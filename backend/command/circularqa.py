"""Module for Circularqa command functionality."""

import contextlib
import gc
import os
from typing import Mapping, Sequence

import fitz
from flask import jsonify, request
from langchain_community.vectorstores import FAISS

from backend.core.command import DZCommand
from backend.functional_blocks.advanced_retrieval import DZAdvancedRetrieval
from dynaconf import Dynaconf
from flask import jsonify, request
from sklearn.metrics.pairwise import cosine_similarity
from langchain_community.vectorstores import FAISS
import gc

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
            question = kwargs["user_input"]
            session = kwargs["session"]
            # qa_context = session["qa_context_circular"]
            # regulator = session["regulator"]
            # qa_context_regulator = qa_context + f" ({regulator})"

            cfg = kwargs["cfg"]
            self.text_db = kwargs["text_db"]
            graph_db = kwargs["graph_db"]
            adv_texts = DZAdvancedRetrieval(self.text_db, graph_db)
            embedding_model = kwargs["embedding_model"]
            generator = kwargs["generator"]
            texts_subset = session["texts_subset"]
            text_embeddings_subset = session["text_embeddings_subset"]
            metadatas_subset = session["metadatas_subset"]
            text_embedding_pairs = zip(texts_subset, text_embeddings_subset)
            if self.vectordb is not None:
                del self.vectordb
                gc.collect()
            self.vectordb = FAISS.from_embeddings(text_embedding_pairs, embedding_model, metadatas=metadatas_subset)
            docs = (self.vectordb.similarity_search_with_score
                        (query=question, k=4))

            ret_response = [dict(i[0]) for i in docs]
            chunk_ids = [i["metadata"]["id"] for i in ret_response]
            ret_response, chunk_ids = self.adjust_chunk_ids(chunk_ids)
            texts = adv_texts.get_page_context(ret_response)
            unique_ids = set()

# Loop through each chunk_id, split, and add the first two parts to the set
            for chunk_id in chunk_ids:
                parts = chunk_id.split("-")
                unique_id = "-".join(parts[:2])
                unique_ids.add(unique_id)

            # Convert the set to a list if needed
            unique_id_list = list(unique_ids)
            # query_vec = embedding_model.get_embeddings(query=kwargs["user_input"])
            # query_vec = np.array(query_vec)
            # query_vec.resize((1, 1536))
            # my_array = session["matrix"]
            # chunks = session["chunks"]
            # texts = [i["text"] for i in chunks][0:len(chunks)]
            # chunk_ids = [i["id"] for i in chunks][0:len(chunks)]
            # cos_array = cosine_similarity(my_array, query_vec)
            # cos_array.resize(1, 10)
            # asc_indices = np.argsort(-cos_array)
            # context = ""
            # for i in range(4):
            #     context += texts[asc_indices[0][i]] + " "
            # res_chunk_ids = []
            # for i in range(4):
            #     res_chunk_ids.append(chunk_ids[asc_indices[0][i]])
            context_list = [i.page_content for i in texts]
            context = "\n".join(context_list)
            user_input = (str(cfg["TEMPLATES"]["RAG_TEMPLATE"]).format
                          (context=context, question=kwargs["user_input"]))
            result = generator.generate_response(user_input)
            citation = self.get_citation(unique_id_list, cfg=cfg, text_db=self.text_db)
            return self.response_jsonify(
                [result, citation[1], citation[2], citation[3], citation[4], citation[5], "qa_context_regulator"],
            )
        except KeyError as k:
            print(k, flush=True)
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No circular results found",
                    },
                },
            )
        except Exception as e:
            print(e, flush=True)
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No circular results found",
                    },
                },
            )
        
    def adjust_chunk_ids(self: "Circularqa", chunk_ids: list) -> list:
        """
        Takes a list of chunk_ids and returns a list with the original,
        incremented, and decremented page_num chunk_ids.
        """
        adjusted_ret_response = []
        adjusted_chunk_ids = []
        print("chunk ids", chunk_ids, flush=True)
        for chunk_id in chunk_ids:
            print(chunk_id, flush=True)
            parts = chunk_id.split('-')
            doc_id, page_num, chunk_size, chunk_no = parts[0], parts[1], parts[2], parts[3]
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
            incremented_chunk_id = f"{doc_id}-{incremented_page_num}-{chunk_size}-{chunk_no}"
            print(incremented_chunk_id, flush=True)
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
                decremented_chunk_id = f"{doc_id}-{decremented_page_num}-{chunk_size}-{chunk_no}"
                print(decremented_chunk_id, flush=True)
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
                pdf_paths_with_hyphens = [
                    os.path.join(pdf_folder_path, str(i) + ".pdf") for i in doc_ids_with_hyphens
                ]
                # chunk_meta_with_hyphens = [text_db.get_metadata(i) for i in chunk_ids_with_hyphens]
                page_meta_with_hyphens = [text_db.get_metadata(i) for i in page_ids_with_hyphens]

                try:
                    doc_meta_with_hyphens = [text_db.get_metadata(i) for i in doc_ids_with_hyphens]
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
                    f"https://complieaze.ai/pdf/{i.split('.')[0]}#page={j}"
                    # f"https://localhost:5000/pdf/{i.split('.')[0]}#page={j}"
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
                    doc_meta_without_hyphens = [text_db.get_metadata(i) for i in chunk_ids_without_hyphens]
                except Exception:
                    doc_meta_without_hyphens = []

                file_names_without_hyphens = [os.path.basename(i) for i in pdf_paths_without_hyphens]

                # Use empty lists for unused variables
                show_path_without_hyphens = [f"https://complieaze.ai/pdf/{i.split('.')[0]}" for i in file_names_without_hyphens]
                # show_path_without_hyphens = [f"https://localhost:5000/pdf/{i.split('.')[0]}" for i in file_names_without_hyphens]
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
                doc_ids_with_one_hyphen = [text_db.get_parent(i)["parent_id"] for i in chunk_ids_with_one_hyphen]
                pdf_paths_with_one_hyphen = [
                    os.path.join(pdf_folder_path, str(i) + ".pdf") for i in doc_ids_with_one_hyphen
                ]
                chunk_meta_with_one_hyphen = [text_db.get_metadata(i) for i in chunk_ids_with_one_hyphen]

                try:
                    doc_meta_with_one_hyphen = [text_db.get_metadata(i) for i in doc_ids_with_one_hyphen]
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
                    # f"https://localhost:5000/pdf/{i.split('.')[0]}#page={j}"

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
        self.vectordb = None
        super().__init__(*args, **kwargs)
