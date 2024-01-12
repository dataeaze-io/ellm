from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import FAISS
import os
from langchain.document_loaders import PyMuPDFLoader, DirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
#local import
import app.config.config as cfg

from sentence_transformers import SentenceTransformer

class VectorCreator:

    def __init__(self):
        self.emb_model = HuggingFaceEmbeddings(model_name = cfg.VEC_MODEL,
                                        model_kwargs = {"device" : "cpu"})


    


    # @classmethod
    def create_embedding(self, chunks):
        '''Arguments, Context text to embed
        Processing, Create embedding
        Return, Embedding vector
        '''
        # TODO : Fix this, do not create every time
        emb_model = self.emb_model # VectorCreator.initialise_vector_embedding_model()
        vectorstore = FAISS.from_documents(chunks, emb_model)
        return vectorstore
    
    @classmethod
    def get_summary_embedding(cls, summary):
        model = SentenceTransformer('paraphrase-MiniLM-L6-v2')
        vector = model.encode(summary)
        return vector
    