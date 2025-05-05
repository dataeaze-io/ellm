import logging
from flask import jsonify, Response

class GetPdf:
    def __init__(self, text_db,app,auth_handler):
        """
        Initialize GetPdf with a database connection.
        """
        self.text_db = text_db
        self.app = app
        self.auth_handler = auth_handler
        self.register_routes()
    
    def register_routes(self):
        """
        Register routes for the PDF retrieval module.
        """
        self.app.route("/pdf/<id>", methods=["GET"])(
            self.auth_handler.login_required(self.get_pdf),
            # self.get_pdf
        )
        
    def get_pdf(self, id):
        try:
            # First check if this ID exists in docmeta
            check_file_query = f"SELECT meta FROM docmeta where id ='{id}';"
            resp = self.text_db.execute_query(check_file_query)
            mime_type = 'application/pdf'

            if resp and len(resp) > 0 and resp[0].get('meta', {}).get('upload_type', '').lower() in ['rcm', 'excel']:
                mime_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

            # Try to get from docdata first
            pdf_query = f"SELECT id, content FROM docdata where id = '{id}';"
            res = self.text_db.execute_query(pdf_query)
            
            pdf_content = None
            if res and len(res) > 0 and "content" in res[0]:
                pdf_content = res[0]["content"]
                logging.info(f"Found content in docdata for id: {id}")
            else:
                logging.info(f"Content not found in docdata for id: {id}, checking doccompare")
                
                # Try direct access to doccompare table
                # Check if the document exists first
                check_doc_query = f"SELECT document_id FROM doccompare WHERE document_id = '{id}';"
                doc_exists = self.text_db.execute_query(check_doc_query)
                
                if not doc_exists or len(doc_exists) == 0:
                    logging.warning(f"Document ID {id} not found in doccompare table")
                    return (
                        jsonify({"message": f"Document ID {id} not found in our database."}),
                        404,
                    )
                
                # Now fetch the binary content
                compare_query = f"SELECT binarycontent FROM doccompare WHERE document_id = '{id}';"
                logging.info(f"Executing query: {compare_query}")
                compare_res = self.text_db.execute_query(compare_query)
                
                if compare_res and len(compare_res) > 0:
                    if "binarycontent" in compare_res[0]:
                        pdf_content = compare_res[0]["binarycontent"]
                        logging.info(f"Found binary content for id: {id}")
                    else:
                        logging.warning(f"binarycontent field not found in result. Fields: {list(compare_res[0].keys())}")
                else:
                    logging.warning(f"No results returned from doccompare query for id: {id}")
            
            if not pdf_content:
                logging.warning(f"No PDF content found for id: {id}")
                return (
                    jsonify({"message": "Sorry, we do not have the requested PDF in our database."}),
                    404,
                )

            # Convert the content to bytes and return the PDF as a response
            try:
                pdf_bytes = bytes(pdf_content)
                logging.info(f"Successfully converted content to bytes for id: {id}")
                return Response(pdf_bytes, mimetype=mime_type)
            except Exception as byte_error:
                logging.error(f"Error converting content to bytes: {str(byte_error)}")
                return (
                    jsonify({"message": f"Error processing document: {str(byte_error)}"}),
                    500,
                )

        except Exception as e:
            logging.error(f"Error in get_pdf for id {id}: {str(e)}", exc_info=True)
            return (
                jsonify({"message": f"An error occurred: {str(e)}"}),
                500,
            )