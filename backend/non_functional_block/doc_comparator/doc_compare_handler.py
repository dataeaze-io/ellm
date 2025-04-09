"""doc comparator handler module."""

import logging
import pandas as pd
from flask import jsonify
import json
logging.basicConfig(level=logging.INFO)

class CompareDocHandler:
    def __init__(self:"CompareDocHandler" ,text_db,comparedoc_obj,cfg,rbac_manager,user_db):
        self.text_db = text_db
        self.comparedoc_obj = comparedoc_obj
        self.cfg=cfg
        self.rbac_manager=rbac_manager
        self.user_db=user_db
    
    def browse_comparedoc_result(self: "CompareDocHandler", lob_list: list) -> list:
        """Fetch comparison results filtered by user's LOB."""
        super_admin_result = self.super_admin_result()
        if super_admin_result:
            query = """
            SELECT doc1_id, doc1_name, doc2_id, doc2_name, id, lob, status, username, date, start_time, end_time
            FROM comparedocresult
            ORDER BY date DESC;
            """
            result = self.text_db.execute_query(query)  # pass flat tuple
            return result
        # If not super admin, filter results by LOB
        params = {}
        for i, lob in enumerate(lob_list):
            params[f"lob_{i}"] = lob

        placeholders = ", ".join([f":lob_{i}" for i in range(len(lob_list))])
        query = f"""
            SELECT doc1_id, doc1_name, doc2_id, doc2_name, id, lob, status, username, date, start_time, end_time
            FROM comparedocresult
            WHERE lob IN ({placeholders})
            ORDER BY date DESC;
        """
        try:
            result = self.text_db.execute_query(query,params)  # pass flat tuple
            return result
        except Exception:
            logging.exception("Error fetching comparison results")
            return []

    def get_count(self: "CompareDocHandler", lob_list) -> int:
        """Get the count of comparison results."""
        try:
            super_admin_result = self.super_admin_result()
            if super_admin_result:
                query = """
                SELECT COUNT(*) 
                FROM comparedocresult;
                """
                result = self.text_db.execute_query(query)  # pass flat tuple
                if result and len(result) > 0:
                    count = result[0]['count'] 
                    return count
            params = {}
            placeholders = []
            
            for i, lob in enumerate(lob_list):
                params[f"lob_{i}"] = lob  
                placeholders.append(f"lob = :lob_{i}")
            
            where_clause = " OR ".join(placeholders)
            query = f"""
                SELECT COUNT(*) 
                FROM comparedocresult
                WHERE {where_clause};
            """
            logging.info(f"Count query: {query}")
            logging.info(f"Count params: {params}")
            
            result = self.text_db.execute_query(query, params)
            logging.info(f"Raw result from query: {result}")
            
            # Access the count value correctly from the dictionary
            if result and len(result) > 0:
                count = result[0]['count']  # Use dictionary key instead of index
                logging.info(f"Found {count} records for LOBs: {lob_list}")
                return count
            else:
                logging.info(f"No results returned for LOBs: {lob_list}")
                return 0

        except Exception as e:
            logging.error(f"Actual error in database query: {e}")
            print(f"Actual error in database query: {e}", flush=True)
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
    
    def super_admin_result(self):
        """Check if the user is a super admin."""
        try:
            response, _ = self.rbac_manager.is_super_admin()
            print(response,flush=True)
            json_data = response.get_json()
            print(json_data,flush=True)
            return json_data.get('is_super_admin', False)
        except Exception as e:
            logging.error(f"Error checking super admin status: {e}")
            return False
    
    def get_user_lob(self,username):
        """Fetch user's LOB from database and add it to the session."""
        user_lob_query = f"""
        SELECT lob FROM cfg_users WHERE LOWER(user_name) = LOWER('{username}');
        """
        print("user_lob_query:", user_lob_query, flush=True)

        user_lob_result = self.user_db.execute_query(user_lob_query)
        print("user_lob_result:", user_lob_result, flush=True)

        if user_lob_result:
            row = user_lob_result[0]
            print("row content:", row, type(row), flush=True)

            user_lob = list(row)  # tuple → list
            print("user_lob (list):", user_lob, flush=True)

            lob_str = ", ".join([str(lob).strip() for lob in user_lob])
            print("lob_str (final):", lob_str, flush=True)
            return lob_str
