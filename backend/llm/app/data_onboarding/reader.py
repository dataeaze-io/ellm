from langchain.document_loaders import PyMuPDFLoader, DirectoryLoader, UnstructuredHTMLLoader, JSONLoader, Docx2txtLoader, S3FileLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
import app.config.config as cfg
# from langchain.document_loaders import UnstructuredHTMLLoader

class Reader:

    @classmethod
    def docx_reader(cls, path):
        loader = Docx2txtLoader(path)
        documents = loader.load()
        # text_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(chunk_size = cfg.CHUNK_SIZE,
        #                                             chunk_overlap = cfg.CHUNK_OVERLAP)
        # chunks = text_splitter.split_documents(documents)
        # for i in chunks:
        #     i.metadata['pdf_name']=i.metadata['source'].split('/')[-1]  
        return documents

    @classmethod
    def json_reader(cls,path, jq_schema):
        loader = JSONLoader(file_path = path, jq_schema = jq_schema,
                            text_content = False,)
        documents = loader.load()

        return documents

    @classmethod
    def html_reader(cls, path):
        loader = UnstructuredHTMLLoader(path)
        documents = loader.load()
        # text_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(chunk_size = cfg.CHUNK_SIZE,
        #                                             chunk_overlap = cfg.CHUNK_OVERLAP)
        # chunks = text_splitter.split_documents(documents)
        # for i in chunks:
        #     i.metadata['pdf_name']=i.metadata['source'].split('/')[-1]  
        return documents


    @classmethod
    def pdf_splitter(cls,path):
        loader = PyMuPDFLoader(path)
        documents = loader.load()
        # text_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(chunk_size = cfg.CHUNK_SIZE, chunk_overlap = cfg.CHUNK_OVERLAP)
        # chunks = text_splitter.split_documents(pages)
        # for i in chunks:
        #     i.metadata['pdf_name']=i.metadata['source'].split('/')[-1]  
        return documents
    
    @classmethod
    def directory_splitter(cls, path):
        loader = DirectoryLoader(path, glob = '**/*.pdf', loader_cls=PyMuPDFLoader)
        documents = loader.load()
        # text_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(chunk_size = 250,
        #                                             chunk_overlap = 25)
        # chunks = text_splitter.split_documents(documents)
        # for i in chunks:
        #     i.metadata['pdf_name']=i.metadata['source'].split('/')[-1]  

        return documents
    
    @classmethod
    def splitter(cls, documents,document_name, file_name, creation_date, document_id,file_id, file_path):
        text_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(chunk_size = cfg.CHUNK_SIZE,
                                                    chunk_overlap = cfg.CHUNK_OVERLAP)
        chunks = text_splitter.split_documents(documents)

        for i in chunks:
            i.metadata['document_id'] = document_id
            i.metadata['document_name']= document_name
            i.metadata['file_id'] = file_id
            i.metadata['file_path'] = file_path
            i.metadata['file_name'] = file_name
            i.metadata['creation_date'] = creation_date

        return chunks
