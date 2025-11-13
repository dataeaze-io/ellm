import contextlib
import time

import fitz
from flask import jsonify, request
from src.backend.core.command import DZCommand
from src.backend.non_functional_block.rbac.access_required import access_required
from src.backend.utils.tracer import trace
from src.backend.utils.get_regulators import get_regulators
from src.backend.utils.db_ingestion_status import handle_textdb_failure
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

logger = logger.bind(phase="application")

class Question(DZCommand):
    """Represents a question command class.

    This class inherits from DZCommand and provides functionality to search for relevant documents and retrieve citations.

    Attributes
    ----------
        None

    Methods
    -------
        run: Executes the search command.
        response_jsonify: Formats the response data into JSON format.
        get_citation: Retrieves citation information for the search results.
        highlight_chunk: Highlights the relevant text chunk in the PDF document.

    """
    
    @access_required()
    @trace
    def run(self, **kwargs):
        """Executes the search command.

        Retrieves user input, session data, and configuration settings.
        Performs a search based on the user input using the RAG model.
        Retrieves citation information for the search results and formats the response.

        Args:
        ----
            **kwargs (dict): Keyword arguments containing user input, session data, RAG model, and configuration settings.

        Returns:
        -------
            JSON response: A JSON formatted response containing search results and citation information.

        """
        with contextlib.suppress(Exception):
            kwargs["user_input"] = request.json["user_input"]
            cfg = kwargs["cfg"]
        try:
            if kwargs["user_input"][0] == "/":
                question = "".join(kwargs["user_input"][1:])
            else:
                question = "".join(kwargs["user_input"])

            session = kwargs["session"]
            self.text_db = kwargs["text_db"]
            # self.audit = kwargs["audit"]
            session = kwargs["session"]
            limit_allowed,jsonfied_response = self.audit.audit_access({"question":question},use_function_name_as_class_name=False)
            logger.info("limit_allowed",limit_allowed)
            logger.info("jsonfied_response",jsonfied_response)
            if not limit_allowed:
                    return jsonfied_response
                
            regulators = get_regulators(session,cfg)
            logger.info("regulator_in_question_mode",regulators)
            rag = kwargs["rag"]
            
            self.text_db = kwargs["text_db"]
            if kwargs["user_input"].lower() == "/question":
                if "chunks" in session:
                    del session["chunks"]
                if "matrix" in session:
                    del session["matrix"]
                session["mode"] = "question"
                return jsonify(
                    {
                        "content_type": "DzSearchUiComponent",
                        "content": {
                            "asstresponse": "Now you are in question mode",
                            "qa_context": f"{regulators.upper()} all documents",
                        },
                    },
                )
            elif question:
                if "chunks" in session:
                    del session["chunks"]
                if "test" in session:
                    del session["test"]
                session["mode"] = "question"
                session["history"] = []

            retrieve_no_chunks = cfg["VECTOR"]["RETRIEVE_NO_CHUNKS"]
            start = time.time()
            docs, response = rag.search_response(
                question=question,
                RETRIEVE_NO_CHUNKS=retrieve_no_chunks,
                tool_selected="broad",
                username=session["email"]
            )
            from flask import Response
            if isinstance(response, Response):
                logger.info("Detected Flask Response object from RAG (handle_textdb_failure). Returning directly.", flush=True)
                return response  # ✅ stop here — don't continue

            end = time.time()
            
            logger.info(f"Time taken for entire process: {end - start}", flush=True)
            session["history"] = [(question, response)]

            citation = self.get_citation(docs, cfg=cfg, text_db=self.text_db)
            
            # ---- DELETE LARGE OBJECT docs ----
            del docs
            
            return self.response_jsonify(
                [
                    response,
                    citation[1],
                    citation[2],
                    citation[3],
                    citation[4],
                    citation[5],
                    regulators.upper(),
                ],
            )
            
        except Exception as e:
            logger.error(f"Exception in question : {e}")
            try:
                session = kwargs["session"]
                cfg = kwargs["cfg"]
                regulators = get_regulators(session,cfg)
                public_regulators = cfg.get("PUBLIC_REGULATORS", [])
                # Split regulators string by "', '" to get list of regulator names
                regulators_list = regulators.split("', '")
                if any(r.lower() in [pr.lower() for pr in public_regulators] for r in regulators_list):
                    print("✅ Public regulator detected in exception handler, calling handle_textdb_failure.",flush=True)
                    return handle_textdb_failure(kwargs)
            except Exception as fallback_error:
                logger.error(f"[question] Error in fallback handling: {fallback_error}")
            
            return jsonify(
            {
                "content_type": "DzTextUiComponent",
                "content": {
                    "asstresponse": "I apologize, but no results were found for your query. \
                    Please consider rephrasing your question or providing additional context.",
                },
            },
            )
        finally:
            for var in ["docs", "response", "citation"]:
                if var in locals():
                    del locals()[var]
                    
    def response_jsonify(self, assistant_response):
        """Formats the response data into JSON format.

        Args:
        ----
            assistant_response (list): A list containing response, distance, PDF link, page number, and PDF name.

        Returns:
        -------
            JSON response: A JSON formatted response containing search results and citation information.

        """
        try:
            return jsonify(
                {
                    "content_type": "DzSearchUiComponent",
                    "content": {
                        "qa_context": f"{assistant_response[6]} all documents",
                        "asstresponse": assistant_response[0],
                        "pdf_link": assistant_response[2],
                        "pdf_name": assistant_response[4],
                        "page_num": assistant_response[3],
                        "distance": assistant_response[1],
                        "doc_id": assistant_response[5],
                    },
                },
            )
        except Exception as e:
            logger.error(f"Exception: {e}")
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "I apologize, but no results were found for your query.\
                        Please consider rephrasing your question or providing additional context.",
                    },
                },
            )

    def get_citation(self, docs, cfg, text_db):
        """Retrieves citation information for the search results.

        Args:
        ----
            docs (list): A list of search results.
            cfg (dict): Configuration settings.
            text_db: Database connection object.

        Returns:
        -------
            tuple: A tuple containing context, distance, PDF URL, page numbers, and document names.

        """
        domain = cfg.get("DOMAIN", "")
        
        try:
            # Validate inputs
            if not docs:
                logger.warning("Empty docs list provided to get_citation")
                return ("", [], [], [], [], [])
                
            if not domain:
                logger.warning("Domain not found in configuration")
                
            # Categorize chunk IDs based on hyphen count
            chunk_ids_with_hyphens = [i for i in docs if isinstance(i, str) and i.count("-") > 1]
            chunk_ids_without_hyphens = [i for i in docs if isinstance(i, str) and i.count("-") < 1]
            chunk_ids_with_one_hyphen = [i for i in docs if isinstance(i, str) and i.count("-") == 1]
            
            # Initialize combined results
            combined_date = []
            combined_show_path = []
            combined_page_nums = []
            combined_doc_names = []
            combined_doc_ids = []

            # Process chunk IDs with more than one hyphen
            if chunk_ids_with_hyphens:
                try:
                    page_ids_with_hyphens = []
                    doc_ids_with_hyphens = []
                    
                    # Get page IDs with error handling
                    for chunk_id in chunk_ids_with_hyphens:
                        try:
                            parent_info = self.text_db.get_parent(id=chunk_id)
                            if parent_info and "parent_id" in parent_info:
                                page_ids_with_hyphens.append(parent_info["parent_id"])
                            else:
                                logger.warning(f"No parent found for chunk_id: {chunk_id}")
                                page_ids_with_hyphens.append(None)
                        except Exception as e:
                            logger.error(f"Error getting parent for chunk_id {chunk_id}: {e}")
                            page_ids_with_hyphens.append(None)
                    
                    # Get document IDs with error handling
                    for page_id in page_ids_with_hyphens:
                        if page_id:
                            try:
                                parent_info = self.text_db.get_parent(page_id)
                                if parent_info and "parent_id" in parent_info:
                                    doc_ids_with_hyphens.append(parent_info["parent_id"])
                                else:
                                    logger.warning(f"No parent found for page_id: {page_id}")
                                    doc_ids_with_hyphens.append(None)
                            except Exception as e:
                                logger.error(f"Error getting parent for page_id {page_id}: {e}")
                                doc_ids_with_hyphens.append(None)
                        else:
                            doc_ids_with_hyphens.append(None)

                    # Get page metadata
                    page_meta_with_hyphens = []
                    for page_id in page_ids_with_hyphens:
                        if page_id:
                            try:
                                meta = self.text_db.get_metadata(page_id)
                                page_meta_with_hyphens.append(meta if meta else {})
                            except Exception as e:
                                logger.error(f"Error getting metadata for page_id {page_id}: {e}")
                                page_meta_with_hyphens.append({})
                        else:
                            page_meta_with_hyphens.append({})

                    # Get document metadata
                    doc_meta_with_hyphens = []
                    for doc_id in doc_ids_with_hyphens:
                        if doc_id:
                            try:
                                meta = self.text_db.get_metadata(doc_id)
                                doc_meta_with_hyphens.append(meta if meta else {})
                            except Exception as e:
                                logger.error(f"Error getting metadata for doc_id {doc_id}: {e}")
                                doc_meta_with_hyphens.append({})
                        else:
                            doc_meta_with_hyphens.append({})

                    # Extract page numbers and convert safely
                    page_nums_with_hyphens = []
                    for meta in page_meta_with_hyphens:
                        try:
                            page_num = meta.get("meta", {}).get("page", "") if isinstance(meta, dict) else ""
                            if page_num and str(page_num).isdigit():
                                page_nums_with_hyphens.append(str(int(page_num) + 1))
                            else:
                                page_nums_with_hyphens.append("")
                        except (ValueError, TypeError) as e:
                            logger.error(f"Error processing page number: {e}")
                            page_nums_with_hyphens.append("")

                    # Extract document names
                    doc_names_with_hyphens = []
                    for meta in doc_meta_with_hyphens:
                        try:
                            subject = meta.get("meta", {}).get("subject", "") if isinstance(meta, dict) else ""
                            doc_names_with_hyphens.append(subject)
                        except Exception as e:
                            logger.error(f"Error extracting document name: {e}")
                            doc_names_with_hyphens.append("")

                    # Extract dates
                    date_with_hyphens = []
                    for meta in doc_meta_with_hyphens:
                        try:
                            date = meta.get("meta", {}).get("date", "") if isinstance(meta, dict) else ""
                            date_with_hyphens.append(date)
                        except Exception as e:
                            logger.error(f"Error extracting date: {e}")
                            date_with_hyphens.append("")

                    # Create show paths
                    show_path_with_hyphens = []
                    for doc_id, page_num in zip(doc_ids_with_hyphens, page_nums_with_hyphens):
                        try:
                            if doc_id and page_num:
                                path = f"{domain}/pdf/{doc_id.split('.')[0]}#page={page_num}"
                            elif doc_id:
                                path = f"{domain}/pdf/{doc_id.split('.')[0]}"
                            else:
                                path = ""
                            show_path_with_hyphens.append(path)
                        except Exception as e:
                            logger.error(f"Error creating show path: {e}")
                            show_path_with_hyphens.append("")

                    # Combine results from this section
                    combined_date.extend(date_with_hyphens)
                    combined_show_path.extend(show_path_with_hyphens)
                    combined_page_nums.extend(page_nums_with_hyphens)
                    combined_doc_names.extend(doc_names_with_hyphens)
                    combined_doc_ids.extend([doc_id for doc_id in doc_ids_with_hyphens if doc_id])

                    # ---- Delete large intermediates ----
                    del page_ids_with_hyphens
                    del doc_ids_with_hyphens
                    del page_meta_with_hyphens
                    del doc_meta_with_hyphens
                    del page_nums_with_hyphens
                    del doc_names_with_hyphens
                    del date_with_hyphens
                    del show_path_with_hyphens

                except Exception as e:
                    logger.error(f"Error processing chunk_ids_with_hyphens: {e}")

            # Process chunk IDs without hyphens
            if chunk_ids_without_hyphens:
                try:
                    doc_meta_without_hyphens = []
                    for chunk_id in chunk_ids_without_hyphens:
                        try:
                            meta = self.text_db.get_metadata(chunk_id)
                            doc_meta_without_hyphens.append(meta if meta else {})
                        except Exception as e:
                            logger.error(f"Error getting metadata for chunk_id {chunk_id}: {e}")
                            doc_meta_without_hyphens.append({})

                    # Create show paths
                    show_path_without_hyphens = []
                    for chunk_id in chunk_ids_without_hyphens:
                        try:
                            path = f"{domain}/pdf/{chunk_id.split('.')[0]}" if chunk_id else ""
                            show_path_without_hyphens.append(path)
                        except Exception as e:
                            logger.error(f"Error creating path for chunk_id {chunk_id}: {e}")
                            show_path_without_hyphens.append("")

                    # Extract dates and document names
                    date_without_hyphens = []
                    doc_names_without_hyphens = []
                    for meta in doc_meta_without_hyphens:
                        try:
                            date = meta.get("meta", {}).get("date", "") if isinstance(meta, dict) else ""
                            subject = meta.get("meta", {}).get("subject", "") if isinstance(meta, dict) else ""
                            date_without_hyphens.append(date)
                            doc_names_without_hyphens.append(subject)
                        except Exception as e:
                            logger.error(f"Error extracting metadata: {e}")
                            date_without_hyphens.append("")
                            doc_names_without_hyphens.append("")

                    page_nums_without_hyphens = [""] * len(chunk_ids_without_hyphens)

                    # Combine results from this section
                    combined_date.extend(date_without_hyphens)
                    combined_show_path.extend(show_path_without_hyphens)
                    combined_page_nums.extend(page_nums_without_hyphens)
                    combined_doc_names.extend(doc_names_without_hyphens)
                    combined_doc_ids.extend(chunk_ids_without_hyphens)

                    del doc_meta_without_hyphens
                    del show_path_without_hyphens
                    del date_without_hyphens
                    del doc_names_without_hyphens
                except Exception as e:
                    logger.error(f"Error processing chunk_ids_without_hyphens: {e}")

            # Process chunk IDs with one hyphen
            if chunk_ids_with_one_hyphen:
                try:
                    doc_ids_with_one_hyphen = []
                    for chunk_id in chunk_ids_with_one_hyphen:
                        try:
                            parent_info = self.text_db.get_parent(chunk_id)
                            if parent_info and "parent_id" in parent_info:
                                doc_ids_with_one_hyphen.append(parent_info["parent_id"])
                            else:
                                logger.warning(f"No parent found for chunk_id: {chunk_id}")
                                doc_ids_with_one_hyphen.append(None)
                        except Exception as e:
                            logger.error(f"Error getting parent for chunk_id {chunk_id}: {e}")
                            doc_ids_with_one_hyphen.append(None)

                    # Get chunk metadata
                    chunk_meta_with_one_hyphen = []
                    for chunk_id in chunk_ids_with_one_hyphen:
                        try:
                            meta = self.text_db.get_metadata(chunk_id)
                            chunk_meta_with_one_hyphen.append(meta if meta else {})
                        except Exception as e:
                            logger.error(f"Error getting metadata for chunk_id {chunk_id}: {e}")
                            chunk_meta_with_one_hyphen.append({})

                    # Get document metadata
                    doc_meta_with_one_hyphen = []
                    for doc_id in doc_ids_with_one_hyphen:
                        if doc_id:
                            try:
                                meta = self.text_db.get_metadata(doc_id)
                                doc_meta_with_one_hyphen.append(meta if meta else {})
                            except Exception as e:
                                logger.error(f"Error getting metadata for doc_id {doc_id}: {e}")
                                doc_meta_with_one_hyphen.append({})
                        else:
                            doc_meta_with_one_hyphen.append({})

                    # Extract page numbers
                    page_nums_with_one_hyphen = []
                    for meta in chunk_meta_with_one_hyphen:
                        try:
                            page_num = meta.get("meta", {}).get("page", "") if isinstance(meta, dict) else ""
                            if page_num and str(page_num).isdigit():
                                page_nums_with_one_hyphen.append(str(int(page_num) + 1))
                            else:
                                page_nums_with_one_hyphen.append("")
                        except (ValueError, TypeError) as e:
                            logger.error(f"Error processing page number: {e}")
                            page_nums_with_one_hyphen.append("")

                    # Extract document names and dates
                    doc_names_with_one_hyphen = []
                    date_with_one_hyphen = []
                    for meta in doc_meta_with_one_hyphen:
                        try:
                            subject = meta.get("meta", {}).get("subject", "") if isinstance(meta, dict) else ""
                            date = meta.get("meta", {}).get("date", "") if isinstance(meta, dict) else ""
                            doc_names_with_one_hyphen.append(subject)
                            date_with_one_hyphen.append(date)
                        except Exception as e:
                            logger.error(f"Error extracting metadata: {e}")
                            doc_names_with_one_hyphen.append("")
                            date_with_one_hyphen.append("")

                    # Create show paths
                    show_path_with_one_hyphen = []
                    for doc_id, page_num in zip(doc_ids_with_one_hyphen, page_nums_with_one_hyphen):
                        try:
                            if doc_id and page_num:
                                path = f"{domain}/pdf/{doc_id.split('.')[0]}#page={page_num}"
                            elif doc_id:
                                path = f"{domain}/pdf/{doc_id.split('.')[0]}"
                            else:
                                path = ""
                            show_path_with_one_hyphen.append(path)
                        except Exception as e:
                            logger.error(f"Error creating show path: {e}")
                            show_path_with_one_hyphen.append("")

                    # Combine results from this section
                    combined_date.extend(date_with_one_hyphen)
                    combined_show_path.extend(show_path_with_one_hyphen)
                    combined_page_nums.extend(page_nums_with_one_hyphen)
                    combined_doc_names.extend(doc_names_with_one_hyphen)
                    combined_doc_ids.extend([doc_id for doc_id in doc_ids_with_one_hyphen if doc_id])

                    # ---- Delete large intermediates ----
                    del doc_ids_with_one_hyphen
                    del chunk_meta_with_one_hyphen
                    del doc_meta_with_one_hyphen
                    del page_nums_with_one_hyphen
                    del doc_names_with_one_hyphen
                    del date_with_one_hyphen
                    del show_path_with_one_hyphen

                except Exception as e:
                    logger.error(f"Error processing chunk_ids_with_one_hyphen: {e}")

            context = ""
            return (context, combined_date, combined_show_path, combined_page_nums, combined_doc_names, combined_doc_ids)

        except Exception as e:

            logger.error(f"Error in get_citation: {e}")

            return ("", [], [], [], [], [])
        finally:
            for var in [
                "page_ids_with_hyphens", "doc_ids_with_hyphens",
                "page_meta_with_hyphens", "doc_meta_with_hyphens",
                "page_nums_with_hyphens", "doc_names_with_hyphens",
                "date_with_hyphens", "show_path_with_hyphens",
                "doc_meta_without_hyphens", "show_path_without_hyphens",
                "date_without_hyphens", "doc_names_without_hyphens",
                "doc_ids_with_one_hyphen", "chunk_meta_with_one_hyphen",
                "doc_meta_with_one_hyphen", "page_nums_with_one_hyphen",
                "doc_names_with_one_hyphen", "date_with_one_hyphen",
                "show_path_with_one_hyphen",
            ]:
                if var in locals():
                    del locals()[var]

    def highlight_chunk(self, pdf_path, save_path, page_number, text_instances):
        """Highlights the relevant text chunk in the PDF document.

        Args:
        ----
            text_instances (str): The relevant text chunk.
            pdf_path (str): The path to the PDF document.
            save_path (str): The path to save the highlighted PDF document.
            page_number (int): The page number where the text chunk is located.

        """
        doc = fitz.open(pdf_path)
        try:
            page = doc[page_number]
            for inst in text_instances:
                highlight = page.add_highlight_annot(inst)
                highlight.update()
            doc.save(save_path, garbage=4, deflate=True, clean=True)
        except Exception:
            doc.save(save_path, garbage=4, deflate=True, clean=True)
        return doc


    def __init__(self, rule, methods, *args, **kwargs) -> None:
        """Initializes a new instance of the Changes class.

        Parameters
        ----------
        - cfg (Dynaconf): The configuration object.
        - app (DZApplication): The application object.
        - *args: Variable length argument list.
        - **kwargs: Arbitrary keyword arguments.

        Returns
        -------
        None

        """
        self.audit = kwargs["audit"]
        super().__init__(*args, **kwargs)
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
