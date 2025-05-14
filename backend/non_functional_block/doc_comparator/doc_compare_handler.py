"""doc comparator handler module."""

import logging
import pandas as pd
from flask import jsonify
import json
from backend.non_functional_block.rbac.rbac_handler import RBACManager
from backend.non_functional_block.user_management.user_management_handler import DZUserManagementHandler
from backend.non_functional_block.doc_comparator.excel_generation import ExcelGeneration

logging.basicConfig(level=logging.INFO)

class CompareDocHandler:
    def __init__(self:"CompareDocHandler" ,text_db,comparedoc_obj,cfg,user_db,session):
        self.text_db = text_db
        self.comparedoc_obj = comparedoc_obj
        self.cfg=cfg
        self.user_db=user_db
        self.session=session
        self.rbac_handler = RBACManager(session=self.session, user_db=self.user_db,cfg=self.cfg)
        self.user_management_handler = DZUserManagementHandler(cfg=self.cfg,session=self.session, user_db=self.user_db)
        self.excel_generation = ExcelGeneration()
        
    
    def _get_user_lob_info(self):
        """Helper method to get user LOB info and superadmin status."""
        email = self.session.get("email")
        is_super_admin = self.rbac_handler.check_super_admin()
        lob_list = []
        
        if not is_super_admin:
            lob_str = self.user_management_handler.get_user_lob(email)
            logging.info(f"LOB: {lob_str}")
            lob_list = [lob.strip() for lob in lob_str.split(",")] if lob_str else []
            
        return is_super_admin, lob_list
    
    def browse_comparedoc_result(self: "CompareDocHandler") -> list:
        """Fetch comparison results filtered by user's LOB."""
        is_super_admin, lob_list = self._get_user_lob_info()
        if is_super_admin:
            query = """
            SELECT doc1_id, doc1_name, doc2_id, doc2_name, id, lob, status, username, date, start_time, end_time
            FROM comparedocresult
            ORDER BY date DESC;
            """
            result = self.text_db.execute_query(query)  # pass flat tuple
            return result
        query = """
            SELECT doc1_id, doc1_name, doc2_id, doc2_name, id, lob, status, username, date, start_time, end_time
            FROM comparedocresult
            WHERE lob IN ({})
            ORDER BY date DESC;
        """.format(','.join([f":lob_{i}" for i in range(len(lob_list))]))
        
        params = {f"lob_{i}": lob for i, lob in enumerate(lob_list)}
        
        try:
            return self.text_db.execute_query(query, params)
        except Exception:
            logging.exception("Error fetching comparison results")
            return []

    def get_count(self: "CompareDocHandler") -> int:
        """Get the count of comparison results."""
        try:
            is_super_admin, lob_list = self._get_user_lob_info()
            if is_super_admin:
                query = """
                SELECT COUNT(*) 
                FROM comparedocresult;
                """
                result = self.text_db.execute_query(query)  # pass flat tuple
                if result and len(result) > 0:
                    count = result[0]['count'] 
                    return count
            if not lob_list:
                logging.info("No LOBs found for user")
                return 0
                
            # Create proper IN clause for multiple LOBs
            query = """
                SELECT COUNT(*)
                FROM comparedocresult
                WHERE lob IN ({});
            """.format(','.join([f":lob_{i}" for i in range(len(lob_list))]))
            
            params = {f"lob_{i}": lob for i, lob in enumerate(lob_list)}
            
            result = self.text_db.execute_query(query, params)
            
            if result and len(result) > 0:
                count = result[0]['count']
                logging.info(f"Found {count} records for LOBs: {lob_list}")
                return count
            return 0

        except Exception as e:
            logging.error(f"Error in get_count: {e}")
            return 0
            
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
                    
                    excel_base64 = self.excel_generation.generate_excel_base64(df_existing_result, doc1_name, doc2_name)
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
    
