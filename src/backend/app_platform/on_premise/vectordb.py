
import logging

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_community.vectorstores.opensearch_vector_search import (
    OpenSearchVectorSearch,
)
from opensearchpy import RequestsHttpConnection
from tqdm import tqdm

from src.backend.core.mixin_text_connection import MixinTestConnection
from src.backend.core.vectordb import AbstractVectorDB


class DzFaiss(AbstractVectorDB,MixinTestConnection,FAISS):
    """A class for interacting with the FAISS vector search engine.
class DzFaiss(AbstractVectorDB,MixinTestConnection,FAISS):
    """A class for interacting with the FAISS vector search engine.

    This class inherits from AbstractVectorDB for general vector database functionality,
    MixinTestConnection for testing connection to \
        the database, and FAISS for interfacing
    with the FAISS vector search engine.
    MixinTestConnection for testing connection to \
        the database, and FAISS for interfacing
    with the FAISS vector search engine.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters.
        embeddings (callable): A model for generating.
        config (dict): A dictionary containing configuration parameters.
        embeddings (callable): A model for generating.

    Attributes:
    ----------
        None

    Methods:
    -------
    __init__: Initializes the DzFaiss instance with the provided configuration.
    query_similarity_search_with_score: Executes a similarity search query with scores.
    test_connection: Tests the connection to the FAISS vector search engine.
    __init__: Initializes the DzFaiss instance with the provided configuration.
    query_similarity_search_with_score: Executes a similarity search query with scores.
    test_connection: Tests the connection to the FAISS vector search engine.

    """

    def __init__(self, config: dict,embedding, index_list:list) -> None:
        # print(embedding, type(embedding))
        self.config = config 
        self._embeddings = embedding
        print(type(embedding))
        self._dimension = self.config["VECTOR"]["EMBEDDING_DIMENSION"] 
        
        try:
            # if index_name is None:
            index_name = config["VECTOR"]["INDEX_NAME"]
            # else:
                # index_name = index_name
            super().__init__(opensearch_url=self.config["VECTOR"]["OPENSEARCH_ENDPOINT"],
                            index_name=index_name,
                            embedding_function=embedding,
                            connection_class = RequestsHttpConnection,
                            verify_certs = False,
                            bulk_size=self.config["VECTOR"]["BULK_SIZE"],
                            # timeout=60,
                            http_auth=(self.config["VECTOR"]["HTTP_AUTH_USERNAME"], self.config["VECTOR"]["HTTP_AUTH_PASSWORD"]),)


        except Exception:
            logging.exception("Exception in DzBedrockChat:")

    def query_from_documents(self,pdf_path:str, embedding_model:callable)-> any:
        """Query documents from a PDF file.

        Args:
        ----
        self (DzOpenSearchVectorSearch): Instance of the DzOpenSearchVectorSearch class.
        pdf_path (str): Path to the PDF file.
        embedding_model (YourEmbeddingModelType): The embedding model to use.

        Returns:
        -------
        Union[YourResultType, bool]: Query result if successful, False otherwise.

        """
        try:
            loader = PyMuPDFLoader(pdf_path)
            text_splitter = RecursiveCharacterTextSplitter\
                .from_tiktoken_encoder(chunk_size = self.config["VECTOR"]["CHUNK_SIZE"], chunk_overlap = self.config["VECTOR"]["CHUNK_OVERLAP"])
            documents = loader.load()
            chunks = text_splitter.split_documents(documents)
            return self.from_documents(chunks, embedding_model,\
                index_name=self.config["VECTOR"]["CIRCULAR_INDEX"],opensearch_url=\
                    self.config["VECTOR"]["OPENSEARCH_URL"])
        except Exception:
            logging.exception("Exception in query_from_documents of DzBedrockChat:")
            return False

    def query_similarity_search_with_score(self:DzFaiss,query: str,k: int = 4) -> list:
    def query_similarity_search_with_score(self:DzFaiss,query: str,k: int = 4) -> list:
        """Execute a similarity search query with scores.

        Args:
        ----
        query (str): The query for which similarity search needs to be performed.
        k (int, optional): The number of results to return. Defaults to 4.
        query (str): The query for which similarity search needs to be performed.
        k (int, optional): The number of results to return. Defaults to 4.

        Returns:
        -------
            list: A list of documents with scores.

        """
        try:
            print("!!!!!!",query, flush=True)
            return self.similarity_search_with_score(query, k)
        except Exception:
            logging.exception\
                ("Exception in query_similarity_search_with_score of DzBedrockChat:")
            return False

    def test_connection(self) -> bool:
        """Test the connection to the OpenSearch Vector Search service.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        try:
            return bool(self.query_similarity_search_with_score("what is credit card?", k=1))
        except Exception:
            logging.exception("Exception in test_connection of DzBedrockChat:")
            return False

    def update_vectordb(self,texts:list,metadata:list,bulk_size:int=200000)-> None:
        """Update texts and metadata to the OpenSearch Vector Search Database.

        Returns
        -------
            None.

        """
        try:
            self.add_texts(
                texts=texts,
                metadatas=metadata,
                bulk_size=bulk_size,
            )
        except Exception:
            logging.exception("Exception in update_vectordb of DzBedrockChat:")
            return False
    
    def get_sub_dataset(self,doc_ids:list,regulator_name)->list:
        
        """Create the subset of dataset for given ids."""
        
        query = {
            "query": {
                "ids": {
                    "values": doc_ids
                }
            },
            "size": len(doc_ids)
        }
        index_name = regulator_name + "_index"
        
        vectordb_results = self.client.search(index=index_name,body=query)
        
        # print(vectordb_results['hits'],flush=True)
        subset_embeddings = [vectordb_results['hits']['hits'][i]['_source']['vector_field'] for i in range(len(vectordb_results))]
        subset_text = [vectordb_results['hits']['hits'][i]['_source']['text'] for i in range(len(vectordb_results))]
        subset_metadata = [vectordb_results['hits']['hits'][i]['_source']['metadata'] for i in range(len(vectordb_results))]
        
        return subset_embeddings,subset_text,subset_metadata

    def update_vectordb_using_embedidngs(self,regulator_name:str, dataset, batch_size:int=2000) -> None:
            
        index_name = f"{regulator_name.lower()}_index"
        print("Index Name : ",index_name, flush=True)
        if not self.index_exists(index_name):
            self.create_index(dimension=self._dimension,index_name=index_name)
        temp_vectordb = OpenSearchVectorSearch(opensearch_url= self.config["VECTOR"]["OPENSEARCH_ENDPOINT"],
                            index_name=index_name,
                            embedding_function=self._embeddings,
                            connection_class = RequestsHttpConnection,
                            verify_certs = False,
                            bulk_size=100000,
                            http_auth=(self.config["VECTOR"]["HTTP_AUTH_USERNAME"], self.config["VECTOR"]["HTTP_AUTH_PASSWORD"]))
        data = range(len(dataset))
        num_batches = len(data) // batch_size + (1 if len(data) % batch_size > 0 else 0)
        for i in tqdm(range(num_batches), desc= 'ingesting in index'):
            batch_start = i * batch_size
            batch_end = min((i + 1) * batch_size, len(data))
            temp_emb = list(dataset[batch_start:batch_end]['embedding'])
            temp_metadata = [{"id": i} for i in dataset[batch_start:batch_end]['id']]
            temp_text = list(dataset[batch_start:batch_end]['text'])
            temp_id = list(dataset[batch_start:batch_end]['id'])
            print(temp_id)

            temp_vectordb.add_embeddings(keys= temp_id,
                            text_embeddings=list(zip(temp_text, temp_emb)),
                        metadatas=temp_metadata, bulk_size=10000
                            )
        
        # temp_vectordb.add_embeddings(keys= ids,
        #                     text_embeddings=list(zip(text, embeddings)),
        #             metadatas=metadata,
        #                 )
        print(f'Data updated in {index_name} in vectordb.')
    