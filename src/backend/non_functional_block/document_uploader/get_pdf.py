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
        check_file_query = None
        resp = None
        mime_type = None
        pdf_query = None
        res = None
        pdf_content = None
        check_doc_query = None
        doc_exists = None
        compare_query = None
        compare_res = None
        pdf_bytes = None
        try:
            # First check if this ID exists in docmeta
            check_file_query = f"SELECT meta FROM docmeta where id ='{id}';"
            resp = self.text_db.execute_query(check_file_query)
            mime_type = 'application/pdf'

            if resp and len(resp) > 0 and resp[0].get('meta', {}).get('upload_type', '').lower() in ['rcm', 'excel']:
                mime_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

            # Clean up check_file_query and resp after use
            del check_file_query, resp

            # Try to get from docdata first
            pdf_query = f"SELECT id, content FROM docdata where id = '{id}';"
            res = self.text_db.execute_query(pdf_query)
            # Clean up pdf_query after execution
            del pdf_query

            pdf_content = None
            if res and len(res) > 0 and "content" in res[0]:
                pdf_content = res[0]["content"]
                logging.info(f"Found content in docdata for id: {id}")
                # Clean up res after extracting content
                del res
            else:
                # Clean up res before proceeding
                del res
                logging.info(f"Content not found in docdata for id: {id}, checking doccompare")

                # Try direct access to doccompare table
                # Check if the document exists first
                check_doc_query = f"SELECT document_id FROM doccompare WHERE document_id = '{id}';"
                doc_exists = self.text_db.execute_query(check_doc_query)
                # Clean up check_doc_query after execution
                del check_doc_query

                if not doc_exists or len(doc_exists) == 0:
                    logging.warning(f"Document ID {id} not found in doccompare table")
                    # Clean up before returning
                    del doc_exists, mime_type, pdf_content
                    return (
                        jsonify({"message": f"Document ID {id} not found in our database."}),
                        404,
                    )

                # Clean up doc_exists after check
                del doc_exists

                # Now fetch the binary content
                compare_query = f"SELECT binarycontent FROM doccompare WHERE document_id = '{id}';"
                logging.info(f"Executing query: {compare_query}")
                compare_res = self.text_db.execute_query(compare_query)
                # Clean up compare_query after execution
                del compare_query

                if compare_res and len(compare_res) > 0:
                    if "binarycontent" in compare_res[0]:
                        pdf_content = compare_res[0]["binarycontent"]
                        logging.info(f"Found binary content for id: {id}")
                    else:
                        logging.warning(f"binarycontent field not found in result. Fields: {list(compare_res[0].keys())}")
                else:
                    logging.warning(f"No results returned from doccompare query for id: {id}")

                # Clean up compare_res after use
                del compare_res

            if not pdf_content:
                logging.warning(f"No PDF content found for id: {id}")
                # Clean up before returning
                del mime_type, pdf_content
                return (
                    jsonify({"message": "Sorry, we do not have the requested PDF in our database."}),
                    404,
                )

            # Convert the content to bytes and return the PDF as a response
            try:
                pdf_bytes = bytes(pdf_content)
                logging.info(f"Successfully converted content to bytes for id: {id}")
                # Clean up pdf_content after conversion
                del pdf_content
                return Response(pdf_bytes, mimetype=mime_type)
            except Exception as byte_error:
                logging.error(f"Error converting content to bytes: {str(byte_error)}")
                # Clean up before returning
                del pdf_content, mime_type
                return (
                    jsonify({"message": f"Error processing document: {str(byte_error)}"}),
                    500,
                )

        except Exception as e:
            logging.error(f"Error in get_pdf for id {id}: {str(e)}", exc_info=True)
            # Clean up all objects conditionally before returning
            if check_file_query is not None:
                del check_file_query
            if resp is not None:
                del resp
            if mime_type is not None:
                del mime_type
            if pdf_query is not None:
                del pdf_query
            if res is not None:
                del res
            if pdf_content is not None:
                del pdf_content
            if check_doc_query is not None:
                del check_doc_query
            if doc_exists is not None:
                del doc_exists
            if compare_query is not None:
                del compare_query
            if compare_res is not None:
                del compare_res
            if pdf_bytes is not None:
                del pdf_bytes
            return (
                jsonify({"message": f"An error occurred: {str(e)}"}),
                500,
            )