"""Module for Circularqa command functionality."""

import contextlib
import gc
from datetime import datetime
from typing import Mapping, Sequence

import fitz
import logging
from flask import jsonify, request
from langchain_community.vectorstores import FAISS

from src.backend.core.command import DZCommand
from src.backend.functional_blocks.advanced_retrieval import DZAdvancedRetrieval
from src.backend.non_functional_block.rbac.access_required import access_required
from src.backend.utils.tracer import trace
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.utils.db_ingestion_status import handle_textdb_failure
from src.backend.utils.get_regulators import get_regulators

logger = logger.bind(phase="application")

class Circularqa(DZCommand):
    """Represents a Circularqa command class.

    This class inherits from DZCommand.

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
    def run(self: "Circularqa", neighbors: int = 4, **kwargs: Mapping):
        """Execute the Circularqa command.

        Retrieves user input, session data, and configuration settings.
        Performs a search based on the user input using the RAG model.
        Retrieves citation information for the search results and formats the response.

        Args:
        ----
            **kwargs (dict): Keyword arguments containing user input,
                            session data, RAG model, and configuration settings.

        Returns:
        -------
            JSON response: A JSON formatted response containing search results.

        """
        with contextlib.suppress(Exception):
            kwargs["user_input"] = request.json["user_input"]
        try:
            question = kwargs["user_input"]
            session = kwargs["session"]
            qa_context = session["qa_context_circular"]
            regulator = session["regulator"]
            qa_context_regulator = qa_context + f" ({regulator})"

            cfg = kwargs["cfg"]
            self.text_db = kwargs["text_db"]
            self.audit = kwargs["audit"]
            graph_db = kwargs["graph_db"]
            adv_texts = DZAdvancedRetrieval(self.text_db, graph_db)
            embedding_model = kwargs["embedding_model"]
            generator = kwargs["generator"]
            texts_subset = session["texts_subset"]
            text_embeddings_subset = session["text_embeddings_subset"]
            metadatas_subset = session["metadatas_subset"]
            document_id=session["circularqa_id"]
            subject= session["subject"]
            limit_allowed,jsonfied_response = self.audit.audit_access({"document_id":document_id,"subject":subject},use_function_name_as_class_name=False)
            if not limit_allowed:
                    return jsonfied_response
            text_embedding_pairs = zip(texts_subset, text_embeddings_subset)
            if self.vectordb is not None:
                del self.vectordb
                gc.collect()
            self.vectordb = FAISS.from_embeddings(text_embedding_pairs, embedding_model, metadatas=metadatas_subset)
            docs = (self.vectordb.similarity_search_with_score
                        (query=question, k=neighbors))

            # free the zip iterator
            del text_embedding_pairs
            
            ret_response = [dict(i[0]) for i in docs]
            chunk_ids = [i["metadata"]["id"] for i in ret_response]

            ret_response, chunk_ids = self.adjust_chunk_ids(chunk_ids)
            
            del docs

            texts = adv_texts.get_page_context(ret_response)
            
            del ret_response
            unique_ids = set()

# Loop through each chunk_id, split, and add the first two parts to the set
            for chunk_id in chunk_ids:
                parts = chunk_id.split("-")
                unique_id = "-".join(parts[:2])
                unique_ids.add(unique_id)

            # Convert the set to a list if needed
            unique_id_list = list(unique_ids)
            context_list = [i.page_content for i in texts]
            context = "\n".join(context_list)
            
            del context_list
           # determine latest_date from retrieved texts metadata (defensive)
            try:
                latest_date = max(
                    (getattr(i, "metadata", {}).get("date") for i in texts if getattr(i, "metadata", {}).get("date")),
                    default="N/A",
                )
            except Exception:
                # fallback if texts' metadata shape differs
                try:
                    latest_date = max(
                        (i.metadata.get("date") for i in texts if i.metadata.get("date")),
                        default="N/A",
                    )
                except Exception:
                    latest_date = "N/A"

            current_datetime_iso = datetime.now().isoformat()
            template = str(cfg["TEMPLATES"]["RAG_TEMPLATE"])
            user_input = template.format(
                context=context, question=kwargs["user_input"], date=latest_date, current_date=current_datetime_iso
            )
            result = generator.generate_response(user_input,feature = "QUESTION_ANSWERING")
            citation = self.get_citation(unique_id_list, cfg=cfg, text_db=self.text_db)
            return self.response_jsonify(
                [result, citation[1], citation[2], citation[3], citation[4], citation[5], qa_context_regulator],
            )
        except Exception as e:
            logger.error(f"Error in Circularqa run method: {e}", exc_info=True)
            session = kwargs["session"]
            cfg = kwargs["cfg"]
            regulators = get_regulators(session,cfg)
            public_regulators = cfg.get("PUBLIC_REGULATORS", [])
            if any(r.lower() in public_regulators for r in regulators):
                return handle_textdb_failure(kwargs)
        except KeyError as e:
            logger.error(f"KeyError in Circularqa: {e}", exc_info=True)
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No circular results found",
                    },
                },
            )
        except Exception as e:
            logging.error(f"Error in Circularqa: {e}", exc_info=True)
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No circular results found",
                    },
                },
            )
        finally:
            # ---- Memory cleanup for large objects ----
            for v in [
                "docs", "ret_response", "chunk_ids", "texts",
                "context_list", "context", "unique_ids", "unique_id_list",
                "result", "citation", "text_embedding_pairs"
            ]:
                if v in locals():
                    del locals()[v]
        
    def adjust_chunk_ids(self: "Circularqa", chunk_ids: list) -> list:
        """
        Takes a list of chunk_ids and returns a list with the original,
        incremented, and decremented page_num chunk_ids.
        """
        adjusted_ret_response = []
        adjusted_chunk_ids = []
        logger.info("chunk ids", chunk_ids)
        for chunk_id in chunk_ids:
            logger.info(chunk_id)
            parts = chunk_id.split('-')
            doc_id, page_num = parts[0], parts[1]
            page_num = int(page_num)

            # Original chunk_id
            entry1 = {
                        'metadata': {
                            'id': chunk_id
                        }
                    }
            adjusted_ret_response.append(entry1)
            adjusted_chunk_ids.append(chunk_id)

            # Incremented page_num
            incremented_page_num = page_num + 1
            incremented_chunk_id = f"{doc_id}-{incremented_page_num}"
            incremented = self.text_db.execute_query(f"SELECT * FROM docmeta WHERE id = '{incremented_chunk_id}'")
            if len(incremented)>0:
                entry2 = {
                            'metadata': {
                                'id': incremented_chunk_id
                            }
                        }
                adjusted_ret_response.append(entry2)
                adjusted_chunk_ids.append(incremented_chunk_id)

            # Decremented page_num
            if page_num > 0:
                decremented_page_num = page_num - 1
                decremented_chunk_id = f"{doc_id}-{decremented_page_num}"
                logger.info(decremented_chunk_id)
                decremented = self.text_db.execute_query(f"SELECT * FROM docmeta WHERE id = '{incremented_chunk_id}'")
                if len(decremented)>0:
                    entry3 = {
                        'metadata': {
                            'id': decremented_chunk_id
                        }
                    }
                    adjusted_ret_response.append(entry3)
                    adjusted_chunk_ids.append(decremented_chunk_id)

        return adjusted_ret_response, adjusted_chunk_ids

    def response_jsonify(self: "Circularqa", assistant_response: list) -> jsonify:
        """Format the response data into JSON format.

        Args:
        ----
            assistant_response (list): A list containing response, distance,
            PDF link, page number, and PDF name.

        Returns:
        -------
            JSON response: A JSON formatted response containing search results.

        """
        try:
            return jsonify(
                {
                    "content_type": "DzSearchUiComponent",
                    "content": {
                        "asstresponse": assistant_response[0],
                        "pdf_link": assistant_response[2],
                        "pdf_name": assistant_response[4],
                        "page_num": assistant_response[3],
                        "distance": assistant_response[1],
                        "doc_id": assistant_response[5],
                        "qa_context": assistant_response[6],
                    },
                },
            )
        except Exception as e:
            logging.error(f"Error in response_jsonify: {e}", exc_info=True)
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No question results found",
                    },
                },
            )

    def get_citation(self, docs, cfg, text_db):
        """Retrieves citation information for the search results.

        Args:
        ----
            docs (list): A list of search results.
            cfg (dict): Configuration settings.

        Returns:
        -------
            tuple: A tuple containing context, distance, PDF URL, page numbers, and document names.

        """
        # pdf_folder_path = cfg["DATA"]["PDFS_PATH"]
        domain = cfg["DOMAIN"]
        try:
            chunk_ids_with_hyphens = [i for i in docs if i.count("-") > 1]
            chunk_ids_without_hyphens = [i for i in docs if i.count("-") < 1]
            chunk_ids_with_one_hyphen = [ i for i in docs if i.count("-") == 1 ]
            # Initialize combined results
            combined_date = []
            combined_show_path = []
            combined_page_nums = []
            combined_doc_names = []
            combined_doc_ids = []

            # Process chunk IDs with more than one hyphen
            if chunk_ids_with_hyphens:
                page_ids_with_hyphens = [text_db.get_parent(id=i)["parent_id"] for i in chunk_ids_with_hyphens]
                doc_ids_with_hyphens = [text_db.get_parent(i)["parent_id"] for i in page_ids_with_hyphens]
                page_meta_with_hyphens = [text_db.get_metadata(i) for i in page_ids_with_hyphens]

                try:
                    doc_meta_with_hyphens = [text_db.get_metadata(i) for i in doc_ids_with_hyphens]
                except Exception:
                    doc_meta_with_hyphens = []

                page_nums_with_hyphens = [i["meta"].get("page", "") for i in page_meta_with_hyphens]

                try:
                    doc_names_with_hyphens = [i["meta"].get("subject", "") for i in doc_meta_with_hyphens]
                except Exception:
                    doc_names_with_hyphens = []

                try:
                    date_with_hyphens = [i["meta"].get("date", "") for i in doc_meta_with_hyphens]
                except Exception:
                    date_with_hyphens = []

                # file_names_with_hyphens = [os.path.basename(i) for i in pdf_paths_with_hyphens]

                # Increment page_nums by 1 to show
                page_nums_with_hyphens = [str(int(i) + 1) for i in page_nums_with_hyphens]
                show_path_with_hyphens = [
                    f"{domain}/pdf/{i.split('.')[0]}#page={j}"
                    for i, j in zip(doc_ids_with_hyphens, page_nums_with_hyphens)
                ]

                # Combine results from this section
                combined_date.extend(date_with_hyphens)
                combined_show_path.extend(show_path_with_hyphens)
                combined_page_nums.extend(page_nums_with_hyphens)
                combined_doc_names.extend(doc_names_with_hyphens)
                combined_doc_ids.extend(doc_ids_with_hyphens)

            # Process chunk IDs without more than one hyphen
            if chunk_ids_without_hyphens:

                try:
                    doc_meta_without_hyphens = [text_db.get_metadata(i) for i in chunk_ids_without_hyphens]
                except Exception:
                    doc_meta_without_hyphens = []

                # file_names_without_hyphens = [os.path.basename(i) for i in pdf_paths_without_hyphens]

                # Use empty lists for unused variables
                show_path_without_hyphens = [f"{domain}/pdf/{i.split('.')[0]}" for i in chunk_ids_without_hyphens]
                date_without_hyphens = [i["meta"].get("date", "") for i in doc_meta_without_hyphens]
                page_nums_without_hyphens = [""] * len(chunk_ids_without_hyphens)
                doc_names_without_hyphens = [i["meta"].get("subject", "") for i in doc_meta_without_hyphens]
                # save_paths_without_hyphens = pdf_paths_without_hyphens

                # Combine results from this section
                combined_date.extend(date_without_hyphens)
                combined_show_path.extend(show_path_without_hyphens)
                combined_page_nums.extend(page_nums_without_hyphens)
                combined_doc_names.extend(doc_names_without_hyphens)
                combined_doc_ids.extend(chunk_ids_without_hyphens)
                
            for v in [
                "doc_meta_without_hyphens", "show_path_without_hyphens",
                "date_without_hyphens", "doc_names_without_hyphens"
            ]:
                if v in locals(): 
                    del locals()[v]


            if chunk_ids_with_one_hyphen:
                doc_ids_with_one_hyphen = [text_db.get_parent(i)["parent_id"] for i in chunk_ids_with_one_hyphen]

                chunk_meta_with_one_hyphen = [text_db.get_metadata(i) for i in chunk_ids_with_one_hyphen]

                try:
                    doc_meta_with_one_hyphen = [text_db.get_metadata(i) for i in doc_ids_with_one_hyphen]
                except Exception:
                    doc_meta_with_one_hyphen = []
                page_nums_with_one_hyphen = [i["meta"].get("page", "") for i in chunk_meta_with_one_hyphen]
                try:
                    doc_names_with_one_hyphen = [i["meta"].get("subject", "") for i in doc_meta_with_one_hyphen]
                except Exception:
                    doc_names_with_one_hyphen = []

                try:
                    date_with_one_hyphen = [i["meta"].get("date", "") for i in doc_meta_with_one_hyphen]
                except Exception:
                    date_with_one_hyphen = []

                # file_names_with_one_hyphen = [os.path.basename(i) for i in pdf_paths_with_one_hyphen]

                page_nums_with_one_hyphen = [str(int(i) + 1) for i in page_nums_with_one_hyphen]
                show_path_with_one_hyphen = [
                    f"{domain}/pdf/{i.split('.')[0]}#page={j}" 
                    for i, j in zip(doc_ids_with_one_hyphen, page_nums_with_one_hyphen)
                ]

                # Combine results from this section
                combined_date.extend(date_with_one_hyphen)
                combined_show_path.extend(show_path_with_one_hyphen)
                combined_page_nums.extend(page_nums_with_one_hyphen)
                combined_doc_names.extend(doc_names_with_one_hyphen)
                combined_doc_ids.extend(doc_ids_with_one_hyphen)
            context = ""
            for v in [
                "doc_ids_with_one_hyphen", "chunk_meta_with_one_hyphen",
                "doc_meta_with_one_hyphen", "page_nums_with_one_hyphen",
                "doc_names_with_one_hyphen", "date_with_one_hyphen",
                "show_path_with_one_hyphen"
            ]:
                if v in locals(): 
                    del locals()[v]

            return (context, combined_date, combined_show_path, combined_page_nums, combined_doc_names, combined_doc_ids)

        except Exception as e:
            logger.error(f"Error in get_citation: {e}")
            return ("", [], [], [], [], [])
        finally:
            for v in [
            "page_ids_with_hyphens", "doc_ids_with_hyphens",
            "page_meta_with_hyphens", "doc_meta_with_hyphens",
            "page_nums_with_hyphens", "doc_names_with_hyphens",
            "date_with_hyphens", "show_path_with_hyphens"
            ]:
                if v in locals(): 
                    del locals()[v]


    def highlight_chunk(self: "Circularqa", pdf_path: str, save_path: str,
                                    page_number: int, text_instances: str):
        """Highlight the relevant text chunk in the PDF document.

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
        except Exception as e:
            logger.error(f"Error in highlight_chunk: {e}")
            doc.save(save_path, garbage=4, deflate=True, clean=True)
        return doc

    def __init__(self: "Circularqa", *args: Sequence, **kwargs: Mapping) -> None:
        """Initialize a new instance of the Circularqa class.

        Parameters
        ----------
        - *args: Variable length argument list.
        - **kwargs: Arbitrary keyword arguments.

        Returns
        -------
        None

        """
        self.vectordb = None
        logger.bind(phase="application").info("Initialized Circularqa with usecase: question_answering")
        self.cfg = kwargs["cfg"]
        self.text_db = kwargs["text_db"]
        self.generator  = kwargs.get("generator", None)
        super().__init__(*args, **kwargs)
