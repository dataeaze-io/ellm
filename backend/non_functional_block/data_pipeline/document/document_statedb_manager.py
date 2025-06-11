from sqlmodel import Session
from typing import Dict, Tuple
from langchain_core.documents import Document
from backend.utils.tracer import trace
from backend.non_functional_block.data_pipeline.utils.logging_config import logger
from backend.utils.tracer import trace_datapipeline


class DocumentStatedbManager():
    def __init__(self, text_db, processor, connector, config_data_ingestion) -> None:
        self.text_db=text_db
        self.processor = processor
        self.app_platform_config = config_data_ingestion
        self.connector = connector

    @trace_datapipeline(phase="data_ingestion")
    def get_chunk_text(self, doc_id):
        query_template ="""
                            SELECT d.id, d.text FROM doctext d
                            JOIN docmeta m 
                            ON d.id = m.id 
                            WHERE m.meta->>'doc_type' = 'chunk' and m.id LIKE '{doc_id}%' 
                        """
        query = query_template.format(doc_id=doc_id)
        metadatas = self.text_db.execute_query(query)
        return metadatas
    
    @trace_datapipeline(phase="data_ingestion")
    def get_file_text(self, doc_id):
        query_template = """select text from doctext where id ='{doc_id}';"""
        query = query_template.format(doc_id=doc_id)
        text = self.text_db.execute_query(query)
        if len(text) == 0:
            return None
        else:
            return text[0]['text']
        
    @trace_datapipeline(phase="data_ingestion")
    def get_first_page_text(self, doc_id):
        query_template = """select text from doctext where id ='{doc_id}-0';"""
        query = query_template.format(doc_id=doc_id)
        text = self.text_db.execute_query(query)
        if len(text) == 0:
            return None
        else:
            return text[0]['text']
        
    @trace_datapipeline(phase="data_ingestion")
    def get_first_two_page_text(self, doc_id):
        doc_text=""
        try:
            for i in range(2):
                query_template = """select text from doctext where id ='{doc_id}-{i}';"""
                query = query_template.format(doc_id=doc_id, i=i)
                text = self.text_db.execute_query(query)
                doc_text+=text[0]['text']
        except Exception:
            print("Error occured while getting first two page text as file contain one page}")
            raise
        return doc_text

    @trace_datapipeline(phase="data_ingestion")  
    def check_file_ingested(self, doc_id):
        query_template = """select id from docmeta where id ='{doc_id}';"""
        query = query_template.format(doc_id=doc_id)
        doc_id = self.text_db.execute_query(query)
        if len(doc_id) == 0:
            return False
        else:
            return True

    @trace_datapipeline(phase="data_ingestion")
    def insert_data(self, file_path: str, metadata: Dict[str, str], regulator: str, file_info=None):
        try:
            regulator = regulator.lower()
            # Validate that metadata contains a valid "id"
            try:
                document_id = str(metadata["id"])
            except KeyError:
                logger.bind(phase="data_ingestion").error("KeyError: Document metadata does not contain a valid 'id'.")
                raise KeyError("Document should have a valid 'id' in metadata.")
            except Exception as e:
                logger.bind(phase="data_ingestion").error(f"Unexpected error while retrieving 'id' from metadata: {e}")
                raise Exception(f"Unexpected error while retrieving 'id' from metadata: {e}")

            # Read the pages of the PDF file
            try:
                if file_info is not None:
                    pages = self.processor.read_file_pages(file_path=file_path, file_info=file_info)
                else:
                    pages = self.processor.read_file_pages(file_path=file_path)
            except FileNotFoundError:
                logger.bind(phase="data_ingestion").error(f"FileNotFoundError: The file at {file_path} was not found.")
                raise FileNotFoundError(f"The file at {file_path} was not found.")
            except Exception as e:
                logger.bind(phase="data_ingestion").error(f"Failed to read file pages from {file_path}: {e}")
                raise Exception(f"Failed to read file pages from {file_path}: {e}")

            # Parse the pages into chunks
            try:
                chunks = self.processor.parse_file_pages(pages)
            except Exception as e:
                logger.bind(phase="data_ingestion").error(f"Failed to parse file pages into chunks: {e}")
                raise Exception(f"Failed to parse file pages into chunks: {e}")

            # Insert the document metadata
            try:
                self.__insert_document(metadata=metadata, pages=pages,file_path=file_path, regulator=regulator)
            except Exception as e:
                logger.bind(phase="data_ingestion").error(f"Failed to insert document metadata: {e}")
                raise Exception(f"Failed to insert document metadata: {e}")

            # Insert the pages into the database
            try:
                self.__insert_pages(pages=pages, document_id=document_id, regulator=regulator)
            except Exception as e:
                logger.bind(phase="data_ingestion").error(f"Failed to insert pages for document_id '{document_id}': {e}")
                raise Exception(f"Failed to insert pages for document_id '{document_id}': {e}")

            # Insert the parsed chunks into the database
            try:
                self.__insert_chunks(chunks=chunks, document_id=document_id, regulator=regulator)
            except Exception as e:
                logger.bind(phase="data_ingestion").error(f"Failed to insert chunks for document_id '{document_id}': {e}")
                raise Exception(f"Failed to insert chunks for document_id '{document_id}': {e}")
            
            self.text_db.update_reg_metadata(id=metadata['id'], is_intextdb=True)
            # self.connector.mark_doc_id_as_processed(document_id, "textdb_checkpoint_file.txt")

        except Exception as e:
            logger.bind(phase="data_ingestion").error(f"An error occurred during data insertion: {e}")
            # General exception handler for any unexpected errors
            print("An error occurred during data insertion ")
            raise

    # def update_docmeta(self,doc_id, meta, regulator):
    #     self.text_db.update_metadata(id=doc_id, updates=meta, regulator=regulator)
    @trace_datapipeline(phase="data_ingestion")
    def update_docmeta(self, doc_id, meta, regulator):
        try:
            regulator = regulator.lower()
            # Attempt to update the document metadata
            self.text_db.update_metadata(id=doc_id, updates=meta, regulator=regulator)
        except KeyError as k:
            logger.bind(phase="data_ingestion").error(f"KeyError for {doc_id}: {k}")
            # Handle the case where a required key is missing
            raise KeyError(f"Key error: Missing key in metadata for doc_id {doc_id}")
        except ConnectionError as c:
            logger.bind(phase="data_ingestion").error(f"ConnectionError for {doc_id}: {c}")
            # Handle any connection issues with the database
            raise ConnectionError(f"Failed to connect to the database while updating metadata for doc_id {doc_id}")
        except Exception as e:
            # General exception handling for any other errors
            logger.bind(phase="data_ingestion").error(f"An error occurred while updating metadata for doc_id {doc_id}: {e}")
            raise Exception(f"An error occurred while updating metadata for doc_id {doc_id}: {e}")


    @trace_datapipeline(phase="data_ingestion")
    def __insert_document(self, metadata, pages, file_path, regulator):
        document_id = str(metadata["id"])
        doc_data, doc_row, meta_row = self.__get_doc_entries(metadata = metadata, pages=pages, file_path=file_path, regulator = regulator)
        text = self.text_db.DocText(**doc_row)
        meta = self.text_db.DocMeta(**meta_row)
        data = self.text_db.DocData(**doc_data)
        with Session(self.text_db.engine) as session:
            self._commit_session(session, [text, meta, data], f"Skipped document {document_id}")

    @trace_datapipeline(phase="data_ingestion")
    def __insert_pages(self, pages, document_id, regulator):
        for page in pages:
            tex, relation, meta = self.__get_page_entries(
                page=page, document_id=document_id, regulator=regulator
            )
            with Session(self.text_db.engine) as session:
                self._commit_session(session, [tex, meta, relation], f"Skipped page:{page.metadata['page']} from document:{document_id}")

    @trace_datapipeline(phase="data_ingestion")
    def __insert_chunks(self, chunks, document_id, regulator):
        for ind, chunk in enumerate(chunks):
            tex, relation, meta = self.__get_chunk_entries(
                chunk=chunk, document_id=document_id, ind=str(ind), regulator=regulator
            )
            # texts = [tex.text]
            meta_vect = dict(meta)['meta']
            meta_vect['id'] = tex.id
            meta_vect = [dict(meta_vect)]
            with Session(self.text_db.engine) as session:
                self._commit_session(session, [tex, meta, relation], f"Skipped chunk:{ind} from page:{chunk.metadata['page']} from document:{document_id}")

    @trace_datapipeline(phase="data_ingestion")
    def __get_doc_entries(self, metadata, pages, file_path, regulator):
        file_binary_content=self.processor.read_pdf_as_binary(pdf_path=file_path)
        document_id = str(metadata["id"])
        doc_data = dict(id=document_id, content=file_binary_content)
        doc_text = [i.page_content for i in pages]
        doc_text = "\n".join(doc_text)
        doc_text = self.processor.preprocess_text(doc_text)
        doc_text = doc_text.encode('utf-8', errors='replace').decode('utf-8')
        doc_row = dict(id=document_id, text=doc_text)
        metadata["doc_type"] = "document"
        meta_row = dict(id=document_id, meta=metadata, regulator=regulator)
        return doc_data, doc_row, meta_row

    @trace_datapipeline(phase="data_ingestion")
    def __get_page_entries(
        self,
        page: Document,
        document_id,regulator
    ) -> Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]:

        page_id = document_id + "-" + str(page.metadata["page"])
        page_text = page.page_content
        page_text = self.processor.preprocess_text(page_text)
        page_text = page_text.encode('utf-8', errors='replace').decode('utf-8')
        page_meta_data = {i: j for i, j in page.metadata.items() if i != "source"}
        page_meta_data["doc_type"] = "page"

        DocTextRow = dict(id=page_id, text=page_text)
        DocRelationRow = dict(id=page_id, parent_id=document_id)
        DocMetaRow = dict(id=page_id, meta=page_meta_data, regulator=regulator)
        doc_text = self.text_db.DocText(**DocTextRow)
        doc_relation = self.text_db.DocRelation(**DocRelationRow)
        doc_meta = self.text_db.DocMeta(**DocMetaRow)
        return doc_text, doc_relation, doc_meta

    @trace_datapipeline(phase="data_ingestion")
    def __get_chunk_entries(
        self,
        chunk: Document,
        document_id: str,
        regulator,
        ind: str = None
    ) -> Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]:

        chunk_id = (
            document_id
            + "-"
            + str(chunk.metadata["page"])
            + "-"
            + str(ind)
            + "-"
            + str(self.processor.chunk_size)
        )
        chunk_text = chunk.page_content
        chunk_text = self.processor.preprocess_text(chunk_text)
        chunk_text = chunk_text.encode('utf-8', errors='replace').decode('utf-8')
        chunk_meta_data = {i: j for i, j in chunk.metadata.items() if i != "source"}
        chunk_meta_data["doc_type"] = "chunk"

        DocTextRow = dict(id=chunk_id, text=chunk_text)
        DocRelationRow = dict(
            id=chunk_id, parent_id=document_id + "-" + str(chunk.metadata["page"])
        )
        DocMetaRow = dict(id=chunk_id, meta=chunk_meta_data, regulator=regulator)

        doc_text = self.text_db.DocText(**DocTextRow)
        doc_relation = self.text_db.DocRelation(**DocRelationRow)
        doc_meta = self.text_db.DocMeta(**DocMetaRow)
        return doc_text, doc_relation, doc_meta

    def _commit_session(self, session: Session, instances: list, log_message: str) -> None:
        try:
            for instance in instances:
                session.add(instance)
            session.commit()
        except Exception as e:
            logger.bind(phase="data_ingestion").error(f"Error while committing session: {e}")
            print(log_message)
            with open("ingest_logs.txt", mode="a") as f:
                f.write(log_message + " due to exception \n")
            session.rollback()




