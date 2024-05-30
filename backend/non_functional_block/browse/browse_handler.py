"""browse handler module."""

from dynaconf import Dynaconf
from backend.core.handler import relationaldb_handler
from backend.core.handler import (
    embedding_handler,
    vectordb_handler,
)
import time
    
metadata_query = """SELECT * FROM docmeta limit 10;"""
search_by_type_query = """SELECT * FROM docmeta WHERE meta->>'rbi_document_type' ILIKE '%{doc_type}%';"""
search_by_topic_query = """SELECT * FROM docmeta WHERE meta->>'topic' ILIKE '%{topic}%';"""
search_by_title_query = """
                SELECT *
                FROM docmeta
                WHERE meta->>'subject' ILIKE '%%{title}%%'
            """
all_documents = """SELECT d.meta FROM docmeta d WHERE d.meta->>'subject' IS NOT NULL""";
search_by_circular_query = """
                SELECT *
                FROM docmeta
                WHERE meta->>'table_circular_number' ILIKE '%{circular_number}%'"""


search_in_time_range_query = """SELECT *
FROM docmeta
WHERE to_date(meta->>'date', 'DD.MM.YYYY') >= to_date('{from_date}', 'DD-MM-YYYY')
  AND to_date(meta->>'date', 'DD.MM.YYYY') <= to_date('{to_date}', 'DD-MM-YYYY');
"""

search_by_context_query = """SELECT * FROM docmeta WHERE meta->>'id' IN ({ids});"""


class LLMDocumentBrowseHandler:
    """Class for handling Browse Documents."""
    
    def __init__(self: "LLMDocumentBrowseHandler", cfg: Dynaconf) -> None:
        """
        Initialize the LLMDocumentBrowseHandler.

        Parameters:
        - cfg (Dynaconf): The configuration object.

        Returns:
        None
        """
        try:
            self.text_db = relationaldb_handler(
                text_database_name=str(cfg["RDBMS"]["TEXTDB"]["CLASS_NAME"]),
                rdbms_name=str(cfg["RDBMS"]["TEXTDB"]["RDBMS_NAME"]),
                username=str(cfg["RDBMS"]["TEXTDB"]["USERNAME"]),
                password=str(cfg["RDBMS_PASSWORD"]["TEXTDB_PASSWORD"]),
                host=str(cfg["RDBMS"]["TEXTDB"]["HOST"]),
                port=int(cfg["RDBMS"]["TEXTDB"]["PORT"]),
                database_name=str(cfg["RDBMS"]["TEXTDB"]["DATABASE_NAME"]),
            )
            self.embedding_model = embedding_handler(config=cfg)
            self.vector_db = vectordb_handler(
                config=cfg, embedding=self.embedding_model
            )
        except Exception as e:
            raise Exception(f"An error occurred during initialization: {e}")   
    
    def search_by_type(self:"LLMDocumentBrowseHandler", doc_type:str) -> list:
        """
        Search documents by document type.

        Parameters:
        - doc_type (str): The document type to search for.

        Returns:
        list: A list of dictionaries representing documents matching the given type.
        """
        try:
            query = search_by_type_query.format(doc_type=doc_type)
            result = self.text_db.execute_query(query=query)
            documents = [dict(row) for row in result]  
            return documents
        except Exception as e:
            raise Exception(f"An error occurred during search by type: {e}")
    
    def search_by_topic(self:"LLMDocumentBrowseHandler", topic:str) -> list:
        """
        Search documents by document type.

        Parameters:
        - doc_type (str): The document type to search for.

        Returns:
        list: A list of dictionaries representing documents matching the given type.
        """
        try:
            query = search_by_topic_query.format(topic=topic)
            result = self.text_db.execute_query(query=query)
            documents = [dict(row) for row in result]  
            return documents
        except Exception as e:
            raise Exception(f"An error occurred during search by topic: {e}")
    
    
    def search_by_title(self:"LLMDocumentBrowseHandler", title: str) -> list:
        """
        Search documents by title.

        Parameters:
        - title (str): The title to search for.

        Returns:
        list: A list of dictionaries representing documents matching the given title.
        """
        try:
            query = search_by_title_query.format(title=title)
            results = self.text_db.execute_query(query=query)
            mapped_results = [dict(row) for row in results]
            return mapped_results
        except Exception as e:
            raise Exception(f"An error occurred during search by title: {e}")
    
    def search_by_circular(self:"LLMDocumentBrowseHandler", circular_number: str) -> list:
        try:
            query = search_by_circular_query.format(circular_number=circular_number)
            results = self.text_db.execute_query(query=query)
            mapped_results = [dict(row) for row in results]
            return mapped_results
        except Exception as e:
            raise Exception(f"An error occurred during search by circular: {e}")
    
    def search_in_time_range(self:"LLMDocumentBrowseHandler", from_date:str, to_date:str) -> list:
        """
        Search documents within a specified time range.

        Parameters:
        - from_date (str): The start time of the time range.
        - to_date (str): The end time of the time range.

        Returns:
        list: A list of dictionaries representing documents within the specified time range.
        """
        try:
            query = search_in_time_range_query.format(from_date=from_date, to_date=to_date)
            query_result = self.text_db.execute_query(query)
            return [dict(row) for row in query_result]
        except Exception as e:
            raise Exception(f"An error occurred during the time range search: {e}")   
        
    def search_by_context(self: "LLMDocumentBrowseHandler", search_string: str) -> list:
        """
        Search documents by context.

        Parameters:
        - search_string (str): The string to search for in document context.

        Returns:
        list: A list of dictionaries representing documents matching the given context.
        """
        try:
            start = time.perf_counter()
            result = self.vector_db.query_similarity_search_with_score(search_string, k=50)
            end = time.perf_counter()
            print("vector search time:",end-start,flush=True)
            
            serialized_result = []
            id_counts = dict()

            
            t2 = time.perf_counter()
            for document, score in result:
                serialized_document = {
                    "metadata": document.metadata,
                    "score": score
                }
                serialized_result.append(serialized_document)
                doc_id = document.metadata["id"].split("-")[0]
                id_counts[doc_id] = id_counts.get(doc_id, 0) + 1
            t3= time.perf_counter()
            print("first for loop time:",t3-t2,flush=True)

            processed_ids = set()
            unique_ids = []
            t4 = time.perf_counter()
            for doc in sorted(serialized_result, 
                            key=lambda x: (id_counts[x['metadata']['id'].split('-')[0]], x['score']), 
                            reverse=True):
                doc_id = doc['metadata']['id'].split("-")[0]
                if doc_id not in processed_ids:
                    processed_ids.add(doc_id)
                    unique_ids.append("'" + doc_id + "'")

            t5 = time.perf_counter()
            print("second for loop time:",t5-t4,flush=True)
            
            unique_ids_string = ', '.join(unique_ids)  
            query_start = time.perf_counter()
            query = search_by_context_query.format(ids=unique_ids_string)
            result = self.text_db.execute_query(query)
            query_end = time.perf_counter()
            print("query time:",query_end-query_start,flush=True)
            
            unique_docs = [dict(row) for row in result]
            return unique_docs

        except Exception as e:
            raise Exception(f"An error occurred during the search by context: {e}")   
        
    def all_documents(self: "LLMDocumentBrowseHandler") -> list:
        result = self.text_db.execute_query(all_documents)
        return [dict(row) for row in result]
