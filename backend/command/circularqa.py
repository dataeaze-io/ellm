"""Module for Circularqa command functionality."""

import contextlib
import os
import uuid
from typing import Mapping, Sequence

import fitz
import numpy as np
from backend.core.command import DZCommand
from dynaconf import Dynaconf
from flask import jsonify, request
from sklearn.metrics.pairwise import cosine_similarity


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

    def run(self: "Circularqa", **kwargs: Mapping):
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
            kwargs["user_input"]
            session = kwargs["session"]
            kwargs["rag"]
            cfg = kwargs["cfg"]
            text_db = kwargs["text_db"]
            embedding_model = kwargs["embedding_model"]
            generator = kwargs["generator"]
            query_vec = embedding_model.get_embeddings(query=kwargs["user_input"])
            query_vec = np.array(query_vec)
            query_vec.resize((1, 1536))
            my_array = session["matrix"]
            chunks = session["chunks"]
            texts = [i["text"] for i in chunks][0:len(chunks)]
            chunk_ids = [i["id"] for i in chunks][0:len(chunks)]
            cos_array = cosine_similarity(my_array, query_vec)
            cos_array.resize(1, 10)
            asc_indices = np.argsort(-cos_array)
            context = ""
            for i in range(4):
                context += texts[asc_indices[0][i]] + " "
            res_chunk_ids = []
            for i in range(4):
                res_chunk_ids.append(chunk_ids[asc_indices[0][i]])

            user_input = (str(cfg["TEMPLATES"]["RAG_TEMPLATE"]).format
                          (context=context, question=kwargs["user_input"]))
            result = generator.generate_response(user_input)
            citation = self.get_citation(res_chunk_ids, cfg=cfg, text_db=text_db)
            return self.response_jsonify(
                [result, citation[1], citation[2], citation[3], citation[4], citation[5]],
            )
            return self.response_jsonify([result])
        except KeyError:
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No circular results found",
                    },
                },
            )
        except Exception:
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No circular results found",
                    },
                },
            )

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
                    },
                },
            )
        except Exception:
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No question results found",
                    },
                },
            )

    def get_citation(self: "Circularqa", chunk_ids: list, cfg: Dynaconf, text_db) -> tuple:
        """Retrieve citation information for the search results.

        Args:
        ----
            docs (list): A list of search results.
            cfg (dict): Configuration settings.

        Returns:
        -------
            tuple: A tuple containing context, distance, PDF URL, page numbers,
            and document names.

        """
        pdf_folder_path = cfg["DATA"]["RBI_PDFS_PATH"]
        try:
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

            page_nums = [str(int(i) + 1) for i in page_nums]
            show_path = [
                f"https://complieaze.ai:8000/tmp/{i}#page={j}"
                for i, j in zip(file_names, page_nums)
            ]
            context = ""
            return (context, date, show_path, page_nums, doc_names, doc_ids)
        except Exception:
            return ("", [], [], [], [], [])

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
        except Exception:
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
        super().__init__(*args, **kwargs)
