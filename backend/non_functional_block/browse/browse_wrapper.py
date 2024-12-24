"""Module for handling document browsing."""

from backend.non_functional_block.browse.browse_handler import (
    LLMDocumentBrowseHandler,
)
from dynaconf import Dynaconf
from flask import Flask, jsonify, request, session
from backend.non_functional_block.rbac.access_required import api_access_required

class DZDocumentBrowse:
    """Class for handling document browsing."""

    def __init__(self: "DZDocumentBrowse",
                 session: session,
                 app: Flask,
                 cfg: Dynaconf,
                 audit:str) -> None:
        """Initialize DZDocumentBrowse.

        Parameters
        ----------
        - session (session): The Flask session object.
        - app (Flask): The Flask application instance.
        - cfg (Dynaconf): The configuration object.

        Returns
        -------
        None

        """
        self.app = app
        self.session=session
        self.audit=audit
        self.handler = LLMDocumentBrowseHandler(cfg=cfg)
        self.register_routes()

    def search_document(self: "DZDocumentBrowse", data: dict, regulator_list:list) -> list:
        """Search documents based on provided parameters.

        Parameters
        ----------
        - data (dict): A dictionary containing search parameters.

        Returns
        -------
        list: A list of documents matching the search criteria.

        """
        search_results = []
        provided_params = 0
        try:
            doc_type = data.get("doc_type")
            if doc_type:
                provided_params += 1
                doc_type_documents = self.handler.search_by_type(doc_type,regulator_list)
                if doc_type_documents:
                    search_results.append(doc_type_documents)
                else:
                    return ["No documents found matching the search criteria."]


            topic = data.get("topic")
            if topic:
                provided_params += 1
                topic_documents = self.handler.search_by_topic(doc_type,regulator_list)
                if topic_documents:
                    search_results.append(topic_documents)
                else:
                    return ["No documents found matching the search criteria."]


            title = data.get("title")
            if title:
                provided_params += 1
                title_documents = self.handler.search_by_title(title,regulator_list)
                if title_documents:
                    search_results.append(title_documents)
                else:
                    return ["No documents found matching the search criteria."]


            circular_number = data.get("circular_number")
            if circular_number:
                provided_params += 1
                circular_documents = self.handler.search_by_circular(circular_number,regulator_list)
                if circular_documents:
                    search_results.append(circular_documents)
                else:
                    return ["No documents found matching the search criteria."]


            from_date = data.get("startDate")
            to_date = data.get("endDate")
            if from_date and to_date:
                provided_params += 1
                time_range_documents = self.handler.search_in_time_range(from_date, to_date,regulator_list)
                if time_range_documents:
                    search_results.append(time_range_documents)
                else:
                    return ["No documents found matching the search criteria."]

            search_string = data.get("context")
            if search_string:
                provided_params += 1
                context_documents = self.handler.search_by_context(search_string,regulator_list)
                if context_documents:
                    search_results.append(context_documents)
                else:
                    return ["No documents found matching the search criteria."]

            status_dict = self.handler.get_upload_status()
            if provided_params == 1:
                for entry in search_results[0]:
                    if entry['id'] in status_dict:
                        entry['meta']['status'] = status_dict[entry['id']]
                return search_results[0]

            if provided_params > 1:
                intersection = self.get_intersection(search_results)
                for entry in intersection:
                    if entry['id'] in status_dict:
                        entry['meta']['status'] = status_dict[entry['id']]
                return intersection
        except Exception:
            return ["An error occurred while searching for documents"]

        return ["No documents found matching the search criteria."]


    def get_intersection(self:"DZDocumentBrowse", documents_list:list) -> list:
        """Get the intersection of documents.

        Parameters
        ----------
        - documents_list (list): A list of lists containing documents.

        Returns
        -------
        list: A list of documents that satisfy all search criteria.
        #

        """
        if not documents_list:
            return []

        document_dict = {doc["id"]: doc for sublist in documents_list for doc in sublist}

        intersection_documents = [value for key, value in document_dict.items() if all(key in set(doc["id"] for doc in sublist) for sublist in documents_list)]

        if len(intersection_documents) < 1:
            return ["No documents found matching the search criteria."]
        return intersection_documents

    def browse_document(self:"DZDocumentBrowse") -> tuple:
        """This endpoint searches documents based on provided parameters.
        ---

        Parameters
        ----------
        - name: arguments_json
            in: body
            schema:
            type: object
            properties:
                doc_type:
                type: string
                description: The type of document to search for.
                title:
                type: string
                description: The title of the document to search for.
                from_time:
                type: string
                format: date
                description: The start time of the time range to search in.
                to_time:
                type: string
                format: date
                description: The end time of the time range to search in.
                search_string:
                type: string
                description: The string to search for in document context.
        responses:
        200:
            description: A list of documents matching the search criteria.
        400:
            description: Bad request if parameters are missing or invalid.

        """
        try:
            data = request.get_json()
            topics = session.get('topics') or ['rbi']
            topics = [i.replace(" ", "_").lower() for i in topics]
            print(topics,flush=True)
            regulator_list = ", ".join(f"'{topic.lower()}'" for topic in topics)
            self.audit.audit_access({"regulators":topics}, use_function_name_as_class_name=True)
            if not data:
                documents= self.handler.all_documents(regulator_list)
            else:
                documents = self.search_document(data,regulator_list)
            return jsonify(documents)
        except Exception:
            return ["An error occurred during document search API"]

    def register_routes(self: "DZDocumentBrowse") -> None:
        """Register routes for handling API endpoints."""
        self.app.route("/browse_document", methods=["POST"])(api_access_required()(self.browse_document))
