"""A class for interacting with the Azure Search Vector Database."""
from __future__ import annotations

import json
from tqdm import tqdm
from src.backend.core.mixin_text_connection import MixinTestConnection
from src.backend.core.vectordb import AbstractVectorDB
from src.backend.utils.tracer import trace_datapipeline

from langchain_community.vectorstores.azuresearch import AzureSearch

from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import HttpResponseError
from azure.search.documents.indexes import SearchIndexClient

from azure.search.documents.indexes.models import (  
    SearchFieldDataType,  
    SimpleField,  
    SearchableField,  
    SearchIndex,
    SearchField,  
    VectorSearch,
    VectorSearchProfile,
    # HnswAlgorithmConfiguration
    ExhaustiveKnnAlgorithmConfiguration
) 
from pathlib import Path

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
        credential = AzureKeyCredential(azure_search_key)
        self.client = SearchIndexClient(azure_search_endpoint, credential)
        index_list = [i.replace(" ","_") for i in index_list]
        print("index_list", index_list, flush=True)
        for index in index_list:
            if not self.check_index_exists(index):
                self.create_index(index_name=index)
            else:
                pass
        
        self.vectordb_list = []
        # index_list = ['sebi_test1_index']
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

    # def query_similarity_search_with_score(self:DzAzureSearch,\
    #     query:str,k:int=4, browse:bool=False) -> list:
    #     """Execute a similarity search query with scores.

    #     Args:
    #     ----
    #         query (str): The query for which similarity search needs to be performed.
    #         k (int): The number of results to return.

    #     Returns:
    #     -------
    #         list: A list of documents with scores.

    #     """
    #     # return self.vector_search_with_score(query=query,k=k)
    #     all_results = []
    #     for vectordb in self.vectordb_list:
    #         # print(query,flush=True)
    #         temp_result = vectordb.vector_search_with_score(query=query,k=k)
    #         for i in temp_result:
    #             all_results.append(i)

    #     if len(self.vectordb_list) > 1:
    #         sorted_results = sorted(all_results , key=lambda x: (-x[1], x[0].get("metadata", {}).get("id", "")))
    #         # sorted_results
    #         if not browse:
    #             selected_results = sorted_results[0:k]
    #         else:
    #             selected_results = sorted_results
    #     else:
    #         selected_results = all_results
    #     # print("all_result:",all_results,flush=True)
    #     # print("vectordb_list",self.vectordb_list,flush=True)
    #     return selected_results
    
    def query_similarity_search_with_score(
        self: DzAzureSearch,
        query: str,
        k: int = 4,
        browse: bool = False,
        threshold: float = 0.6
    ) -> list:
        """
        Execute a similarity search query with relevance scores and optional threshold filtering.

        Args:
        ----
            query (str): The query for which similarity search needs to be performed.
            k (int): The number of results to return.
            browse (bool): If True, returns all results instead of top-k.
            threshold (float): Minimum relevance score to include in results (0–1 scale).

        Returns:
        -------
            list: A list of (Document, relevance_score) tuples that meet the threshold criteria.
        """
        all_results = []

        for vectordb in self.vectordb_list:
            # Perform similarity search with relevance scores
            temp_results = vectordb.similarity_search_with_relevance_scores(query=query, k=k)
            for doc, score in temp_results:
                print(f"Doc ID: {doc.metadata.get('id')} | Score: {score}", flush=True)


            # Filter by threshold
            # filtered_results = [(doc, score) for doc, score in temp_results if score >= threshold]
            effective_threshold = min(threshold, max([s for _, s in temp_results]) * 0.95)
            filtered_results = [(doc, score) for doc, score in temp_results if score >= effective_threshold]

            all_results.extend(filtered_results)

        if not all_results:
            return []  # No results above threshold

        # If multiple vector DBs, sort and trim results
        if len(self.vectordb_list) > 1:
            sorted_results = sorted(
                all_results,
                key=lambda x: (-x[1], x[0].metadata.get("id", ""))
            )

            selected_results = sorted_results if browse else sorted_results[:k]
        else:
            selected_results = all_results if browse else all_results[:k]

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

    @trace_datapipeline(phase="data_ingestion")
    def update_vectordb_using_embedidngs(self:DzAzureSearch,regulator_name:str, dataset, batch_size:int=2000) -> None:
            
        index_name = f"{regulator_name.lower()}_index"
        temp_vectordb = AzureSearch(azure_search_endpoint=self.azure_search_endpoint,
                                azure_search_key=self.azure_search_key,
                                index_name=index_name,
                                embedding_function=self.embedding_model,
                                semantic_configuration_name="default")
        data = range(len(dataset))
        num_batches = len(data) // batch_size + (1 if len(data) % batch_size > 0 else 0)
        for i in tqdm(range(num_batches), desc= 'ingesting in index'):
            batch_start = i * batch_size
            batch_end = min((i + 1) * batch_size, len(data))
            temp_emb = list(dataset[batch_start:batch_end]['embedding'])
            temp_metadata = [{"id": i} for i in dataset[batch_start:batch_end]['id']]
            temp_text = list(dataset[batch_start:batch_end]['text'])
            temp_id = list(dataset[batch_start:batch_end]['id'])

            temp_vectordb.add_embeddings(keys= temp_id,
                            text_embeddings=list(zip(temp_text, temp_emb)),
                        metadatas=temp_metadata,
                            )
        
        # temp_vectordb.add_embeddings(keys= ids,
        #                     text_embeddings=list(zip(text, embeddings)),
        #             metadatas=metadata,
        #                 )
        print(f'Data updated in {index_name} in vectordb.')
    
    def create_index(self,index_name):
        
        fields = [
        SimpleField(name="id", type=SearchFieldDataType.String, key=True, sortable=True, filterable=True, facetable=True),
        SearchableField(name="metadata", type=SearchFieldDataType.String, sortable=True, filterable=True, facetable=True),
        SearchableField(name="content", type=SearchFieldDataType.String),
        SearchField(name="content_vector", type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                    searchable=True, vector_search_dimensions=1536, vector_search_profile_name="my-vector-config"),
        ]
        vector_search = VectorSearch(
            profiles=[VectorSearchProfile(name="my-vector-config", algorithm_configuration_name="my-algorithms-config")],
        #     algorithms=[HnswAlgorithmConfiguration(name="my-algorithms-config")],
            algorithms=[ExhaustiveKnnAlgorithmConfiguration(name="my-algorithms-config")],
        )

        index = SearchIndex(name=index_name, fields=fields, vector_search=vector_search)
        self.client.create_or_update_index(index)
        
        print("Index_created")


    def check_index_exists(self,index_name):
        # Function to check if an index exists
        # def check_index(self,index_name):
        try:
            # Try to get the index
            self.client.get_index(index_name)
            return True
        except HttpResponseError as e:
            if e.status_code == 404:
                return False
            raise  # Re-raise other exceptions

        # Check if the index exists
        # index_exists = self.check_index(index_name)

        # if index_exists:
        #     print(f"Index '{index_name}' exists.")
        # else:
        #     print(f"Index '{index_name}' does not exist.")
        
    def update_vectordb_using_texts(self:DzAzureSearch,regulator_name:str,ids:list,text:list,metadata:list):
        index_name = f"{regulator_name.lower()}_index"
        temp_vectordb = AzureSearch(azure_search_endpoint=self.azure_search_endpoint,
                                azure_search_key=self.azure_search_key,
                                index_name=index_name,
                                embedding_function=self.embedding_model,
                                semantic_configuration_name="default")
        temp_vectordb.add_texts(texts=text,embedding=self.embedding_model,metadatas=metadata,keys=ids)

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

    @trace_datapipeline(phase="data_ingestion")
    def check_id_exists(self, ids_list, regulator_name):
        # ids_list should be the chunk IDs not the docIds.
        print("Checking Vector ingestion health....", flush=True)
        failed_list = []
        succeeded_list = []
        if isinstance(ids_list, list):
            all_doc_ids_ingested = ids_list
        else:
            ingested_ids_path = Path(ids_list)
            all_doc_ids_ingested = ingested_ids_path.read_text().strip().split("\n")

        temp_vectordb = AzureSearch(azure_search_endpoint=self.azure_search_endpoint,
                                azure_search_key=self.azure_search_key,
                                index_name=f"{regulator_name.lower()}_index",
                                embedding_function=self.embedding_model,
                                semantic_configuration_name="default")
        
        for doc_id in tqdm(all_doc_ids_ingested, total=len(all_doc_ids_ingested)):
            try:
                temp_vectordb.client.get_document(key=doc_id)
                succeeded_list.append(doc_id)
            except Exception:
                failed_list.append(doc_id)

        final_dict = {'failed_ids':failed_list, 'failed_count':len(failed_list), 'successful_documents':succeeded_list,'success_count':len(succeeded_list)}

        return final_dict
    
