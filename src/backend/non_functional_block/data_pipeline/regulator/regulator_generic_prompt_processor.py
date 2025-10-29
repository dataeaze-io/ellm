from src.backend.non_functional_block.data_pipeline.core.prompt_processor import DZPromptProcessor
# from src.backend.non_functional_block.data_pipeline.core.master_document_parser import MasterDocumentParser
import os
import json
import os
from datetime import datetime
from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.non_functional_block.data_pipeline.core.checklist_processor import ChecklistProcessor 
from src.backend.non_functional_block.data_pipeline.core.checklist_rephrase import ChecklistRephraseProcessor
from src.backend.non_functional_block.data_pipeline.core.handler import (
    get_section_extractor_handler,
)
from src.backend.non_functional_block.data_pipeline.core.prompt_processor import DZPromptProcessor
from src.backend.utils.tracer import trace
from src.backend.non_functional_block.data_pipeline.core.json_schemas import ActionChecklist, DocumentKnowledgeGraphSchema, SummaryResponse
from pydantic import ValidationError
from typing import ClassVar
import traceback

class RegulatorGenericPromptProcessor(DZPromptProcessor):
    user_name: ClassVar[str] = None
    def __init__(self, config, general_config,generator, prompts, connector, statedb_manager,text_db) -> None:
        self.config = config
        self.generator=generator
        self.text_db = text_db
        self.prompts = prompts
        self.connector = connector
        self.statedb_manager = statedb_manager
        self.master_parser = get_section_extractor_handler(config=self.config, generator=self.generator, connector=self.connector, string_match_prompt=self.prompts['textdb']['string_match_prompt'], recreation_prompt=self.prompts['textdb']['recreation_prompt'], text_db=self.statedb_manager.text_db, save_dir=None)
        self.checklist_processor = ChecklistProcessor(
            generator=self.generator,
            system_prompt=self.prompts["textdb"]["system_prompt"],
            config=self.config,
        )
        self.checklist_rephrase_processor = ChecklistRephraseProcessor(generator=self.generator)

    def _get_text_prompt(self, prompt_name):
        if prompt_name in self.prompts["textdb"]:
            return self.prompts["textdb"][prompt_name]

    def __get_graph_prompt(self, prompt_name):
        if prompt_name in self.prompts["graphdb"]:
            return self.prompts["graphdb"][prompt_name]

    @classmethod
    def set_user_name(cls, user_name):
        cls.user_name = user_name
        print(f"User name set to: {cls.user_name}")

    @classmethod
    def get_user_name(cls):
        return cls.user_name
    
    @trace_datapipeline(phase="data_ingestion")
    def extract_action_from_section(self, all_sections, prompt, metadata):
        # json_obj = {}
        logger.bind(phase="data_ingestion").info(f"Extracting actions from sections: {all_sections}")
        correct_circ_num = metadata.get("circular_number", None)
        if correct_circ_num is None:
            correct_circ_num = metadata.get("subject", " ")
        json_obj = self._process_circular_number_response(correct_circ_num)
        # json_obj["table_circular_number"] = correct_circ_num
        # norm_number = correct_circ_num.replace(" ", "")
        
        # json_obj["norm_number"] = norm_number

        section_wise_prompt = prompt
        all_responses = []
        if self.config['PLATFORM'] == 'ON_PREMISE':
            if not self.config["GENERATOR"]["CHECKLIST_BATCHED"]:
                for section in all_sections:
                    extracted_text = section["text"]
                    chapter_name = section["chapter_name"]
                    print("chapter_name ", chapter_name, flush=True)
                    extracted_text = chapter_name + "\n" + extracted_text
                    final_prompt = section_wise_prompt.format(context=extracted_text)
                    print("final prompt")
                    print(final_prompt, flush=True)
                    response_content = self.generator.generate_response(final_prompt, feature="CHECKLIST_MODEL_NAME")
                    response_json = self.extract_json(response_content)
                    response_json = json.loads(response_json)
                    if response_json:
                        print(response_json, flush=True)
                        response_json["chapter_name"] = chapter_name
                        all_responses.append(response_json)
            else:
                all_prompts = []
                all_chapters = []
                for section in all_sections:
                    extracted_text = section["text"]
                    chapter_name = section["chapter_name"]
                    extracted_text = chapter_name + "\n" + extracted_text
                    final_prompt = section_wise_prompt.format(context=extracted_text)
                    all_prompts.append(final_prompt)
                    all_chapters.append(chapter_name)
                responses = self.generator.generate_response(input_text = all_prompts, batched = True, model_name ="CHECKLIST_MODEL_NAME")
                assert len(responses) == len(all_chapters), "Number of responses generated and sections should be the same"
                for response, chapter_name in zip(responses, all_chapters):
                    response_json = self.extract_json(response)
                    if response_json:
                        response_json["chapter_name"] = chapter_name
                        all_responses.append(response_json)
            json_obj["auditor_checklist"] = all_responses
            logger.bind(phase="data_ingestion").info(f"Extracted JSON: {json_obj}")
        else:
            for section in all_sections:
                extracted_text = section['text']
                chapter_name = section['chapter_name']
                extracted_text = chapter_name + "\n" + extracted_text
                schema = json.dumps(ActionChecklist.model_json_schema())
                final_prompt = section_wise_prompt.format(context=extracted_text, schema=schema)

                # response_content = self.generator.invoke(final_prompt).content
                logger.bind(phase="data_ingestion").info(f"Final prompt for section {chapter_name}: {final_prompt}")
                max_retries = 2
                for attempt in range(max_retries + 1):
                    response_content = self.generator.generate_response(final_prompt, response_format="json",feature = "CHECKLIST_CREATION")
                    logger.bind(phase="data_ingestion").info(f"Response content for section {chapter_name} (Attempt {attempt+1}): {response_content}")
                    try:
                        validated_response = ActionChecklist.model_validate_json(response_content)
                        response_json = validated_response.model_dump()
                        break  # Exit retry loop if successful
                    except ValidationError as v:
                        logger.bind(phase="data_ingestion").warning(
                            f"Validation error in section {chapter_name} on attempt {attempt+1}: {v}"
                        )
                        if attempt == max_retries:
                            logger.bind(phase="data_ingestion").error(
                                f"Final validation failure for section {chapter_name}. Skipping this section."
                            )
                    
                
                response_json['chapter_name'] = chapter_name
                all_responses.append(response_json)
            json_obj['auditor_checklist'] = all_responses
            logger.bind(phase="data_ingestion").info(f"Extracted JSON: {json_obj}")
        return json_obj

    def generate_unique_ids_for_checklist(self,data):
        formatted_json = json.dumps(data, indent=4)
        data = json.loads(formatted_json)
        for chapter_index, chapter in enumerate(data.get("auditor_checklist", [])):
            chapter_id = chapter.get("id") or f"chapter_{chapter_index + 1:03d}"
            for action_index, action in enumerate(chapter.get("checklist", [])):
                action_id = f"{chapter_id}_{action_index + 1:03d}"
                action["unique_action_id"] = action_id  # Assign unique ID for the action
                if action.get("steps"):
                    action["steps_id"] = f"{action_id}_steps"
        return data
    
    # @trace
    def process_text_prompt(self, file_text, metadata, prompt_name, file_info=None):
        try:
            if str(metadata["regulator_document_type"]) in self.config["REGULATOR_DOC_PROCESS_PROMPT"]:#["master_circulars", "master_directions", "upload_doc", "circulars"]:
                if prompt_name == "create_checklist_prompt" and 'sheet_name' in metadata.keys():
                    page_count=self.statedb_manager.text_db.execute_query(f"""select count(*) from docmeta where id like '{metadata['id']}-%' and meta->>'doc_type'='page';""")
                    page_count = page_count[0]['count']
                    sections = []
                    final_checklist = []
                    for i in range(page_count):
                        text1=self.statedb_manager.text_db.execute_query(f"select text from doctext where id = '{metadata['id']}-{i}';")
                        content=""
                        content_dict = {}
                        for j in file_info['column_list']:
                            content += j+': '+str(json.loads(text1[0]['text'])[j])+'\n'
                            content_dict[j] = str(json.loads(text1[0]['text'])[j])
                        
                        section = { "text": content, "chapter_name": f'{int(i)+1}_row'}
                        sections.append(section)
                        schema = ActionChecklist.model_json_schema()
                        user_prompt =self.prompts['textdb']["create_checklist_prompt"].format(context=content,schema=schema)
                        system_prompt =  self.prompts['textdb']["checklist_creation_system_prompt"]
                        messages = [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt}
                        ]

                        logger.bind(phase="data_ingestion").info(f"Messages for checklist creation: {messages}")

                        res1 = self.generator.generate_response(messages, feature="CHECKLIST_CREATION")
                        res1 = self.extract_json(res1)
                        json_string = text1[0]['text']#json.dumps(context)
                        action_steps = self.generator.generate_response(self.prompts['textdb']["action_steps_prompt"].format(checklist=res1, section_text=json_string,  schema=schema), feature="CHECKLIST_CREATION")
                        ac_res = self.extract_json(action_steps)
                        action_steps = json.loads(ac_res)
                        action = json.loads(res1)
                        for c in action_steps['checklist']:
                            c['text_span']= content_dict
                        combined_checklist = {'checklist': []}

                        for item_a in action_steps['checklist']:
                            for item_b in action['checklist']:
                                if item_a['short_title'] == item_b['short_title']:
                                    data1={
                                        'short_title': item_a['short_title'],
                                        'steps': item_a.get('steps_required', item_a.get('steps', [])),
                                        'action_item': item_b['action_item']
                                    }
                                    preprocessed_text_span = {key.lower().replace(" ", "_"): value for key, value in item_a['text_span'].items()}
                                    data1.update(preprocessed_text_span)
                                    combined_checklist['checklist'].append(data1)
                    
                        final_checklist.append({'chapter_name':f'{int(i)+1}'+'_row','checklist':combined_checklist['checklist']})
                    # Prepare data structures (matching PDF processing)
                    all_sections = {"sections": sections}
                    excel_checklist = {"auditor_checklist": final_checklist}
                    
                    # Save intermediate files (same as PDF processing)
                    new_file_path = metadata['id'] + ".json"
                    file_name = os.path.basename(new_file_path)
                    
                    # Save sections file
                    output_file_path = self.connector.master_pdf_section_path + "/" + file_name
                    self.connector.save_json(all_sections=all_sections, file_location=output_file_path)
                    
                    # Save initial checklist
                    output_file_path2 = self.connector.master_pdf_section_path + "/" + f"checklist_{file_name}"
                    self.connector.save_json(all_sections=excel_checklist, file_location=output_file_path2)
                    
                    # Generate detailed steps using checklist processor 
                    new_checklist = self.checklist_processor.main_old(
                        section_json_path=all_sections["sections"],
                        checklist_path=excel_checklist,
                        span_prompt=self.prompts["textdb"]["span_prompt"],
                        action_steps_prompt=self.prompts["textdb"]["action_steps_prompt"],
                    )
                    # Save final checklist with detailed steps
                    output_file_path3 = self.connector.master_pdf_section_path + "/" + f"updated_checklist_{file_name}"
                    self.connector.save_json(all_sections=new_checklist, file_location=output_file_path3)
                    
                    # Generate unique IDs and format final output
                    formatted_checklist = self.generate_unique_ids_for_checklist(new_checklist)                    
                    return (formatted_checklist, all_sections)
                elif prompt_name == "create_checklist_prompt" or prompt_name == "create_checklist_prompt_regllm":
                    metadata = self.statedb_manager.text_db.execute_query(
                        f"select meta from docmeta where id = '{metadata['id']}'"
                    )[0]["meta"]

                    # check if the sections are already extracted
                    extracted_sections = self.statedb_manager.text_db.get_sections(id = metadata["id"])
                    if not extracted_sections:
                        extracted_sections = self.master_parser.extract_section(file_text=file_text, metadata=metadata)
                    else:
                        extracted_sections = {metadata["id"] : extracted_sections}
                    # print("All sections : ", extracted_sections, flush = True)

                    if self.config["SECTION_EXTRACTOR"]["SECTION_EXTRACTOR_NAME"] == "generator":
                        all_sections = extracted_sections
                    else:
                        all_sections = dict(sections= extracted_sections[f'{metadata["id"]}'])

                    new_file_path = metadata['id'] + ".json"

                    # Extract just the file name from the new file path
                    file_name = os.path.basename(new_file_path)

                    output_file_path = self.connector.master_pdf_section_path +"/"+ file_name
                    self.connector.save_json(all_sections=all_sections, file_location=output_file_path)
                    if metadata["regulator_document_type"] == 'circulars':
                        prompt_name = "circular_checklist_prompt"
                    prompt_template = self._get_text_prompt(prompt_name)
                    json_obj = self.extract_action_from_section(all_sections=all_sections["sections"], prompt=prompt_template, metadata=metadata)
                    output_file_path2 = self.connector.master_pdf_section_path +"/"+ f"checklist_{file_name}"
                    self.connector.save_json(all_sections=json_obj, file_location=output_file_path2)
                    if  self.config['PLATFORM'] == 'ON_PREMISE':
                        if self.config["GENERATOR"]["SPAN_AUDIT_BATHCED"]:
                            new_checklist = self.checklist_processor.main(
                                section_json_path=all_sections["sections"],
                                checklist_path=json_obj,
                                span_prompt=self.prompts["textdb"]["span_prompt_regllm"],
                                action_steps_prompt=self.prompts["textdb"][
                                    "action_steps_prompt_regllm"
                                ],
                            )
                        else:
                            new_checklist = self.checklist_processor.main_old(
                                section_json_path=all_sections["sections"],
                                checklist_path=json_obj,
                                span_prompt=self.prompts["textdb"]["span_prompt_regllm"],
                                action_steps_prompt=self.prompts["textdb"][
                                    "action_steps_prompt_regllm"
                                ],
                        )
                    else:
                        new_checklist = self.checklist_processor.main_old(
                            section_json_path=all_sections["sections"],
                            checklist_path=json_obj,
                            span_prompt=self.prompts["textdb"]["span_prompt"],
                            action_steps_prompt=self.prompts["textdb"][
                                "action_steps_prompt"
                            ],
                        )

                    output_file_path3 = self.connector.master_pdf_section_path +"/"+ f"updated_checklist_{file_name}"
                    self.connector.save_json(all_sections=new_checklist, file_location=output_file_path3)
                    # rephrase_checklist = self.checklist_rephrase_processor.process_checklist(checklist_json_path=new_checklist, action_rephrase_prompt=self.prompts["textdb"]["action_rephrase_prompt"], step_rephrase_prompt=self.prompts["textdb"]["step_rephrase_prompt"])
                    formatted_checklist = self.generate_unique_ids_for_checklist(new_checklist)
                    return (formatted_checklist, all_sections)
                elif prompt_name == "circular_number":
                    prompt_template = self._get_text_prompt(prompt_name)
                    pdf_text = self.statedb_manager.get_first_page_text(
                        doc_id=metadata["id"]
                    )
                    input_text = prompt_template.format(context=pdf_text)
                    response = self.generator.generate_response(input_text, feature = "CHECKLIST_CREATION")
                    json_obj = self._process_circular_number_response(response=response)

                    return (json_obj,)
                elif prompt_name == "summary_prompt":
                    all_summaries = []
                    prompt_template = self._get_text_prompt(prompt_name)
                    all_text = self.master_parser.process_long_pdf_in_chunks(doc_id=metadata["id"])
                    for pdf_text in all_text:
                        # response = self._generate_json(pdf_text, prompt_template)
                        max_retries = 2
                        schema = json.dumps(SummaryResponse.model_json_schema())
                        for attempt in range(max_retries + 1):
                            response = self._generate_json(pdf_text, prompt_template, feature="CHECKLIST_CREATION", schema=schema)
                            try:
                                validated_response = SummaryResponse.model_validate_json(response)
                                response = json.dumps(validated_response.model_dump())
                                break
                            except ValidationError as v:
                                logger.bind(phase="data_ingestion").error(
                                    f"Validation error in summary response for {metadata['id']} on attempt {attempt+1}: {v}")
                                if attempt == max_retries:
                                    logger.bind(phase="data_ingestion").error(
                                        f"Final validation failure for summary response for {metadata['id']}. Skipping this document."
                                    )
                        json_obj = self.__load_summary_response(response, metadata)
                        all_summaries.append(json_obj["summary"])
                    if len(all_text) > 1:
                        flattened_summaries = []
                        for item in all_summaries:
                            if isinstance(item, list):
                                flattened_summaries.extend(item)
                            else:
                                flattened_summaries.append(item)

                        summaries_concatenated = "\n".join(flattened_summaries)
                        join_summary_prompt_template = self._get_text_prompt("join_summary_prompt")
                        # response = self._generate_json(summaries_concatenated, join_summary_prompt_template)
                        max_retries = 2
                        schema = json.dumps(SummaryResponse.model_json_schema())
                        for attempt in range(max_retries + 1):
                            response = self._generate_json(summaries_concatenated, join_summary_prompt_template, feature="CHECKLIST_CREATION", schema=schema)
                            try:
                                validated_response = SummaryResponse.model_validate_json(response)
                                response = json.dumps(validated_response.model_dump())
                                break
                            except ValidationError as v:
                                logger.bind(phase="data_ingestion").error(
                                    f"Validation error in summary response for {metadata['id']} on attempt {attempt+1}: {v}")
                                if attempt == max_retries:
                                    logger.bind(phase="data_ingestion").error(
                                        f"Final validation failure for summary response for {metadata['id']}. Skipping this document."
                                    )
                        json_obj = self.__load_summary_response(response, metadata)
                    return (json_obj,)

            elif str(metadata["regulator_document_type"]) in [
                "circulars",
                "notifications",
            ]:
                full_text = self.statedb_manager.get_file_text(doc_id=metadata["id"])
                try:
                    if prompt_name == "action_summary":
                        prompt_template = self._get_text_prompt(prompt_name)
                        json_obj = self._generate_json(
                            full_text, prompt_template, model_name="REGLLM_BASE_MODEL_NAME"
                        )
                        json_obj = self.__process_meta_response(
                            meta=json_obj, metadata=metadata
                        )
                        return json_obj
                    elif prompt_name == "circular_number":
                        prompt_template = self._get_text_prompt(prompt_name)
                        pdf_text = self.statedb_manager.get_first_page_text(
                            doc_id=metadata["id"]
                        )
                        input_text = prompt_template.format(context=pdf_text)
                        response = self.generator.generate_response(input_text, feature = "CHECKLIST_CREATION")
                        json_obj = self._process_circular_number_response(response=response)
                        return json_obj
                except Exception as e:
                    logger.bind(phase="data_ingestion").error(f"Error while processing prompt: {prompt_name} for file: {metadata['id']}. Error: {str(e)}")
                    print("An error occurred:",e,flush=True)
            else:
                return

        except Exception as e:
            print("An error occurred while processing text prompt:", str(e))
            traceback.print_exc()
        # return json_obj
    
    @trace
    def process_graph_prompt(self, file_text, metadata, prompt_name):
        all_relations = []
        prompt = self.__get_graph_prompt(prompt_name=prompt_name)
        all_text = self.master_parser.process_long_pdf_in_chunks(doc_id=metadata['id'])
        for index, pdf_text in enumerate(all_text):
            max_retries = 2
            for attempt in range(max_retries + 1):
                schema = DocumentKnowledgeGraphSchema.model_json_schema()
                response_text = self._generate_json(pdf_text=pdf_text, final_prompt=prompt, feature="CHECKLIST_CREATION", schema=schema)
                try:
                    validated_response = DocumentKnowledgeGraphSchema.model_validate_json(response_text)
                    response_text = json.dumps(validated_response.model_dump())
                    break
                except ValidationError as v:
                    logger.bind(phase="data_ingestion").error(
                        f"Validation error in graph prompt response for {metadata['id']} on attempt {attempt+1}: {v}")
                    if attempt == max_retries:
                        logger.bind(phase="data_ingestion").error(
                            f"Final validation failure for graph prompt response for {metadata['id']}. Skipping this document."
                        )
            all_relations.append(response_text)
            logger.bind(phase="data_ingestion").info(f"Response for chunk {index+1}:\n{response_text}")
        if len(all_relations) > 1:
            response_text = self._concatenate_json_strings(*all_relations)
        else:
            response_text = all_relations[0]
        return response_text
    

    @trace_datapipeline(phase="data_ingestion")
    def _generate_json(self, pdf_text, final_prompt, feature = None, schema=None):
        if schema is None:
            final_prompt = final_prompt.format(context=pdf_text)
        else:
            final_prompt = final_prompt.format(context=pdf_text, schema=schema)
        #final_prompt = final_prompt.format(context=pdf_text)
        output = self.generator.generate_response(final_prompt, response_format="json", feature=feature)

        logger.bind(phase="data_ingestion").info(f"generate_json:- {output}")
        print("generate_json:-",output)
        response_text = output
        if "```" in response_text.strip():
            response_text = self.extract_json(response_text)
        return response_text
    
    def _process_circular_number_response(self, response):
        json_obj = {"circular_number": response}
        if "\n" in response:
            correct_circ_num = response.strip().split("\n")
            correct_circ_num = [element.strip() for element in correct_circ_num]
            correct_circ_num = "".join(correct_circ_num[1:])
        else:
            correct_circ_num = response
        norm_number = correct_circ_num.replace(" ", "")
        json_obj["norm_number"] = norm_number
        json_obj["table_circular_number"] = correct_circ_num
        return json_obj

    def __load_summary_response(self, response, metadata):
        summary_obj=json.loads(response)
        correct_circ_num = metadata.get('circular_number', None)
        if correct_circ_num is None:
            correct_circ_num = metadata.get("subject", "N/A")
        json_obj = self._process_circular_number_response(correct_circ_num)
        # json_obj["table_circular_number"] = correct_circ_num
        # norm_number = correct_circ_num.replace(" ", "")
        json_obj['summary'] = summary_obj['summary']
        # json_obj["norm_number"] = norm_number
        return json_obj
    
    def __process_meta_response(self, meta, metadata):
        json_obj = json.loads(meta)
        if "circular_number" in metadata:
            if "\n" in metadata["circular_number"]:
                correct_circ_num = metadata["circular_number"].strip().split("\n")
                correct_circ_num = [element.strip() for element in correct_circ_num]
                correct_circ_num = "".join(correct_circ_num[1:])
            else:
                correct_circ_num = metadata["circular_number"]
            norm_number = correct_circ_num.replace(" ", "")
            json_obj["table_circular_number"] = correct_circ_num
            json_obj["norm_number"] = norm_number
        json_obj["Status"] = "Unread"
        prev_deadline = json_obj.get("PreviousDeadline", "")
        new_deadline = json_obj.get("NewDeadline", "")
        json_obj["summary"] = json_obj.get("Summary", "")
        try:
            prev_obj = datetime.strptime(prev_deadline, "%B %d, %Y")
            prev_deadline = prev_obj.strftime("%d-%m-%Y")
        except Exception:
            pass
        try:
            new_obj = datetime.strptime(new_deadline, "%B %d, %Y")
            new_deadline = new_obj.strftime("%d-%m-%Y")
        except Exception:
            pass
        if (
            prev_deadline == "N/A"
            or prev_deadline == "None"
            or prev_deadline is None
        ):
            prev_deadline = "Not applicable"
        if new_deadline == "N/A" or new_deadline == "None" or new_deadline is None:
            new_deadline = "Not applicable"
        json_obj["PreviousDeadline"] = prev_deadline
        json_obj["NewDeadline"] = new_deadline
        return json_obj
    
    @trace_datapipeline(phase="data_ingestion")
    def _concatenate_json_strings(self, *json_strings):
        """
        Concatenate multiple JSON strings by merging their arrays.
        
        Args:
            *json_strings: Variable number of JSON string arguments
            
        Returns:
            str: Concatenated JSON as string
        """
        merged_data = {
            "referredDocuments": [],
            "changedDocuments": []
        }
        
        for json_str in json_strings:
            try:
                # Parse JSON string to dictionary
                data = json.loads(json_str.strip())
                
                # Extend arrays (concatenate lists)
                if "referredDocuments" in data:
                    merged_data["referredDocuments"].extend(data["referredDocuments"])
                
                if "changedDocuments" in data:
                    merged_data["changedDocuments"].extend(data["changedDocuments"])
                    
            except json.JSONDecodeError as e:
                print(f"Error parsing JSON: {e}")
                continue
        
        # Convert back to JSON string
        return json.dumps(merged_data, indent=2)