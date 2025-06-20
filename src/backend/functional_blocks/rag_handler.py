"""Module for RAG Handle."""
import time
from datetime import datetime
from typing import Mapping

from dynaconf import Dynaconf
from langchain.retrievers.document_compressors import LLMChainFilter

from src.backend.functional_blocks.advanced_retrieval import DZAdvancedRetrieval
from src.backend.core.handler import generator_handler


class DZRAGHandler:
    """Handles RAG (Retrieve and Generate) operations.

    Attributes
    ----------
        cfg (dict): Configuration settings.
        vector_db: Database for vector operations.
        generator: Generator for response generation.

    """

    def __init__(self: "DZRAGHandler", cfg: Dynaconf, vector_db: object, \
                 generator: object, text_db: object, graph_db: object) -> None:
        """Initialize the RAG handler.

        Args:
        ----
            cfg (dict): Configuration settings.
            vector_db: Database for vector operations.
            generator: Generator for response generation.

        """
        self.cfg = cfg
        self.vector_db = vector_db
        # self.generator = generator
        self.text_db = text_db
        self.graph_db = graph_db
        self.adv_texts = DZAdvancedRetrieval(self.text_db, self.graph_db)
        
        print("usecase =======>>>>>>>", "RAG_HANDLER QA", flush=True)
        self.generator = generator_handler(config=self.cfg, usecase="QUESTION_ANSWERING", text_db=self.text_db)
        print("usecase.QUESTION_ANSWERING", self.cfg["USECASE.QUESTION_ANSWERING"], flush=True)
        self.document_compressor = LLMChainFilter.from_llm(self.generator)
        
    def parse_date(self, date_str):
    # Define possible date formats
        date_formats = ["%d-%m-%Y", "%d-%m-%Y", "%d.%m.%Y"]
        for date_format in date_formats:
            try:
                return datetime.strptime(date_str, date_format)
            except ValueError:
                continue
        raise ValueError(f"Date format for {date_str} is not recognized.")

    def search_response(self: "DZRAGHandler", **kwargs: Mapping) -> tuple:
        """Search for a response to a given question.

        Args:
        ----
            **kwargs: Arbitrary keyword arguments.
                question (str): The question for which a response is sought.
                RETRIEVE_NO_CHUNKS (int): The number of chunks to retrieve.

        Returns:
        -------
            tuple or None: A tuple containing the retrieved documents
                           and the generated response, or None if an
                           error occurs.

        Raises:
        ------
            Exception: If an error occurs during the search process.

        """
        try:
            question = kwargs["question"]
            tool_selected = kwargs["tool_selected"]
            retrieve_no_chunks = kwargs["RETRIEVE_NO_CHUNKS"]
            docs = (self.vector_db.query_similarity_search_with_score
                    (query=question, k=retrieve_no_chunks))
            ret_response = [dict(i[0]) for i in docs]
            chunk_ids = [i["metadata"]["id"] for i in ret_response]
            # texts = [i["page_content"] for i in ret_response]
            if tool_selected == "broad":
                ret_response = self.adv_texts.get_parent_documents(ret_response)
                chunk_ids = [i["metadata"]["id"] for i in ret_response]
            texts = self.adv_texts.get_page_context(ret_response)
            filtered_texts = [doc for doc in texts if "num_tokens" in doc.metadata and doc.metadata["num_tokens"] is not None]
            sorted_texts = sorted(filtered_texts, key=lambda doc: doc.metadata["num_tokens"])

            total_tokens = sum([i.metadata["num_tokens"] for i in sorted_texts])
            print("Total tokens:", total_tokens, flush=True)
            if total_tokens > 15000:

                num_documents_to_compress = max(1, int(len(sorted_texts) * 0.5))
                documents_to_compress = sorted_texts[-num_documents_to_compress:]
                remaining_documents = sorted_texts[:-num_documents_to_compress]

                final_texts = self.document_compressor.compress_documents(documents=documents_to_compress, query=question)

                final_context = remaining_documents + final_texts
                print(len(final_context), "\n", flush=True)
            else:
                final_context = texts
            try:
                final_context.sort(key=lambda doc: self.parse_date(doc.metadata["date"]))
            except Exception:
                pass

            context_list = [i.page_content for i in final_context]
            context = "\n".join(context_list)
            print("CHUNK IDS", chunk_ids, flush=True)
            user_input = (str(self.cfg["TEMPLATES"]["RAG_TEMPLATE"]).format
                          (context=context, question=question))
            if self.cfg["GENERATOR"]["MODEL_ID"].startswith("meta.llama3"):
                user_input = (str(self.cfg["TEMPLATES"]["RAG_TEMPLATE_LLAMA3"]).format(context=context, question=question))
                print(user_input, flush = True)
            system_prompt = self.cfg["TEMPLATES"]["SYSTEM_PROMPT_RAG"]
            final_prompt = [
                            (
                                "system",
                                system_prompt,
                            ),
                            ("human", user_input),
                        ]
            start = time.time()
            self.generator.set_user_name(user_name=kwargs["username"])
            response = self.generator.generate_response(final_prompt)
            end = time.time()
            print(f"Time taken to generate response: {end - start}", flush=True)
            return chunk_ids, response
        except KeyError as e:
            return None, f"An error occurred in search_response: {e}"

    def chat_response(self: "DZRAGHandler", **kwargs: Mapping) -> str:
        """Generate a response to a given question in a chat context.

        Args:
        ----
            **kwargs: Arbitrary keyword arguments.
                question (str): The question to respond to.
                history (str): Chat history.
                RETRIEVE_NO_CHUNKS (int): The number of chunks to retrieve.

        Returns:
        -------
            str: The generated response.

        Raises:
        ------
            Exception: If an error occurs during the response
                       generation process.

        """
        try:
            question = kwargs["question"]
            history = kwargs["history"]
            retrieve_no_chunks = kwargs["RETRIEVE_NO_CHUNKS"]
            docs = (self.vector_db.query_similarity_search_with_score
                    (query=question, k=retrieve_no_chunks))
            ret_response = [dict(i[0]) for i in docs]
            texts = [i["page_content"] for i in ret_response]
            context = "\n".join(texts)
            user_input = (self.cfg["TEMPLATES"]["CHAT_TEMPLATE"].format
                          (context=context, question=question,
                           chat_history=history))
            return self.generator.generate_response(user_input)
        except KeyError as e:
            return f"An error occurred in chat_response: {e}"
