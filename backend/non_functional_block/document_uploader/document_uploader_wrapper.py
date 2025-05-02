"""Module for Chat Bot functionality."""

from datetime import datetime
import hashlib
import os
import pandas as pd
from io import BytesIO
from flask import jsonify, request
import json
from threading import Thread
import uuid
import pytz
import random
from pathlib import Path
import logging
from backend.non_functional_block.rbac.access_required import api_access_required
from backend.utils.tracer import trace

class DocumentUploaderWrapper:
    """
    Wrapper class for DocumentUploader to handle file uploads.
    """

    def __init__(self,app,statedb_manager,text_db,command,session,connector,upload_cfg,data_loader):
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
        self.logger = logging.getLogger(__name__)
        self.register_routes()
        
    def register_routes(self):
        """
        Registers all the API endpoints associated with document upload.
        """
        self.app.route("/upload_doc/upload_file_type", methods=["POST"])(self.upload_file_type)
        self.app.route("/upload_doc", methods=["POST","GET"])(api_access_required()(self.upload_docs))
        self.app.route("/upload_doc/get_excel_sheetname", methods=["POST",'GET'])(self.get_excel_sheetname)
        self.app.route("/upload_doc/get_excel_sheet_columns", methods=["POST",'GET'])(self.get_excel_sheet_columns)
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
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'excel'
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
        try:
            if 'file' not in request.files:
                return jsonify({'error': 'No file part'}), 400

            file = request.files['file']

            if file.filename == '':
                return jsonify({'error': 'No selected file'}), 400

            # Get the MIME type from the uploaded file
            file_mime_type = file.mimetype
            file_type = self._get_file_type(file_mime_type)

            if file_type:
                return jsonify({'file_type': file_type}), 200
            else:
                return jsonify({'error': 'Invalid file type'}), 400
        except Exception as e:
            self.logger.exception(f"Error in upload_file_type: {e}")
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
        hash_obj = hashlib.sha256()
        hash_obj.update(content)
        return hash_obj.hexdigest()
    
    @trace  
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
            if len(date)==0:
                date = pytz.timezone('Asia/Kolkata')
                current_time_ist = datetime.now(date)
                date = current_time_ist.strftime('%d-%m-%Y')
            elif "/" in date:
                date = date.replace("/","-")
            print("setdate:-", date,type(date),len(date), flush=True)
            
            if 'file' not in request.files:
                return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content":{"asstresponse": "No file part in the request"},
                            },
                            ), 400
            
            file = request.files['file']
            
            if file.filename == '':
                return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content":{"asstresponse": "No file selected for uploading"},
                            },
                            ), 400
            
            if not file.filename.lower().endswith(('.pdf', '.xls', '.xlsx')):
                return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content":{"asstresponse": "Only PDF, EXCEL files are allowed"},
                            },
                            ), 400
            
            if file.filename.lower().endswith(('.xls', '.xlsx')):
                custom_regulator_name = request.form.get("selected Regulator", "")
                custom_regulator = [i.replace(" ", "_").lower() for i in custom_regulator_name.split(",")]
                prefixed_values = [item for item in custom_regulator if item != "internal_guidelines" and item.endswith("internal_guidelines")]
                selected_value = random.choice(prefixed_values) if prefixed_values else "internal_guidelines"
                custom_regulator_name = selected_value#custom_regulator_name.replace(" ", "_").lower()
                self.statedb_manager.processor = self.processor(file_type='excel', connector=self.connector)
                file_info = request.form.get("file_info")
                file_info=json.loads(file_info)
                upload_type = "excel"#request.form.get("documentType")
                file_info.update({"upload_type":str(upload_type)})
                file_info.update({"header_row_no":int(file_info['header'])-1})
                print("file_info",file_info,flush=True)
            else:
                file_info=None
            file_content = file.read()
            pdf_id = self._generate_pdf_id(file_content)
            file_extension = Path(file.filename.lower()).suffix
            file.seek(0)  # Reset the file pointer to the beginning
            task_id = str(uuid.uuid4())
            existing_query = """SELECT * from docmeta where id=:pdfid"""
            params = {'pdfid': pdf_id}
            results = self.text_db.execute_query(query=existing_query, params=params)
            command = self.commands.get("action")
            user_name = self.session["user_name"]
            if len(results) > 0 and results[0]['meta'].get('auditor_checklist', None) is not None:
                subject = results[0]['meta']['subject']
                auditors_checklist = results[0]['meta']['auditor_checklist']
                pdf_path = f"{self.cfg['DOMAIN']}pdf/{pdf_id}"
                checklist_creation_date = results[0]["meta"].get("checklist_timestamp","No Date")
                res = self.commands.get("action").response_jsonify((auditors_checklist, subject, pdf_path, checklist_creation_date, pdf_id))
                self.audit.audit_access({"document_id":pdf_id,"subject":subject},use_function_name_as_class_name=True)
                return res, 200
            else:
                response = jsonify({"message": "Document upload accepted. You will be notified when the processing is complete.","taskID":task_id})
                # response = jsonify({"message": "Document upload accepted. You will be notified when the processing is complete.","pdf_id":pdf_id})
                self.text_db.create_upload_entry(task_id,"accepted",{'id':pdf_id})
                process_thread = Thread(target=self.process_document, args=(file_content, pdf_id, subject, date, command, task_id, user_name, custom_regulator_name, file_info, file_extension))
                process_thread.start()
                return response, 202
        except Exception as e:
            self.logger.exception(f"Error in upload_docs: {e}")
            return jsonify(
            {
                "content_type": "DzTextUiComponent",
                "content":{"asstresponse": "An error occurred while uploading the document. Please try again later.."},
                },
                ), 400
    
    def process_document(self, file_content, pdf_id, subject, date, command, task_id, user_name, custom_regulator_name, file_info,file_extension):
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
        try:
            destination_folder = self.upload_cfg[self.upload_cfg["DESTINATION_TYPE"]]["DESTINATION_FOLDER_PATH"] + "/" + self.upload_cfg[self.upload_cfg["DESTINATION_TYPE"]]["PDF_FOLDER_NAME"]
            file_path = [os.path.join(destination_folder, f"{pdf_id}"+f"{file_extension}")]
            self.connector.save_pdf(file_content, file_path[0])
            ist_timezone = pytz.timezone('Asia/Kolkata')
            current_time_ist = datetime.now(ist_timezone)
            checklist_timestamp = current_time_ist.strftime('%d-%m-%Y %H:%M:%S')
            metadata = [{"id": pdf_id, "subject": subject, "date": date, "regulator_document_type": "upload_doc", "document_uploader": user_name, "checklist_timestamp": checklist_timestamp}]
            if file_info is not None:
                metadata[0].update(file_info)
            self.text_db.update_upload_status(task_id,"processing",metadata[0])
            if self.upload_cfg["DESTINATION_TYPE"] == "AZURESTORE":
                file_path = [self.upload_cfg[self.upload_cfg["DESTINATION_TYPE"]]["PDF_FOLDER_NAME"] + "/" + pdf_id + ".pdf"]
            self.data_loader.run(files_to_be_processed=file_path, metas_to_be_processed=metadata, custom_regulator_name=custom_regulator_name, file_info=file_info)
            status = {"status":"completed"}
            self.text_db.update_metadata(id=pdf_id,updates=status, regulator=custom_regulator_name)
            # results = self.text_db.execute_query(query=existing_query, params=params)
            # print("doc result", results,
            self.text_db.update_upload_status(task_id,"completed",metadata[0])

        except Exception as e:
            self.logger.exception(f"Error in process_document: {e}")
            self.text_db.update_upload_status(task_id,"failed",{'id':pdf_id,'error':str(e)})

    def check_status(self):
        """
        Endpoint to check the status of a previously uploaded document.

        Returns
        -------
        Response
            JSON containing processing status or result.
        """
        try:
            task_id = request.args.get('task_id')
            status_info = self.text_db.check_upload_status(task_id)
            if len(status_info) > 0:
                if status_info[0]['status'] == 'completed':
                    subject = status_info[0]['meta'].get('subject')
                    res = jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content":{"title": subject},
                            },
                            )
                    return res, 200

                elif status_info[0]['status'] == 'failed':
                    return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content":{"asstresponse": "Error processing document, please try again later"},
                            },
                            ), 500

                else:
                    return jsonify({"status": "processing"}), 202
            else:
                return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content":{"asstresponse": "Error processing document, please try again later"},
                    },
                    ), 404
        except Exception as e:
            self.logger.exception(f"Error in check_status: {e}")
            return jsonify({'error': 'Unable to check document status at the moment.'}), 500
    
    def get_excel_sheetname(self):
        """
        Endpoint to extract sheet names from an uploaded Excel file.

        Returns
        -------
        Response
            JSON response with list of sheet names or error message.
        """
        if 'file' not in request.files:
            return jsonify({'error': 'No file part in the request'}), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        try:
            # Read the uploaded file into a Pandas ExcelFile object
            excel_file = pd.ExcelFile(BytesIO(file.read()))

            # Get the sheet names
            sheet_names = excel_file.sheet_names

            return jsonify({'sheet_names': sheet_names}), 200
        except Exception as e:
            self.logger.exception(f"Error in get_excel_sheetname: {e}")
            return jsonify({'error': 'Unable to read sheet names. Ensure the Excel file is valid.'}), 500
    
    def get_excel_sheet_columns(self):
        """
        Endpoint to extract column names from a specific sheet of an Excel file.

        Request Form Parameters
        -----------------------
        sheet_name : str
            Name of the Excel sheet.
        header : str
            Row number (1-indexed) to use as the header.

        Returns
        -------
        Response
            JSON with list of column names or error messages.
        """
        # Check if a file is included in the request
        if 'file' not in request.files:
            return jsonify({'error': 'No file part in the request'}), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        # Check if sheet_name is provided
        sheet_name = request.form.get('sheet_name')
        if not sheet_name:
            return jsonify({'error': 'No sheet_name provided'}), 400

        # Check if row_header_no is provided and valid
        row_header_no = request.form.get('header')
        if not row_header_no:
            return jsonify({'error': 'No header provided'}), 400
        
        try:
            row_header_no = int(row_header_no) - 1
        except ValueError:
            return jsonify({'error': 'header must be an integer'}), 400

        try:
            # Read the uploaded Excel file into a DataFrame
            excel_file = pd.ExcelFile(BytesIO(file.read()))
            
            # Ensure the sheet exists
            if sheet_name not in excel_file.sheet_names:
                return jsonify({'error': f'Sheet "{sheet_name}" not found in the file'}), 400

            # Read the sheet without setting a header
            df = pd.read_excel(excel_file, sheet_name=sheet_name, header=None)
            
            # Ensure the row_header_no is within valid range
            if row_header_no >= len(df):
                return jsonify({'error': 'Invalid header: Exceeds total number of rows'}), 400

            # Extract column names from the specified row
            df.columns = df.iloc[row_header_no].astype(str)
            df = df[row_header_no + 1:].reset_index(drop=True)  # Remove the header row from data
            
            # Get the column list
            columns = df.columns.tolist()
            
            # Check if all columns are "nan"
            if all(col.lower() == "nan" for col in columns):
                return jsonify({'error': 'Invalid header row: Please select a correct header row to get column names.'}), 400
            
            columns = [col for col in columns if col != "nan"]

            if any(str(col).startswith("Unnamed") for col in columns):
                return jsonify({'error': 'Invalid format: Some columns are unnamed. Ensure the specified header row contains valid column names.'}), 400

            return jsonify({'columns': columns}), 200
        except Exception as e:
            self.logger.exception(f"Error in get_excel_sheet_columns: {e}")
            return jsonify({'Failed to extract columns. Please verify the header row and file format.'}), 500

