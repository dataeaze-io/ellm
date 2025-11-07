"""Module for RAG Handle."""
import time
from datetime import datetime
from typing import Mapping
from src.backend.utils.get_regulators import get_regulators
from src.backend.utils.db_ingestion_status import handle_textdb_failure

from dynaconf import Dynaconf

from src.backend.functional_blocks.advanced_retrieval import DZAdvancedRetrieval
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

class DZRAGHandler:
    """Handles RAG (Retrieve and Generate) operations.

    Attributes
    ----------
        cfg (dict): Configuration settings.
        vector_db: Database for vector operations.
        generator: Generator for response generation.

    """

    def __init__(self: "DZRAGHandler", cfg: Dynaconf, vector_db: object, \
                 generator: object, text_db: object, graph_db: object,session) -> None:
        """Initialize the RAG handler.

        Args:
        ----
            cfg (dict): Configuration settings.
            vector_db: Database for vector operations.
            generator: Generator for response generation.

        """
        self.cfg = cfg
        self.vector_db = vector_db
        self.generator = generator
        self.text_db = text_db
        self.graph_db = graph_db
        self.session = session
        self.adv_texts = DZAdvancedRetrieval(self.text_db, self.graph_db)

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
            threshold = self.cfg["VECTOR"]["THRESHOLD"]
            docs = (self.vector_db.query_similarity_search_with_score
                    (query=question, k=retrieve_no_chunks,threshold=threshold))
            ret_response = [dict(i[0]) for i in docs]
            chunk_ids = [i["metadata"]["id"] for i in ret_response]
            # texts = [i["page_content"] for i in ret_response]
            if tool_selected == "broad":
                ret_response = self.adv_texts.get_parent_documents(ret_response,self.cfg)
                chunk_ids = [i["metadata"]["id"] for i in ret_response]
            texts = self.adv_texts.get_page_context(ret_response)
            filtered_texts = [doc for doc in texts if "num_tokens" in doc.metadata and doc.metadata["num_tokens"] is not None]
            sorted_texts = sorted(filtered_texts, key=lambda doc: doc.metadata["num_tokens"])

            total_tokens = sum([i.metadata["num_tokens"] for i in sorted_texts])
            enable_compression = self.cfg.get("COMPRESSION", {}).get("ENABLE", False)
            token_threshold = self.cfg.get("COMPRESSION", {}).get("TOKEN_THRESHOLD", 15000)
            
            if enable_compression and total_tokens > token_threshold:
                from langchain_classic.retrievers.document_compressors.chain_filter import LLMChainFilter
                self.document_compressor = LLMChainFilter.from_llm(self.generator)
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

            #context_list = [i.page_content for i in final_context]
            context_list = [
                f"Title: {i.metadata.get('title', 'Unknown Title')}, "
                f"Page: {i.metadata.get('page_number', 'N/A')}, "
                f"Date: {i.metadata.get('date', 'N/A')}\n"
                f"{i.page_content}"
                for i in final_context
            ]
            context = "\n".join(context_list)
            if not context.strip():
                logger.warning("[RAG] Empty context detected — possible text_db ingestion issue.")
                regulators = get_regulators(self.session, self.cfg)

                # Ensure regulators is a list
                if isinstance(regulators, str):
                    regulators = [regulators]

                public_regulators = self.cfg.get("PUBLIC_REGULATORS", [])
                print("Public regulators from config:", public_regulators, flush=True)

                failure_kwargs = {
                    "cfg": self.cfg,
                    "session": self.session,
                    "text_db": self.text_db
                }

                # Correct membership check
                if any(r.lower() in [p.lower() for p in public_regulators] for r in regulators):
                    response = handle_textdb_failure(failure_kwargs)
                    # Always return as tuple so unpacking doesn't fail
                    return [], response
                                            
            latest_date = max(
                (i.metadata.get("date") for i in final_context if i.metadata.get("date")),
                default="N/A"
            )
            current_datetime_iso = datetime.now().isoformat()
            print("CHUNK IDS", chunk_ids, flush=True)
            user_input = (str(self.cfg["TEMPLATES"]["RAG_TEMPLATE"]).format
                          (context=context, question=question, date=latest_date, current_date=current_datetime_iso))
            system_prompt = self.cfg["TEMPLATES"]["SYSTEM_PROMPT_RAG"]
            final_prompt = [
                            (
                                "system",
                                system_prompt,
                            ),
                            ("user", user_input),
                        ]
            start = time.time()
            response = self.generator.generate_response(final_prompt,feature = "QUESTION_ANSWERING")
            end = time.time()
            logger.bind(phase="application").info(f"Time taken to generate the response: {end - start} seconds", flush=True)
            response_lower = response.lower()
            response_stripped = response.strip()

            # Case 1: No relevant information found - more precise detection
            no_info_indicators = self.cfg.get("RESPONSE_HANDLING", {}).get("NO_INFO_INDICATORS",[])

            # Check if it's genuinely a "no information" response
            is_no_info_response = any(indicator in response_lower for indicator in no_info_indicators)

            # But exclude if it has substantive content
            has_substantive_content = (
                len(response_stripped) > 200 or  # Long responses are likely substantive
                "most relevant context" in response_lower or  # Citations present
                any(word in response_lower for word in ["regulation", "circular", "guideline", "requires", "states that", "according to"])
            )

            if is_no_info_response and not has_substantive_content:
                professional_response = self.cfg.get("RESPONSE_HANDLING", {}).get("NO_INFO_MESSAGE", 
                    "I apologize, but I couldn't find relevant information in the available documents specific to the selected regulator to answer your question. "
                    "Please consider rephrasing your question or providing more specific details."
                )
                return chunk_ids, professional_response

            # Case 2: Context found but answer seems incomplete/insufficient - more precise detection
            insufficient_indicators = self.cfg.get("RESPONSE_HANDLING", {}).get("INSUFFICIENT_INDICATORS", [])

            is_insufficient_response = any(indicator in response_lower for indicator in insufficient_indicators)

            # Very short responses without substance
            is_too_short = len(response_stripped) < 50 and not any(char.isdigit() for char in response_stripped)

            if (is_insufficient_response or is_too_short) and not has_substantive_content:
                retry_response = self.cfg.get("RESPONSE_HANDLING", {}).get("INSUFFICIENT_MESSAGE",
                "I apologize, but I was unable to generate a satisfactory response based on the available documents. "
                "Please try rephrasing your question or providing more specific details to help refine the search."
                )
                return chunk_ids, retry_response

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
            return self.generator.generate_response(user_input,feature = "QUESTION_ANSWERING")
        except KeyError as e:
            return f"An error occurred in chat_response: {e}"
