from abc import ABC, abstractmethod
from typing import Dict, NoReturn, Optional, List, Any, Tuple
from sqlalchemy.exc import InternalError, ProgrammingError
from sqlmodel import JSON, Column, Field, Session, SQLModel, create_engine, text, Integer
import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from urllib.parse import urlparse
from datetime import datetime
from sqlalchemy import TIMESTAMP, func
import json
from pathlib import Path
import logging
from tqdm import tqdm
import time 

class DzTextDB(ABC):
    class DocText(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        text: str
        created_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), nullable=False)
        )
        updated_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), onupdate=func.now(), nullable=False)
        )
        __table_args__ = {"extend_existing": True}

    class DocRelation(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        parent_id: str
        created_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), nullable=False)
        )
        updated_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), onupdate=func.now(), nullable=False)
        )
        __table_args__ = {"extend_existing": True}

    class DocMeta(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        meta: Dict = Field(default={}, sa_column=Column("meta", JSON))
        regulator: str
        created_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), nullable=False)
        )
        updated_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), onupdate=func.now(), nullable=False)
        )
        __table_args__ = {"extend_existing": True}

    class DocData(SQLModel, table=True):
        id: Optional[int] = Field(default=None, primary_key=True)
        content: bytes  # Store PDF as binary data
        created_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), nullable=False)
        )
        updated_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), onupdate=func.now(), nullable=False)
        )
        __table_args__ = {"extend_existing": True}

    @abstractmethod
    def execute_query(
        self,
        query: Optional[str] = None,
    ) -> NoReturn:
        raise NotImplementedError


class CompliDataBase(DzTextDB):
    # SQL Model classes
    class DocText(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        text: str
        created_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), nullable=False)
        )
        updated_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), onupdate=func.now(), nullable=False)
        )
        __table_args__ = {"extend_existing": True}

    class DocRelation(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        parent_id: str
        created_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), nullable=False)
        )
        updated_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), onupdate=func.now(), nullable=False)
        )
        __table_args__ = {"extend_existing": True}

    class DocMeta(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        meta: Dict = Field(default={}, sa_column=Column("meta", JSON))
        regulator: str
        created_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), nullable=False)
        )
        updated_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), onupdate=func.now(), nullable=False)
        )
        __table_args__ = {"extend_existing": True}

    class DocData(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        content: bytes  # Store PDF as binary data
        created_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), nullable=False)
        )
        updated_at: str = Field(
            default=None, 
            sa_column=Column(TIMESTAMP, server_default=func.now(), onupdate=func.now(), nullable=False)
        )
        __table_args__ = {"extend_existing": True}
    
    class DocUpload(SQLModel, table=True):
        sr_no: int = Field(default=None, sa_column=Column(Integer, autoincrement=True, primary_key=True))
        id: str = Field(default=None, unique=True, index=True)
        meta: Dict = Field(default={}, sa_column=Column("meta", JSON))
        status: str
        __table_args__ = {"extend_existing": True}
    
    
    class DocLogs(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        text_db_logs: Dict = Field(default={}, sa_column=Column("text_db_logs", JSON))
        graph_db_logs: Dict = Field(default={}, sa_column=Column("graph_db_logs", JSON))
        vector_db_logs: Dict = Field(default={}, sa_column=Column("vector_db_logs", JSON))
        meta: List[Dict] = Field(default={}, sa_column=Column("meta", JSON))
        regulator: str
        __table_args__ = {"extend_existing": True}
        
    class DocCompare(SQLModel, table=True):
        document_id: str = Field(default=None, primary_key=True, max_length=64)
        document_name: str = Field(nullable=False, max_length=255)
        binarycontent: Optional[bytes]  # Store PDF as binary data
        uploaded_at: datetime = Field(default_factory=datetime.utcnow)
        uploader_name: Optional[str]  # Optional text field for uploader name
        textcontent: str
        
        __table_args__ = {"extend_existing": True}

    class DocToken(SQLModel, table=True):
        id: int = Field(default=None, sa_column=Column(Integer, autoincrement=True, primary_key=True))
        input: int = Field(default=None, sa_column=Column(Integer, nullable=False))
        output: int = Field(default=None, sa_column=Column(Integer, nullable=False))
        created_at: str = Field(default=None, sa_column=Column(TIMESTAMP, server_default=func.now()))

        __table_args__ = {"extend_existing": True}
        
    class CompareDocResult(SQLModel, table=True):
        sr_no: int = Field(default=None, sa_column=Column(Integer, autoincrement=True, primary_key=True))
        id: str = Field(default=None, unique=True, index=True)
        username:str = Field(nullable=False, max_length=255)
        lob:str = Field(nullable=False, max_length=255)
        doc1_name: str = Field(nullable=False, max_length=255)
        doc2_name: str = Field(nullable=False, max_length=255)
        doc1_id: str = Field(default=None, primary_key=True, max_length=64)
        doc2_id: str = Field(default=None, primary_key=True, max_length=64)
        result: dict = Field(default={}, sa_column=Column("result", JSON))
        status: str = Field(nullable=False, max_length=255)
        date: str = Field(default=None, sa_column=Column(TIMESTAMP, server_default=func.now()))

        __table_args__ = {"extend_existing": True}

    def __init__(
        self,
        database_link: Optional[str] = None,
    ) -> None:

        self.database_link = database_link
        result = urlparse(self.database_link)
        # Extract the database name
        self.database_name = result.path.lstrip('/')
        if not self.check_database(self.database_name):
            self.create_new_database(new_database_name=self.database_name)
        # Create the engine to perform operations on database
        self.engine = create_engine(self.database_link)
        
        # Alter existing tables to add timestamp columns and create trigger function
        self.migrate_tables()

        # Create all the tables that we have defined in the database
        SQLModel.metadata.create_all(self.engine)

    def execute_with_retry(
        self, 
        conn: Connection, 
        sql: str, 
        max_retries: int = 3, 
        retry_delay: int = 1
    ) -> any:
        """
        Executes an SQL statement with retry logic to handle concurrency-related errors.

        Parameters:
        ----------
        conn : Connection
            The SQLAlchemy database connection object used to execute the SQL statement.
        sql : str
            The SQL query to be executed.
        max_retries : int, optional
            The maximum number of retry attempts if a concurrency-related error occurs. Default is 3.
        retry_delay : int, optional
            The delay in seconds between retry attempts. Default is 1 second.

        Returns:
        -------
        any
            The result of the SQL execution, which depends on the query type.
        """
        retries = 0
        while retries < max_retries:
            try:
                return conn.execute(text(sql))
            except (InternalError, ProgrammingError) as e:
                if "concurrently updated" in str(e) or "already exists" in str(e):
                    retries += 1
                    if retries >= max_retries:
                        raise
                    time.sleep(retry_delay)
                else:
                    raise
    
    def migrate_tables(self):
        """Add timestamp columns to existing tables and set up triggers in a dynamic way.
        Ensures existing rows have proper default values."""
        # Define tables and columns to migrate
        migrations: List[Dict[str, List[Tuple[str, str, str]]]] = [
            {
                "table": "doctext",
                "columns": [
                    ("created_at", "TIMESTAMP", "NOW()"),
                    ("updated_at", "TIMESTAMP", "NOW()")
                ]
            },
            {
                "table": "docrelation",
                "columns": [
                    ("created_at", "TIMESTAMP", "NOW()"),
                    ("updated_at", "TIMESTAMP", "NOW()")
                ]
            },
            {
                "table": "docmeta",
                "columns": [
                    ("created_at", "TIMESTAMP", "NOW()"),
                    ("updated_at", "TIMESTAMP", "NOW()")
                ]
            },
            {
                "table": "docdata",
                "columns": [
                    ("created_at", "TIMESTAMP", "NOW()"),
                    ("updated_at", "TIMESTAMP", "NOW()")
                ]
            }
            # Add more tables here as needed
        ]
        
        # List of tables that need the updated_at trigger
        trigger_tables = ["doctext", "docrelation","docmeta","docdata"]
        
        with self.engine.connect() as conn:
            # Create trigger function with IF NOT EXISTS logic
            trigger_func_sql = """
            DO $$
            BEGIN
                -- Drop the function if it exists
                DROP FUNCTION IF EXISTS trigger_set_timestamp() CASCADE;
                
                -- Create the function
                CREATE FUNCTION trigger_set_timestamp()
                RETURNS TRIGGER AS $BODY$
                BEGIN
                    NEW.updated_at = NOW();
                    RETURN NEW;
                END;
                $BODY$ LANGUAGE plpgsql;
            END
            $$;
            """
            self.execute_with_retry(conn, trigger_func_sql)
            
            # Process each table migration one by one 
            for migration in migrations:
                table_name = migration["table"]
                columns = migration["columns"]
                
                # First check if table exists
                table_check_sql = f"""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = '{table_name}'
                );
                """
                result = conn.execute(text(table_check_sql)).fetchone()
                
                if not result or not result[0]:
                    continue  # Skip if table doesn't exist
                
                # Add nullable columns first
                for col_name, col_type, _ in columns:
                    col_sql = f"""
                    DO $$
                    BEGIN
                        IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                                      WHERE table_name = '{table_name}' AND column_name = '{col_name}') THEN
                            ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type} NULL;
                        END IF;
                    END
                    $$;
                    """
                    self.execute_with_retry(conn, col_sql)
                
                # Set default values for existing rows
                for col_name, _, _ in columns:
                    update_sql = f"""
                    UPDATE {table_name} 
                    SET {col_name} = NOW() 
                    WHERE {col_name} IS NULL;
                    """
                    self.execute_with_retry(conn, update_sql)
                
                # Make columns NOT NULL after setting defaults
                for col_name, _, _ in columns:
                    not_null_sql = f"""
                    ALTER TABLE {table_name} 
                    ALTER COLUMN {col_name} SET NOT NULL;
                    """
                    self.execute_with_retry(conn, not_null_sql)
                
                # Set default constraints for new rows
                for col_name, _, col_default in columns:
                    default_sql = f"""
                    ALTER TABLE {table_name} 
                    ALTER COLUMN {col_name} SET DEFAULT {col_default};
                    """
                    self.execute_with_retry(conn, default_sql)
            
            # Create triggers for all tables
            for table in trigger_tables:
                trigger_sql = f"""
                DO $$
                BEGIN
                    -- Drop trigger if it exists
                    DROP TRIGGER IF EXISTS set_timestamp_{table} ON {table};
                    
                    -- Create the trigger
                    CREATE TRIGGER set_timestamp_{table}
                    BEFORE UPDATE ON {table}
                    FOR EACH ROW
                    EXECUTE FUNCTION trigger_set_timestamp();
                END
                $$;
                """
                self.execute_with_retry(conn, trigger_sql)
            
            conn.commit()

    def check_health(self):
        # Get the ids of docs from doctext
        doc_ids_query = (
            "SELECT d.id FROM docmeta d WHERE d.meta ->> 'doc_type' = 'document' "
        )
        doc_ids_data_query = "SELECT d.id FROM docdata d"
        ids = self.execute_query(doc_ids_query)
        ids_data = self.execute_query(doc_ids_data_query)
        ids = [i["id"] for i in ids]
        ids_data = [str(i["id"]) for i in ids_data]

        # Get unique ids
        set_ids = set(ids)
        set_ids_data = set(ids_data)
        # Elements there in docmeta but not in docdata
        ids_to_ingest = set_ids - set_ids_data
        # Elements there in docdata but not in docmeat
        ids_to_process = set_ids_data - set_ids

        return list(ids_to_ingest), list(ids_to_process)

    def ingest_file(
        self,
        id: str,
        file_binary_content: bytes,
    ) -> None:

        with Session(self.engine) as session:
            pdf_document = self.DocData(id=id, content=file_binary_content)
            session.add(pdf_document)
            session.commit()

    # def execute_query(
    #     self,
    #     query: Optional[str] = None,
    # ):
    #     with Session(self.engine) as session:
    #         result = session.exec(text(query))
    #         responses = result.fetchall()
    #         lis = []
    #         for i in responses:
    #             dic = dict(zip(result.keys(), i))
    #             lis.append(dic)
    #         try:
    #             session.commit()
    #         except Exception:
    #             session.rollback()
    #         return lis
    
    def execute_query(
        self,
        query: Optional[str] = None,
        params: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        
        with Session(self.engine) as session:
            if params is not None:
                result = session.execute(text(query),params)
            else:
                result = session.execute(text(query))
                
            responses = result.fetchall()
            lis = []
            for i in responses:
                dic = dict(zip(result.keys(), i))
                lis.append(dic)
            try:
                session.commit()
            except Exception:
                session.rollback()
            return lis

    def get_metadata(
        self,
        id: Optional[str] = None,
    ) -> Dict[str, str]:
        query = f"""SELECT id, meta FROM docmeta WHERE id = '{id}'"""
        res = self.execute_query(query=query)
        return res[0]

    def update_metadata(
        self,
        id: str,
        updates: Dict[str, str],
        regulator:str
    ) -> None:
        with Session(self.engine) as session:
            statement = text(f"SELECT * FROM docmeta d WHERE d.id = '{id}'")
            delete_statement = text(f"DELETE FROM docmeta d WHERE d.id = '{id}'")

            # Get the doc that is to be modified
            results = session.exec(statement)
            try:
                doc = results.one()
            except Exception:
                return

            # Extract contents from original doc
            id = str(doc[0])
            meta_data = dict(doc[1])
            meta_data.update(updates)

            # Create a modified doc
            modified_doc = self.DocMeta(id=id, meta=meta_data, regulator=regulator)

            # Delete the original doc
            session.exec(delete_statement)

            # Add the modified doc
            session.add(modified_doc)

            # Commit the changes
            session.commit()

    def get_text(
        self,
        id: Optional[str] = None,
    ) -> Dict[str, str]:
        query = f"""SELECT id, text FROM doctext WHERE id = '{id}'"""
        res = self.execute_query(query=query)
        return res[0]

    def get_parent(
        self,
        id: Optional[str] = None,
    ) -> Dict[str, str]:
        query = f"""SELECT id, parent_id FROM docrelation WHERE id = '{id}'"""
        res = self.execute_query(query=query)
        # print(res, "SQL query", flush=True)
        return res[0]

    def check_database(self, database_name):

        # Parse the connection string
        result = urlparse(self.database_link)

        # Extract the parameters
        db_params = {
            "dbname": "postgres",
            "user": result.username,
            "password": result.password,
            "host": result.hostname
        }

        try:
            conn = psycopg2.connect(**db_params)
            conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)  # To execute CREATE DATABASE command
            cur = conn.cursor()
            cur.execute(f"SELECT 1 FROM pg_database WHERE datname = '{database_name}';")
            exists = cur.fetchone()

            if exists:
                print(f"Database '{database_name}' exists.")
                return True
            else:
                print(f"Database '{database_name}' does not exist.")
                
                return False
        except Exception:
            print("An error occurred")

    def create_new_database(self, new_database_name):
        result = urlparse(self.database_link)
        # Extract the parameters
        db_params = {
            "user": result.username,
            "password": result.password,
            "host": result.hostname
        }

        # Connect to the default 'postgres' database to create a new database
        conn = psycopg2.connect(dbname="postgres", **db_params)
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()

        create_db_query = sql.SQL("CREATE DATABASE {}").format(sql.Identifier(new_database_name))
        cur.execute(create_db_query)

        print(f"Database '{new_database_name}' created successfully.")

        cur.close()
        conn.close()
    
    def ingest_logs(
        self,
        ingest_id: str,
        metadatas: List[Dict],
        text_db_logs: Dict,
        graph_db_logs: Dict,
        vector_db_logs: Dict,
        regulator:str
    ):
        with Session(self.engine) as session:
            logs_entry = self.DocLogs(id=ingest_id, meta = metadatas,text_db_logs = text_db_logs, graph_db_logs = graph_db_logs, vector_db_logs = vector_db_logs, regulator = regulator)

            # Add the logs entry 
            session.add(logs_entry)

            # Commit the changes
            session.commit()


    def delete_document(
        self,
        doc_id: str,
    ) -> None:
        all_ids = []
        id_query = f"select * from doctext where id='{doc_id}';"
        page_query = f"select * from doctext where id like '{doc_id}-%' and id not like '{doc_id}-%-%';"
        chunk_query = f"select * from doctext where id like '{doc_id}-%-%-%';"
        get_id = [i['id'] for i in self.execute_query(id_query)]
        get_page = [i['id'] for i in self.execute_query(page_query)]
        get_chunks = [i['id'] for i in self.execute_query(chunk_query)]

        all_ids.extend(get_id)
        all_ids.extend(get_page)
        all_ids.extend(get_chunks)

        if len(all_ids) > 0:
            with Session(self.engine) as session:
                for id in all_ids:
                    delete_statement_docdata = text(f"DELETE FROM docdata d WHERE d.id = '{id}'")
                    delete_statement_docmeta = text(f"DELETE FROM docmeta d WHERE d.id = '{id}'")
                    delete_statement_doctext = text(f"DELETE FROM doctext d WHERE d.id = '{id}'")
                    delete_statement_docdata = text(f"DELETE FROM docdata d WHERE d.id = '{id}'")
                    delete_statement_docrelation = text(f"DELETE FROM docrelation d WHERE d.id = '{id}'")

                    # Get the doc that is to be modified
                    # results1 = session.exec(delete_statement_docdata)
                    # results2 = session.exec(delete_statement_docmeta)
                    # results3 = session.exec(delete_statement_doctext)
                    # results4 = session.exec(delete_statement_docdata)
                    # results5 = session.exec(delete_statement_docrelation)

                    # Delete the original doc
                    session.exec(delete_statement_docdata)
                    session.exec(delete_statement_docmeta)
                    session.exec(delete_statement_doctext)
                    session.exec(delete_statement_docdata)
                    session.exec(delete_statement_docrelation)
                    # Commit the changes
                    session.commit()
        else:
            print("no document, pages, chunks found")

    def check_id(self, doc_id:str):
        id_query = f"select * from doctext where id='{doc_id}';"
        page_query = f"select * from doctext where id like '{doc_id}-%' and id not like '{doc_id}-%-%';"
        chunk_query = f"select * from doctext where id like '{doc_id}-%-%-%';"
        get_id = [i['id'] for i in self.execute_query(id_query)]
        get_page = [i['id'] for i in self.execute_query(page_query)]
        get_chunks = [i['id'] for i in self.execute_query(chunk_query)]
        if len(get_id) == 0:
            return doc_id, 0, len(get_page), len(get_chunks)
        return get_id[0], len(get_id), len(get_page), len(get_chunks)

    def check_ingestion_health(self, ids_checkpoint_path: str):

        print("Checking TextDB ingestion health....", flush=True)
        documents_no_chunks_no_pages = []
        documents_with_chunks_no_pages = []
        documents_with_pages_no_chunks = []
        documents = []
        no_documents = []
        no_documents_with_chunks_no_pages = []
        no_documents_with_pages_no_chunks = []
        no_document_with_chunks_with_pages = []

        if isinstance(ids_checkpoint_path, list):
            all_doc_ids_ingested = ids_checkpoint_path
        else:
            ingested_ids_path = Path(ids_checkpoint_path)
            all_doc_ids_ingested = ingested_ids_path.read_text().strip().split("\n")
        # all_doc_ids = [i.stem for i in landing_folder_path.iterdir()]

        # all_doc_ids_database = [i['id'] for i in self.execute_query("select id from docmeta where meta->> 'doc_type' = 'document'")]

        for doc_id in tqdm(all_doc_ids_ingested, total = len(all_doc_ids_ingested)):
            id, len_id, num_pages, num_chunks = self.check_id(doc_id) 

            if len_id > 0:
                if num_chunks == 0 and num_pages == 0:
                    documents_no_chunks_no_pages.append(doc_id)

                elif num_chunks > 0 and num_pages == 0:
                    documents_with_chunks_no_pages.append(doc_id)

                elif num_pages > 0 and num_chunks == 0:
                    documents_with_pages_no_chunks.append(doc_id)
                
                else:
                    documents.append(doc_id)
                
            else:
                if num_chunks == 0 and num_pages == 0:
                    no_documents.append(doc_id)

                elif num_chunks > 0 and num_pages == 0:
                    no_documents_with_chunks_no_pages.append(doc_id)

                elif num_pages > 0 and num_chunks == 0:
                    no_documents_with_pages_no_chunks.append(doc_id)

                else:
                    no_document_with_chunks_with_pages.append(doc_id)
        dic ={}
        dic['no_documents'] = no_documents
        dic['no_documents_with_pages_no_chunks'] = no_documents_with_pages_no_chunks
        dic['no_documents_with_chunks_no_pages'] = no_documents_with_chunks_no_pages
        dic['no_documents_with_chunks_and_pages'] = no_document_with_chunks_with_pages
        dic['documents'] = documents
        dic['documents_no_chunks_no_pages'] = documents_no_chunks_no_pages
        dic['documents_with_chunks_no_pages'] = documents_with_chunks_no_pages
        dic['documents_with_pages_no_chunks'] = documents_with_pages_no_chunks

        return dic

    def create_upload_entry(self, task_id, status, meta):
        with Session(self.engine) as session:
            upload_entry = self.DocUpload(id=task_id, meta = meta, status = status)

            session.add(upload_entry)

            session.commit()


    def check_upload_status(self, task_id):
    
        query = f"select * from docupload where id='{task_id}';"
        result = self.execute_query(query)

        return result

    def update_upload_status(self, task_id, status, meta):
        with Session(self.engine) as session:
            statement = text(f"SELECT * FROM docupload d WHERE d.id = '{task_id}'")
            delete_statement = text(f"DELETE FROM docupload d WHERE d.id = '{task_id}'")

            results = session.exec(statement)
            try:
                doc = results.one()
            except Exception:
                return
            sr_no = str(doc[0])

            modified_doc = self.DocUpload(sr_no=sr_no, id=task_id, meta = meta, status = status)

            session.exec(delete_statement)

            session.add(modified_doc)

            session.commit()
            
    def create_comparedoc_entry(self, task_id, username, lob,doc1_name, doc2_name, doc1_id, doc2_id, result, status):
        with Session(self.engine) as session:
            compare_entry = self.CompareDocResult(id=task_id, username=username, lob=lob,doc1_name=doc1_name, doc2_name=doc2_name, 
                                                doc1_id=doc1_id, doc2_id=doc2_id, result=result, status=status)
            session.add(compare_entry)
            session.commit()

    def update_comparedoc_status(self, task_id, username, lob,doc1_name, doc2_name, doc1_id, doc2_id, result, status):
        """
        Updates the status and result of a document comparison task in the database.
        """
        try:
            with Session(self.engine) as session:
                statement = text("SELECT * FROM comparedocresult WHERE id = :task_id AND username = :username")
                result_entry = session.execute(statement, {"task_id": task_id, "username": username}).fetchone()
                if result_entry:
                    update_statement = text(
                        """
                        UPDATE comparedocresult 
                        SET 
                            result = :result, status = :status 
                        WHERE id = :task_id AND username = :username
                        """
                    )
                    session.execute(update_statement, {
                        "task_id": task_id,
                        "username": username,  # Added this parameter
                        "result": json.dumps(result),
                        "status": status
                    })
                else:
                    # Fixed parameter order to match create_comparedoc_entry signature
                    self.create_comparedoc_entry(task_id, username, lob,doc1_name, doc2_name, doc1_id, doc2_id, result, status)
                session.commit()
                logging.info(f"Updated comparison status for task_id: {task_id} to {status}")
        except Exception as e:
            logging.error(f"Failed to update comparison status for task_id {task_id}: {e}")