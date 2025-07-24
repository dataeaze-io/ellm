import json
import copy
import os
from tqdm import tqdm
from tenacity import RetryError
from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.non_functional_block.data_pipeline.core.json_schemas import ActionChecklistTextSpan, StepChecklist
from pydantic import ValidationError

class ChecklistProcessor:
    def __init__(self, generator, system_prompt, text_db = None, save_directory=None, chunk_size=10):
        self.llm = generator
        self.text_db = text_db
        self.directory_path = save_directory
        self.system_prompt = system_prompt
        self.chunk_size = chunk_size


    @trace_datapipeline(phase="data_ingestion")
    def divide_chunks(self, lst, n):
        """Divide the list into chunks of size n."""
        for i in range(0, len(lst), n):
            yield lst[i:i + n]


    @trace_datapipeline(phase="data_ingestion")
    def parse_response(self, response: str, use_extractor: bool = False) -> dict:
        """Parse the response string to JSON.

        Args:
            response (str): The raw response string.
            use_extractor (bool): Whether to extract JSON before loading.

        Returns:
            dict: Parsed JSON object.
        """
        if use_extractor:
            response = self.extract_json(response)
        return json.loads(response)

    @trace_datapipeline(phase="data_ingestion")
    def extract_json(self, output):
        """Extract JSON content from a string."""
        logger.bind(phase="data_ingestion").info(f"In extract_json method for {output}")
        start_markers = ["```json:","```json", "```"]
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
    def get_section_text(self, chapter_name, sections):
        """Get section text for the given chapter name."""
        for sec in sections:
            if sec['chapter_name'] == chapter_name:
                return sec['text']
        return ""


    @trace_datapipeline(phase="data_ingestion")
    def process_checklist_item(self, check_item, section_text, span_prompt, action_steps_prompt):
        """Process a single checklist item to extract spans and steps."""
        span_results = {"chapter_name": check_item['chapter_name'], "checklist": []}
        steps_results = {"chapter_name": check_item['chapter_name'], "checklist": []}

        checklist_chunks = list(self.divide_chunks(check_item['checklist'], self.chunk_size))
        for chunk in checklist_chunks:
            checklist_text = str(chunk)
            span_schema = json.dumps(ActionChecklistTextSpan.model_json_schema())
            step_schema = json.dumps(StepChecklist.model_json_schema())
            final_span_prompt = span_prompt.format(checklist=checklist_text, section_text=section_text, schema=span_schema)
            final_steps_prompt = action_steps_prompt.format(checklist=checklist_text, section_text=section_text, schema=step_schema)
            system_final_steps_prompt = [
                            (
                                "system",
                                self.system_prompt,
                            ),
                            ("human", final_steps_prompt),
                        ]

            try:
                # span_response = self.llm.generate_response(final_span_prompt, response_format="json")
                max_retries = 2
                for attempt in range(max_retries + 1):
                    span_response = self.llm.generate_response(final_span_prompt, response_format="json",feature = "CHECKLIST_CREATION")
                    try:
                        validated_response = ActionChecklistTextSpan.model_validate_json(span_response)
                        span_response = json.dumps(validated_response.model_dump())
                        break
                    except ValidationError as v:
                        logger.bind(phase="data_ingestion").error(
                            f"Validation error in span response on attempt {attempt+1}: {v}")
                        if attempt == max_retries:
                            logger.bind(phase="data_ingestion").error(
                                f"Final validation failure for span response. Skipping this chunk."
                            )
                # print("RESPONSE:", span_response)

                span_results_chunk = json.loads(span_response)#self.parse_response(span_response) #json.loads(self.extract_json(span_response))
            except RetryError as retry_exc:
                 # Check if the RetryError was caused by a ValueError related to the content filter
                cause = retry_exc.last_attempt.exception()
                if isinstance(cause, ValueError) and "content filter" in str(cause):
                    logger.bind(phase="data_ingestion").info("Content filter triggered, assigning default 'Couldn't extract span message.")
        
                    print("Content filter triggered, assigning default 'Couldn't extract span message.")
                    # Manually construct steps_results_chunk to match the checklist structure
                    span_results_chunk = {
                        "checklist": [
                            {"short_title": item["short_title"], "text_span": "Couldn't extract span due to content filter"}
                            for item in chunk
                        ]
                    }
                else:
                    raise

            except ValueError as value_err:
                 # Check if the RetryError was caused by a ValueError related to the content filter
                if "content filter" in str(value_err):
                    logger.bind(phase="data_ingestion").info("Content filter triggered, assigning default 'Couldn't extract span message.")
        
                    print("Content filter triggered, assigning default 'Couldn't extract span message.")
                    # Manually construct steps_results_chunk to match the checklist structure
                    span_results_chunk = {
                        "checklist": [
                            {"short_title": item["short_title"], "text_span": "Couldn't extract span due to content filter"}
                            for item in chunk
                        ]
                    }
                else:
                    raise
            
            span_results["checklist"].extend(span_results_chunk['checklist'])

            try:
                # steps_response = self.llm.generate_response(system_final_steps_prompt, response_format="json")
                max_retries = 2
                for attempt in range(max_retries + 1):
                    steps_response = self.llm.generate_response(system_final_steps_prompt, response_format="json",feature = "CHECKLIST_CREATION")
                    try:
                        validated_response = StepChecklist.model_validate_json(steps_response)
                        steps_response = json.dumps(validated_response.model_dump())
                        break
                    except ValidationError as v:
                        logger.bind(phase="data_ingestion").error(
                            f"Validation error in steps response on attempt {attempt+1}: {v}")
                        if attempt == max_retries:
                            logger.bind(phase="data_ingestion").error(
                                f"Final validation failure for steps response. Skipping this chunk."
                            )
                # print("RESPONSE:", steps_response)

                steps_results_chunk = json.loads(steps_response)#self.parse_response(steps_response) #json.loads(self.extract_json(steps_response))
                # steps_results_chunk = {'checklist':[steps_results_chunk]}
                logger.bind(phase="data_ingestion").info(f"Steps results chunk: {steps_results_chunk}")
            except RetryError as retry_exc:
                 # Check if the RetryError was caused by a ValueError related to the content filter
                cause = retry_exc.last_attempt.exception()
                if isinstance(cause, ValueError) and "content filter" in str(cause): 
                    logger.bind(phase="data_ingestion").info("Content filter triggered, assigning default 'Couldn't extract steps' message.")      
                    print("Content filter triggered, assigning default 'Couldn't extract steps' message.")
                    # Manually construct steps_results_chunk to match the checklist structure
                    steps_results_chunk = {
                        "checklist": [
                            {"short_title": item["short_title"], "steps_required": ["Couldn't extract steps due to content filter"]}
                            for item in chunk
                        ]
                    }
                else:
                    raise

            except ValueError as value_err:
                 # Check if the RetryError was caused by a ValueError related to the content filter
                if "content filter" in str(value_err):
                    logger.bind(phase="data_ingestion").info("Content filter triggered, assigning default 'Couldn't extract steps' message.")
        
                    print("Content filter triggered, assigning default 'Couldn't extract steps' message.")
                    # Manually construct steps_results_chunk to match the checklist structure
                    steps_results_chunk = {
                        "checklist": [
                            {"short_title": item["short_title"], "steps_required": "Couldn't extract steps due to content filter"}
                            for item in chunk
                        ]
                    }
                else:
                    raise

            steps_results["checklist"].extend(steps_results_chunk['checklist'])

        return span_results, steps_results
    

    @trace_datapipeline(phase="data_ingestion")
    def combine_results(self, span_results, steps_results, mapping_list, metadata=None, regulator=None):
        """Combine the span results with action items and steps."""

        if metadata is not None:
            document_id = metadata['id']
        else:
            document_id = None

        results_copy = copy.deepcopy(span_results)
        for result_item in range(len(results_copy)):
            worked = False
            if len(results_copy[result_item]['checklist']) > 0:
                for entry in results_copy[result_item]['checklist']:
                    short_title = entry['short_title']
                    if short_title in mapping_list[result_item]:
                        entry['action_item'] = mapping_list[result_item][short_title]
                        for step in steps_results[result_item]['checklist']:
                            if step['short_title'] == short_title:
                                entry['steps'] = step['steps_required']
                                worked = True
                                break
                        if not worked:
                            entry['steps'] = []
                    else:
                        entry['action_item'] = []
                        entry['steps'] = []
        
        combined_dict = results_copy

        if self.text_db is not None and document_id is not None:
            self.text_db.update_metadata(id = document_id, updates = combined_dict, regulator = regulator)

        if self.directory_path is not None and document_id is not None:
            combined_dir = os.path.join(self.directory_path, 'combined_results')
            os.makedirs(combined_dir, exist_ok=True)
            final_file_path = os.path.join(combined_dir, f'{document_id}_results_combined.json')
            with open(final_file_path, 'w') as final_file:
                json.dump(results_copy, final_file, indent=4)

        return combined_dict


    @trace_datapipeline(phase="data_ingestion")
    def main(self, section_json_path, checklist_path, span_prompt, action_steps_prompt, metadata=None, regulator=None):
        
        if metadata is not None:
            document_id = metadata['id']
        else:
            document_id = None

        if isinstance(section_json_path, list):
            section = section_json_path
        else:
            with open(section_json_path, 'r') as file:
                section = json.load(file)

        if isinstance(checklist_path, dict):
            checklist = checklist_path["auditor_checklist"]
        else:
            with open(checklist_path, 'r') as file:
                checklist = json.load(file)

        mapping_list = []
        for item in checklist:
            if len(item['checklist']) > 0:
                original_checklist_map = {item2['short_title']: item2['action_item'] for item2 in item['checklist']}
                mapping_list.append(original_checklist_map)
            else:
                mapping_list.append({})

        if self.directory_path is not None and document_id is not None:
            mapping_dir = os.path.join(self.directory_path, 'mapping_dicts')
            os.makedirs(mapping_dir, exist_ok=True)
            with open(os.path.join(mapping_dir, f'{document_id}_mapping_list.json'), 'w') as mapping_file:
                json.dump(mapping_list, mapping_file, indent=4)

        span_results, steps_results = [], []
        for check_item in tqdm(checklist):
            if len(check_item['checklist']) >= 1:
                section_text = self.get_section_text(check_item['chapter_name'], section)
                if section_text and check_item['checklist']:
                    span_result, steps_result = self.process_checklist_item(check_item, section_text, span_prompt, action_steps_prompt)
            else:
                span_result = {"chapter_name": check_item['chapter_name'], "checklist": []}
                steps_result = {"chapter_name": check_item['chapter_name'], "checklist": []}
            span_results.append(span_result)
            steps_results.append(steps_result)

        def save_results(results, filename):
            # Ensure the directory exists
            file_path = os.path.join(self.directory_path, filename)
            directory = os.path.dirname(file_path)
            os.makedirs(directory, exist_ok=True)

            # Save the results to the file
            with open(file_path, 'w') as file:
                json.dump(results, file, indent=4)

        # Save the span_results and steps_results
        if self.directory_path is not None and document_id is not None:
            save_results(span_results, f'span_results/{document_id}_results_span.json')
            save_results(steps_results, f'step_results/{document_id}_results_steps.json')

        final_checklist = self.combine_results(span_results, steps_results, mapping_list, metadata, regulator)
        checklist_path["auditor_checklist"] = final_checklist
        return checklist_path
    