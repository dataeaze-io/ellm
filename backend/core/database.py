from abc import ABC, abstractmethod
from typing import Dict, NoReturn, Optional
from pathlib import Path
from sqlmodel import JSON, Column, Field, Session, SQLModel, create_engine, text
from tqdm import tqdm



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
        meta: Dict = Field(default={}, sa_column=Column("meta", JSON))
        __table_args__ = {"extend_existing": True}

    class DocData(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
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
        __table_args__ = {"extend_existing": True}

    class DocRelation(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        parent_id: str
        __table_args__ = {"extend_existing": True}

    class DocMeta(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        meta: Dict = Field(default={}, sa_column=Column("meta", JSON))
        __table_args__ = {"extend_existing": True}

    class DocData(SQLModel, table=True):
        id: str = Field(default=None, primary_key=True)
        content: bytes  # Store PDF as binary data
        __table_args__ = {"extend_existing": True}

    def __init__(
        self,
        database_link: Optional[str] = None,
    ) -> None:

        self.database_link = database_link

        # Create the engine to perform operations on database
        self.engine = create_engine(self.database_link)

        # Create all the tables that we have defined in the database
        SQLModel.metadata.create_all(self.engine)

    def check_health(self):
        # Get the ids of docs from doctext
        doc_ids_query = ( "SELECT d.id FROM docmeta d WHERE d.meta ->> 'doc_type' = 'document' ")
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

    def execute_query(
        self,
        query: Optional[str] = None,
    ):
        with Session(self.engine) as session:
            result = session.exec(text(query))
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
            modified_doc = self.DocMeta(id=id, meta=meta_data)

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
    from tqdm import tqdm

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
        documents_no_chunks_no_pages = []
        documents_with_chunks_no_pages = []
        documents_with_pages_no_chunks = []
        documents = []
        no_documents = []
        no_documents_with_chunks_no_pages = []
        no_documents_with_pages_no_chunks = []
        no_document_with_chunks_with_pages = []

        ingested_ids_path = Path(ids_checkpoint_path)
        all_doc_ids_ingested = ingested_ids_path.read_text().strip().split("\n")
        # all_doc_ids = [i.stem for i in landing_folder_path.iterdir()]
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