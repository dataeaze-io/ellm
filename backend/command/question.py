import contextlib
import os
import uuid

import fitz
from flask import jsonify, request

from backend.core.command import DZCommand


class Question(DZCommand):
    """Represents a search command class.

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
        try:
            # question = kwargs["user_input"]
            question = "".join(kwargs["user_input"][1:])
            session = kwargs["session"]
            rag = kwargs["rag"]
            cfg = kwargs["cfg"]
            meter = kwargs["meter"]
            text_db = kwargs["text_db"]
            print("in question mode user input:", kwargs["user_input"], flush=True)
            # if kwargs["user_input"][0] == "search" and not question:
            if kwargs["user_input"] == "/question":
                session["mode"] = "question"
                return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content": {
                            "asstresponse": "Now you are in question mode",
                        },
                    },
                )
            elif question:
                session["mode"] = "question"
                session["history"] = []

            retrieve_no_chunks = cfg["VECTOR"]["RETRIEVE_NO_CHUNKS"]
            docs, response = rag.search_response(
                question=question,
                RETRIEVE_NO_CHUNKS=retrieve_no_chunks,
            )
            print(docs, "DOCS", flush=True)
            username = session.get("profile", {}).get("email")
            meter(question, response, username)
            session["history"] = [(question, response)]

            citation = self.get_citation(docs, cfg=cfg, text_db=text_db)
            print(citation, "CITATION", flush=True)
            # print(session["history"], flush=True)
            return self.response_jsonify(
                [response, citation[1], citation[2], citation[3], citation[4]],
            )
        except KeyError as e:
            print(e, "KeyError", flush=True)
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No question results found",
                    },
                },
            )
        except Exception as e:
            print(e, "Exception", flush=True)
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No question results found",
                    },
                },
            )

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
                        "asstresponse": assistant_response[0],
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
        pdf_folder_path = cfg["DATA"]["RBI_PDFS_PATH"]
        try:
            print("Docs", docs, flush=True)
            chunk_ids = [i[0].metadata["id"] for i in docs]
            print(chunk_ids, flush=True)
            page_ids = [text_db.get_parent(id=i)["parent_id"] for i in chunk_ids]
            print(page_ids, "Page", flush=True)
            doc_ids = [text_db.get_parent(i)["parent_id"] for i in page_ids]
            print("doc ids", doc_ids, flush= True)
            pdf_paths = [
                os.path.join(pdf_folder_path, str(i) + ".pdf") for i in doc_ids
            ]
            print(pdf_paths, "pdf_paths", flush=True)
            # print(f"pdf paths are {pdf_paths}")
            chunk_meta = [text_db.get_metadata(i) for i in chunk_ids]
            page_meta = [text_db.get_metadata(i) for i in page_ids]
            try:
                doc_meta = [text_db.get_metadata(i) for i in doc_ids]
                print(doc_meta, "doc_meta", flush=True)
            except Exception:
                doc_meta = []
            page_nums = [i["meta"].get("page", "") for i in page_meta]
            save_paths = [
                os.path.join("/tmp", str(uuid.uuid4()) + ".pdf") for i in doc_ids
            ]
            print(f"save paths are {save_paths}")
            try:
                text_instances = [
                    eval(i["meta"].get("chunk_cors", "[]")) for i in chunk_meta
                ]
                print(type(chunk_meta[0]["meta"].get("chunk_cors", "[]")), flush=True)
                print(text_instances, "text_instances", flush=True)
                print(f"Type of text instances: {type(text_instances)}")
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
                f"https://complieaze.ai:8000/tmp/{i}#page={j}"
                for i, j in zip(file_names, page_nums)
            ]
            print(f"show paths are {show_path[0]}", flush=True)
            context = ""
            return (context, date, show_path, page_nums, doc_names)
        except Exception as e:
            print(e, "Error")
            return ("", [], [], [], [])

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

    # def search(self):
    #     """
    #     Executes the search command.

    #     Retrieves user input, session data, and configuration settings.
    #     Performs a search based on the user input using the RAG model.
    #     Retrieves citation information for the search results and formats the response.

    #     Args:
    #         **kwargs (dict): Keyword arguments containing user input, session data, RAG model, and configuration settings.

    #     Returns:
    #         JSON response: A JSON formatted response containing search results and citation information.
    #     """
    #     try:
    #         request_content = request.json
    #         question = request_content['query']
    #         regulator = request_content['regulator']

    #         cfg = self.cfg
    #         text_db = self.text_db
    #         docs, response = self.rag.search_response(question=question,RETRIEVE_NO_CHUNKS = 4)
    #         citation = self.get_citation(docs, cfg = cfg, text_db = text_db)
    #         assistant_response= {"query": question, "regulator": regulator, "answer" : response, "citations": [i['meta'] for i in citation]}
    #         return(jsonify(assistant_response))
    #     except KeyError as e:
    #         assistant_response= {"query": question, "regulator": regulator, "answer" : "sorry", "citations": "sorry"}
    #         return(jsonify(assistant_response))
    #     except Exception as e:
    #         assistant_response= {"query": question, "regulator": regulator, "answer" : "sorry", "citations": "sorry"}
    #         return(jsonify(assistant_response))

    # def get_citation_api(self, docs,cfg, text_db):

    #     try:
    #         chunk_ids = [i[0].metadata['id'] for i in docs]
    #         page_ids = [self.text_db.get_parent(id = i)['parent_id'] for i in chunk_ids]
    #         doc_ids = [self.text_db.get_parent(i)['parent_id'] for i in page_ids]
    #         doc_meta = [self.text_db.get_metadata(i) for i in doc_ids]
    #         return doc_meta
    #     except Exception as e:
    #         print(f"4th exception in search command: {e}")
    #         return ([])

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
        # self.cfg = cfg
        # self.app = app
        super().__init__(*args, **kwargs)
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
