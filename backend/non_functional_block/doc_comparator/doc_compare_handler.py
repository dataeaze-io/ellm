"""doc comparator handler module."""

import logging
import pandas as pd
from flask import jsonify
import json
logging.basicConfig(level=logging.INFO)

class CompareDocHandler:
    def __init__(self:"CompareDocHandler" ,text_db,comparedoc_obj,cfg):
        self.text_db = text_db
        self.comparedoc_obj = comparedoc_obj
        self.cfg=cfg
    
    def browse_comparedoc_result(self:"CompareDocHandler",lob_list:list) -> list:
        """Compare two documents and return the comparison result."""
        if not lob_list:
            return [] 
        query = """
            SELECT doc1_id, doc1_name, doc2_id, doc2_name, id, lob, status, username, date 
            FROM comparedocresult 
            WHERE LOWER(lob) IN ({lob_list})
        """  

        query = query.format(lob_list=lob_list)
        # Assuming execute_query supports parameterized queries
        result = self.text_db.execute_query(query)
        return result
    
    def get_count(self:"CompareDocHandler", lob_list) ->list:
        """Get the count of comparison results."""
        if not lob_list:
            return [] 
        query = """SELECT COUNT(*) FROM comparedocresult WHERE LOWER(lob) IN ({lob_list})"""
        # Assuming execute_query supports parameterized queries
        query = query.format(lob_list=lob_list)
        result = self.text_db.execute_query(query)
        return result
    
    def get_result(self:"CompareDocHandler", doc1_id:str, doc2_id:str) -> list:
        """Get existing comparison result from database"""
        try:
            logging.info("Getting existing comparison result from database")
            query = """
            SELECT * FROM comparedocresult 
            WHERE doc1_id = :doc1_id AND doc2_id = :doc2_id
            ORDER BY date DESC
            """
            params = {'doc1_id': doc1_id, 'doc2_id': doc2_id}
            
            result = self.text_db.execute_query(query, params)
            # First explicitly check if we have results and if any have completed status
            if result and len(result) > 0:
                completed_results = [r for r in result if r['status'] == 'completed']
                processing_result = [r for r in result if r['status'] == 'Processing']
                if completed_results:
                    # Use the most recent completed result
                    completed_result = completed_results[0]
                    logging.info("Completed comparison result found in database")
                    payload = json.loads(completed_result['result'])
                    # Extract and convert the final_df JSON string to a DataFrame
                    df_existing_result = pd.read_json(payload['final_df']) 
                    # Extract pages_base64 from the payload
                    pages_base64 = payload['pages_base64']
                    
                    # Get document names
                    doc1_name = completed_result['doc1_name']
                    doc2_name = completed_result['doc2_name']
                    
                    excel_base64 = self.comparedoc_obj.generate_excel_base64(df_existing_result, doc1_name, doc2_name)
                    structure_response = self.comparedoc_obj.response_structure(
                        df_existing_result.to_dict(orient='records'),
                        doc1_id, 
                        doc2_id,
                        doc1_name,
                        doc2_name,
                        excel_base64,
                        self.cfg,
                        self.text_db,
                        pages_base64 
                    )
                    return structure_response
                elif processing_result:
                    # If there is a processing result, return it
                    logging.info("Processing comparison result found in database")
                    return jsonify({"message": "Document comparison is still processing."}), 202
                else:
                    print("No completed results found, only found statuses:", 
                        [r['status'] for r in result], flush=True)
            
            print("No matching comparison results found", flush=True)
            return None
                
        except Exception:
            logging.error("Error retrieving comparison result")
            print("Error retrieving comparison result", flush=True)
            return None
                
    def comparedoc_check_status(self:"CompareDocHandler",task_id):
        """Check the status of the document comparison task."""
        
        query = """
        SELECT status FROM comparedocresult WHERE id = :task_id
        """
        params = {'task_id': task_id}
        status_info = self.text_db.execute_query(query, params)
        return status_info
        