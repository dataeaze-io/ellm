from tqdm import tqdm
from src.backend.non_functional_block.data_pipeline.document.document_dataloader import DocumentDataLoader
import os
import traceback
import ray
from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger


@ray.remote
def process_doc_ray(data_ingestion_config, file, metadata, custom_regulator_name, modify_textdb, file_info, rate_limiter):
    try:
        from src.backend.non_functional_block.data_pipeline.core.data_ingestion import DataIngestion
        if rate_limiter is None:
            raise ValueError("Rate limiter is None.")
        data_ingest = DataIngestion(data_ingestion_config, rate_limiter)
        data_loader = data_ingest.data_loader
        return {
            "file": file,
            "status": "success",
            "result": data_loader.process_single_document(file, metadata, custom_regulator_name, modify_textdb, file_info)
        }
    except Exception as e:
        import traceback
        return {
            "file": file,
            "status": "error",
            "error": str(e),
            "traceback": traceback.format_exc()
        }
    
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
                         vector_db=kwargs["vector_db"],
                         rate_limiter=kwargs.get("rate_limiter", None)
                         )

    def process_single_document(self, file, metadata, custom_regulator_name=None, modify_textdb=False, file_info=None):
        try:
            if os.path.splitext(os.path.basename(file))[0] == metadata["id"]:
                logger.bind(phase="data_ingestion").info(f"Processing file: {file}, metadata id: {metadata['id']}", flush=True)
                file_text = self.statedb_manager.get_file_text(doc_id=metadata['id'])
                logger.bind(phase="data_ingestion").info(f"file_text is None: {file_text is None}", flush=True)
                if file_text is None:
                    with open("textdb_logs.txt", mode="a") as f:
                        f.write(metadata['id']+'\n')
                    return
                if file_info is not None:
                    metadata.update(file_info)

                # TEXTDB prompts
                for prompt_name in self.data_ingestion_config["PROMPTS"]["TEXTDB"]:
                    if self.connector.is_doc_id_processed(str(metadata['id']), "prompt_textdb_checkpoint_file.txt"):
                        logger.bind(phase="data_ingestion").info(f"Document ID {str(metadata['id'])} has already been processed for prompt. Skipping.")
                        break
                    else:
                        if str(metadata["regulator_document_type"]) not in self.data_ingestion_config["REGULATOR_DOC_PROCESS_PROMPT"]:
                            break
                        elif str(metadata["regulator_document_type"]) in self.data_ingestion_config["REGULATOR_DOC_PROCESS_PROMPT"] and prompt_name in self.data_ingestion_config["PROMPTS"]["TEXTDB"]:
                            meta = self.prompt_processor.process_text_prompt(file_text=file_text, metadata=metadata, prompt_name=prompt_name, file_info=file_info)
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

                # GRAPHDB prompts
                for prompt_name in self.data_ingestion_config["PROMPTS"]["GRAPHDB"]:
                    if self.connector.is_doc_id_processed(str(metadata['id']), "graph_checkpoint_file.txt"):
                        logger.bind(phase="data_ingestion").info(f"Document ID {str(metadata['id'])} has already been processed for graphdb. Skipping.")
                    else:
                        if str(metadata["regulator_document_type"]) in self.data_ingestion_config["REGULATOR_DOC_PROCESS_GRAPH_PROMPT"]:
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
                                    logger.bind(phase="data_ingestion").error(f"Error processing GraphDB for document ID {str(metadata['id'])}")
            return f"Processed {metadata['id']}"
        except Exception as ex:
            logger.bind(phase="data_ingestion").error(f"Error processing document {metadata['id']}: {ex}")
            traceback.print_exc()
            raise
            return f"Failed {metadata['id']}: {ex}"
        
    @trace_datapipeline(phase="data_ingestion")
    def run(self, files_to_be_processed, metas_to_be_processed, custom_regulator_name=None, modify_textdb=False, file_info=None, parallel=True):
        try:
            logger.bind(phase="data_ingestion").info("In Regulator Data Loader run method")
            # ray.init(ignore_reinit_error=True, num_cpus=16)

            super().run(files_to_be_processed, metas_to_be_processed, custom_regulator_name, modify_textdb, file_info)
            if not parallel:
                # Sequential: original behavior
                for file, metadata in tqdm(
                        zip(files_to_be_processed, metas_to_be_processed),
                        total=len(files_to_be_processed),
                        desc="Updating textDB for prompt and ingesting data in graphDB",
                ):
                    self.process_single_document(file, metadata, custom_regulator_name, modify_textdb, file_info)
            else:
                # Parallel processing using Ray
                futures = [
                    process_doc_ray.remote(
                        self.data_ingestion_config, file, metadata, custom_regulator_name, modify_textdb, file_info, self.rate_limiter
                    )
                        for file, metadata in zip(files_to_be_processed, metas_to_be_processed)
                    ]
                results = ray.get(futures)

                # Print summary
                for res in results:
                    if res["status"] == "error":
                        logger.bind(phase="data_ingestion").error(f"[FAILED] {res['file']}:\n{res['error']}\n{res['traceback']}")
                    else:
                        logger.bind(phase="data_ingestion").info(f"[OK] {res['file']}: {res['result']}")

                logger.bind(phase="data_ingestion").info("Parallel per-document processing complete:", results)
                ray.shutdown()

        except Exception as e:
            logger.bind(phase="data_ingestion").error(f"An error occurred in the run method:{e}")
            traceback.print_exc()
            raise
