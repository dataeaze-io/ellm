from src.backend.non_functional_block.data_pipeline.regulator.regulator_generic_prompt_processor import RegulatorGenericPromptProcessor
import json
from src.backend.utils.tracer import trace_datapipeline

class IrdaiPromptProcessor(RegulatorGenericPromptProcessor):
    def __init__(self,config, general_config, generator, prompts, connector, statedb_manager, text_db) -> None:
        super().__init__(config=config, general_config=general_config, generator=generator, prompts=prompts, connector=connector, statedb_manager=statedb_manager, text_db=text_db)

    @trace_datapipeline(phase="data_ingestion")
    def process_text_prompt(self, file_text, metadata, prompt_name, file_info=None):
        response = super().process_text_prompt(file_text, metadata, prompt_name, file_info)
        try:
            if str(metadata["regulator_document_type"]) in self.config["REGULATOR_DOC_PROCESS_PROMPT"] and response is None:
                if prompt_name == "circular_number_subject_date_prompt":
                    result = self.statedb_manager.text_db.execute_query(f"select meta->>'subject' as subject, meta->>'circular_number' as circular_number, meta->>'date' as date from docmeta where id='{metadata['id']}';")
                    try:
                        if any(value == 'NA' for value in result[0].values()):
                            prompt_template = self._get_text_prompt(prompt_name)
                            pdf_text = self.statedb_manager.get_first_two_page_text(doc_id = metadata['id'])
                            json_obj = self._generate_json(pdf_text, prompt_template)
                            json_obj = json.loads(json_obj)

                            for key, value in result[0].items():
                                if value == 'NA':
                                    result[0][key] = json_obj.get(key)          
                            cn_json_obj = self._process_circular_number_response(response=result[0].get("circular_number"))
                            final_json_obj = result[0] | cn_json_obj
                            return (final_json_obj,)
                        else:
                            cn_json_obj = self._process_circular_number_response(response=result[0].get("circular_number"))
                            final_json_obj = result[0] | cn_json_obj
                            return (final_json_obj,)
                    except Exception:
                        print("Error occured in irdai process circular_number_subject_date_prompt:")
            return response
        except Exception:
            print("Error occured in irdai process text prompt")
