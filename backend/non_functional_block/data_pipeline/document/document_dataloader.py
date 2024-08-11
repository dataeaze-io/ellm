from tqdm import tqdm
from datasets import Dataset,concatenate_datasets
import concurrent.futures
from langchain_community.vectorstores.opensearch_vector_search import (
    OpenSearchVectorSearch,
)
from backend.non_functional_block.data_pipeline.core.dataloader import \
    DzDataLoader

# from datasets.utils.logging import disable_progress_bar
# disable_progress_bar()

class DocumentDataLoader(DzDataLoader):
    def __init__(
        self,
        embedding_model,
        data_ingestion_config,
        app_platform_config,
        statedb_manager,
        connector
    ) -> None:
        self.landing_folder = str(data_ingestion_config[data_ingestion_config['DESTINATION_TYPE']]['DESTINATION_FOLDER_PATH']+'/'+data_ingestion_config[data_ingestion_config['DESTINATION_TYPE']]['PDF_FOLDER_NAME'])
        self.destination_folder = str(data_ingestion_config[data_ingestion_config['DESTINATION_TYPE']]['DESTINATION_FOLDER_PATH']+'/'+data_ingestion_config[data_ingestion_config['DESTINATION_TYPE']]['PROCESSED_PDF_FOLDER'])
        self.data_ingestion_config = data_ingestion_config
        self.app_platform_config = app_platform_config
        self.embedding_model = embedding_model
        self.statedb_manager = statedb_manager
        self.connector = connector
        connector.initialize_checkpoint_file("textdb_checkpoint_file.txt")
        connector.initialize_checkpoint_file("embedding_checkpoint.txt")

    
    def run(self, files_to_be_processed, metas_to_be_processed):
        for file, metadata in tqdm(
                    zip(files_to_be_processed, metas_to_be_processed),
                    total=len(files_to_be_processed),
                    desc="Ingesting Data in textDB and embedding",
                ):
            print("#$", file, flush=True)
            self.__update_textdb(file ,metadata, self.data_ingestion_config["REGULATOR"])
            self.__ingest_embeddings(doc_id=str(metadata["id"]), embedding_file=self.data_ingestion_config[self.data_ingestion_config['DESTINATION_TYPE']]["EMBEDDING_FOLDER"])
            
        self.__ingest_vectordb()


    def __update_textdb(self, file ,metadata, regulator):
        # self.initialize_checkpoint_file("textdb_checkpoint_file.txt")
        if self.connector.is_doc_id_processed(str(metadata['id']), "textdb_checkpoint_file.txt"):
            print(f"Document ID {str(metadata['id'])} has already been processed. Skipping.")
            return
        self.statedb_manager.insert_data(file ,metadata, regulator)
        # self.mark_doc_id_as_processed(str(metadata['id']), "textdb_checkpoint_file.txt")

    def __ingest_embeddings(self, doc_id, embedding_file):
        try:
            # Check if the document ID has already been processed
            try:
                if self.connector.is_doc_id_processed(doc_id, "embedding_checkpoint.txt"):
                    # Document has been processed, skip further processing
                    return
            except Exception as e:
                raise Exception(f"Failed to check if doc_id {doc_id} is processed: {e}")

            # Retrieve metadata from the database
            try:
                metadatas = self.statedb_manager.get_chunk_text(doc_id=doc_id)
                dataset = Dataset.from_list(metadatas)
            except Exception as e:
                raise Exception(f"Failed to retrieve metadata for doc_id {doc_id}: {e}")

            def process_item(item):
                """Process a single item to get the embedding."""
                try:
                    emb = self.embedding_model.get_embeddings(item["text"])
                    return item["id"], item["text"], emb
                except Exception as e:
                    raise Exception(f"Failed to process item with id {item['id']}: {e}")

            results = {"id": [], "text": [], "embedding": []}

            # Process the items concurrently to get embeddings
            try:
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future_to_item = {executor.submit(process_item, item): item for item in dataset}
                    for future in concurrent.futures.as_completed(future_to_item):
                        item_id, item_text, item_emb = future.result()
                        results["id"].append(item_id)
                        results["text"].append(item_text)
                        results["embedding"].append(item_emb)
            except Exception as e:
                raise Exception(f"Failed during concurrent processing: {e}")

            chunk_dataset = Dataset.from_dict(results)

            # Check if the embedding file already exists
            try:
                if self.connector.file_exist(file=embedding_file):
                    try:
                        # Load existing dataset and merge with new embeddings
                        dataset = self.connector.get_embedding(embedding_file)
                        dataset = Dataset.from_dict(dataset.to_dict())
                        merged_dataset = concatenate_datasets([dataset, chunk_dataset])
                        self.connector.save_embeddings(dataset=merged_dataset)
                    except Exception as e:
                        raise Exception(f"Failed to merge and save embeddings for file {embedding_file}: {e}")
                else:
                    try:
                        # Save new embeddings directly
                        self.connector.save_embeddings(dataset=chunk_dataset)
                    except Exception as e:
                        raise Exception(f"Failed to save new embeddings for file {embedding_file}: {e}")
            except Exception as e:
                raise Exception(f"Failed to check or save embeddings for file {embedding_file}: {e}")

            # Mark the document ID as processed
            try:
                self.connector.mark_doc_id_as_processed(doc_id, "embedding_checkpoint.txt")
            except Exception as e:
                raise Exception(f"Failed to mark doc_id {doc_id} as processed: {e}")

        except Exception as e:
            # General exception handler for unexpected errors
            print(f"An error occurred during embedding ingestion for doc_id {doc_id}: {e}")
            raise


    # def __ingest_embeddings(self, doc_id, embedding_file):
    #     # self.initialize_checkpoint_file(checkpoint_file)
    #     if self.is_doc_id_processed(doc_id, "embedding_checkpoint.txt"):
    #         # print(f"Document ID {doc_id} has already been processed. Skipping.")
    #         return
    #     metadatas = self.statedb_manager.get_chunk_text(doc_id=doc_id)
    #     dataset = Dataset.from_list(metadatas)

    #     def process_item(item):
    #         """Process a single item to get the embedding."""
    #         emb = self.embedding_model.get_embeddings(item["text"])
    #         return item["id"], item["text"], emb
            
    #     results = {"id": [], "text": [], "embedding": []}
            

    #     with concurrent.futures.ThreadPoolExecutor() as executor:
    #         future_to_item = {executor.submit(process_item, item): item for item in dataset}
    #         for future in concurrent.futures.as_completed(future_to_item):
    #             item_id, item_text, item_emb = future.result()
    #             results["id"].append(item_id)
    #             results["text"].append(item_text)
    #             results["embedding"].append(item_emb)

    #     chunk_dataset = Dataset.from_dict(results)
        
    #     if self.connector.file_exist(file=embedding_file):
    #         chunk_dataset = Dataset.from_dict(chunk_dataset.to_dict())
    #         dataset = self.connector.get_embedding(embedding_file)
    #         dataset = Dataset.from_dict(dataset.to_dict())
    #         merged_dataset = concatenate_datasets([dataset, chunk_dataset])
    #         self.connector.save_embeddings(dataset=merged_dataset)
    #         # merged_dataset.save_to_disk(embedding_file)
    #     else:
    #         self.connector.save_embeddings(dataset=chunk_dataset)
    #         # chunk_dataset.save_to_disk(embedding_file)

    #     # self.mark_doc_id_as_processed(doc_id, checkpoint_file)


    def __ingest_vectordb(self):
        print("in vector ingestion:")
        dataset = self.connector.get_embedding(self.data_ingestion_config[self.data_ingestion_config['DESTINATION_TYPE']]['EMBEDDING_FOLDER'])
        temp_id = [{"id": i} for i in dataset['id']]
        temp_text = dataset['text']
        temp_embedding = dataset['embedding']
        index_name = str(self.data_ingestion_config["REGULATOR"]).lower() + '_index'

        vectordb = OpenSearchVectorSearch(
                                opensearch_url=str(self.app_platform_config["VECTOR"]["OPENSEARCH_URL"]),
                                index_name=index_name,
                                embedding_function=self.embedding_model,
                                use_ssl = False,
                                verify_certs = False,
                                bulk_size= 1000000,
                                timeout = 100000,
                                engine='faiss')
        
        if vectordb.client.indices.exists(index=index_name):
            vectordb.client.indices.delete(index=index_name)
            vectordb = OpenSearchVectorSearch(
                                opensearch_url=str(self.app_platform_config["VECTOR"]["OPENSEARCH_URL"]),
                                index_name=index_name,
                                embedding_function=self.embedding_model,
                                use_ssl = False,
                                verify_certs = False,
                                bulk_size= 1000000,
                                timeout = 100000,
                                engine='faiss')
            
        vectordb.from_embeddings(opensearch_url=str(self.app_platform_config["VECTOR"]["OPENSEARCH_URL"]),
                         embeddings=temp_embedding,
                         texts=temp_text,
                         metadatas=temp_id,
                         embedding=self.embedding_model,
                         bulk_size=1000000,
                         verify_certs = False,
                         index_name = index_name,
                         timeout = 1000000,
                         engine = 'faiss'
                         )
        print("vectorDB created successfully!!",index_name)
