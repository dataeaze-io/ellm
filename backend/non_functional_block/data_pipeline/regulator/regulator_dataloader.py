from tqdm import tqdm
import fitz
from backend.non_functional_block.data_pipeline.document.document_dataloader import DocumentDataLoader
import os

class RegulatorDataLoader(DocumentDataLoader):
    def __init__(
        self,
        **kwargs
    ) -> None:
        self.node_creator = kwargs["node_creator"]
        self.node_resolver = kwargs["node_resolver"]
        self.edge_creator = kwargs["edge_creator"]
        self.prompt_processor = kwargs["prompt_processor"]
        super().__init__(embedding_model=kwargs["embedding_model"],
                         data_ingestion_config=kwargs["data_ingestion_config"],
                         app_platform_config=kwargs["app_platform_config"],
                         statedb_manager=kwargs["statedb_manager"]
                         )


    def run(self, files_to_be_processed, metas_to_be_processed):
        super().run(files_to_be_processed, metas_to_be_processed)
        for file, metadata in tqdm(
                    zip(files_to_be_processed, metas_to_be_processed),
                    total=len(files_to_be_processed),
                    desc="Updating textDB for prompt and ingesting data in graphDB",
                ):
            print("files path", file, metadata)
            for prompt_name in self.data_ingestion_config["PROMPTS"]["TEXTDB"]:
                self.initialize_checkpoint_file("prompt_textdb_checkpoint_file.txt")
                if self.is_doc_id_processed(str(metadata['id']), "prompt_textdb_checkpoint_file.txt"):
                    pass
                    # print(f"Document ID {str(metadata['id'])} has already been processed. Skipping.")
                else:
                    meta = self.prompt_processor.process_text_prompt(file_path=file, metadata=metadata, prompt_name=prompt_name)
                    if meta is not None:
                        self.statedb_manager.update_docmeta(doc_id=str(metadata["id"]), meta=meta, regulator=self.data_ingestion_config["REGULATOR"])
                    # else:
                    #     self.statedb_manager.update_docmeta(doc_id=str(metadata["id"]), meta=meta, regulator=self.data_ingestion_config["REGULATOR"])
                    #     self.mark_doc_id_as_processed(str(metadata['id']), "prompt_textdb_checkpoint_file.txt")
            self.mark_doc_id_as_processed(str(metadata['id']), "prompt_textdb_checkpoint_file.txt")


            for prompt_name in self.data_ingestion_config["PROMPTS"]["GRAPHDB"]:
                self.initialize_checkpoint_file("graph_checkpoint_file.txt")
                if self.is_doc_id_processed(str(metadata['id']), "graph_checkpoint_file.txt"):
                    pass
                    # print(f"Document ID {str(metadata['id'])} has already been processed. Skipping.")
                else:
                    json_data = self.prompt_processor.process_graph_prompt(file_path=file, metadata=metadata, prompt_name=prompt_name)
                    if json_data is not None:
                        all_queries = self.node_creator.create_node(document_id = metadata["id"])
                        resolved_json_data = self.node_resolver.resolve_nodes(json_data=json_data)
                        cypher_query = self.edge_creator.create_edges(all_queries=all_queries, json_data=resolved_json_data)

                        if not cypher_query:
                            print(f"No cypher query generated for document with id {metadata['id']}") 

            self.mark_doc_id_as_processed(str(metadata['id']), "graph_checkpoint_file.txt")

