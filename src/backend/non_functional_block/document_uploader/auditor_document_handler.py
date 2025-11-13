# Feature-specific code should be in separate classes/modules
class AuditorDocumentHandler:
    """
    Handles auditor document specific operations.
    This is an example of how feature-specific code could be extracted.
    """
    
    def __init__(self, text_db, commands, upload_cfg,cfg):
        self.text_db = text_db
        self.commands = commands
        self.upload_cfg = upload_cfg,
        self.cfg = cfg
    
    def _check_for_existing_document(self, file_id):
        """
        Checks if document already exists in database.
        
        Parameters
        ----------
        file_id : str
            File ID to check
            
        Returns
        -------
        list
            Query results if document exists
        """
        existing_query = """SELECT * from docmeta where id=:pdfid"""
        params = {'pdfid': file_id}
        result = self.text_db.execute_query(query=existing_query, params=params)
        # Clean up temporary objects
        del existing_query, params
        return result
        
    def handle_existing_document(self, file_id):
        """
        Handles existing auditor documents.
        
        Parameters
        ----------
        file_id : str
            File ID
            
        Returns
        -------s
        tuple or None
            Response tuple if document exists with auditor checklist, None otherwise
        """
        results = None
        subject = None
        auditors_checklist = None
        pdf_path = None
        checklist_creation_date = None
        command = None
        res = None
        try:
            results = self._check_for_existing_document(file_id)
            if len(results) > 0 and results[0]['meta'].get('auditor_checklist', None) is not None:
                subject = results[0]['meta']['subject']
                auditors_checklist = results[0]['meta']['auditor_checklist']
                pdf_path = f"{self.cfg['DOMAIN']}pdf/{file_id}"
                checklist_creation_date = results[0]["meta"].get("checklist_timestamp", "No Date")

                command = self.commands.get("action")
                res = command.response_jsonify((auditors_checklist, subject, pdf_path, checklist_creation_date, file_id))
                # Clean up before returning
                del results, subject, auditors_checklist, pdf_path, checklist_creation_date, command
                return res, 200

            # Clean up before returning None
            del results, subject, auditors_checklist, pdf_path, checklist_creation_date, command, res
            return None
        except Exception:
            # Clean up on exception
            if results is not None:
                del results
            if subject is not None:
                del subject
            if auditors_checklist is not None:
                del auditors_checklist
            if pdf_path is not None:
                del pdf_path
            if checklist_creation_date is not None:
                del checklist_creation_date
            if command is not None:
                del command
            if res is not None:
                del res
            raise