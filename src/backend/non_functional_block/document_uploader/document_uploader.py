"""Module for Chat Bot functionality."""

from datetime import datetime
import os
from flask import jsonify, request
import json
from threading import Thread
import uuid
import pytz
import random
import xxhash
import subprocess
from pathlib import Path
import logging
from src.backend.non_functional_block.rbac.access_required import api_access_required
from src.backend.utils.tracer import trace
from src.backend.non_functional_block.document_uploader.auditor_document_handler import AuditorDocumentHandler
from src.backend.non_functional_block.data_pipeline.core.handler import (
    get_file_processor_handler
)
from src.backend.core.handler import get_billing_decorator

class DocumentUploaderWrapper:
    """
    Wrapper class for DocumentUploader to handle file uploads.
    """

    def __init__(self,app,statedb_manager,text_db,command,session,connector,upload_cfg,data_loader,cfg,audit,prompt_processor,license_manager):
        """
        Initialize the DocumentUploaderWrapper with a DocumentUploader instance.

        :param document_uploader: An instance of DocumentUploader.
        """
        self.app = app
        self.text_db = text_db
        self.commands = command
        self.session = session
        self.connector = connector
        self.upload_cfg = upload_cfg
        self.data_loader = data_loader
        self.statedb_manager=statedb_manager
        self.cfg = cfg
        self.audit = audit
        self.processor = get_file_processor_handler(file_type='pdf', chunk_size=self.upload_cfg['CHUNK_SIZE'], chunk_overlap=self.upload_cfg['CHUNK_OVERLAP'], connector=self.connector)

        self.logger = logging.getLogger(__name__)
        self.prompt_processor = prompt_processor
        self.license_manager=license_manager
        self.document_handler = AuditorDocumentHandler(text_db, command, upload_cfg,cfg)
        self.billing_guard = get_billing_decorator(self.cfg)
        self.register_routes()
        
    def register_routes(self):
        """
        Registers all the API endpoints associated with document upload.
        """
        self.app.route("/upload_doc/upload_file_type", methods=["POST"])(self.upload_file_type)
        # self.app.route("/upload_doc", methods=["POST","GET"])(api_access_required()(self.upload_docs))
        self.app.route("/upload_doc", methods=["POST","GET"])(
            api_access_required()(
                self.license_manager.license_validator(
                    self.billing_guard(
                        self.upload_docs
                    )
                )
            )
        )

  
        self.app.route("/check_status")(self.check_status)
        
    def _get_file_type(self, mimetype):
        """
        Maps MIME type to supported file types.

        Parameters
        ----------
        mimetype : str
            MIME type of the uploaded file.

        Returns
        -------
        str or None
            'pdf', 'excel' or None if unsupported.
        """
        allowed_types = {
            'application/pdf': 'pdf',
            'application/vnd.ms-excel': 'excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'excel',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'word',
            'application/msword': 'word'
        }
        return allowed_types.get(mimetype)
        
    def upload_file_type(self):
        """
        Endpoint to determine the file type (PDF or Excel) based on MIME type.

        Returns
        -------
        Response
            JSON response with detected file type or error message.
        """
        file = None
        file_mime_type = None
        file_type = None
        try:
            if 'file' not in request.files:
                # Clean up before returning
                del file, file_mime_type, file_type
                return jsonify({'error': 'No file part'}), 400

            file = request.files['file']

            if file.filename == '':
                # Clean up before returning
                del file, file_mime_type, file_type
                return jsonify({'error': 'No selected file'}), 400

            # Get the MIME type from the uploaded file
            file_mime_type = file.mimetype
            file_type = self._get_file_type(file_mime_type)

            if file_type:
                # Clean up before returning success
                del file, file_mime_type
                return jsonify({'file_type': file_type}), 200
            else:
                # Clean up before returning error
                del file, file_mime_type, file_type
                return jsonify({'error': 'Invalid file type'}), 400
        except Exception as e:
            self.logger.exception(f"Error in upload_file_type: {e}")
            # Clean up before returning on error
            if file is not None:
                del file
            if file_mime_type is not None:
                del file_mime_type
            if file_type is not None:
                del file_type
            return jsonify({'error': 'We couldn’t identify the uploaded file type. Please upload a valid PDF or Excel file.'}), 400
        
    def _generate_pdf_id(self, content):
        """
        Generates a SHA256 hash as a unique ID for the PDF.

        Parameters
        ----------
        content : bytes
            Binary content of the file.

        Returns
        -------
        str
            SHA256 hash string.
        """
        hash_object = xxhash.xxh64()
        hash_object.update(content)
        hash_digest = hash_object.hexdigest()
        # Clean up hash_object after use
        del hash_object
        return hash_digest
    
    def _normalize_date(self, date):
        """
        Normalizes the date string to a standard format.

        Parameters
        ----------
        date_str : str
            Date string to normalize.

        Returns
        -------
        str
            Normalized date string.
        """
        timezone = None
        current_time_ist = None
        try:
            if len(date)==0:
                timezone = pytz.timezone('Asia/Kolkata')
                current_time_ist = datetime.now(timezone)
                date = current_time_ist.strftime('%d-%m-%Y')
            elif "/" in date:
                date = date.replace("/","-")
            print("setdate:-", date,type(date),len(date), flush=True)
            return date
        except ValueError:
            return None
        finally:
            # Clean up objects only if they were created
            if timezone is not None:
                del timezone
            if current_time_ist is not None:
                del current_time_ist
        
    def _create_error_response(self, message, status=400):
        """
        Creates standardized error response.

        Parameters
        ----------
        message : str
            Error message
        status : int
            HTTP status code (default is 400)

        Returns
        -------
        tuple
            JSON response and status code
        """
        return jsonify({
            "content_type": "DzTextUiComponent",
            "content": {"asstresponse": message},
        }), status
        
    def _validate_file(self, file):
        """
        Validates uploaded file.
        
        Parameters
        ----------
        file : FileStorage
            Uploaded file object
            
        Returns
        -------
        tuple or None
            Error response tuple if validation fails, None if passes
        """
        if not file:
            return self._create_error_response("No file part in the request")
            
        if file.filename == '':
            return self._create_error_response("No file selected for uploading")
            
        if not file.filename.lower().endswith(('.pdf', '.xls', '.xlsx', '.doc', '.docx')):
            return self._create_error_response("Only PDF, EXCEL, WORD files are allowed")

            
        return None
    
    def _prepare_excel_file_info(self, file, custom_regulator_name):
        """
        Feature-specific method for Excel file info preparation.
        
        Parameters
        ----------
        file : FileStorage
            Uploaded file
        custom_regulator_name : str
            Regulator name
            
        Returns
        -------
        dict
            Excel file info
        """
        custom_regulator = None
        prefixed_values = None
        selected_value = None
        file_info = None
        upload_type = None
        try:
            # Extract Excel-specific metadata
            custom_regulator_name = request.form.get("selected Regulator", "")
            custom_regulator = [i.replace(" ", "_").lower() for i in custom_regulator_name.split(",")]
            
            # Feature-specific logic for selecting regulator
            prefixed_values = [item for item in custom_regulator if item != "internal_guidelines" and item.endswith("internal_guidelines")]
            selected_value = random.choice(prefixed_values) if prefixed_values else "internal_guidelines"
            custom_regulator_name = selected_value
            # Clean up temporary lists
            del custom_regulator, prefixed_values, selected_value

            # Set processor for Excel files
            self.statedb_manager.processor = get_file_processor_handler(file_type='excel', connector=self.connector)
            
            # Parse file info
            file_info = request.form.get("file_info")
            print("file_info", file_info, flush=True)
            file_info = json.loads(file_info)
            upload_type = "excel"
            file_info.update({"upload_type": str(upload_type)})
            file_info.update({"header_row_no": int(file_info['header'])-1})
            # Clean up upload_type after use
            del upload_type

            return file_info
        except Exception as e:
            self.logger.error("Bad JSON in file_info: %s", e)
            self.logger.exception(f"Error in _prepare_excel_file_info: {e}")
            # Clean up objects conditionally on error
            if custom_regulator is not None:
                del custom_regulator
            if prefixed_values is not None:
                del prefixed_values
            if selected_value is not None:
                del selected_value
            if upload_type is not None:
                del upload_type
            return None
    
    @trace  
    # @billing_spike_guard  #uncomment only for saas
    def upload_docs(self):
        """
        Endpoint to handle uploading of PDF or Excel documents.
        Triggers asynchronous processing if file is new.

        Returns
        -------
        Response
            202 if accepted, 400 if failed, or 200 if duplicate with results.
        """
        try:
            subject = request.form.get("subject")
            date = request.form.get("date", "")
            custom_regulator_name = request.form.get("regulator", "")
            custom_regulator_name = custom_regulator_name.replace(" ", "_").lower()
            print("presetdate:-", date,type(date),len(date),"custom_regulator_name",custom_regulator_name, flush=True)
            date = self._normalize_date(date)
            file = request.files['file']
            validation_error = self._validate_file(file)
            if validation_error:
                return validation_error
            
            if file.filename.lower().endswith(('.xls', '.xlsx')):
                custom_regulator_name = request.form.get("selected Regulator", "")
                custom_regulator = [i.replace(" ", "_").lower() for i in custom_regulator_name.split(",")]
                prefixed_values = [item for item in custom_regulator if item != "internal_guidelines" and item.endswith("internal_guidelines")]
                selected_value = random.choice(prefixed_values) if prefixed_values else "internal_guidelines"
                custom_regulator_name = selected_value#custom_regulator_name.replace(" ", "_").lower()
                # Clean up temporary lists after use
                del custom_regulator, prefixed_values, selected_value
                self.statedb_manager.processor = get_file_processor_handler(file_type='excel', connector=self.connector)
                file_info = request.form.get("file_info")
                file_info=json.loads(file_info)
                upload_type = "excel"#request.form.get("documentType")
                file_info.update({"upload_type":str(upload_type)})
                file_info.update({"header_row_no":int(file_info['header'])-1})
                print("file_info",file_info,flush=True)
                # Clean up upload_type after use
                del upload_type
            else:
                file_info=None
            file_content = file.read()
            pdf_id = self._generate_pdf_id(file_content)
            if self.cfg['WORKSPACE']:
                username = self.session.get("email").lower()
                pdf_id = f"{pdf_id}_{username}"
                # Clean up username after use
                del username
            file_extension = Path(file.filename.lower()).suffix
            file.seek(0)  # Reset the file pointer to the beginning
            task_id = str(uuid.uuid4())
            command = self.commands.get("action")
            user_name = self.session["user_name"]
            email = self.session["email"]
            session_copy = dict(self.session) if hasattr(self, 'session') and self.session else {}
            self._update_connector_session(email)
            existing_doc = self.document_handler.handle_existing_document(file_id=pdf_id)
            if existing_doc:
                # Clean up objects before returning
                del file, validation_error, file_content, file_extension, task_id, command, user_name, email, session_copy
                return existing_doc
            else:
                response = jsonify({"message": "Document upload accepted. You will be notified when the processing is complete.","taskID":task_id})
                # response = jsonify({"message": "Document upload accepted. You will be notified when the processing is complete.","pdf_id":pdf_id})
                self.text_db.create_upload_entry(task_id,"accepted",{'id':pdf_id})
                limit_allowed,jsonfied_response =self.audit.audit_access({"document_id":pdf_id,"subject":subject},use_function_name_as_class_name=True)
                if not limit_allowed:
                    # Clean up objects before returning
                    del file, validation_error, existing_doc, response, limit_allowed
                    return jsonfied_response
                process_thread = Thread(target=self.process_document, args=(file_content, pdf_id, subject, date, command, task_id, user_name, custom_regulator_name, file_info, file_extension,email,session_copy))
                process_thread.start()
                # Clean up objects after thread starts (thread has copies of needed args)
                del file, validation_error, existing_doc, limit_allowed, jsonfied_response
                return response, 202
        except Exception as e:
            self.logger.exception(f"Error in upload_docs: {e}")
            return self._create_error_response(
                "An error occurred while uploading the document. Please try again later."
            )
    
    def _get_current_timestamp(self):
        """
        Returns current timestamp in IST timezone.
        s
        Returns
        -------
        str
            Current timestamp in DD-MM-YYYY HH:MM:SS format
        """
        ist_timezone = pytz.timezone('Asia/Kolkata')
        current_time_ist = datetime.now(ist_timezone)
        timestamp = current_time_ist.strftime('%d-%m-%Y %H:%M:%S')
        # Clean up temporary objects
        del ist_timezone, current_time_ist
        return timestamp
    
    
    def _create_metadata(self, file_id, subject, date, user_name, file_info):
        """
        Creates metadata for document.
        
        Parameters
        ----------
        file_id : str
            File ID
        subject : str
            Document subject
        date : str
            Document date
        user_name : str
            Uploader username
        file_info : dict or None
            Additional file info
            
        Returns
        -------
        list
            List containing metadata dict
        """
        checklist_timestamp = self._get_current_timestamp()
        metadata = [{
            "id": file_id,
            "subject": subject,
            "date": date,
            "regulator_document_type": "upload_doc",
            "document_uploader": user_name,
            "checklist_timestamp": checklist_timestamp
        }]
        
        if file_info is not None:
            metadata[0].update(file_info)

        # Clean up timestamp after use
        del checklist_timestamp
        return metadata
    
    def _save_file(self, file_content, pdf_id,file_extension):
        """
        Saves the uploaded file to the specified path.

        Parameters
        ----------
        file_content : bytes
            Content of the uploaded file.
        file_path : str
            Path where the file will be saved.
        file_extension : str
            File extension (.pdf, .xls, .xlsx)
        """
        destination_folder = None
        word_file_path = None
        pdf_file_path = None
        file_path = None
        try:
            destination_folder = self.upload_cfg[self.upload_cfg["DESTINATION_TYPE"]]["DESTINATION_FOLDER_PATH"] + "/" + self.upload_cfg[self.upload_cfg["DESTINATION_TYPE"]]["PDF_FOLDER_NAME"]
            os.makedirs(destination_folder, exist_ok=True)

            # For Word files: first save locally, then convert to PDF
            if file_extension in ['.doc', '.docx']:
                word_file_path = os.path.join(destination_folder, f"{pdf_id}{file_extension}")
                with open(word_file_path, "wb") as f:
                    f.write(file_content)
                # Convert Word to PDF
                pdf_file_path = self._convert_word_to_pdf(word_file_path, destination_folder)
                return [pdf_file_path]  # return as list

            # For PDF or other files
            file_path = os.path.join(destination_folder, f"{pdf_id}{file_extension}")
            self.connector.save_pdf(file_content, file_path)
            return [file_path]  # return as list
        finally:
            # Clean up temporary path objects only if they were assigned
            if destination_folder is not None:
                del destination_folder
            if word_file_path is not None:
                del word_file_path
            if pdf_file_path is not None:
                del pdf_file_path
            if file_path is not None:
                del file_path

    def process_document(self, file_content, pdf_id, subject, date, command, task_id, user_name, custom_regulator_name, file_info,file_extension,email,session_data):
        """
        Background task to save and process uploaded document.

        Parameters
        ----------
        file_content : bytes
            Content of the uploaded file.
        pdf_id : str
            Unique ID of the file.
        subject : str
            Subject associated with the document.
        date : str
            Upload date.
        command : object
            Command logic handler.
        task_id : str
            Task ID for tracking processing.
        user_name : str
            Name of the user who uploaded the file.
        custom_regulator_name : str
            Normalized regulator name for document tagging.
        file_info : dict or None
            Metadata for Excel files.
        file_extension : str
            File extension (.pdf, .xls, .xlsx)
        """
        file_path = None
        metadata = None
        status = None
        try:
            self.session = session_data            
            self._update_connector_session(email)
            
            #save file
            file_path =  self._save_file(file_content, pdf_id,file_extension)
            # Clean up file_content and file_extension after saving
            del file_content, file_extension

            #create metadata
            metadata = self._create_metadata(pdf_id, subject, date, user_name, file_info)
            # Clean up individual metadata components after creating metadata dict
            del subject, date, user_name

            # Update task status
            self.text_db.update_upload_status(task_id,"processing",metadata[0])
            
            # Adjust file path for Azure storage if needed
            if self.upload_cfg["DESTINATION_TYPE"] == "AZURESTORE":
                file_path = [self.upload_cfg[self.upload_cfg["DESTINATION_TYPE"]]["PDF_FOLDER_NAME"] + "/" + pdf_id + ".pdf"]
                
            #process document
            self.data_loader.run(files_to_be_processed=file_path, metas_to_be_processed=metadata, custom_regulator_name=custom_regulator_name, file_info=file_info,parallel=False)
            # Clean up after processing
            del file_path, file_info

            #update status and metadata
            status = {"status":"completed"}
            self.text_db.update_metadata(id=pdf_id,updates=status, regulator=custom_regulator_name)
            self.text_db.update_upload_status(task_id, "completed", metadata[0])

            # Clean up remaining objects after successful processing
            del command, email, session_data, pdf_id, task_id, custom_regulator_name, metadata, status

        except Exception as e:
            print("error in process_document", e, flush=True)
            self.logger.exception(f"Error in process_document: {e}")
            self.text_db.update_upload_status(task_id,"failed",{'id':pdf_id,'error':str(e)})
            # Clean up remaining objects conditionally on error
            if command is not None:
                del command
            if email is not None:
                del email
            if session_data is not None:
                del session_data
            if pdf_id is not None:
                del pdf_id
            if task_id is not None:
                del task_id
            if custom_regulator_name is not None:
                del custom_regulator_name
            if metadata is not None:
                del metadata
            if status is not None:
                del status
            if file_path is not None:
                del file_path

    def _handle_completed_status(self, status_info):
        """
        Handles completed document status.
        
        Parameters
        ----------
        status_info : list
            Status information
            
        Returns
        -------
        tuple
            Response and status code
        """
        subject = status_info[0]['meta'].get('subject')
        res = jsonify({
            "content_type": "DzTextUiComponent",
            "content": {"title": subject},
        })
        # Clean up subject after use
        del subject
        return res, 200
    
    def check_status(self):
        """
        Endpoint to check the status of a previously uploaded document.

        Returns
        -------
        Response
            JSON containing processing status or result.
        """
        task_id = None
        status_info = None
        status = None
        try:
            task_id = request.args.get('task_id')
            status_info = self.text_db.check_upload_status(task_id)
            if len(status_info) > 0:
                status = status_info[0]['status']
                if status == 'completed':
                    result = self._handle_completed_status(status_info)
                    # Clean up before returning
                    del task_id, status_info, status
                    return result
                elif status == 'failed':
                    # Clean up before returning
                    del task_id, status_info, status
                    return self._create_error_response("Error processing document, please try again later",status=500)

                else:
                    # Clean up before returning
                    del task_id, status_info, status
                    return jsonify({"status": "processing"}), 202
            else:
                # Clean up before returning
                del task_id, status_info, status
                return self._create_error_response("Error processing document, please try again later",status=404)

        except Exception as e:
            self.logger.exception(f"Error in check_status: {e}")
            # Clean up before returning on error
            if task_id is not None:
                del task_id
            if status_info is not None:
                del status_info
            if status is not None:
                del status
            return jsonify({'error': 'Unable to check document status at the moment.'}), 500
    
    def _update_connector_session(self, user_name):
        """Update the connector's subscription handler session with current user info."""
        current_session = None
        try:
            if hasattr(self.connector, 'subscription_handler') and self.connector.subscription_handler:
                # Get current Flask session
                from flask import session as flask_session, has_request_context
                
                current_session = {}
                
                # Try to get session from Flask first
                if has_request_context():
                    try:
                        current_session = dict(flask_session)
                        print(f"✅ Got Flask session: {list(current_session.keys())}", flush=True)
                    except Exception as e:
                        print(f"⚠️ Could not access Flask session: {e}", flush=True)
                
                # Ensure user email is in session
                if not current_session.get('email') and user_name:
                    current_session['email'] = user_name
                    current_session['username'] = user_name
                    current_session['user_name'] = user_name
                    
                # Also use the wrapper's session if available
                if hasattr(self, 'session') and self.session:
                    for key, value in self.session.items():
                        if key not in current_session:
                            current_session[key] = value
                            
                print(f"✅ Final session to update: {list(current_session.keys())}", flush=True)
                
                # Update the subscription handler's session
                self.connector.subscription_handler.session = current_session
                print(f"✅ Updated subscription handler session with user: {current_session.get('email', 'no-email')}", flush=True)
                
        except Exception as e:
            print(f"❌ Error updating connector session: {e}", flush=True)
        finally:
            # Clean up temporary session object only if it was created
            if current_session is not None:
                del current_session
    
    def _convert_word_to_pdf(self, input_file: str, upload_folder) -> str:
        """
        Converts a Word document (DOC/DOCX) to a PDF using LibreOffice in headless mode.
        Returns the file path of the converted PDF.
        """
        output_folder = None
        command = None
        base_name = None
        pdf_file = None
        try:
            output_folder = upload_folder
            command = [
                'libreoffice',
                '--headless',
                "--convert-to", "pdf",
                "--outdir", output_folder,
                input_file
            ]

            subprocess.run(command, check=False)
            base_name = os.path.splitext(os.path.basename(input_file))[0]
            pdf_file = os.path.join(output_folder, f"{base_name}.pdf")
            logging.info(f"Converted {input_file} to {pdf_file}")
            return pdf_file
        finally:
            # Clean up temporary objects only if they were assigned
            if output_folder is not None:
                del output_folder
            if command is not None:
                del command
            if base_name is not None:
                del base_name