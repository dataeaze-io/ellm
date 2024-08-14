from tqdm import tqdm
from backend.non_functional_block.data_pipeline.document.document_dataloader import DocumentDataLoader

class RegulatorDataLoader(DocumentDataLoader):
    def __init__(
        self,
        **kwargs
    ) -> None:
        self.node_creator = kwargs["node_creator"]
        self.node_resolver = kwargs["node_resolver"]
        self.edge_creator = kwargs["edge_creator"]
        self.prompt_processor = kwargs["prompt_processor"]
        kwargs["connector"].initialize_checkpoint_file("prompt_textdb_checkpoint_file.txt")
        kwargs["connector"].initialize_checkpoint_file("graph_checkpoint_file.txt")
        super().__init__(embedding_model=kwargs["embedding_model"],
                         data_ingestion_config=kwargs["data_ingestion_config"],
                         app_platform_config=kwargs["app_platform_config"],
                         statedb_manager=kwargs["statedb_manager"],
                         connector= kwargs["connector"]
                         )


    # def run(self, files_to_be_processed, metas_to_be_processed):
    #     super().run(files_to_be_processed, metas_to_be_processed)
    #     for file, metadata in tqdm(
    #                 zip(files_to_be_processed, metas_to_be_processed),
    #                 total=len(files_to_be_processed),
    #                 desc="Updating textDB for prompt and ingesting data in graphDB",
    #             ):
    #         print("files path", file, metadata)
    #         for prompt_name in self.data_ingestion_config["PROMPTS"]["TEXTDB"]:
    #             # self.initialize_checkpoint_file("prompt_textdb_checkpoint_file.txt")
    #             if self.connector.is_doc_id_processed(str(metadata['id']), "prompt_textdb_checkpoint_file.txt"):
    #                 print(f"Document ID {str(metadata['id'])} has already been processed. Skipping.")
    #                 # print(f"Document ID {str(metadata['id'])} has already been processed. Skipping.")
    #             else:
    #                 if str(metadata["regulator_document_type"]) not in ["master_directions", "circulars", "master_circulars"]:
    #                     self.connector.mark_doc_id_as_processed(str(metadata['id']), "prompt_textdb_checkpoint_file.txt")
    #                 else:
    #                     meta = self.prompt_processor.process_text_prompt(file_path=file, metadata=metadata, prompt_name=prompt_name)
    #                     if meta is not None:
    #                         self.statedb_manager.update_docmeta(doc_id=str(metadata["id"]), meta=meta, regulator=self.data_ingestion_config["REGULATOR"])
            


    #         for prompt_name in self.data_ingestion_config["PROMPTS"]["GRAPHDB"]:
    #             # self.initialize_checkpoint_file("graph_checkpoint_file.txt")
    #             if self.is_doc_id_processed(str(metadata['id']), "graph_checkpoint_file.txt"):
    #                 pass
    #                 # print(f"Document ID {str(metadata['id'])} has already been processed. Skipping.")
    #             else:
    #                 if str(metadata["regulator_document_type"]) not in ["circulars"]:
    #                     self.connector.mark_doc_id_as_processed(str(metadata['id']), "graph_checkpoint_file.txt")
    #                 else:
    #                     json_data = self.prompt_processor.process_graph_prompt(file_path=file, metadata=metadata, prompt_name=prompt_name)
    #                     if json_data is not None:
    #                         all_queries = self.node_creator.create_node(document_id = metadata["id"])
    #                         resolved_json_data = self.node_resolver.resolve_nodes(json_data=json_data)
    #                         cypher_query = self.edge_creator.create_edges(all_queries=all_queries, json_data=resolved_json_data)
    #                         self.connector.mark_doc_id_as_processed(str(metadata['id']), "graph_checkpoint_file.txt")
    #                         if not cypher_query:
    #                             print(f"No cypher query generated for document with id {metadata['id']}") 

    def run(self, files_to_be_processed, metas_to_be_processed):
        try:
            super().run(files_to_be_processed, metas_to_be_processed)
            for file, metadata in tqdm(
                    zip(files_to_be_processed, metas_to_be_processed),
                    total=len(files_to_be_processed),
                    desc="Updating textDB for prompt and ingesting data in graphDB",
            ):
                print("files path", file, metadata)
                
                try:
                # Processing for TEXTDB prompts
                    for prompt_name in self.data_ingestion_config["PROMPTS"]["TEXTDB"]:
                        # try:
                            if self.connector.is_doc_id_processed(str(metadata['id']), "prompt_textdb_checkpoint_file.txt"):
                                print(f"Document ID {str(metadata['id'])} has already been processed for prompt. Skipping.")
                                break  # Exit the loop if the document is already processed
                            else:
                                if str(metadata["regulator_document_type"]) not in ["master_directions", "circulars", "master_circulars"]:
                                    break  # Exit the loop early since it's not eligible for processing
                                elif str(metadata["regulator_document_type"]) in ["master_directions",  "master_circulars"] and prompt_name in ["create_checklist_prompt", "circular_number"]:
                                    meta = self.prompt_processor.process_text_prompt(file_path=file, metadata=metadata, prompt_name=prompt_name)
                                    if meta is not None:
                                        self.statedb_manager.update_docmeta(doc_id=str(metadata["id"]), meta=meta, regulator=self.data_ingestion_config["REGULATOR"])
                                    else:
                                        raise ValueError("Meta is None after processing text prompt.")
                                elif str(metadata["regulator_document_type"]) =="circulars" and prompt_name in ["action_summary", "circular_number"]:
                                    meta = self.prompt_processor.process_text_prompt(file_path=file, metadata=metadata, prompt_name=prompt_name)
                                    if meta is not None:
                                        self.statedb_manager.update_docmeta(doc_id=str(metadata["id"]), meta=meta, regulator=self.data_ingestion_config["REGULATOR"])
                                    else:
                                        raise ValueError("Meta is None after processing text prompt.")
                                
                    if self.connector.is_doc_id_processed(str(metadata['id']), "prompt_textdb_checkpoint_file.txt"):
                        pass
                    else:
                        self.connector.mark_doc_id_as_processed(str(metadata["id"]), "prompt_textdb_checkpoint_file.txt")
                except Exception as e:
                    print(f"Error processing TEXTDB prompt '{prompt_name}' for document ID {str(metadata['id'])}: {e}")
                    return  # Exit if there is an error

                # Processing for GRAPHDB prompts
                for prompt_name in self.data_ingestion_config["PROMPTS"]["GRAPHDB"]:
                    try:
                        if self.connector.is_doc_id_processed(str(metadata['id']), "graph_checkpoint_file.txt"):
                            print(f"Document ID {str(metadata['id'])} has already been processed for graphdb. Skipping.")
                        else:
                            if str(metadata["regulator_document_type"]) not in ["circulars"]:
                                self.connector.mark_doc_id_as_processed(str(metadata['id']), "graph_checkpoint_file.txt")
                            else:
                                json_data = self.prompt_processor.process_graph_prompt(file_path=file, metadata=metadata, prompt_name=prompt_name)
                                if json_data is not None:
                                    all_queries = self.node_creator.create_node(document_id=metadata["id"])
                                    resolved_json_data = self.node_resolver.resolve_nodes(json_data=json_data)
                                    cypher_query = self.edge_creator.create_edges(all_queries=all_queries, json_data=resolved_json_data)
                                    if not cypher_query:
                                        print(f"No cypher query generated for document with id {metadata['id']}")
                                    if self.connector.is_doc_id_processed(str(metadata['id']), "graph_checkpoint_file.txt"):
                                        pass
                                    else:
                                        self.connector.mark_doc_id_as_processed(str(metadata["id"]), "graph_checkpoint_file.txt")
                    except Exception as e:
                        print(f"Error processing GRAPHDB prompt '{prompt_name}' for document ID {str(metadata['id'])}: {e}")

        except Exception as e:
            print(f"An error occurred in the run method: {e}")

