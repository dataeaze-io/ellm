from abc import ABC, abstractmethod
from typing import Dict, NoReturn, Optional, List, Any
from zoneinfo import ZoneInfo
from sqlmodel import JSON, Column, Field, Session, SQLModel, create_engine, text, Text, Integer, select, String
from sqlalchemy.dialects.postgresql import JSONB
from datetime import datetime
from sqlalchemy import TIMESTAMP, func, Time, DateTime, Boolean, Text
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from sqlalchemy.orm import sessionmaker
import json
from pathlib import Path
import logging
from tqdm import tqdm
from datetime import time
from src.backend.utils.tracer import trace

class DzTextDB(ABC):
    class DocText(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        text: str
        __table_args__ = {"extend_existing": True}

    class DocRelation(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        parent_id: str
        __table_args__ = {"extend_existing": True}

    class DocMeta(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        meta: Dict = Field(default={}, sa_column=Column("meta", JSONB))
        regulator: str
        __table_args__ = {"extend_existing": True}

    class DocData(SQLModel, table=True):
        id: Optional[int] = Field(default=None, primary_key=True)
        content: bytes  # Store PDF as binary data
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
        created_at: datetime = Field(
            default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata"))
        )
        modified_at: datetime = Field(
            default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
            sa_column=Column(
                "modified_at",
                DateTime,
                onupdate=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
            ),
        )
        __table_args__ = {"extend_existing": True}

    class DocRelation(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        parent_id: str
        created_at: datetime = Field(
            default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata"))
        )
        modified_at: datetime = Field(
            default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
            sa_column=Column(
                "modified_at",
                DateTime,
                onupdate=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
            ),
        )
        __table_args__ = {"extend_existing": True}

    class DocMeta(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        meta: Dict = Field(default={}, sa_column=Column("meta", JSONB))
        regulator: str
        created_at: datetime = Field(
            default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata"))
        )
        modified_at: datetime = Field(
            default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
            sa_column=Column(
                "modified_at",
                DateTime,
                onupdate=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
            ),
        )
        __table_args__ = {"extend_existing": True}

    class DocData(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        content: bytes  # Store PDF as binary data
        created_at: datetime = Field(
            default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata"))
        )
        modified_at: datetime = Field(
            default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
            sa_column=Column(
                "modified_at",
                DateTime,
                onupdate=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
            ),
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
        user_name: str = Field(default=None, sa_column=Column(String(255), nullable=True))
        func_name: str = Field(default=None, sa_column=Column(String(255), nullable=True))
        created_at: str = Field(default=None, sa_column=Column(TIMESTAMP, server_default=func.now()))
        user_name: str = Field(default="", nullable=True)
        func_name: str = Field(default="", sa_column=Column(String, nullable=False, server_default=""))
        effective_start_time: str = Field(default=None, sa_column=Column(TIMESTAMP, nullable=True))
        reported_to_azure: bool = Field(default=False, sa_column=Column(Boolean, server_default='false', nullable=False))
        usage_event_id: str = Field(default=None, sa_column=Column(String(255), nullable=True))
        azure_status: str = Field(default=None, sa_column=Column(String(50), nullable=True))
        dimension: str = Field(default='token', sa_column=Column(String(100), server_default='token', nullable=False))
        subscription_id: str = Field(default=None,sa_column=Column(String, nullable=True))
        plan_id: str = Field(default=None, sa_column=Column(String(255), nullable=True))
        
        __table_args__ = {"extend_existing": True}
        
    class CompareDocResult(SQLModel, table=True):
        sr_no: int = Field(default=None, sa_column=Column(Integer, autoincrement=True, primary_key=True))
        id: str = Field(default=None, unique=True, index=True)
        username:str = Field(nullable=False, max_length=255)
        lob:str = Field(default=None, max_length=255)
        doc1_name: str = Field(nullable=False, max_length=255)
        doc2_name: str = Field(nullable=False, max_length=255)
        doc1_id: str = Field(default=None, primary_key=True, max_length=64)
        doc2_id: str = Field(default=None, primary_key=True, max_length=64)
        result: dict = Field(default={}, sa_column=Column("result", JSON))
        status: str = Field(nullable=False, max_length=255)
        date: str = Field(default=None, sa_column=Column(TIMESTAMP, server_default=func.now()))
        start_time: time = Field(default=None, sa_column=Column(Time, server_default=func.now().cast(Time)))
        end_time: time = Field(default=None, sa_column=Column(Time))


        __table_args__ = {"extend_existing": True}
        
        

    class RegDocMeta(SQLModel, table=True):
        pk_id: Optional[int] = Field(default=None, primary_key=True)

        id: Optional[str] = Field(
            default=None,
            sa_column=Column("id", Text, nullable=True, unique=True, autoincrement=False)
        )
        meta: Dict = Field(sa_column=Column("meta", JSON))

        is_invalid: Optional[bool] = Field(
            default=None, sa_column=Column(Boolean, nullable=True)
        )
        is_intextdb: Optional[bool] = Field(
            default=False, sa_column=Column(Boolean, nullable=True)
        )
        is_invectordb: Optional[bool] = Field(
            default=False, sa_column=Column(Boolean, nullable=True)
        )
        is_textdb_prompt_processed: Optional[bool] = Field(
            default=False, sa_column=Column(Boolean, nullable=True)
        )
        is_textdb_checklist_processed: Optional[bool] = Field(
            default=False, sa_column=Column(Boolean, nullable=True)
        )
        is_textdb_summary_processed: Optional[bool] = Field(
            default=False, sa_column=Column(Boolean, nullable=True)
        )
        is_ingraphdb: Optional[bool] = Field(
            default=False, sa_column=Column(Boolean, nullable=True)
        )

        invalid_reason: Optional[str] = Field(
            default=None, sa_column=Column(Text, nullable=True)
        )

        regulator: Optional[str] = Field(
            default=None, sa_column=Column(Text, nullable=True)
        )

        created_at: datetime = Field(
            default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata"))
        )

        modified_at: datetime = Field(
            default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
            sa_column=Column("modified_at", DateTime)
        )

        __table_args__ = {"extend_existing": True}


    class Token_Limit_Config(SQLModel, table=True):
        __tablename__ = 'token_limit_config'
        id: int = Field(default=None, sa_column=Column(Integer, autoincrement=True, primary_key=True))
        token_limit: int = Field(default=0, sa_column=Column(Integer, nullable=False, server_default="0"))
        max_token_value: int = Field(default=1000, sa_column=Column(Integer, nullable=False, server_default="1000"))

        __table_args__ = {"extend_existing": True}
    
    class UsageEvent(SQLModel, table=True):
        __tablename__ = 'usage_events'
        id: int = Field(default=None, sa_column=Column(Integer, autoincrement=True, primary_key=True))
        user_name: str = Field(default=None, sa_column=Column(String, nullable=True))  # Optional field for user name
        resource_id: str = Field(default=None, sa_column=Column(String, nullable=False))  # Non-nullable field
        dimension: str = Field(default=None, sa_column=Column(String, nullable=False))  # Non-nullable field
        plan_id: str = Field(default=None, sa_column=Column(String, nullable=False))  # Non-nullable field
        timestamp: datetime = Field(default=datetime.utcnow, sa_column=Column(DateTime, default=datetime.utcnow))  # Auto-set timestamp
        is_usage_event_sent: bool = Field(default=False, sa_column=Column(Boolean, default=False))  # Boolean field for status

        __table_args__ = {"extend_existing": True}

        
    class APIUsageTracker(SQLModel, table=True):
        __tablename__ = 'api_usage_tracker'
        id: int = Field(default=None, sa_column=Column(Integer, primary_key=True, autoincrement=True))
        resource_id: str = Field(default=None, sa_column=Column(String, nullable=False))
        dimension: str = Field(default=None, sa_column=Column(String, nullable=False))
        plan_id: str = Field(default=None, sa_column=Column(String, nullable=False))
        timestamp: datetime = Field(default=datetime.utcnow, sa_column=Column(DateTime, default=datetime.utcnow))  # Auto-set timestamp

        __table_args__ = {"extend_existing": True}

    class UserTokenQuota(SQLModel, table=True):
        __tablename__ = "user_token_quota"  # 👈 match the existing table name exactly

        user_name: str = Field(sa_column=Column(Text, primary_key=True))
        token_limit: int = Field(sa_column=Column(Integer, nullable=False))
        state: str = Field(
            default="resume",
            sa_column=Column(String(10), nullable=False, server_default="resume")
        )
        updated_at: str = Field(
            default=None,
            sa_column=Column(TIMESTAMP, nullable=False, server_default=func.now())
        )

        __table_args__ = {"extend_existing": True}    
        
    class WebhookEvent(SQLModel, table=True):
        """Model to store webhook events from Azure Marketplace"""
        __tablename__ = 'webhook_events'
        
        id: Optional[int] = Field(default=None, sa_column=Column(Integer, primary_key=True))
        user_id: Optional[str] = Field(default=None, max_length=64)  # Optional user ID if available
        event_id: str = Field(unique=True, max_length=64)
        action: str = Field(max_length=50)
        subscription_id: str = Field(max_length=64)
        publisher_id: Optional[str] = Field(default=None, max_length=64)
        offer_id: Optional[str] = Field(default=None, max_length=64)
        plan_id: Optional[str] = Field(default=None, max_length=64)
        quantity: Optional[int] = Field(default=None)
        timestamp: Optional[datetime] = Field(default=None, sa_column=Column(DateTime, server_default=func.now()))
        status: str = Field(default='pending', max_length=20)
        payload: str = Field(sa_column=Column(Text))  # Store the full JSON payload
        
        __table_args__ = {"extend_existing": True}
        
        def __repr__(self):
            return f"<WebhookEvent(id={self.id}, action={self.action}, subscription_id={self.subscription_id})>"
        
    class DataIngestionStatus(SQLModel, table=True):
        __tablename__ = "data_ingestion_status"

        id: int = Field(default=None, sa_column=Column(Integer, autoincrement=True, primary_key=True))
        is_ingested: bool = Field(default=False, sa_column=Column(Boolean, nullable=False))
        ingested_at: Optional[datetime] = Field(default=None, sa_column=Column(DateTime, nullable=True))

        __table_args__ = {"extend_existing": True}



    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None
    ) -> None:
        
        self.config = config  # ✅ Assign config to self

        # Extract the database name
        self.database_name = config['RDBMS']['TEXTDB']['DATABASE_NAME']
        self.protocol = config['RDBMS']['TEXTDB']['PROTOCOL']
        self.endpoint = config['RDBMS']['TEXTDB']['ENDPOINT']
        self.default_database_name = config['RDBMS']['TEXTDB']['DEFAULT_DATABASE_NAME']
        self.database_link = f"{self.protocol}://{self.endpoint}/{self.database_name}"
        if not self.check_database(self.database_name, self.protocol, self.endpoint):
            self.create_new_database(new_database_name=self.database_name, protocol=self.protocol, endpoint=self.endpoint)
        # Create the engine to perform operations on database
        # self.engine = create_engine(self.database_link)
        pool_pre_ping = str(config['RDBMS']['TEXTDB'].get("POOL_PRE_PING", "True")).lower() == "true"
        pool_recycle = int(config['RDBMS']['TEXTDB'].get("POOL_RECYCLE", 1800))

        self.engine = create_engine(
            self.database_link,
            pool_pre_ping=pool_pre_ping,          # ✅ Test if connection is alive before using it
            pool_recycle=pool_recycle,           # ✅ Recycle connections every 30 minutes            # ✅ (Optional) Temporary connections above pool size
        )

        # Create all the tables that we have defined in the database
        SQLModel.metadata.create_all(self.engine)
        self.ensure_meta_is_jsonb(engine=self.engine,table_name="docmeta",column_name="meta")
        self.insert_default_token_limit_config()
        self.insert_default_data_ingestion_status()
        self.create_date_function()

        try:
            self.ensure_docmeta_indexes(self.engine)
        except Exception as e:
            logging.error("Error creating docmeta indexes: %s", e, exc_info=True)
        

    def ensure_meta_is_jsonb(self, engine, table_name: str = "docmeta", column_name: str = "meta"):
        """
        Checks if table_name.column_name is type 'json'; if so, ALTERs to 'jsonb'.
        """
        check_sql = (
            "SELECT data_type FROM information_schema.columns "
            "WHERE table_name = :table AND column_name = :column"
        )
        alter_sql = (
            f"ALTER TABLE {table_name} ALTER COLUMN {column_name} TYPE jsonb USING {column_name}::jsonb"
        )

        # Use a transactional connection so DDL is committed
        with engine.begin() as conn:
            row = conn.execute(text(check_sql), {"table": table_name, "column": column_name}).fetchone()
            if not row:
                logging.warning(f"Column {table_name}.{column_name} not found.")
                return
            dtype = row[0]
            if dtype.lower() == "json":
                logging.info(f"Altering {table_name}.{column_name} from JSON to JSONB...")
                conn.execute(text(alter_sql))
                logging.info("Alteration complete.")
            else:
                logging.debug(f"{table_name}.{column_name} is already {dtype}; no action needed.")


    def ensure_docmeta_indexes(self, engine):
        """
        Create all required indexes on docmeta if they do not exist.
        """
        stmts = [
            "CREATE INDEX IF NOT EXISTS idx_docmeta_circular_number ON docmeta ((meta ->> 'table_circular_number'));",
            "CREATE INDEX IF NOT EXISTS idx_docmeta_date ON docmeta ((meta ->> 'date'));",
            "CREATE INDEX IF NOT EXISTS idx_docmeta_doc_type ON docmeta ((meta ->> 'doc_type'));",
            "CREATE INDEX IF NOT EXISTS idx_docmeta_meta_gin ON docmeta USING gin (meta jsonb_path_ops);",
            "CREATE INDEX IF NOT EXISTS idx_meta_gin_default ON docmeta USING gin (meta);",
            "CREATE INDEX IF NOT EXISTS idx_docmeta_regulator ON docmeta (regulator);",
            "CREATE INDEX IF NOT EXISTS idx_docmeta_regulator_doctype ON docmeta (regulator, (meta ->> 'doc_type'));",
            "CREATE INDEX IF NOT EXISTS idx_docmeta_subject ON docmeta ((meta ->> 'subject'));",
            "CREATE INDEX IF NOT EXISTS idx_meta_gin ON docmeta USING gin (meta jsonb_path_ops);"
        ]

        with engine.begin() as conn:
            for sql in stmts:
                conn.execute(text(sql))
        logging.info("All docmeta indexes ensured.")
        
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
    
    @trace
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
        regulator: str
    ) -> None:
        with Session(self.engine) as session:
            # Query using ORM
            statement = select(self.DocMeta).where(self.DocMeta.id == id)
            
            # Get the doc that is to be modified
            doc = session.exec(statement).first()
            if not doc:
                return
            
            # Update metadata dictionary
            meta_data = dict(doc.meta)
            meta_data.update(updates)
            
            # Update doc properties
            doc.meta = meta_data
            doc.regulator = regulator
            
            # Save changes
            session.add(doc)
            session.commit()

    def get_text(
        self,
        id: Optional[str] = None,
    ) -> Dict[str, str]:
        query = f"""SELECT id, text FROM doctext WHERE id = '{id}'"""
        res = self.execute_query(query=query)
        return res[0]

    def get_sections(
        self,
        id: Optional[str] = None,
    ) -> Dict[str, str]:
        try:
            sections = self.execute_query(f"select meta ->> 'sections' as sections from docmeta where id = '{id}'")
        except Exception:
            return False
        if len(sections) > 0:
            section_str = sections[0]['sections']
            if section_str:
                section_lis = json.loads(section_str)
                return section_lis
            else:
                return False
        else:
            return False
        
    def update_reg_metadata(
        self,
        id: str,
        is_intextdb: str= None,
        is_invectordb: str= None,
        is_ingraphdb: str= None,
        is_textdb_prompt_processed: str= None,
        is_textdb_checklist_processed: str=None,
        is_textdb_summary_processed: str=None
        
    ) -> None:
        with Session(self.engine) as session:
            # Query using ORM
            statement = select(self.RegDocMeta).where(self.RegDocMeta.id == id)
            
            # Get the doc that is to be modified
            doc = session.exec(statement).first()
            if not doc:
                return
            
            # Update doc properties
            if is_textdb_prompt_processed is not None:
                logger.bind(phase="data_completeness_validation").info(f"Updating textdb prompt processed status for id: {id}")
                doc.is_textdb_prompt_processed = is_textdb_prompt_processed
            if is_intextdb is not None:
                logger.bind(phase="data_completeness_validation").info(f"Updating intextdb status for id: {id}")
                doc.is_intextdb = is_intextdb  
            if is_invectordb is not None:
                logger.bind(phase="data_completeness_validation").info(f"Updating invectordb status for id: {id}")
                doc.is_invectordb = is_invectordb
            if is_ingraphdb is not None:
                logger.bind(phase="data_completeness_validation").info(f"Updating ingraphdb status for id: {id}")
                doc.is_ingraphdb = is_ingraphdb     
            if is_textdb_checklist_processed is not None:
                logger.bind(phase="data_completeness_validation").info(f"Updating textdb checklist processed status for id: {id}")
                doc.is_textdb_checklist_processed = is_textdb_checklist_processed  
            if is_textdb_summary_processed is not None:
                logger.bind(phase="data_completeness_validation").info(f"Updating textdb summary processed status for id: {id}")
                print("Updating textdb summary processed status", flush=True)
                doc.is_textdb_summary_processed = is_textdb_summary_processed       
            # Save changes
            session.add(doc)
            session.commit()

    def get_parent(
        self,
        id: Optional[str] = None,
    ) -> Dict[str, str]:
        query = f"""SELECT id, parent_id FROM docrelation WHERE id = '{id}'"""
        res = self.execute_query(query=query)
        # print(res, "SQL query", flush=True)
        return res[0]

    def check_database(self, database_name, protocol, endpoint):
        
        # Create a connection string for the default postgres database
        database_link = f"{protocol}://{endpoint}/{self.default_database_name}"
        
        try:
            # Create engine and session
            engine = create_engine(database_link)
            with Session(engine) as session:
                # Query to check if database exists
                query = text("SELECT 1 FROM pg_database WHERE datname = :database_name")
                result = session.execute(query, {"database_name": database_name}).fetchone()
                
                if result:
                    print(f"Database '{database_name}' exists.")
                    return True
                else:
                    print(f"Database '{database_name}' does not exist.")
                    return False
        except Exception as e:
            print(f"An error occurred: {e}")
            return False


    def create_new_database(self, new_database_name, protocol, endpoint):
        
        # Create a connection string for the default postgres database
        database_link = f"{protocol}://{endpoint}/{self.default_database_name}"
        
        try:
            # Create engine with isolation_level="AUTOCOMMIT"
            engine = create_engine(database_link, isolation_level="AUTOCOMMIT")
            
            # Use SQLAlchemy text() for safe query construction
            create_db_query = text(f"CREATE DATABASE {new_database_name}")
            
            # Execute the query directly with the engine
            with engine.connect() as connection:
                connection.execute(create_db_query)
            
            print(f"Database '{new_database_name}' created successfully.")
            return True
        
        except Exception:
            return False
    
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
            
    def create_comparedoc_entry(self, task_id, username, lob,doc1_name, doc2_name, doc1_id, doc2_id, result, status,start_time):
        with Session(self.engine) as session:
            compare_entry = self.CompareDocResult(id=task_id, username=username, lob=lob,doc1_name=doc1_name, doc2_name=doc2_name, 
                                                doc1_id=doc1_id, doc2_id=doc2_id, result=result, status=status,start_time=start_time)
            session.add(compare_entry)
            session.commit()

    def update_comparedoc_status(self, task_id, username, lob,doc1_name, doc2_name, doc1_id, doc2_id, result, status,end_time):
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
                            result = :result, status = :status, end_time = :end_time
                        WHERE id = :task_id AND username = :username
                        """
                    )
                    session.execute(update_statement, {
                        "task_id": task_id,
                        "username": username,  # Added this parameter
                        "result": json.dumps(result),
                        "status": status,
                        "end_time": end_time
                    })
                else:
                    # Fixed parameter order to match create_comparedoc_entry signature
                    self.create_comparedoc_entry(task_id, username, lob,doc1_name, doc2_name, doc1_id, doc2_id, result, status,end_time)
                session.commit()
                logging.info(f"Updated comparison status for task_id: {task_id} to {status}")
        except Exception as e:
            logging.error(f"Failed to update comparison status for task_id {task_id}: {e}")
        
    
    def create_usage_entry(self, resource_id, dimension, plan_id, user_name=None):
        now = datetime.utcnow()
        retries = 3
        delay = 2  # seconds

        for attempt in range(retries):
            try:
                with Session(self.engine) as session:
                    usage_entry = self.UsageEvent(
                        user_name=user_name,
                        resource_id=resource_id,
                        dimension=dimension,
                        plan_id=plan_id,
                        timestamp=now,
                        is_usage_event_sent=False
                    )
                    session.add(usage_entry)
                    session.commit()
                return  # ✅ Success
            except Exception as e:
                logging.error(f"🚨 Attempt {attempt+1} - Failed to record usage: {e}")
                if attempt < retries - 1:
                    time.sleep(delay * (2 ** attempt))  # Exponential backoff
                else:
                    raise

    def insert_default_token_limit_config(self):
        """Inserts a default row into Token_Limit_Config after table creation."""
        session = sessionmaker(bind=self.engine)()
        try:
            # Check if there are any records already
            existing_config = session.query(self.Token_Limit_Config).first()
            if existing_config is None:
                default_token_limit = self.config.get("TOKEN_LIMIT", 0)
                default_max_token_value = self.config.get("MAX_TOKEN_VALUE", 5000)

                # Insert default values if no record exists
                new_token_limit_config = self.Token_Limit_Config(
                    token_limit=default_token_limit,
                    max_token_value=default_max_token_value
                )
                session.add(new_token_limit_config)
                session.commit()
                print("✅ Default Token_Limit_Config inserted successfully.")
            else:
                print("✅ Token_Limit_Config already exists.")
        except Exception as e:
            print(f"🚨 Error inserting Token_Limit_Config: {e}")
            session.rollback()
        finally:
            session.close()
            
    def create_token_entry(self, email, token):
        try:
            with Session(self.engine) as session:
                token_entry = self.UserTokenQuota(
                    user_name=email,
                    token_limit=token,
                    state='resume'
                )
                session.add(token_entry)
                session.commit()
                return True   # ✅ success
        except Exception as e:
            print("Error in create_token_entry:", e, flush=True)
            return False    # ✅ failure

            
    def insert_default_data_ingestion_status(self):
        """Insert a default row into data_ingestion_status if none exists."""
        session = sessionmaker(bind=self.engine)()
        try:
            existing = session.query(self.DataIngestionStatus).first()
            if not existing:
                row = self.DataIngestionStatus(is_ingested=False, ingested_at=None)
                session.add(row)
                session.commit()
                print("✅ Default row inserted into data_ingestion_status.")
            else:
                print("✅ data_ingestion_status row already exists.")
        except Exception as e:
            print(f"🚨 Error inserting data_ingestion_status row: {e}")
            session.rollback()
        finally:
            session.close()


    def update_ingestion_flag(self):
        """
        Updates the ingestion flag to true for all rows (or just the first row).
        
        Only the 'is_ingested' flag is updated.

        Returns:
            dict: Status of the update operation.
        """
        try:
            print("Step 2: Checking ingestion status.", flush=True)

            # Check if the row exists
            with Session(self.engine) as session:
                statement = text("SELECT * FROM data_ingestion_status LIMIT 1")
                result_entry = session.execute(statement).fetchone()
                
                if result_entry:
                    print("Step 2: Row exists, updating ingestion flag.", flush=True)
                    
                    # Update the ingestion flag
                    update_statement = text("""
                        UPDATE data_ingestion_status
                        SET is_ingested = true
                    """)
                    session.execute(update_statement)
                    logging.info("Ingestion flag updated successfully.")
                    print("Step 2: Ingestion flag updated successfully.", flush=True)
                else:
                    print("Step 2: No row found, inserting new row.", flush=True)
                    # If no row exists, insert a new row (if needed)
                    insert_statement = text("""
                        INSERT INTO data_ingestion_status (is_ingested)
                        VALUES (true)
                    """)
                    session.execute(insert_statement)
                    logging.info("New row inserted with ingestion flag set to true.")
                    print("Step 2: New row inserted.", flush=True)

                session.commit()
                return {"status": "updated"}

        except Exception as e:
            logging.error(f"Failed to update ingestion flag: {str(e)}")
            print(f"Step 2: Error updating ingestion flag - {str(e)}", flush=True)
            return {"status": "failed", "message": str(e)}




    def mark_tokens_as_reported(self):
        """
        Marks all unreported tokens as reported by setting reported_to_azure = true.

        Returns:
            dict: Status of the update operation.
        """
        try:
            with Session(self.engine) as session:
                update_statement = text("""
                    UPDATE doctoken
                    SET reported_to_azure = true
                    WHERE reported_to_azure = false
                """)
                result = session.execute(update_statement)
                session.commit()
                affected_rows = result.rowcount  # number of rows updated
            return {"status": "success", "updated_rows": affected_rows}
        except Exception as e:
            return {"status": "failed", "message": str(e)}
        
    
    def delete_user_token_quota(self, username: str) -> dict:
        """
        Deletes a user's token quota entry from the user_token_quota table.

        Args:
            username (str): The username (email) of the user.

        Returns:
            dict: Status of the delete operation with number of rows deleted.
        """
        try:
            with Session(self.engine) as session:
                delete_statement = text("""
                    DELETE FROM user_token_quota
                    WHERE LOWER(user_name) = LOWER(:username)
                """)
                result = session.execute(delete_statement, {"username": username})
                session.commit()
                rows_deleted = result.rowcount  # number of rows deleted

            if rows_deleted > 0:
                return {"status": "success", "rows_deleted": rows_deleted}
            else:
                return {"error": "No matching user found in token quota"}
        except Exception as e:
            return {"status": "failed", "message": str(e)}
        
    def edit_user_token_limit(self, user_name: str, token_limit: int) -> dict:
            """Edit the token limit for a user with robust debugging."""
            try:
                with Session(self.engine) as session:
                    # Ensure token_limit is int
                    if not isinstance(token_limit, int):
                        token_limit = int(token_limit)

                    query = """
                    UPDATE user_token_quota
                    SET token_limit = :token_limit
                    WHERE user_name = :user_name
                    RETURNING user_name, token_limit, state, updated_at
                    """

                    params = {"token_limit": token_limit, "user_name": user_name}
                    result = session.execute(text(query), params)
                    updated_row = result.fetchone()
                    session.commit()
                if updated_row:
                    logger.info(f"Token limit updated successfully: {updated_row}")
                    return {"success": True, "updated_row": dict(updated_row)}
                else:
                    logger.warning("No rows updated. User may not exist or value is same.")
                    return {"success": False, "message": "No rows updated. User may not exist or value is unchanged."}

            except Exception as e:
                logger.error(f"Error updating token limit: {str(e)}")
                return {"error": f"Exception occurred while updating token limit: {str(e)}"}


    def update_user_token_state(self, user_name: str, state: str) -> dict:
        """Update the token state for a user with robust debugging."""
        try:
            with Session(self.engine) as session:
                query = """
                UPDATE user_token_quota
                SET state = :state
                WHERE user_name = :user_name
                RETURNING user_name, token_limit, state, updated_at
                """

                params = {"state": state, "user_name": user_name}

                result = session.execute(text(query), params)
                updated_row = result.fetchone()
                session.commit()
            if updated_row:
                keys = ["user_name", "token_limit", "state", "updated_at"]
                return {"success": True, "updated_row": dict(zip(keys, updated_row))}

            else:
                logger.warning("No rows updated. User may not exist or state is unchanged.")
                return {"success": False, "message": "No rows updated. User may not exist or state is unchanged."}

        except Exception as e:
            logger.error(f"Error updating user state: {str(e)}")
            return {"error": f"Exception occurred while updating user state: {str(e)}"}
        
    
    def create_date_function(self):
        """
        Creates the get_document_date PostgreSQL function if it doesn't exist.
        This function safely handles date parsing from JSONB metadata.
        """
        create_function_sql = """
        -- Drop existing function if it exists
        DROP FUNCTION IF EXISTS get_document_date(jsonb, timestamp);
        
        -- Create the function
        CREATE OR REPLACE FUNCTION get_document_date(meta jsonb, created_at timestamp)
        RETURNS date AS $$
        BEGIN
            RETURN COALESCE(
                TO_DATE(meta->>'date', 'DD-MM-YYYY'),
                DATE(created_at)
            );
        EXCEPTION WHEN OTHERS THEN
            RETURN DATE(created_at);
        END;
        $$ LANGUAGE plpgsql IMMUTABLE;
        """
        
        try:
            with self.engine.begin() as conn:
                conn.execute(text(create_function_sql))
            logging.info("✅ Successfully created get_document_date function")
            print("✅ get_document_date function created successfully", flush=True)
        except Exception as e:
            logging.error(f"🚨 Error creating get_document_date function: {e}")
            print(f"🚨 Error creating get_document_date function: {e}", flush=True)