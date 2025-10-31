"""browse handler module."""

from src.backend.core.handler import (
    embedding_handler,
    relationaldb_handler,
    vectordb_handler,
)
from dynaconf import Dynaconf


metadata_query = """SELECT * FROM docmeta order by id LIMIT :limit OFFSET :offset;"""
search_by_type_query = """
SELECT 
    (SELECT COUNT(*) 
     FROM docmeta 
     WHERE meta->>'regulator_document_type' ILIKE '%{doc_type}%'
     AND meta->>'doc_type'='document'
     AND regulator IN ({regulator})) AS total_count,
    id,
    regulator,
    jsonb_build_object(                                             
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',                                                            
       'subject', meta->>'subject',
       'date', 
           CASE 
               WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN meta->>'date'
               ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
           END,
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp'
   ) AS meta
FROM docmeta
WHERE meta->>'regulator_document_type' ILIKE '%{doc_type}%'
AND regulator IN ({regulator})
ORDER BY 
    TO_DATE(
        CASE 
            WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN meta->>'date'
            ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
        END,
        'DD-MM-YYYY'
    ) DESC
LIMIT :limit OFFSET :offset;
"""

search_by_topic_query = """
SELECT 
    (SELECT COUNT(*) 
     FROM docmeta 
     WHERE meta->>'topic' ILIKE '%{topic}%' AND meta->>'doc_type'='document') AS total_count,
    id,
    regulator,
    jsonb_build_object(                                             
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',                                                            
       'subject', meta->>'subject',
       'date', 
           CASE 
               WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN meta->>'date'
               ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
           END,
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp'
   ) AS meta
FROM docmeta
WHERE meta->>'topic' ILIKE '%{topic}%'
AND regulator IN ({regulator})
ORDER BY 
    TO_DATE(
        CASE 
            WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN meta->>'date'
            ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
        END,
        'DD-MM-YYYY'
    ) DESC
LIMIT :limit OFFSET :offset;
"""

search_by_title_query = """
SELECT 
    (SELECT COUNT(*) 
     FROM docmeta 
     WHERE meta->>'subject' ILIKE '%%{title}%%'
     AND meta->>'doc_type'='document'
     AND regulator IN ({regulator})) AS total_count,
    id,
    regulator,
    jsonb_build_object(                                             
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',                                                            
       'subject', meta->>'subject',
       'date', 
           CASE 
               WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN meta->>'date'
               ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
           END,
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp'
   ) AS meta
FROM docmeta
WHERE meta->>'subject' ILIKE '%%{title}%%'
AND regulator IN ({regulator})
ORDER BY 
    TO_DATE(
        CASE 
            WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN meta->>'date'
            ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
        END, 
        'DD-MM-YYYY'
    ) DESC
LIMIT :limit OFFSET :offset;
"""

all_documents = """
    SELECT 
    (SELECT COUNT(*) 
     FROM docmeta 
     WHERE meta->>'subject' IS NOT NULL 
       AND meta->>'doc_type'='document' 
       AND regulator IN ({regulator})) AS total_count,
    id, 
    regulator, 
    jsonb_build_object(                                             
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',                                                            
       'subject', meta->>'subject',
       'date', 
           CASE 
               WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN meta->>'date'
               ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
           END,
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp'
   ) AS meta    
FROM docmeta                                                                   
WHERE meta->>'subject' IS NOT NULL
AND regulator IN ({regulator})
ORDER BY 
    TO_DATE(
        CASE 
            WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN meta->>'date'
            ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
        END, 
        'DD-MM-YYYY'
    ) DESC 
LIMIT :limit OFFSET :offset;
"""





search_date_circular_number = """WITH circular_query AS (
    SELECT *
    FROM docmeta
    WHERE meta->>'table_circular_number' ILIKE '%{circular_number}%'
    AND regulator IN ({regulator})
),
time_range_query AS (
    SELECT *
    FROM docmeta
    WHERE 
      to_date(
          CASE 
              WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN meta->>'date'
              ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
          END, 'DD-MM-YYYY'
      ) BETWEEN to_date('{from_date}', 'DD-MM-YYYY') AND to_date('{to_date}', 'DD-MM-YYYY')
      AND regulator IN ({regulator})
)
SELECT 
    (SELECT COUNT(*) 
     FROM circular_query cq
     INNER JOIN time_range_query tq
     ON cq.id = tq.id) AS total_count,
    cq.id,
    cq.regulator,
    jsonb_build_object(
        'table_circular_number', cq.meta->>'table_circular_number',
        'circular_number', cq.meta->>'circular_number',
        'subject', cq.meta->>'subject',
        'date',
            CASE 
                WHEN (cq.meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN cq.meta->>'date'
                ELSE TO_CHAR(cq.created_at, 'DD-MM-YYYY')
            END
    ) AS meta
FROM circular_query cq
INNER JOIN time_range_query tq
ON cq.id = tq.id
ORDER BY 
    TO_DATE(
        CASE 
            WHEN (cq.meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN cq.meta->>'date'
            ELSE TO_CHAR(cq.created_at, 'DD-MM-YYYY')
        END, 'DD-MM-YYYY'
    ) DESC
LIMIT :limit OFFSET :offset;
"""

search_by_circular_query = """
SELECT         
    (SELECT COUNT(*) 
     FROM docmeta                                        
     WHERE meta->>'table_circular_number' ILIKE '%{circular_number}%'
     AND meta->>'doc_type'='document'
     AND regulator IN ({regulator})) AS total_count,
    id,
    regulator,
    jsonb_build_object(                                             
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',                                                            
       'subject', meta->>'subject',
       'date', 
           CASE 
               WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN meta->>'date'
               ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
           END,
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp'
   ) AS meta
FROM docmeta
WHERE meta->>'table_circular_number' ILIKE '%{circular_number}%' 
AND regulator IN ({regulator})
ORDER BY 
    TO_DATE(
        CASE 
            WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN meta->>'date'
            ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
        END, 
        'DD-MM-YYYY'
    ) DESC 
LIMIT :limit OFFSET :offset;
"""


search_in_time_range_query = """
SELECT 
    (SELECT COUNT(*) 
     FROM docmeta
     WHERE 
       to_date(
           CASE 
               WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$'
                   THEN meta->>'date'
               ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
           END, 'DD-MM-YYYY'
       ) BETWEEN to_date('{from_date}', 'DD-MM-YYYY')
             AND to_date('{to_date}', 'DD-MM-YYYY')
       AND meta->>'doc_type'='document'
       AND regulator IN ({regulator})
    ) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',                                                            
       'subject', meta->>'subject',
       'date', 
           CASE 
               WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$'
                   THEN meta->>'date'
               ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
           END,
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp'
    ) AS meta
FROM docmeta
WHERE 
  to_date(
      CASE 
          WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$'
              THEN meta->>'date'
          ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
      END, 'DD-MM-YYYY'
  ) BETWEEN to_date('{from_date}', 'DD-MM-YYYY')
        AND to_date('{to_date}', 'DD-MM-YYYY')
  AND regulator IN ({regulator})
  AND meta->>'doc_type'='document'
ORDER BY 
    TO_DATE(
        CASE 
            WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$'
                THEN meta->>'date'
            ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
        END, 'DD-MM-YYYY'
    ) DESC
LIMIT :limit OFFSET :offset;
"""


search_by_context_query = """
SELECT 
    (SELECT COUNT(*) 
     FROM docmeta 
     WHERE meta->>'id' IN ({ids}) 
     AND meta->>'doc_type'='document'
     AND regulator IN ({regulator})) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'date', 
           CASE 
               WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$'
                   THEN meta->>'date'
               ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
           END,
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp'
   ) AS meta
FROM docmeta
WHERE meta->>'id' IN ({ids}) 
AND regulator IN ({regulator})
ORDER BY 
    TO_DATE(
        CASE 
            WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$'
                THEN meta->>'date'
            ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
        END, 'DD-MM-YYYY'
    ) DESC 
LIMIT :limit OFFSET :offset;
"""

search_context_date = """WITH time_range_query AS (
    SELECT id
    FROM docmeta
    WHERE 
      to_date(
          CASE 
              WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN meta->>'date'
              ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
          END, 'DD-MM-YYYY'
      ) BETWEEN to_date('{from_date}', 'DD-MM-YYYY') AND to_date('{to_date}', 'DD-MM-YYYY')
      AND regulator IN ({regulator})
),
context_query AS (
    SELECT id
    FROM docmeta
    WHERE meta->>'id' IN ({ids})
    AND regulator IN ({regulator})
)
SELECT 
    (SELECT COUNT(*)
     FROM time_range_query trq
     INNER JOIN context_query cq
     ON trq.id = cq.id) AS total_count,
    dm.id,
    dm.regulator,
    jsonb_build_object(
        'id', dm.meta->>'id',
        'subject', dm.meta->>'subject',
        'date',
            CASE 
                WHEN (dm.meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN dm.meta->>'date'
                ELSE TO_CHAR(dm.created_at, 'DD-MM-YYYY')
            END,
        'regulator_document_type', dm.meta->>'regulator_document_type',
        'circular_number', dm.meta->>'circular_number'
    ) AS meta
FROM docmeta dm
INNER JOIN time_range_query trq
ON dm.id = trq.id
INNER JOIN context_query cq
ON dm.id = cq.id
WHERE regulator IN ({regulator})
ORDER BY 
    TO_DATE(
        CASE 
            WHEN (dm.meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN dm.meta->>'date'
            ELSE TO_CHAR(dm.created_at, 'DD-MM-YYYY')
        END, 'DD-MM-YYYY'
    ) DESC
LIMIT :limit OFFSET :offset;
"""


search_title_date = """WITH time_range_query AS (
    SELECT id
    FROM docmeta
    WHERE 
      to_date(
          CASE 
              WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN meta->>'date'
              ELSE TO_CHAR(created_at, 'DD-MM-YYYY')
          END, 'DD-MM-YYYY'
      ) BETWEEN to_date('{from_date}', 'DD-MM-YYYY') AND to_date('{to_date}', 'DD-MM-YYYY')
      AND regulator IN ({regulator})
),
title_query AS (
    SELECT id
    FROM docmeta
    WHERE meta->>'subject' ILIKE '%%{title}%%'
    AND regulator IN ({regulator})
)
SELECT 
    (SELECT COUNT(*)
     FROM time_range_query trq
     INNER JOIN title_query tq
     ON trq.id = tq.id) AS total_count,
    dm.id,
    dm.regulator,
    jsonb_build_object(
        'subject', dm.meta->>'subject',
        'date',
            CASE 
                WHEN (dm.meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN dm.meta->>'date'
                ELSE TO_CHAR(dm.created_at, 'DD-MM-YYYY')
            END
    ) AS meta
FROM docmeta dm
INNER JOIN time_range_query trq
ON dm.id = trq.id
INNER JOIN title_query tq
ON dm.id = tq.id
WHERE regulator IN ({regulator})
ORDER BY 
    TO_DATE(
        CASE 
            WHEN (dm.meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN dm.meta->>'date'
            ELSE TO_CHAR(dm.created_at, 'DD-MM-YYYY')
        END, 'DD-MM-YYYY'
    ) DESC
LIMIT :limit OFFSET :offset;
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
            if not cfg["DISABLE_VECTOR_DB"]:
                self.embedding_model = embedding_handler(config=cfg)
                self.vector_db = vectordb_handler(
                    config=cfg, embedding=self.embedding_model,
                )
            else:
                self.embedding_model = None
                self.vector_db = None
        except Exception as e:
            error_message = f"An error occurred during initialization: {e}"
            raise Exception(error_message) from e

    def search_by_type(self:"LLMDocumentBrowseHandler", data,doc_type: str, regulator: str) -> list:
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
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            documents = [dict(row) for row in result]
            return documents
        except Exception as e:
            error_message = f"An error occurred during search by type: {e}"
            raise Exception(error_message) from e

    def search_by_topic(self:"LLMDocumentBrowseHandler", data,topic:str, regulator: str) -> list:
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
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)#self.text_db.execute_query(query=query)
            documents = [dict(row) for row in result]
            return documents
        except Exception as e:
            error_message = f"An error occurred during search by topic: {e}"
            raise Exception(error_message) from e
        
    def get_paginated_results(self, query, page_number=1, page_size=50):
        """
        Fetch paginated results from the database.

        This method executes a query to retrieve a subset of results based on the specified
        page number and page size, enabling efficient pagination.

        Args:
            query (str): The SQL query to be executed.
            page_number (int, optional): The current page number to fetch. Defaults to 1.
            page_size (int, optional): The number of records per page. Defaults to 50.

        Returns:
            list: A list of results from the query for the specified page.

        """
        offset = (page_number - 1) * page_size
        result = self.text_db.execute_query(query=query, params={"limit": page_size, "offset": offset})
        return result

    def search_by_date_circular_number(self, data,circular_number, from_date, to_date,regulator):
        """
        Searches for records based on the circular number, date range, and regulator.

        Args:
            data (dict): Pagination data containing the keys "currentPage" and "pageSize".
            circular_number (str): The circular number to filter the results.
            from_date (str): The start date of the search range in YYYY-MM-DD format.
            to_date (str): The end date of the search range in YYYY-MM-DD format.
            regulator (str): The regulator to filter the results.

        Returns:
            list: A list of mapped results, where each result is a dictionary.

        Raises:
            Exception: If an error occurs during query execution or processing.
        """
        try:
            query = search_date_circular_number.format(circular_number=circular_number,from_date=from_date, to_date=to_date, regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            results = self.get_paginated_results(query, page_number=page_number, page_size=page_size)#self.text_db.execute_query(query=query)
            mapped_results = [dict(row) for row in results]
            return mapped_results
        except Exception as e:
            error_message = f"An error occurred during search by date and title: {e}"
            raise Exception(error_message) from e

    def search_by_date_title(self, data,title, from_date, to_date,regulator):
        """
        Searches for records based on the title, date range, and regulator.

        Args:
            data (dict): Pagination data containing the keys "currentPage" and "pageSize".
            title (str): The title to filter the results.
            from_date (str): The start date of the search range in YYYY-MM-DD format.
            to_date (str): The end date of the search range in YYYY-MM-DD format.
            regulator (str): The regulator to filter the results.

        Returns:
            list: A list of mapped results, where each result is a dictionary.

        Raises:
            Exception: If an error occurs during query execution or processing.
        """
        try:
            query = search_title_date.format(title=title,from_date=from_date, to_date=to_date, regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            results = self.get_paginated_results(query, page_number=page_number, page_size=page_size)#self.text_db.execute_query(query=query)
            mapped_results = [dict(row) for row in results]
            return mapped_results
        except Exception as e:
            error_message = f"An error occurred during search by date and title: {e}"
            raise Exception(error_message) from e



    def search_by_title(self:"LLMDocumentBrowseHandler", data,title: str, regulator: str) -> list:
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
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            results = self.get_paginated_results(query, page_number=page_number, page_size=page_size)#self.text_db.execute_query(query=query)
            mapped_results = [dict(row) for row in results]
            return mapped_results
        except Exception as e:
            error_message = f"An error occurred during search by title: {e}"
            raise Exception(error_message) from e

    def search_by_circular(self:"LLMDocumentBrowseHandler", data,circular_number: str, regulator: str) -> list:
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
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            results = self.get_paginated_results(query, page_number=page_number, page_size=page_size)#self.text_db.execute_query(query=query)
            mapped_results = [dict(row) for row in results]
            return mapped_results
        except Exception as e:
            raise Exception(f"An error occurred during search by circular: {e}")

    def search_in_time_range(self:"LLMDocumentBrowseHandler", data,from_date:str, to_date:str, regulator: str) -> list:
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
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)#self.text_db.execute_query(query)
            return [dict(row) for row in result]
        except Exception as e:
            error_message = f"An error occurred during the time range search:{e}"
            raise Exception(error_message) from e

    def search_by_context(self: "LLMDocumentBrowseHandler",data,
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
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)#self.text_db.execute_query(query)
            return [dict(row) for row in result]

        except Exception as e:
            error_message = f"An error occurred during the search by context: {e}"
            raise RuntimeError(error_message) from e

    def search_by_context_date(self: "LLMDocumentBrowseHandler",data,
                      search_string: str,from_date, to_date,
                      regulator: str) -> list:
        """
        Searches for records based on context, date range, and regulator, prioritizing unique results with high relevance.

        Args:
            data (dict): Pagination data containing the keys "currentPage" and "pageSize".
            search_string (str): The search query to find relevant records.
            from_date (str): The start date of the search range in YYYY-MM-DD format.
            to_date (str): The end date of the search range in YYYY-MM-DD format.
            regulator (str): A comma-separated string of regulators to filter the results.

        Returns:
            list: A list of records, where each record is represented as a dictionary.

        Raises:
            RuntimeError: If an error occurs during query execution or processing.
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

            query = search_context_date.format(
                ids=unique_ids_string,from_date=from_date, to_date=to_date,
                regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)#self.text_db.execute_query(query)
            return [dict(row) for row in result]

        except Exception as e:
            error_message = f"An error occurred during the search by context and date: {e}"
            raise RuntimeError(error_message) from e

    def all_documents(self: "LLMDocumentBrowseHandler",data, regulator:str) -> list:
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
        query = all_documents.format(regulator=str(regulator))
        page_number = data["currentPage"]
        page_size = data["pageSize"]
        result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)#self.text_db.execute_query(query)
        status_dict = self.get_upload_status()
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
