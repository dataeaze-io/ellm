from src.backend.non_functional_block.data_pipeline.regulator.regulator_generic_prompt_processor import RegulatorGenericPromptProcessor
import json
class NpciPromptProcessor(RegulatorGenericPromptProcessor):
    def __init__(self,config, general_config, generator, prompts, connector, statedb_manager, text_db) -> None:
        super().__init__(config=config, general_config=general_config, generator=generator, prompts=prompts, connector=connector, statedb_manager=statedb_manager, text_db=text_db)

    def process_text_prompt(self, file_text, metadata, prompt_name, file_info=None):
        response = super().process_text_prompt(file_text, metadata, prompt_name, file_info)
        try:
            if str(metadata["regulator_document_type"]) in self.config["REGULATOR_DOC_PROCESS_PROMPT"] and response is None:
                if prompt_name == "circular_number_subject_date_prompt":
                    prompt_template = self._get_text_prompt(prompt_name)
                    pdf_text = self.statedb_manager.get_first_page_text(doc_id = metadata['id'])
                    json_obj = self._generate_json(pdf_text, prompt_template)
                    json_obj = json.loads(json_obj)
                    cn_json_obj = self._process_circular_number_response(response=json_obj.get("circular_number"))
                    final_json_obj = json_obj | cn_json_obj
                    return (final_json_obj,)
            return response
        except Exception:
            print("Error occured in npci process text prompt")


