import json
import os

from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.non_functional_block.data_pipeline.core.json_schemas import RelevanceResponse, RephrasedChecklistPoint, RephrasedActionSteps
from pydantic import ValidationError

class ChecklistRephraseProcessor:
    def __init__(self, generator, system_prompt = "You are an expert in Regulatory compliance", text_db=None, save_dir=None):
        self.generator = generator
        self.text_db = text_db
        self.save_dir = save_dir
        self.action_item_failures_file = 'action_item_failures.txt'
        self.action_steps_failures_file = 'action_steps_failures.txt'
        self.system_prompt = system_prompt


    @trace_datapipeline(phase="data_ingestion")
    def load_checklist(self, checklist_json_path):
        with open(checklist_json_path) as f:
            return json.load(f)
        

    @trace_datapipeline(phase="data_ingestion")
    def extract_json(self, output):
        start_markers = ["```json", "```"]
        end_marker = "```"

        for start_marker in start_markers:
            start_index = output.lower().find(start_marker)
            if start_index != -1:
                start_index += len(start_marker)
                content_after_start = output[start_index:]
                end_index = content_after_start.find(end_marker)
                if end_index != -1:
                    result_text = content_after_start[:end_index].strip()
                    return result_text

        result_text = output
        return result_text


    @trace_datapipeline(phase="data_ingestion")
    def process_checklist(self, checklist_json_path, action_rephrase_prompt, step_rephrase_prompt, relevancy_prompt = "", meta=None, regulator=None):
        with open(self.action_item_failures_file, 'a') as item_fail_log, \
             open(self.action_steps_failures_file, 'a') as steps_fail_log:
            if isinstance(checklist_json_path, dict):
                checklist = checklist_json_path["auditor_checklist"]
            else:
                checklist = self.load_checklist(checklist_json_path)
            for item in checklist:
                print(item['chapter_name'])
                if len(item['checklist']) > 0:
                    # new_checklist = []
                    for item2 in item['checklist']:
                        action_item = item2['action_item']
                        action_steps = str(item2['steps'])
                        
                        item2['action_item'] = self.process_action_item(action_item, item_fail_log, action_rephrase_prompt) # comment these two lines if you want to check 'Relevancy' of a checklist point
                        item2['steps'] = self.process_action_steps(action_steps, steps_fail_log, step_rephrase_prompt)

                        # action_item = item2['action_item']
                    #     relevancy = self.process_relevancy(action_item, relevancy_prompt)

                    #     if relevancy.lower() != 'no':
                    #         new_checklist.append(item2)

                    # # Replace the original checklist with the new one
                    # item['checklist'] = new_checklist

            checklist_json_path["auditor_checklist"] = checklist

            if self.text_db is not None:
                self.text_db.update_metadata(id=str(meta['id']), updates=checklist_json_path, regulator=regulator)

            if self.save_dir is not None:
                self.save_updated_checklist(checklist, meta['id'])
            
        return checklist_json_path
    

    @trace_datapipeline(phase="data_ingestion")
    def process_relevancy(self, checklist_point, relevancy_prompt):
        schema = json.dumps(RelevanceResponse.model_json_schema())
        relavancy = relevancy_prompt.format(checklist_point = checklist_point, schema=schema)
        final0 = [
                    (
                        "system",
                        self.system_prompt,
                    ),
                    ("human", relavancy),
                ]
        try:
            # response = self.generator.generate_response(final0, response_format="json")
            max_retries = 2
            for attempt in range(max_retries + 1):
                response = self.generator.generate_response(final0, response_format="json",feature = "CHECKLIST_CREATION")
                try:
                    validated_response = RelevanceResponse.model_validate_json(response)
                    response = json.dumps(validated_response.model_dump())
                    break
                except ValidationError as v:
                    logger.bind(phase="data_ingestion").error(
                        f"Validation error in relevancy response on attempt {attempt+1}: {v}")
                    if attempt == max_retries:
                        logger.bind(phase="data_ingestion").error(
                            f"Final validation failure for relevancy response.")
            json_response = json.loads(response)#json.loads(self.extract_json(response))

            return json_response.get('relevant', 'yes')
        except Exception:
            return 'yes'


    @trace_datapipeline(phase="data_ingestion")
    def process_action_item(self, action_item, log_file, action_rephrase_prompt):
        schema = json.dumps(RephrasedChecklistPoint.model_json_schema())
        action_item_final_prompt = action_rephrase_prompt.format(checklist_point=action_item, schema=schema)
        final1 = [
                    (
                        "system",
                        self.system_prompt,
                    ),
                    ("human", action_item_final_prompt),
                ]
        
        try:
            # response = self.generator.generate_response(final1, response_format="json")
            # if '```' in response:
            #     response = self.extract_json(response)
            max_retries = 2
            for attempt in range(max_retries + 1):
                response = self.generator.generate_response(final1, response_format="json",feature = "CHECKLIST_CREATION")
                try:
                    validated_response = RephrasedChecklistPoint.model_validate_json(response)
                    response = json.dumps(validated_response.model_dump())
                    break
                except ValidationError as v:
                    logger.bind(phase="data_ingestion").error(
                        f"Validation error in action item response on attempt {attempt+1}: {v}")
                    if attempt == max_retries:
                        logger.bind(phase="data_ingestion").error(
                            f"Final validation failure for action item response. Skipping this chunk.")
            json_response = json.loads(response)
            return json_response.get('action_item', action_item)
        except Exception:
            print(response)
            log_file.write(f"Failed action_item: {action_item}\n")
            return action_item


    @trace_datapipeline(phase="data_ingestion")
    def process_action_steps(self, action_steps, log_file, step_rephrase_prompt):
        schema = json.dumps(RephrasedActionSteps.model_json_schema())
        action_steps_final_prompt = step_rephrase_prompt.format(action_steps=action_steps, schema=schema)
        final2 = [
                    (
                        "system",
                        self.system_prompt,
                    ),
                    ("human", action_steps_final_prompt),
                ]
        try:
            # response = self.generator.generate_response(final2, response_format="json")
            # if '```' in response:
            #     response = self.extract_json(response)
            max_retries = 2
            for attempt in range(max_retries + 1):
                response = self.generator.generate_response(final2, response_format="json",feature = "CHECKLIST_CREATION")
                try:
                    validated_response = RephrasedActionSteps.model_validate_json(response)
                    response = json.dumps(validated_response.model_dump())
                    break
                except ValidationError as v:
                    logger.bind(phase="data_ingestion").error(
                        f"Validation error in action steps response on attempt {attempt+1}: {v}")
                    if attempt == max_retries:
                        logger.bind(phase="data_ingestion").error(
                            f"Final validation failure for action steps response. Skipping this chunk.")
            json_response = json.loads(response)
            return json_response.get('action_steps', action_steps)
        except Exception:
            print(response)
            log_file.write(f"Failed action_steps: {action_steps}\n")
            return action_steps


    @trace_datapipeline(phase="data_ingestion")
    def save_updated_checklist(self, checklist, doc_id):
        os.makedirs(self.save_dir, exist_ok=True)
        updated_file_path = os.path.join(self.save_dir, f'{doc_id}.json')
        with open(updated_file_path, 'w') as updated_file:
            json.dump(checklist, updated_file, indent=4)