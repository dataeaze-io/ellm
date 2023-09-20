import faiss
import langchain
import json
import logging
import os
import pickle
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.document_loaders import PyPDFLoader, DirectoryLoader, TextLoader
from langchain.embeddings import HuggingFaceEmbeddings
from sentence_transformers import SentenceTransformer


class Retriever:
    def __init__(self, faiss_index_path: str = None, use_gpu: bool = False):
        self.path = faiss_index_path
        if not os.path.exists(self.path):
            raise Exception("Please provide a proper path to the faiss index")
        else:
            info_path = os.path.join(self.path, "index_info.json")
            with open(info_path) as f:
                info = json.load(f)
            emb_model_name = info["emb_model_name"]
            self.emb_model = SentenceTransformer(emb_model_name, device="cpu")

            index_path = os.path.join(faiss_index_path, "index.faiss")
            self.index = faiss.read_index(index_path)
            if use_gpu:
                if faiss.get_num_gpus() > 0:
                    self.index = faiss.index_cpu_to_all_gpus(
                        self.index, ngpu=faiss.get_num_gpus()
                    )
                    print("Using gpu")
                else:
                    raise Exception("No Gpu available")

            docs_path = os.path.join(faiss_index_path, "mod_chunks.pkl")
            with open(docs_path, "rb") as f:
                self.docs = pickle.load(f)

    def retrieve(self, query: str = None, k: int = 4, retrieval_type: str = "stuff"):
        query_vector = self.emb_model.encode([query])
        D, I = self.index.search(query_vector, k)
        relevant_docs = [self.docs[i] for i in I[0]]
        # doc_names = [i.metadata['doc_name'] for i in relevant_docs]
        context = [i.page_content for i in relevant_docs]
        context = "\n".join(context)
        return relevant_docs

    def retrieve_batches(self, queries: list = None, k: int = 4):
        query_vectors = self.emb_model.encode(queries)
        D, I = self.index.search(query_vectors, k)
        doc_names = [[self.docs[i] for i in I[j]] for j in range(len(I))]
        return doc_names
