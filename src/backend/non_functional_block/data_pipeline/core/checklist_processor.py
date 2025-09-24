import copy
import itertools
import json
import os
import time

from tenacity import RetryError
from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.non_functional_block.data_pipeline.core.json_schemas import ActionChecklistTextSpan, StepChecklist
from pydantic import ValidationError
from tqdm import tqdm
from src.backend.non_functional_block.data_pipeline.regulator.regulator_generic_prompt_factory import RegulatorPromptFactory

class ChecklistProcessor:
    def __init__(self, generator, system_prompt, config, text_db = None, save_directory=None, chunk_size=1):
        self.llm = generator
        self.text_db = text_db
        self.config = config
        self.directory_path = save_directory
        self.system_prompt = system_prompt
        self.chunk_size = chunk_size
        prompt_factory = RegulatorPromptFactory()
        prompts = prompt_factory.get_prompts(self.config)
        self.json_correction_prompt_regllm = prompts["textdb"]["json_correction_prmpt_regllm"]

    @trace_datapipeline(phase="data_ingestion")
    def divide_chunks(self, lst, n):
        """Divide the list into chunks of size n."""
        for i in range(0, len(lst), n):
            yield lst[i:i + n]

    def extract_json(self, output):
        # print("************", output, flush=True)
        try:
            result_text=json.loads(output)
            return result_text
        except Exception as _:
            pass

        try:
            start_markers = ["```json:","```json", "```","###"]
            end_marker = "```"

            for start_marker in start_markers:
                if start_marker =="###":
                    end_marker="###"
                start_index = output.lower().find(start_marker)
                if start_index != -1:
                    start_index += len(start_marker)
                    content_after_start = output[start_index:]
                    end_index = content_after_start.find(end_marker)
                    if end_index != -1:
                        result_text = content_after_start[:end_index].strip()
                        return result_text

            result_text=json.loads(output)
            # result_text = output
            return result_text
        except Exception as e:
            print('Exception in format',e,flush=True)

    def get_section_text(self, chapter_name, sections):
        """Get section text for the given chapter name."""
        for sec in sections:
            if sec['chapter_name'] == chapter_name:
                return sec['text']
        return ""

    def attempt_json_correction(self, invalid_json_str):
        """Attempt to correct invalid JSON using the model."""
        try:
            # Handle None or empty input
            if invalid_json_str is None or invalid_json_str.strip() == "":
                logger.bind(phase="data_ingestion").info("Cannot correct None or empty JSON")
                return None, False
                
            correction_prompt = self.json_correction_prompt_regllm.format(invalid_json=invalid_json_str)
            corrected_response = self.llm.generate_response(correction_prompt)
            corrected_json = self.extract_json(corrected_response)
            
            # Check if corrected response is valid
            if corrected_json is None or corrected_json.strip() == "":
                logger.bind(phase="data_ingestion").info("JSON correction returned empty response")
                return None, False
            
            # Try to parse the corrected JSON
            corrected_data = json.loads(corrected_json)
            logger.bind(phase="data_ingestion").info(f"JSON correction successful")
            return corrected_data, True
            
        except Exception as correction_err:
            logger.bind(phase="data_ingestion").error(f"JSON correction failed: {correction_err}")
            return None, False
            
    def process_checklist_item(self, check_item, section_text, span_prompt, action_steps_prompt):
        """Process a single checklist item to extract spans and steps."""
        if self.config['PLATFORM'] == 'ON_PREMISE':
            span_results = {"chapter_name": check_item['chapter_name'], "checklist": []}
            steps_results = {"chapter_name": check_item['chapter_name'], "checklist": []}

            checklist_chunks = list(self.divide_chunks(check_item['checklist'], self.chunk_size))
            for chunk in checklist_chunks:
                checklist_text = str(chunk)
                final_span_prompt = span_prompt.format(checklist=checklist_text, section_text=section_text)
                final_steps_prompt = action_steps_prompt.format(checklist=checklist_text, section_text=section_text)
                system_final_steps_prompt = [
                                (
                                    "system",
                                    self.system_prompt,
                                ),
                                ("human", final_steps_prompt),
                            ]

                # Initialize span_results_chunk to None
                span_results_chunk = None
                
                try:
                    span_response = self.llm.generate_response(final_span_prompt)
                    span_response = self.extract_json(span_response)
                    logger.bind(phase="data_ingestion").info("RESPONSE:", span_response)
                    
                    # Check if span_response is None or empty before JSON parsing
                    if span_response is None or (isinstance(span_response, str) and span_response.strip() == ""):
                        logger.bind(phase="data_ingestion").info("Empty or None span response from model, skipping this chunk")
                        continue
                    
                    try:
                        span_results_chunk = json.loads(span_response)
                    except Exception as err:
                        logger.bind(phase="data_ingestion").error(f"JSON decode error: {err}")
                        logger.bind(phase="data_ingestion").error(f"Problematic JSON: {span_response}")
                        
                        # Attempt JSON correction using the model
                        corrected_data, correction_success = self.attempt_json_correction(span_response)
                        
                        if correction_success:
                            span_results_chunk = corrected_data
                            logger.bind(phase="data_ingestion").info("Successfully corrected JSON using model")
                        else:
                            logger.bind(phase="data_ingestion").info("JSON correction failed, skipping this chunk")
                            continue  # Skip this chunk entirely

                except RetryError as retry_exc:
                    # Check if the RetryError was caused by a ValueError related to the content filter
                    cause = retry_exc.last_attempt.exception()
                    if isinstance(cause, ValueError) and "content filter" in str(cause):
            
                        logger.bind(phase="data_ingestion").info("Content filter triggered, assigning default 'Couldn't extract span message.")
                        # Manually construct span_results_chunk to match the checklist structure
                        span_results_chunk = {
                            "checklist": [
                                {"short_title": item["short_title"], "text_span": "Couldn't extract span due to content filter"}
                                for item in chunk
                            ]
                        }
                    else:
                        raise

                except ValueError as value_err:
                    # Check if the ValueError was caused by content filter
                    if "content filter" in str(value_err):
            
                        logger.bind(phase="data_ingestion").error("Content filter triggered, assigning default 'Couldn't extract span message.")
                        # Manually construct span_results_chunk to match the checklist structure
                        span_results_chunk = {
                            "checklist": [
                                {"short_title": item["short_title"], "text_span": "Couldn't extract span due to content filter"}
                                for item in chunk
                            ]
                        }
                    else:
                        raise
            
                # Only extend if span_results_chunk is valid and has 'checklist' key
                if span_results_chunk is not None and 'checklist' in span_results_chunk:
                    span_results["checklist"].extend(span_results_chunk['checklist'])
                else:
                    logger.bind(phase="data_ingestion").info("span_results_chunk is None or missing 'checklist' key, skipping chunk")
                    continue

                # Initialize steps_results_chunk to None
                steps_results_chunk = None
                
                try:
                    steps_response = self.llm.generate_response(system_final_steps_prompt)
                    steps_response_json = self.extract_json(steps_response)
                    
                    # Check if steps_response_json is None or empty
                    if steps_response_json is None or (isinstance(steps_response_json, str) and steps_response_json.strip() == ""):
                        logger.bind(phase="data_ingestion").info("Empty or None steps response from model, using default")
                        steps_results_chunk = {
                            "checklist": [
                                {"short_title": item["short_title"], "steps_required": "Couldn't extract steps due to empty response"}
                                for item in chunk
                            ]
                        }
                    else:
                        try:
                            steps_results_chunk = json.loads(steps_response_json)
                        except Exception as e:
                            logger.bind(phase="data_ingestion").info(f"Steps JSON decode error: {str(e)}")
                            logger.bind(phase="data_ingestion").info(f"Problematic Steps JSON: {steps_response_json}")
                            
                            # Attempt JSON correction using the model
                            corrected_data, correction_success = self.attempt_json_correction(steps_response_json)
                            
                            if correction_success:
                                steps_results_chunk = corrected_data
                                logger.bind(phase="data_ingestion").info("Successfully corrected steps JSON using model")
                            else:
                                logger.bind(phase="data_ingestion").info("Steps JSON correction failed, using default")
                                steps_results_chunk = {
                                    "checklist": [
                                        {"short_title": item["short_title"], "steps_required": "Couldn't extract steps due to JSON error"}
                                        for item in chunk
                                    ]
                                }
                            
                except Exception as e:
                    logger.bind(phase="data_ingestion").info(f"Steps extraction error: {str(e)}")
                    steps_results_chunk = {
                        "checklist": [
                            {"short_title": item["short_title"], "steps_required": "Couldn't extract steps due to error"}
                            for item in chunk
                        ]
                    }
                    # else:
                    #     raise

                except ValueError as value_err:
                    # Check if the ValueError was caused by content filter
                    if "content filter" in str(value_err):
            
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

                # Only extend if steps_results_chunk is valid and has 'checklist' key
                if steps_results_chunk is not None and 'checklist' in steps_results_chunk:
                    steps_results["checklist"].extend(steps_results_chunk['checklist'])

            return span_results, steps_results
        else:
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
                                    f"Final validation failure for span response. Skipping this chunk.")

                    span_results_chunk = json.loads(span_response)#self.parse_response(span_response) #json.loads(self.extract_json(span_response))
                    if 'checklist' not in span_results_chunk:
                        logger.bind(phase="data_ingestion").info("Span results chunk does not contain 'checklist'.")
                        span_results_chunk = {'checklist': []}
                        logger.bind(phase="data_ingestion").info(f"Span results chunk updated to: {span_results_chunk}")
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
                
                if 'checklist' in span_results_chunk:
                    logger.bind(phase="data_ingestion").info(f"Span results chunk: {span_results_chunk}")
                    span_results["checklist"].extend(span_results_chunk['checklist'])
                # span_results["checklist"].extend(span_results_chunk['checklist'])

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

                if 'checklist' in steps_results_chunk:
                    logger.bind(phase="data_ingestion").info(f"Steps results chunk: {steps_results_chunk}")
                    steps_results["checklist"].extend(steps_results_chunk['checklist'])
                # steps_results["checklist"].extend(steps_results_chunk['checklist'])
                
            return span_results, steps_results

    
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
    def main_old(self, section_json_path, checklist_path, span_prompt, action_steps_prompt, metadata=None, regulator=None):
        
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
    
    @staticmethod
    def batched(iterable, batch_size):
        """Batch an iterable into chunks of specified size"""
        iterator = iter(iterable)
        while True:
            batch = list(itertools.islice(iterator, batch_size))
            if not batch:
                break
            yield batch

    def process_batched(self, triplets: list[tuple[str, str, list[dict]]], prompt, model_name):
        chapter_name_usecase_mapping = {}
        for batch in self.batched(triplets, self.chunk_size):
            chapter_names = [item[0] for item in batch]
            section_texts = [item[1] for item in batch]
            checklists = [item[2] for item in batch]
            prompt_formatted = [prompt.format(checklist=checklist, section_text=section_text) for checklist, section_text in zip(checklists, section_texts)]
            responses = self.llm.generate_response(prompt_formatted, feature=model_name, batched = True)
            responses_json = [self.extract_json(response) for response in responses]
            responses_json_cleaned = [response if isinstance(response, dict) else {"checklist": []} for response in responses_json]
            for chapter_name, response in zip(chapter_names, responses_json_cleaned):
                chapter_name_usecase_mapping[chapter_name] = response["checklist"]
        return chapter_name_usecase_mapping

    def main(self, section_json_path, checklist_path, span_prompt, action_steps_prompt, metadata=None, regulator=None):
        # if metadata is not None:
        #     document_id = metadata['id']
        # else:
        #     document_id = None

        if isinstance(section_json_path, list):
            section = section_json_path
        else:
            with open(section_json_path, 'r') as file:
                section = json.load(file)

        # read the checklist
        if isinstance(checklist_path, dict):
            checklist = checklist_path["auditor_checklist"]
        else:
            with open(checklist_path, 'r') as file:
                checklist = json.load(file)
                checklist = checklist["auditor_checklist"]

        # read the sections
        if isinstance(section_json_path, list):
            sections = section_json_path
        else:
            with open(section_json_path, 'r') as file:
                section_json_path = json.load(file)
                sections = section_json_path["sections"]


        # create a chapter_name -> text mapping
        chapter_name_section_text_mapping = {}
        for section in sections:
            chapter_name_section_text_mapping[section["chapter_name"]] = section["text"]

        # create a chapter_name -> checklist mapping 
        chapter_name_checklist_mapping = {}
        for item in checklist:
            chapter_name_checklist_mapping[item["chapter_name"]] = item["checklist"]


        # combined_results = []
        # for chapter_name, checklist in chapter_name_checklist_mapping.items():
        #     short_title_action_item_mapping = {item["short_title"]: item["action_item"] for item in checklist}
        #     chapter_checklist = []
        #     for short_title, action_item in short_title_action_item_mapping.items():
        #         action_item = action_item
        #         text_span = ""
        #         steps = []
        #         chapter_checklist.append({
        #             "short_title": short_title,
        #             "action_item": action_item,
        #             "text_span": text_span,
        #             "steps": steps
        #         })
        #     combined_results.append({
        #         "chapter_name": chapter_name,
        #         "checklist": chapter_checklist
        #     })
        # checklist_path["auditor_checklist"] = combined_results
        # print("combined_results without spans and steps: ", checklist_path, flush=True)
        # return checklist_path 
        
        # create (chapter_name, section_text, checklist) triplets
        if self.config["GENERATOR"]["SPAN_AUDIT_BATHCED"]:
            triplets = []
            for chapter_name, checklist in chapter_name_checklist_mapping.items():
                checklist_str = json.dumps(checklist, indent = 2)
                triplets.append((chapter_name, chapter_name_section_text_mapping[chapter_name], checklist_str))
            
            # process spans
            chapter_name_span_results_mapping = self.process_batched(triplets, span_prompt, self.config['GENERATOR']['SPAN_MODEL_NAME'])

            # process audit steps
            chapter_name_steps_results_mapping = self.process_batched(triplets, action_steps_prompt, self.config['GENERATOR']['AUDIT_MODEL_NAME'])
        else:
            # process spans
            chapter_name_span_results_mapping = {}
            for chapter_name, checklist in chapter_name_checklist_mapping.items():
                # query section text
                section_text = chapter_name_section_text_mapping[chapter_name]
                # query span prompt
                checklist_str = json.dumps(checklist, indent = 2)
                span_infer_prompt = span_prompt.format(checklist=checklist_str, section_text=section_text)
                # query span model
                span_response = self.llm.generate_response(span_infer_prompt, feature=self.config['GENERATOR']['SPAN_MODEL_NAME'])
                # extract the structured output in a python dict
                span_response_json = self.extract_json(span_response)
                # handle the case where the response is not a valid json
                if not isinstance(span_response_json, dict):
                    span_response_json = {"checklist": []}
                chapter_name_span_results_mapping[chapter_name] = span_response_json["checklist"]
            
                
            # process audit steps
            chapter_name_steps_results_mapping = {}
            for chapter_name, checklist in chapter_name_checklist_mapping.items():
                # query section text
                section_text = chapter_name_section_text_mapping[chapter_name]
                # action steps prompt
                checklist_str = json.dumps(checklist, indent = 2)
                action_steps_infer_prompt = action_steps_prompt.format(checklist=checklist_str, section_text=section_text)
                # query action steps model
                action_steps_response = self.llm.generate_response(action_steps_infer_prompt, feature=self.config['GENERATOR']['AUDIT_MODEL_NAME'])
                # extract the structured output in a python dict
                action_steps_response_json = self.extract_json(action_steps_response)
                # handle the case where the response is not a valid json
                if not isinstance(action_steps_response_json, dict):
                    action_steps_response_json = {"checklist": []}
                chapter_name_steps_results_mapping[chapter_name] = action_steps_response_json["checklist"]
    
        # combine results
        combined_results = []
        for chapter_name, checklist in chapter_name_checklist_mapping.items():
            short_title_action_item_mapping = {item["short_title"]: item["action_item"] for item in checklist}
            short_title_span_mapping = {item["short_title"]: item["text_span"] for item in chapter_name_span_results_mapping[chapter_name]}
            short_title_steps_mapping = {item["short_title"]: item["steps"] for item in chapter_name_steps_results_mapping[chapter_name]}
            chapter_checklist = []
            for short_title, action_item in short_title_action_item_mapping.items():
                action_item = action_item
                text_span = short_title_span_mapping.get(short_title, "")
                steps = short_title_steps_mapping.get(short_title, [])
                chapter_checklist.append({
                    "short_title": short_title,
                    "action_item": action_item,
                    "text_span": text_span,
                    "steps": steps
                })
            combined_results.append({
                "chapter_name": chapter_name,
                "checklist": chapter_checklist
            })

        checklist_path["auditor_checklist"] = combined_results
        print("final checklist: ", checklist_path, flush = True)
        return checklist_path 