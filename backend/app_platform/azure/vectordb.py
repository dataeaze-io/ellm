"""A class for interacting with the Azure Search Vector Database."""
from __future__ import annotations

import json

from langchain_community.vectorstores.azuresearch import AzureSearch

from backend.core.mixin_text_connection import MixinTestConnection
from backend.core.vectordb import AbstractVectorDB


class DzAzureSearch(AbstractVectorDB,MixinTestConnection,AzureSearch):
    """A class for interacting with the Azure Search Vector Database.

    This class inherits from AbstractVectorDB for general vector database functionality,
    MixinTestConnection for testing connection to the database, and AzureSearch for
    interfacing with the Azure Search Vector Database.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'VECTOR', 'INDEX_NAME', 'AZURE_SEARCH_ENDPOINT',\
                and 'AZURE_SEARCH_KEY'
            necessary for initializing the AzureSearch instance.
        embedding (callable): A function for generating embeddings.

    Attributes:
    ----------
        None

    Methods:
    -------
        __init__: Initializes the DzAzureSearch instance with the\
            provided configuration. query_similarity_search_with_score: \
            Executes a similarity search query with scores.
        test_connection: Tests the connection to the Azure Search Vector Database.

    """

    def __init__(self: DzAzureSearch,config: dict,embedding: callable, index_list:list) -> None:

        platform_name  = config["PLATFORM"]

        # index_name = config["VECTOR"]["INDEX_NAME"]
        azure_search_endpoint = config["VECTOR"]["AZURE_SEARCH_ENDPOINT"]
        azure_search_key = config[platform_name]["AZURE_SEARCH_KEY"]
        
        self.azure_search_endpoint = azure_search_endpoint
        self.azure_search_key = azure_search_key
        self.embedding_model = embedding
        
        self.vectordb_list = []
        # index_list = ['rbi_index','sebi_index']
        for i in index_list:
        # index_name = ['rbi_index','sebi_index']
            azure_search_endpoint = azure_search_endpoint
            azure_search_key = azure_search_key
            vectordb = AzureSearch(azure_search_endpoint=azure_search_endpoint,
                                azure_search_key=azure_search_key,
                                index_name=i,
                                embedding_function=embedding,
                                semantic_configuration_name="default")
            self.vectordb_list.append(vectordb)

    def query_similarity_search_with_score(self:DzAzureSearch,\
        query:str,k:int=4) -> list:
        """Execute a similarity search query with scores.

        Args:
        ----
            query (str): The query for which similarity search needs to be performed.
            k (int): The number of results to return.

        Returns:
        -------
            list: A list of documents with scores.

        """
        # return self.vector_search_with_score(query=query,k=k)
        all_results = []
        for vectordb in self.vectordb_list:
            # print(query,flush=True)
            temp_result = vectordb.vector_search_with_score(query=query,k=k)
            for i in temp_result:
                all_results.append(i)

        if len(self.vectordb_list) > 1:
            sorted_results = sorted(all_results , key=lambda x: x[1], reverse=True)
            # sorted_results
            selected_results = sorted_results[0:4]
        else:
            selected_results = all_results
        # print("all_result:",all_results,flush=True)
        # print("vectordb_list",self.vectordb_list,flush=True)
        return selected_results
    
    

    def test_connection(self:DzAzureSearch) -> bool:
        """Test the connection to the Azure Search Vector Database.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        return bool(self.vectordb_list[0].vector_search_with_score("what \
            is credit card?", k=1))

    def update_vectordb(self: AbstractVectorDB) -> None:
        pass


    def get_sub_dataset(self:DzAzureSearch,doc_ids:list,regulator_name:str)->list:
        
        """Create the subset of dataset for given ids.

        """
        
        subset_embeddings = []
        subset_text = []
        subset_metadata = []
        print( 11111111111111111,flush=True)
        subset_vectordb = AzureSearch(azure_search_endpoint=self.azure_search_endpoint,
                                azure_search_key=self.azure_search_key,
                                index_name=f"{regulator_name.lower()}_index",
                                embedding_function=self.embedding_model,
                                semantic_configuration_name="default")
        print("***********",flush=True)
        for ids in doc_ids:
            results = subset_vectordb.client.get_document(key=ids)
            subset_text.append(results['content'])
            subset_embeddings.append(results['content_vector'])
            subset_metadata.append(json.loads(results['metadata']))
            print("in vector db....",flush=True)                        
        return subset_embeddings,subset_text,subset_metadata
    
