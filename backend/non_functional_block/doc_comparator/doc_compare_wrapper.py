"""doc comparator handler module."""
from flask import Flask, jsonify, request, session
from backend.non_functional_block.doc_comparator.doc_compare_handler import CompareDocHandler
from flask import Response
import logging
from datetime import datetime, time

class CompareDocWrapper:
    def __init__(self:"CompareDocWrapper",
                 session: session,
                 app: Flask,
                 cfg,
                 text_db,
                 comparedoc_obj):
        """
        Initialize CompareDocWrapper with session, app, text_db, and comparedoc_obj.

        Args:
            session (session): Flask session object.
            app (Flask): Flask application instance.
            text_db: Database object for text data.
            comparedoc_obj: Object handling document comparison logic.
        """
        self.text_db = text_db
        self.comparedoc_obj = comparedoc_obj
        self.cfg = cfg
        self.handler = CompareDocHandler(text_db=self.text_db,comparedoc_obj=self.comparedoc_obj,cfg=self.cfg)
        self.app = app
        self.domain = self.cfg["DOMAIN"]
        self.session=session
        self.register_routes()
            
    def register_routes(self:"CompareDocWrapper"):
        """Register routes for the doc comparator module."""
        self.app.route("/browse_comparedoc_result", methods=["GET"])(self.browse_comparedoc_result)
        self.app.route("/get_comparedoc_result", methods=["POST"])(self.get_result)
        self.app.route("/comparedoc_check_status", methods=["POST"])(self.comparedoc_check_status)
        
    def browse_comparedoc_result(self:"CompareDocWrapper") -> Response:
        """
        Browse comparison document result.

        Returns:
            Response: JSON response with result and count.
        """
        try:
            topics = session.get('topics') or ['rbi']
            topics = [i.replace(" ", "_").lower() for i in topics]
            lob_list = ", ".join(f"'{topic.lower()}'" for topic in topics)

            logging.info(f"Retrieving comparison results for LOBs: {lob_list}")
            result = self.handler.browse_comparedoc_result()
            count = self.handler.get_count()
            for item in result:
                if isinstance(item.get('date'), datetime):
                    item['date'] = item['date'].isoformat()
                if isinstance(item.get('start_time'), time):
                    item['start_time'] = item['start_time'].isoformat()
                if isinstance(item.get('end_time'), time):
                    item['end_time'] = item['end_time'].isoformat()

                item["doc1_url"] = f"{self.domain}/pdf/{item['doc1_id']}"
                item["doc2_url"] = f"{self.domain}/pdf/{item['doc2_id']}"

            # Logging the updated result
            logging.info(f"Updated result with URLs: {result}")
            response = {
                "result": result,
                "count": count,
            }
            return jsonify(response)
        except Exception:
            logging.error("Error browsing document comparison result")
            return jsonify({"error": "Internal server error"}), 500
    
    def get_result(self:"CompareDocWrapper") -> Response:
        """
        Get comparison result between two documents.

        Returns:
            Response: JSON response with comparison result or error message.
        """
        try:
            data = request.get_json()
            if not data:
                return jsonify({"error": "Invalid request", "status": 400}), 400
            doc1_id = data.get("doc1_id")
            doc2_id = data.get("doc2_id")
            result = self.handler.get_result(doc1_id, doc2_id)
            if not result:
                return jsonify({"error": "Comparison result not found", "status": 404}), 404
            return result
        except Exception:
            logging.error("Error getting comparison result")
            return jsonify({"error": "Internal server error"})
    
    def comparedoc_check_status(self:"CompareDocWrapper") -> Response:
        """
        Check the status of document comparison.

        Returns:
            Response: JSON response indicating the status of the document comparison.
        """
        try:
            data = request.get_json()
            if not data:
                return jsonify({"error": "Invalid request", "status": 400}), 400

            task_id = data.get('taskID')
            status_info = self.handler.comparedoc_check_status(task_id)

            if not status_info:  # If the query returns an empty list or None
                return jsonify({
                    "content_type": "DzTextUiComponent",
                    "content": {"asstresponse": "Task ID not found or status unknown."},
                }), 404

            status = status_info[0]['status']  # Extract status from query result

            if status == 'completed':
                return jsonify({
                    "content_type": "DzTextUiComponent",
                    "content": {"asstresponse": "Document comparison completed"},
                }), 200

            elif status == 'failed':
                return jsonify({
                    "content_type": "DzTextUiComponent",
                    "content": {"asstresponse": "Error processing document, please try again later"},
                }), 500

            else:
                return jsonify({"status": "processing"}), 202  # Ensure a valid response for 'processing' state

        except Exception as e:
            logging.error(f"Error checking document comparison status: {str(e)}")
            return jsonify({
                "content_type": "DzTextUiComponent",
                "content": {"asstresponse": "Error processing document, please try again later"},
            }), 500
