"""Module for Search command functionality."""

import contextlib
import os
import uuid
from typing import Mapping, Sequence

import fitz
from backend.core.command import DZCommand
from dynaconf import Dynaconf
from flask import jsonify, request
from backend.license_manager.billing_spike_guard import BillingSpikeException



class Search(DZCommand):
    """Represent a search command class.

    This class inherits from DZCommand and provides functionality to search for
    relevant documents and retrieve citations.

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

    def run(self: "Search", **kwargs: Mapping):
        """Execute the search command.

        Retrieves user input, session data, and configuration settings.
        Performs a search based on the user input using the RAG model.
        Retrieves citation information for the search results and formats the response.

        Args:
        ----
            **kwargs (dict): Keyword arguments containing user input, session data,
            RAG model, and configuration settings.

        Returns:
        -------
            JSON response: A JSON formatted response containing search results
            and citation information.

        """
        with contextlib.suppress(Exception):
            kwargs["user_input"] = request.json["user_input"]
        try:
            question = "".join(kwargs["user_input"][1:])
            session = kwargs["session"]
            rag = kwargs["rag"]
            cfg = kwargs["cfg"]
            text_db = kwargs["text_db"]
            if kwargs["user_input"].lower() == "/search":
                if "chunks" in session:
                    del session["chunks"]
                if "matrix" in session:
                    del session["matrix"]
                session["mode"] = "search"
                return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content": {
                            "asstresponse": "Now you are in search mode",
                        },
                    },
                )
            elif question:
                if "chunks" in session:
                    del session["chunks"]
                if "test" in session:
                    del session["test"]
                session["mode"] = "search"
                session["history"] = []

            retrieve_no_chunks = cfg["VECTOR"]["RETRIEVE_NO_CHUNKS"]
            docs, response = rag.search_response(
                question=question,
                RETRIEVE_NO_CHUNKS=retrieve_no_chunks,
            )
            ret_response = [dict(i[0]) for i in docs]
            texts = [i["page_content"] for i in ret_response]
            response = "\n\n\n".join(texts)

            citation = self.get_citation(docs, cfg=cfg, text_db=text_db)
            return self.response_jsonify(
                [response, citation[1], citation[2], citation[3], citation[4]],
            )
        
        except BillingSpikeException as e:
            return jsonify({
                "content_type": "DzTextUiComponent",
                "content": {
                    "asstresponse": str(e),
                }
            })
            
        except KeyError:
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No search results found",
                    },
                },
            )
        except Exception:
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No search results found",
                    },
                },
            )

    def response_jsonify(self: "Search", assistant_response: list) -> jsonify:
        """Format the response data into JSON format.

        Args:
        ----
            assistant_response (list): A list containing response,
            distance, PDF link, page number, and PDF name.

        Returns:
        -------
            JSON response: A JSON formatted response containing search
            results and citation information.

        """
        try:
            return jsonify(
                {
                    "content_type": "DzSearchUiComponent",
                    "content": {
                        "asstresponse": "Below is the set of documents related to your search query. You can open any of them and see the relevant portion highlighted in yellow.",
                        "pdf_link": assistant_response[2],
                        "pdf_name": assistant_response[4],
                        "page_num": assistant_response[3],
                        "distance": assistant_response[1],
                    },
                },
            )
        except Exception:
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No search results found",
                    },
                },
            )

    def get_citation(self: "Search", docs, cfg: Dynaconf, text_db) -> tuple:
        """Retrieve citation information for the search results.

        Args:
        ----
            docs (list): A list of search results.
            cfg (dict): Configuration settings.

        Returns:
        -------
            tuple: A tuple containing context, distance, PDF URL, page
            numbers, and document names.

        """
        pdf_folder_path = cfg["DATA"]["RBI_PDFS_PATH"]
        domain = cfg["DOMAIN"]
        try:
            chunk_ids = [i[0].metadata["id"] for i in docs]
            page_ids = [text_db.get_parent(id=i)["parent_id"] for i in chunk_ids]
            doc_ids = [text_db.get_parent(i)["parent_id"] for i in page_ids]
            pdf_paths = [
                os.path.join(pdf_folder_path, str(i) + ".pdf") for i in doc_ids
            ]
            chunk_meta = [text_db.get_metadata(i) for i in chunk_ids]
            page_meta = [text_db.get_metadata(i) for i in page_ids]
            try:
                doc_meta = [text_db.get_metadata(i) for i in doc_ids]
            except Exception:
                doc_meta = []
            page_nums = [i["meta"].get("page", "") for i in page_meta]
            save_paths = [
                os.path.join("/tmp", str(uuid.uuid4()) + ".pdf") for i in doc_ids
            ]
            try:
                text_instances = [
                    eval(str(i["meta"].get("chunk_cors", "[]"))) for i in chunk_meta
                ]
                for ind in range(len(pdf_paths)):
                    self.highlight_chunk(
                        pdf_path=pdf_paths[ind],
                        save_path=save_paths[ind],
                        page_number=page_nums[ind],
                        text_instances=text_instances[ind],
                    )
            except Exception:
                for ind in range(len(pdf_paths)):
                    doc = fitz.open(pdf_paths[ind])
                    doc.save(save_paths[ind], garbage=4, deflate=True, clean=True)
            try:
                doc_names = [i["meta"].get("subject", "") for i in doc_meta]
            except Exception:
                doc_names = []
            try:
                date = [i["meta"].get("date", "") for i in doc_meta]
            except Exception:
                date = []
            file_names = [os.path.basename(i) for i in save_paths]
            # Increment page_nums by 1 to show
            page_nums = [str(int(i) + 1) for i in page_nums]
            show_path = [
                f"{domain}:8000/tmp/{i}#page={j}"
                for i, j in zip(file_names, page_nums)
            ]
            context = ""
            return (context, date, show_path, page_nums, doc_names)
        except Exception:
            return ("", [], [], [], [])

    def highlight_chunk(self: "Search", pdf_path: str, save_path: str,
                        page_number: int, text_instances: str):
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


    def __init__(self: "Search", *args: Sequence, **kwargs: Mapping) -> None:
        """Initialize a new instance of the Changes class.

        Parameters
        ----------
        - *args: Variable length argument list.
        - **kwargs: Arbitrary keyword arguments.

        Returns
        -------
        None

        """
        super().__init__(*args, **kwargs)
