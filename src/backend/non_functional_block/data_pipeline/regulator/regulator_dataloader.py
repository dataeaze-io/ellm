from tqdm import tqdm
from src.backend.non_functional_block.data_pipeline.document.document_dataloader import DocumentDataLoader
import os

from src.backend.utils.tracer import trace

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
                         connector= kwargs["connector"],
                         vector_db=kwargs["vector_db"]
                         )

    @trace
    def run(self, files_to_be_processed, metas_to_be_processed, custom_regulator_name=None, modify_textdb=False, file_info=None):
        try:
            super().run(files_to_be_processed, metas_to_be_processed, custom_regulator_name, modify_textdb, file_info)
            if self.data_ingestion_config["INGEST_ONLY_TEXTDB"].strip().lower() != "true":
                for file, metadata in tqdm(
                        zip(files_to_be_processed, metas_to_be_processed),
                        total=len(files_to_be_processed),
                        desc="Updating textDB for prompt and ingesting data in graphDB",
                ):
                    print("files path", file, metadata)
                    if os.path.splitext(os.path.basename(file))[0] == metadata["id"]:
                        try:
                            file_text = self.statedb_manager.get_file_text(doc_id = metadata['id'])
                            if file_text is None:
                                with open("textdb_logs.txt", mode="a") as f:
                                    f.write(metadata['id']+'\n')
                                continue

                            if file_info is not None:
                                metadata.update(file_info)

                        # Processing for TEXTDB prompts
                            for prompt_name in self.data_ingestion_config["PROMPTS"]["TEXTDB"]:
                                # try:
                                    if self.connector.is_doc_id_processed(str(metadata['id']), "prompt_textdb_checkpoint_file.txt"):
                                        print(f"Document ID {str(metadata['id'])} has already been processed for prompt. Skipping.")
                                        break
                                    else:
                                        if str(metadata["regulator_document_type"]) not in self.data_ingestion_config["REGULATOR_DOC_PROCESS_PROMPT"]:#["master_directions", "circulars", "master_circulars","notifications","upload_doc"]:
                                            break
                                        elif str(metadata["regulator_document_type"]) in self.data_ingestion_config["REGULATOR_DOC_PROCESS_PROMPT"] and prompt_name in self.data_ingestion_config["PROMPTS"]["TEXTDB"]:
                                            meta = self.prompt_processor.process_text_prompt(file_text=file_text, metadata=metadata, prompt_name=prompt_name,file_info=file_info)
                                            if meta is not None:
                                                if self.data_ingestion_config["CUSTOM_REGULATOR"].strip().lower() == "true" and custom_regulator_name is not None:
                                                    for entry in meta:
                                                        self.statedb_manager.update_docmeta(doc_id=str(metadata["id"]), meta=entry, regulator=custom_regulator_name)
                                                else:
                                                    for entry in meta:
                                                        self.statedb_manager.update_docmeta(doc_id=str(metadata["id"]), meta=entry, regulator=self.data_ingestion_config["REGULATOR"])
                                            else:
                                                raise ValueError("Meta is None after processing text prompt.")
                                        elif str(metadata["regulator_document_type"]) in ["circulars", "notifications"] and prompt_name in ["action_summary", "circular_number"]:
                                            meta = self.prompt_processor.process_text_prompt(file_text=file_text, metadata=metadata, prompt_name=prompt_name)
                                            if meta is not None:
                                                self.statedb_manager.update_docmeta(doc_id=str(metadata["id"]), meta=meta, regulator=self.data_ingestion_config["REGULATOR"])
                                            else:
                                                raise ValueError("Meta is None after processing text prompt.")
                                        
                            if self.connector.is_doc_id_processed(str(metadata['id']), "prompt_textdb_checkpoint_file.txt"):
                                pass
                            else:
                                self.connector.mark_doc_id_as_processed(str(metadata["id"]), "prompt_textdb_checkpoint_file.txt")
                        except Exception:
                            print(f"Error processing TEXTDB prompt '{prompt_name}' for document ID {str(metadata['id'])}:")

                        # Processing for GRAPHDB prompts
                        for prompt_name in self.data_ingestion_config["PROMPTS"]["GRAPHDB"]:
                            try:
                                if self.connector.is_doc_id_processed(str(metadata['id']), "graph_checkpoint_file.txt"):
                                    print(f"Document ID {str(metadata['id'])} has already been processed for graphdb. Skipping.")
                                else:
                                    if str(metadata["regulator_document_type"]) not in ["circulars"]:
                                        self.connector.mark_doc_id_as_processed(str(metadata['id']), "graph_checkpoint_file.txt")
                                    else:
                                        json_data = self.prompt_processor.process_graph_prompt(file_text=file_text, metadata=metadata, prompt_name=prompt_name)
                                        if json_data is not None:
                                            try:
                                                all_queries = self.node_creator.create_node(document_id=metadata["id"])
                                                resolved_json_data = self.node_resolver.resolve_nodes(json_data=json_data)
                                                cypher_query = self.edge_creator.create_edges(all_queries=all_queries, json_data=resolved_json_data)
                                                if not cypher_query:
                                                    print(f"No cypher query generated for document with id {metadata['id']}")
                                                if self.connector.is_doc_id_processed(str(metadata['id']), "graph_checkpoint_file.txt"):
                                                    pass
                                                else:
                                                    self.connector.mark_doc_id_as_processed(str(metadata["id"]), "graph_checkpoint_file.txt")
                                            except Exception:
                                                print(f"Error proessing GraphDB for document ID {str(metadata['id'])}")
                            except Exception:
                                print(f"Error processing GRAPHDB prompt '{prompt_name}' for document ID {str(metadata['id'])}")

        except Exception:
            print("An error occurred in the run method:")

