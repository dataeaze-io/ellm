"""Module for handling document browsing."""

from src.backend.non_functional_block.browse.browse_handler import (
    LLMDocumentBrowseHandler,
)
from dynaconf import Dynaconf
from flask import Flask, jsonify, request, session
from src.backend.non_functional_block.rbac.access_required import api_access_required
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

logger = logger.bind(phase="application")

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
        self.cfg = cfg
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
            logger.info(f"Starting document search with parameters: {list(data.keys())}")
            logger.debug(f"Search data: {data}")

            # Combined filters
            if 'startDate' in data.keys() and 'endDate' in data.keys() and 'circular_number' in data.keys():
                logger.info("Using combined filter: date range + circular number")
                circular_number = data.get("circular_number")
                from_date = data.get("startDate")
                to_date = data.get("endDate")
                docs = self.handler.search_by_date_circular_number(data,circular_number,from_date, to_date,regulator_list)
                if docs:
                    logger.info(f"Date+Circular filter returned {len(docs)} documents")
                    search_results.append(docs)
                    provided_params += 1
                else:
                    logger.warning("Date+Circular filter returned no documents")
                del docs

            if 'startDate' in data.keys() and 'endDate' in data.keys() and 'title' in data.keys():
                logger.info("Using combined filter: date range + title")
                title = data.get("title")
                from_date = data.get("startDate")
                to_date = data.get("endDate")
                docs = self.handler.search_by_date_title(data,title,from_date, to_date,regulator_list)
                if docs:
                    logger.info(f"Date+Title filter returned {len(docs)} documents")
                    search_results.append(docs)
                    provided_params += 1
                else:
                    logger.warning("Date+Title filter returned no documents") 
                del docs

            if 'startDate' in data.keys() and 'endDate' in data.keys() and 'context' in data.keys():
                logger.info("Using combined filter: date range + context")
                search_string = data.get("context")
                from_date = data.get("startDate")
                to_date = data.get("endDate")
                docs = self.handler.search_by_context_date(data,search_string,from_date, to_date,regulator_list)
                if docs:
                    logger.info(f"Date+Context filter returned {len(docs)} documents")
                    search_results.append(docs)
                    provided_params += 1
                else:
                    logger.warning("Date+Context filter returned no documents")
                del docs

            # Individual filters - don't return early, collect all results
            doc_type = data.get("doc_type")
            if doc_type:
                logger.info(f"Applying doc_type filter: {doc_type}")
                provided_params += 1
                doc_type_documents = self.handler.search_by_type(data,doc_type,regulator_list)
                if doc_type_documents:
                    logger.info(f"Doc_type filter returned {len(doc_type_documents)} documents")
                    search_results.append(doc_type_documents)
                else:
                    logger.warning(f"Doc_type filter '{doc_type}' returned no documents")
                del doc_type_documents

            topic = data.get("topic")
            if topic:
                logger.info(f"Applying topic filter: {topic}")
                provided_params += 1
                topic_documents = self.handler.search_by_topic(data,topic,regulator_list)
                if topic_documents:
                    logger.info(f"Topic filter returned {len(topic_documents)} documents")
                    search_results.append(topic_documents)
                else:
                    logger.warning(f"Topic filter '{topic}' returned no documents")
                del topic_documents

            title = data.get("title")
            if title:
                logger.info(f"Applying title filter: {title}")
                provided_params += 1
                title_documents = self.handler.search_by_title(data,title,regulator_list)
                if title_documents:
                    logger.info(f"Title filter returned {len(title_documents)} documents")
                    search_results.append(title_documents)
                else:
                    logger.warning(f"Title filter '{title}' returned no documents")
                del title_documents

            circular_number = data.get("circular_number")
            if circular_number:
                logger.info(f"Applying circular_number filter: {circular_number}")
                provided_params += 1
                circular_documents = self.handler.search_by_circular(data,circular_number,regulator_list)
                if circular_documents:
                    logger.info(f"Circular_number filter returned {len(circular_documents)} documents")
                    search_results.append(circular_documents)
                else:
                    logger.warning(f"Circular_number filter '{circular_number}' returned no documents")
                del circular_documents

            from_date = data.get("startDate")
            to_date = data.get("endDate")
            if from_date and to_date:
                logger.info(f"Applying date range filter: {from_date} to {to_date}")
                provided_params += 1
                time_range_documents = self.handler.search_in_time_range(data,from_date, to_date,regulator_list)
                if time_range_documents:
                    logger.info(f"Date range filter returned {len(time_range_documents)} documents")
                    search_results.append(time_range_documents)
                else:
                    logger.warning("Date range filter returned no documents")
                del time_range_documents

            search_string = data.get("context")
            if search_string:
                logger.info(f"Applying context filter: {search_string[:50]}...")
                provided_params += 1
                context_documents = self.handler.search_by_context(data,search_string,regulator_list)
                if context_documents:
                    logger.info(f"Context filter returned {len(context_documents)} documents")
                    search_results.append(context_documents)
                else:
                    logger.warning("Context filter returned no documents")
                del context_documents

            if not search_results:
                return ["No documents found matching the search criteria."]

            status_dict = self.handler.get_upload_status()
            if provided_params > 1:
                # Multiple filters applied - use intersection
                logger.info(f"Multiple filters detected ({provided_params}). Computing intersection.")
                intersection = self.get_intersection(search_results)
                if not intersection:
                    return ["No documents found matching the search criteria."]
                for entry in intersection:
                    if entry['id'] in status_dict:
                        entry['meta']['status'] = status_dict[entry['id']]
                del status_dict
                return intersection
            else:
                # Single filter applied - return as-is
                for entry in search_results[0]:
                    if entry['id'] in status_dict:
                        entry['meta']['status'] = status_dict[entry['id']]
                return search_results[0]
        except Exception as e:
            logger.error("Error during document search",e)
            return ["No documents found matching the search criteria."]
        
        finally:
            # Safety cleanup
            try:
                del search_results
                del provided_params
                del data
                del regulator_list
            except Exception:
                pass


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
        try:
            if not documents_list:
                return []

            document_dict = {doc["id"]: doc for sublist in documents_list for doc in sublist}

            intersection_documents = [value for key, value in document_dict.items() if all(key in set(doc["id"] for doc in sublist) for sublist in documents_list)]
            # Add total_count to each document if results found
            if len(intersection_documents) > 0:
                count = len(intersection_documents)
                for doc in intersection_documents:
                    doc["total_count"] = count
                logger.info(f"Intersection found {count} documents matching all filters")
            else:
                logger.info("Intersection found no documents matching all filters")

            # Return empty list instead of error message
            # Error handling is done in search_document()
            return intersection_documents
        finally:
            del documents_list
            del document_dict
    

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
            print("data", data, flush=True)
            topics = session.get('topics') or [self.cfg["PUBLIC_REGULATORS"][0].lower()]
            topics = [i.replace(" ", "_").lower() for i in topics]
            print(topics,flush=True)
            if self.cfg['WORKSPACE']:
                username = self.session.get("email")
                saas_workspace = f'{username}_workspace'
                topics = [saas_workspace]
            regulator_list = ", ".join(f"'{topic.lower()}'" for topic in topics)
            if set(data.keys()) == {"currentPage","pageSize"}:
                documents= self.handler.all_documents(data,regulator_list)
            else:
                documents = self.search_document(data,regulator_list)
            return jsonify(documents)
        except Exception:
            return ["An error occurred during document search API"]
        finally:
            try:
                del data
                del topics
                del regulator_list
            except Exception:
                pass

    def register_routes(self: "DZDocumentBrowse") -> None:
        """Register routes for handling API endpoints."""
        self.app.route("/browse_document", methods=["POST"])(api_access_required()(self.browse_document))
