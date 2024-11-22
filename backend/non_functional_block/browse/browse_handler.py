"""browse handler module."""

from backend.core.handler import (
    embedding_handler,
    relationaldb_handler,
    vectordb_handler,
)
from dynaconf import Dynaconf

metadata_query = """SELECT * FROM docmeta limit 10;"""
search_by_type_query = """
    SELECT * FROM docmeta
    WHERE meta->>'regulator_document_type' ILIKE '%{doc_type}%'
    AND regulator IN ({regulator});
    """
search_by_topic_query = """
    SELECT * FROM docmeta
    WHERE meta->>'topic' ILIKE '%{topic}%';
    """
search_by_title_query = """
                SELECT *
                FROM docmeta
                WHERE meta->>'subject' ILIKE '%%{title}%%'
                AND regulator IN ({regulator})
            """
all_documents = """
    SELECT id, regulator, jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'date', meta->>'date',
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp'
   ) AS meta 
    FROM docmeta
    WHERE meta->>'subject' IS NOT NULL
    AND regulator IN ({regulator});

    """
search_by_circular_query = """
                SELECT *
                FROM docmeta
        WHERE meta->>'table_circular_number' ILIKE '%{circular_number}%'
                AND regulator IN ({regulator})"""

search_in_time_range_query = """SELECT *
FROM docmeta
WHERE
  CASE
    WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN
      to_date(meta->>'date', 'DD-MM-YYYY')
    ELSE
      NULL
  END IS NOT NULL
  AND to_date(meta->>'date', 'DD-MM-YYYY') >= to_date('{from_date}', 'DD-MM-YYYY')
  AND to_date(meta->>'date', 'DD-MM-YYYY') <= to_date('{to_date}', 'DD-MM-YYYY') 
  AND regulator IN ({regulator});
"""
search_by_context_query = """
    SELECT * FROM docmeta 
    WHERE meta->>'id' IN ({ids}) 
    AND regulator IN ({regulator});
    """
upload_status_query = """
    SELECT * FROM docupload ORDER BY sr_no DESC limit 10;
    """

class LLMDocumentBrowseHandler:
    """Class for handling Browse Documents."""

    def __init__(self: "LLMDocumentBrowseHandler", cfg: Dynaconf) -> None:
        """Initialize the LLMDocumentBrowseHandler.

        Parameters
        ----------
        - cfg (Dynaconf): The configuration object.

        Returns
        -------
        None

        """
        try:
            self.cfg = cfg
            self.text_db = relationaldb_handler(config=cfg)
            self.embedding_model = embedding_handler(config=cfg)
            self.vector_db = vectordb_handler(
                config=cfg, embedding=self.embedding_model,
            )
        except Exception as e:
            error_message = f"An error occurred during initialization: {e}"
            raise Exception(error_message) from e

    def search_by_type(self:"LLMDocumentBrowseHandler", doc_type: str, regulator: str) -> list:
        """Search documents by document type.

        Parameters
        ----------
        - doc_type (str): The document type to search for.
        - regulator: The regulator to filter by.

        Returns
        -------
        list: A list of dictionaries representing documents matching the given type.

        """
        try:
            query = search_by_type_query.format(doc_type=doc_type,regulator=regulator)
            result = self.text_db.execute_query(query=query)
            documents = [dict(row) for row in result]
            return documents
        except Exception as e:
            error_message = f"An error occurred during search by type: {e}"
            raise Exception(error_message) from e

    def search_by_topic(self:"LLMDocumentBrowseHandler", topic:str, regulator: str) -> list:
        """Search documents by document type.

        Parameters
        ----------
        - doc_type (str): The document type to search for.
        - regulator: The regulator to filter by.

        Returns
        -------
        list: A list of dictionaries representing documents matching the given type.

        """
        try:
            query = search_by_topic_query.format(topic=topic, regulator=regulator)
            result = self.text_db.execute_query(query=query)
            documents = [dict(row) for row in result]
            return documents
        except Exception as e:
            error_message = f"An error occurred during search by topic: {e}"
            raise Exception(error_message) from e


    def search_by_title(self:"LLMDocumentBrowseHandler", title: str, regulator: str) -> list:
        """Search documents by title.

        Parameters
        ----------
        - title (str): The title to search for.
        - regulator: The regulator to filter by.

        Returns
        -------
        list: A list of dictionaries representing documents matching the given title.

        """
        try:
            query = search_by_title_query.format(title=title, regulator=regulator)
            results = self.text_db.execute_query(query=query)
            mapped_results = [dict(row) for row in results]
            return mapped_results
        except Exception as e:
            error_message = f"An error occurred during search by title: {e}"
            raise Exception(error_message) from e

    def search_by_circular(self:"LLMDocumentBrowseHandler", circular_number: str, regulator: str) -> list:
        """Searches for documents in the database based on the given circular number and regulator.

        This method formats and executes a query to find documents related to a specific circular number
        and regulator, then maps the results into a list of dictionaries.

        Args:
        ----
            circular_number (str): The circular number to search for in the database.
            regulator (str): The regulator associated with the circular number.

        Returns:
        -------
            list: A list of dictionaries, where each dictionary represents a row from the query results.

        """
        try:
            query = search_by_circular_query.format(circular_number=circular_number, regulator=regulator)
            results = self.text_db.execute_query(query=query)
            mapped_results = [dict(row) for row in results]
            return mapped_results
        except Exception as e:
            raise Exception(f"An error occurred during search by circular: {e}")

    def search_in_time_range(self:"LLMDocumentBrowseHandler", from_date:str, to_date:str, regulator: str) -> list:
        """Search documents within a specified time range.

        Parameters
        ----------
        - from_date (str): The start time of the time range.
        - to_date (str): The end time of the time range.

        Returns
        -------
        list: A list of dictionaries representing documents within the specified time range.

        """
        try:
            query = search_in_time_range_query.format(from_date=from_date, to_date=to_date, regulator=regulator)
            query_result = self.text_db.execute_query(query)
            return [dict(row) for row in query_result]
        except Exception as e:
            error_message = f"An error occurred during the time range search:{e}"
            raise Exception(error_message) from e

    def search_by_context(self: "LLMDocumentBrowseHandler",
                      search_string: str,
                      regulator: str) -> list:
        """Search documents by context.

        Parameters
        ----------
        - search_string (str): The string to search for in document context.
        - regulator: The regulator to filter by.

        Returns
        -------
        list: A list of dictionaries representing documents matching the given context.

        """
        try:
            regulator_list = [reg.strip().strip("'") for reg in regulator.split(',')]
            self.vector_db = vectordb_handler(self.cfg, self.embedding_model,regulator_list)
            result = self.vector_db.query_similarity_search_with_score(
                search_string, k=50, browse = True)
            serialized_result = []
            id_counts = {}  # Changed from tuple to dictionary

            for document, score in result:
                serialized_document = {
                    "metadata": document.metadata,
                    "score": score,
                }
                serialized_result.append(serialized_document)
                doc_id = document.metadata["id"].split("-")[0]
                id_counts[doc_id] = id_counts.get(doc_id, 0) + 1  # Now this line will work

            processed_ids = set()
            unique_ids = []
            for doc in sorted(serialized_result,
                            key=lambda x: (id_counts[x["metadata"]["id"].split("-")[0]],
                                            x["score"]),
                            reverse=True):
                doc_id = doc["metadata"]["id"].split("-")[0]
                if doc_id not in processed_ids:
                    processed_ids.add(doc_id)
                    unique_ids.append("'" + doc_id + "'")
            unique_ids_string = ", ".join(unique_ids)
            query = search_by_context_query.format(
                ids=unique_ids_string,
                regulator=regulator)
            result = self.text_db.execute_query(query)
            return [dict(row) for row in result]

        except Exception as e:
            error_message = f"An error occurred during the search by context: {e}"
            raise RuntimeError(error_message) from e

    def all_documents(self: "LLMDocumentBrowseHandler",regulator:str) -> list:
        """Retrieve all documents for the specified regulator.

        Parameters
        ----------
        regulator : str
            The regulator to filter documents by.

        Returns
        -------
        list
            A list of dictionaries representing documents.

        """
        query = all_documents.format(regulator=regulator)
        result = self.text_db.execute_query(query)
        status_dict = self.get_upload_status()
        print(status_dict, flush=True)
        # return [dict(row) for row in result]

        return_dict = [dict(row) for row in result]
        for entry in return_dict:
            if entry['id'] in status_dict:
                entry['meta']['status'] = status_dict[entry['id']]
        return return_dict
    
    def get_upload_status(self: "LLMDocumentBrowseHandler") -> dict:
        result = self.text_db.execute_query(upload_status_query)
        status_dict = {}
        for entry in result:
            pdf_id = entry['meta'].get('id')
            status = entry['status']
            status_dict[pdf_id] = status
        return status_dict
