import contextlib
import os

import time
import fitz
from backend.core.command import DZCommand
from flask import jsonify, request


# from backend.functional_blocks.workflows.multiagent.langgraph.helper import question_type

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
            print(kwargs["user_input"], flush=True)
            # question = kwargs["user_input"]
            if kwargs["user_input"][0] == "/":
                question = "".join(kwargs["user_input"][1:])
            else:
                question = "".join(kwargs["user_input"])

            # out = question_type.invoke({"user_query": question})
            # print("*" * 50, flush=True)
            # print("SELECTION", out, flush=True )
            # tool_selected = out.question_type       
            session = kwargs["session"]
            self.text_db = kwargs["text_db"]
            session = kwargs['session']
            
            if session is None:
                regulator_list = ['rbi']
                regulators = "', '".join(regulator_list)
            else:
                if "topics" not in session:
                    session["topics"] = None
                    regulator_list = ['rbi']
                    regulators = "', '".join(regulator_list)
                else:      
                    regulator_list = session['topics']
                    if regulator_list is None or len(regulator_list) == 0 :
                        regulator_list = ['rbi']
                        regulators = "', '".join(regulator_list)
                    else:
                        # regulator = regulator_list[0].upper()
                        if len(regulator_list) > 1:
                            regulator_list = [ i.lower() for i in regulator_list]
                            regulators = "', '".join(regulator_list)
                        else:
                            # regulator_list = ['rbi']
                            regulator_list = [ i.lower() for i in regulator_list]
                            regulators = "', '".join(regulator_list)
            print("regulator_in_question_mode",regulators,flush=True)         
            rag = kwargs["rag"]
            cfg = kwargs["cfg"]
            meter = kwargs["meter"]
            self.text_db = kwargs["text_db"]
            # if kwargs["user_input"][0] == "search" and not question:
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
                tool_selected='broad'
            )
            end = time.time()
            print(f"Time taken for entire process: {end - start}", flush=True)
            username = session.get("profile", {}).get("email")
            meter(question, response, username)
            session["history"] = [(question, response)]

            citation = self.get_citation(docs, cfg=cfg, text_db=self.text_db)
            # print(session["history"], flush=True)
            return self.response_jsonify(
                [
                    response,
                    citation[1],
                    citation[2],
                    citation[3],
                    citation[4],
                    citation[5],
                    regulators.upper()
                ],
            )
        except KeyError as k:
            print(k, flush=True)
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No question results found",
                    },
                },
            )
        except Exception as e:
            print("EXception", e, flush=True)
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
        pdf_folder_path = cfg["DATA"]["PDFS_PATH"]
        try:
            chunk_ids_with_hyphens = [i for i in docs if i.count('-') > 1]
            chunk_ids_without_hyphens = [i for i in docs if i.count('-') < 1]
            chunk_ids_with_one_hyphen = [ i for i in docs if i.count('-') == 1 ]
            # Initialize combined results
            combined_date = []
            combined_show_path = []
            combined_page_nums = []
            combined_doc_names = []
            combined_doc_ids = []

            # Process chunk IDs with more than one hyphen
            if chunk_ids_with_hyphens:
                page_ids_with_hyphens = [self.text_db.get_parent(id=i)["parent_id"] for i in chunk_ids_with_hyphens]
                doc_ids_with_hyphens = [self.text_db.get_parent(i)["parent_id"] for i in page_ids_with_hyphens]
                pdf_paths_with_hyphens = [
                    os.path.join(pdf_folder_path, str(i) + ".pdf") for i in doc_ids_with_hyphens
                ]
                # chunk_meta_with_hyphens = [text_db.get_metadata(i) for i in chunk_ids_with_hyphens]
                page_meta_with_hyphens = [self.text_db.get_metadata(i) for i in page_ids_with_hyphens]

                try:
                    doc_meta_with_hyphens = [self.text_db.get_metadata(i) for i in doc_ids_with_hyphens]
                except Exception:
                    doc_meta_with_hyphens = []

                page_nums_with_hyphens = [i["meta"].get("page", "") for i in page_meta_with_hyphens]
                
                # save_paths_with_hyphens = [
                #     os.path.join("/tmp", str(uuid.uuid4()) + ".pdf") for i in doc_ids_with_hyphens
                # ]
                # print('*'*50,flush=True)
                # print("8", flush=True)

                # try:
                #     text_instances_with_hyphens = [
                #         eval(str(i["meta"].get("chunk_cors", "[]"))) for i in chunk_meta_with_hyphens
                #     ]
                #     start2 = time.time()
                #     for ind in range(len(pdf_paths_with_hyphens)):
                #         ind_start = time.time()
                #         self.highlight_chunk(
                #             pdf_path=pdf_paths_with_hyphens[ind],
                #             save_path=save_paths_with_hyphens[ind],
                #             page_number=page_nums_with_hyphens[ind],
                #             text_instances=text_instances_with_hyphens[ind],
                #         )
                #         ind_stop = time.time()
                #         print("Time taken for one chunk highlight: ", ind_stop - ind_start, flush=True)
                #     end_inside = time.time()
                #     print("Time taken to highlight chunk: ", end_inside - start2, flush=True)

                # except Exception:
                #     start3 = time.time()
                #     for ind in range(len(pdf_paths_with_hyphens)):
                #         doc = fitz.open(pdf_paths_with_hyphens[ind])
                #         doc.save(save_paths_with_hyphens[ind], garbage=4, deflate=True, clean=True)
                #     ende_ = time.time()
                #     print("Time taken to highlight chunk 2: ", ende_ - start3, flush=True)
                try:
                    doc_names_with_hyphens = [i["meta"].get("subject", "") for i in doc_meta_with_hyphens]
                except Exception:
                    doc_names_with_hyphens = []

                try:
                    date_with_hyphens = [i["meta"].get("date", "") for i in doc_meta_with_hyphens]
                except Exception:
                    date_with_hyphens = []

                file_names_with_hyphens = [os.path.basename(i) for i in pdf_paths_with_hyphens]

                # Increment page_nums by 1 to show
                page_nums_with_hyphens = [str(int(i) + 1) for i in page_nums_with_hyphens]
                show_path_with_hyphens = [
                    # f"http://localhost:5000/pdf/{i.split('.')[0]}#page={j}"
                    f"https://complieaze.ai/pdf/{i.split('.')[0]}#page={j}"
                    for i, j in zip(file_names_with_hyphens, page_nums_with_hyphens)
                ]

                # Combine results from this section
                combined_date.extend(date_with_hyphens)
                combined_show_path.extend(show_path_with_hyphens)
                combined_page_nums.extend(page_nums_with_hyphens)
                combined_doc_names.extend(doc_names_with_hyphens)
                combined_doc_ids.extend(doc_ids_with_hyphens)

            # Process chunk IDs without more than one hyphen
            if chunk_ids_without_hyphens:
                # Define your different processing logic here
                # For example, just return basic metadata or perform a simpler operation
                pdf_paths_without_hyphens = [
                    os.path.join(pdf_folder_path, str(i) + ".pdf") for i in chunk_ids_without_hyphens
                ]
                # chunk_meta_without_hyphens = [text_db.get_metadata(i) for i in chunk_ids_without_hyphens]
                
                try:
                    doc_meta_without_hyphens = [self.text_db.get_metadata(i) for i in chunk_ids_without_hyphens]
                except Exception:
                    doc_meta_without_hyphens = []

                file_names_without_hyphens = [os.path.basename(i) for i in pdf_paths_without_hyphens]

                # Use empty lists for unused variables
                show_path_without_hyphens = [f"https://complieaze.ai/pdf/{i.split('.')[0]}" for i in file_names_without_hyphens]
                # show_path_without_hyphens = [f"http://localhost:5000/pdf/{i.split('.')[0]}" for i in file_names_without_hyphens]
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
            
            if chunk_ids_with_one_hyphen:
                doc_ids_with_one_hyphen = [self.text_db.get_parent(i)["parent_id"] for i in chunk_ids_with_one_hyphen]
                pdf_paths_with_one_hyphen = [
                    os.path.join(pdf_folder_path, str(i) + ".pdf") for i in doc_ids_with_one_hyphen
                ]
                chunk_meta_with_one_hyphen = [self.text_db.get_metadata(i) for i in chunk_ids_with_one_hyphen]

                try:
                    doc_meta_with_one_hyphen = [self.text_db.get_metadata(i) for i in doc_ids_with_one_hyphen]
                except Exception:
                    doc_meta_with_one_hyphen = []
                page_nums_with_one_hyphen = [i["meta"].get("page", "") for i in chunk_meta_with_one_hyphen]
                # save_paths_with_one_hyphen = [
                #     os.path.join("/tmp", str(uuid.uuid4()) + ".pdf") for i in doc_ids_with_one_hyphen
                # ]

                # for ind in range(len(pdf_paths_with_one_hyphen)):
                #     doc = fitz.open(pdf_paths_with_one_hyphen[ind])
                #     doc.save(save_paths_with_one_hyphen[ind], garbage=4, deflate=True, clean=True)

                try:
                    doc_names_with_one_hyphen = [i["meta"].get("subject", "") for i in doc_meta_with_one_hyphen]
                except Exception:
                    doc_names_with_one_hyphen = []

                try:
                    date_with_one_hyphen = [i["meta"].get("date", "") for i in doc_meta_with_one_hyphen]
                except Exception:
                    date_with_one_hyphen = []

                file_names_with_one_hyphen = [os.path.basename(i) for i in pdf_paths_with_one_hyphen]

                page_nums_with_one_hyphen = [str(int(i) + 1) for i in page_nums_with_one_hyphen]
                show_path_with_one_hyphen = [
                    f"https://complieaze.ai/pdf/{i.split('.')[0]}#page={j}"
                    # f"http://localhost:5000/pdf/{i.split('.')[0]}#page={j}"
                    for i, j in zip(file_names_with_one_hyphen, page_nums_with_one_hyphen)
                ]

                # Combine results from this section
                combined_date.extend(date_with_one_hyphen)
                combined_show_path.extend(show_path_with_one_hyphen)
                combined_page_nums.extend(page_nums_with_one_hyphen)
                combined_doc_names.extend(doc_names_with_one_hyphen)
                combined_doc_ids.extend(doc_ids_with_one_hyphen)
            context = ""
            return (context, combined_date, combined_show_path, combined_page_nums, combined_doc_names, combined_doc_ids)

        except Exception as e:
            print(f"An error occurred: {e}", flush=True)
            return ("", [], [], [], [], [])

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
        super().__init__(*args, **kwargs)
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
