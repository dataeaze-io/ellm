# from backend.non_functional_block.data_pipeline.regulators.sebi.prompt_factory import kgraph_prompt, checklist_prompt, action_plan_prompt
from backend.non_functional_block.data_pipeline.core.prompt_processor import DZPromptProcessor
from backend.non_functional_block.data_pipeline.core.master_document_parser import MasterDocumentParser
import os
import json

# from backend.non_functional_block.data_pipeline.core.master_document_parser import MasterDocumentParser
# from backend.non_functional_block.data_pipeline.core.master_document_parser_mineru import MasterDocumentParser
import os
import time
from datetime import datetime
from backend.non_functional_block.data_pipeline.section_extractor.docling_sectionextractor import  DocumentExtractionClient
from backend.non_functional_block.data_pipeline.core.checklist_processor import (
    ChecklistProcessor,
)
from backend.non_functional_block.data_pipeline.core.checklist_rephrase import (
    ChecklistRephraseProcessor,
)
from backend.non_functional_block.data_pipeline.core.handler import (
    get_section_extractor_handler,
)
from backend.non_functional_block.data_pipeline.core.prompt_processor import (
    DZPromptProcessor,
)
from tqdm import tqdm
import logging

from backend.utils.tracer import trace

class RegulatorGenericPromptProcessor(DZPromptProcessor):
    def __init__(self, config, generator, prompts, connector, statedb_manager) -> None:
        self.config = config
        self.generator = generator
        self.prompts = prompts
        self.connector = connector
        self.statedb_manager = statedb_manager
        self.master_parser = DocumentExtractionClient(config=config, connector=connector, text_db=self.statedb_manager.text_db)
        # self.master_parser = get_section_extractor_handler(
        #     config=config, connector=connector, text_db=self.statedb_manager.text_db
        # )
        self.checklist_processor = ChecklistProcessor(
            generator=generator,
            system_prompt=self.prompts["textdb"]["system_prompt"],
            config=config,
        )
        self.checklist_rephrase_processor = ChecklistRephraseProcessor(
            generator=generator
        )

    def _get_text_prompt(self, prompt_name):
        if prompt_name in self.prompts["textdb"]:
            return self.prompts["textdb"][prompt_name]

    def __get_graph_prompt(self, prompt_name):
        if prompt_name in self.prompts["graphdb"]:
            return self.prompts["graphdb"][prompt_name]

    @trace
    def extract_action_from_section(self, all_sections, prompt, metadata):
        try:
            action_generation_start = time.perf_counter()
            # json_obj = {}
            correct_circ_num = metadata.get("circular_number", None)
            if correct_circ_num is None:
                correct_circ_num = metadata.get("subject", " ")
            json_obj = self._process_circular_number_response(correct_circ_num)
            # json_obj["table_circular_number"] = correct_circ_num
            # norm_number = correct_circ_num.replace(" ", "")

            # json_obj["norm_number"] = norm_number

            section_wise_prompt = prompt
            all_responses = []
            for section in all_sections:
                extracted_text = section["text"]
                chapter_name = section["chapter_name"]
                extracted_text = chapter_name + "\n" + extracted_text
                final_prompt = section_wise_prompt.format(context=extracted_text)

                # response_content = self.generator.invoke(final_prompt).content
                response_content = self.generator.generate_response(
                    final_prompt,
                    model_name=self.config["GENERATOR"]["CHECKLIST_MODEL_NAME"],
                )

                response_json = self.extract_json(response_content)
                if response_json:
                    # response_json = json.loads(response_json)
                    response_json["chapter_name"] = chapter_name
                    all_responses.append(response_json)
            json_obj["auditor_checklist"] = all_responses
            action_generation_end = time.perf_counter()
            print(
                "Time taken to generate checklist: ",
                action_generation_end - action_generation_start,
                flush=True,
            )
            return json_obj
        except Exception as e:
            logging.warning(f"Error while extracting action from section : {str(e)}")
    
    def generate_unique_ids_for_checklist(self, data):
        formatted_json = json.dumps(data, indent=4)
        data = json.loads(formatted_json)
        for chapter_index, chapter in enumerate(data.get("auditor_checklist", [])):
            chapter_id = chapter.get("id") or f"chapter_{chapter_index + 1:03d}"
            for action_index, action in enumerate(chapter.get("checklist", [])):
                action_id = f"{chapter_id}_{action_index + 1:03d}"
                action["unique_action_id"] = (
                    action_id  # Assign unique ID for the action
                )
                if action.get("steps"):
                    action["steps_id"] = f"{action_id}_steps"
        return data
    
    @trace
    def process_text_prompt(self, file_text, metadata, prompt_name, file_info=None):
        try:
            if (
                str(metadata["regulator_document_type"])
                in self.config["REGULATOR_DOC_PROCESS_PROMPT"]
            ):  # ["master_circulars", "master_directions", "upload_doc", "circulars"]:
                if prompt_name == "create_checklist_prompt" and 'sheet_name' in metadata.keys():
                    page_count=self.statedb_manager.text_db.execute_query(f"""select count(*) from docmeta where id like '{metadata['id']}-%' and meta->>'doc_type'='page';""")
                    page_count = page_count[0]['count']
                    final_checklist = []
                    for i in range(page_count):
                        text1=self.statedb_manager.text_db.execute_query(f"select text from doctext where id = '{metadata['id']}-{i}';")
                        content=""
                        content_dict = {}
                        for j in file_info['column_list']:
                            content += j+': '+str(json.loads(text1[0]['text'])[j])+'\n'
                            content_dict[j] = str(json.loads(text1[0]['text'])[j])
                        res1 = self.generator.generate_response(self.prompts['textdb']["create_checklist_prompt"].format(context=content))
                        res1 = self.extract_json(res1)
                        json_string = text1[0]['text']#json.dumps(context)
                        action_steps = self.generator.generate_response(self.prompts['textdb']["action_steps_prompt"].format(checklist=res1, section_text=json_string))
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
                                        'steps': item_a['steps_required'],
                                        'action_item': item_b['action_item']
                                    }
                                    preprocessed_text_span = {key.lower().replace(" ", "_"): value for key, value in item_a['text_span'].items()}
                                    data1.update(preprocessed_text_span)
                                    combined_checklist['checklist'].append(data1)
                    
                        final_checklist.append({'chapter_name':f'{int(i)+1}'+'_row','checklist':combined_checklist['checklist']})
                    return ({"auditor_checklist":final_checklist},)
                elif prompt_name == "create_checklist_prompt":
                    print("in create_checklist_prompt", metadata["id"], flush=True)
                    metadata = self.statedb_manager.text_db.execute_query(
                        f"select meta from docmeta where id = '{metadata['id']}'"
                    )[0]["meta"]
                    print("Inside process_text_prompt : ",flush = True)
                    print("-----1- Metadata : ", metadata)
                    section_extraction_start = time.perf_counter()
                    extracted_sections = self.master_parser.extract_section(metadata)
                    # print("All sections : ", extracted_sections, flush = True)
                    section_extraction_end = time.perf_counter()

                    all_sections = dict(sections= extracted_sections[f'{metadata["id"]}'])
                    print("All sections : ", all_sections, flush = True)
                    # if all_sections is None:
                    #     # Log that we're skipping this document
                    #     print(f"Skipping document: {metadata.get('filename', 'unknown')}", flush=True)

                    print("-----2")

                    new_file_path = metadata["id"] + ".json"

                    # Extract just the file name from the new file path
                    file_name = os.path.basename(new_file_path)

                    output_file_path = (
                        self.connector.master_pdf_section_path + "/" + file_name
                    )
                    self.connector.save_json(
                        all_sections=all_sections, file_location=output_file_path
                    )
                    print("-----3")

                    try:
                        try:
                            if metadata["regulator_document_type"] == "circulars":
                                prompt_name = "circular_checklist_prompt"
                            prompt_template = self._get_text_prompt(prompt_name)

                            action_extraction_start = time.perf_counter()
                            json_obj = self.extract_action_from_section(
                                all_sections=all_sections["sections"],
                                prompt=prompt_template,
                                metadata=metadata,
                            )
                            action_extraction_end = time.perf_counter()

                            output_file_path2 = (
                                self.connector.master_pdf_section_path
                                + "/"
                                + f"checklist_{file_name}"
                            )
                            self.connector.save_json(
                                all_sections=json_obj, file_location=output_file_path2
                            )

                            audit_span_extraction_start = time.perf_counter()
                            new_checklist = self.checklist_processor.main(
                                section_json_path=all_sections["sections"],
                                checklist_path=json_obj,
                                span_prompt=self.prompts["textdb"]["span_prompt"],
                                action_steps_prompt=self.prompts["textdb"][
                                    "action_steps_prompt"
                                ],
                            )
                            audit_span_extraction_end = time.perf_counter()
                        except Exception as e:
                            print("Error debugging ------------ : ",str(e))
                        print("")
                        print("-----4")
                        # print("~~~~~22222",new_checklist,flush=True)
                        output_file_path3 = (
                            self.connector.master_pdf_section_path
                            + "/"
                            + f"updated_checklist_{file_name}"
                        )
                        self.connector.save_json(
                            all_sections=new_checklist, file_location=output_file_path3
                        )
                        print("~~~~~~3333", flush=True)
                        # rephrase_checklist = self.checklist_rephrase_processor.process_checklist(checklist_json_path=new_checklist, action_rephrase_prompt=self.prompts["textdb"]["action_rephrase_prompt"], step_rephrase_prompt=self.prompts["textdb"]["step_rephrase_prompt"])
                        # print("~~~~~1111",rephrase_checklist,flush=True)
                        formatted_checklist = self.generate_unique_ids_for_checklist(
                            new_checklist
                        )
                        print("~~~~~~~~~~~~~~", flush=True)
                        unique_ids_generation_end = time.perf_counter()

                        print(
                            "Time taken for section extraction : ",
                            section_extraction_start - section_extraction_end,
                        )
                        print(
                            "Time taken bet section extraction & action extraction : ",
                            section_extraction_end - action_extraction_start,
                        )
                        print(
                            "Time taken for action extraction : ",
                            action_extraction_start - action_extraction_end,
                        )
                        print(
                            "Time taken bet action extraction & audit span : ",
                            action_extraction_end - audit_span_extraction_start,
                        )
                        print(
                            "Time taken for audit span extraction : ",
                            audit_span_extraction_start - audit_span_extraction_end,
                        )
                        print(
                            "Time taken bet audit span extraction and unique id generation : ",
                            audit_span_extraction_end - unique_ids_generation_end,
                        )
                        return (formatted_checklist, all_sections)
                    except Exception as e:
                        print("Error inside create checkilst prompt : ",str(e))
                    
                elif prompt_name == "circular_number":
                    circular_number_extraction_start = time.perf_counter()
                    prompt_template = self._get_text_prompt(prompt_name)
                    pdf_text = self.statedb_manager.get_first_page_text(
                        doc_id=metadata["id"]
                    )
                    input_text = prompt_template.format(context=pdf_text)
                    response = self.generator.generate_response(
                        input_text,
                        model_name=self.config["GENERATOR"][
                            "CIRCULAR_NUMBER_MODEL_NAME"
                        ],
                    )
                    json_obj = self._process_circular_number_response(response=response)
                    circular_number_extraction_end = time.perf_counter()
                    print(
                        "Time taken for circular number extraction : ",
                        circular_number_extraction_start
                        - circular_number_extraction_end,
                    )
                    return (json_obj,)
                elif prompt_name == "summary_prompt":
                    summary_extraction_start = time.perf_counter()

                    all_summaries = []
                    prompt_template = self._get_text_prompt(prompt_name)
                    all_text = self.master_parser.process_long_pdf_in_chunks(
                        doc_id=metadata["id"]
                    )
                    print("$$$$$$$$$$", all_text)
                    for pdf_text in all_text:
                        response = self._generate_json(
                            pdf_text,
                            prompt_template,
                            model_name=self.config["GENERATOR"]["SUMMARY_MODEL_NAME"],
                        )
                        json_obj = self.__load_summary_response(response, metadata)
                        all_summaries.append(json_obj["summary"])
                    if len(all_text) > 1:
                        summaries_concatenated = "\n".join(all_summaries)
                        join_summary_prompt_template = self._get_text_prompt(
                            "join_summary_prompt"
                        )
                        response = self._generate_json(
                            summaries_concatenated,
                            join_summary_prompt_template,
                            model_name=self.config["GENERATOR"]["SUMMARY_MODEL_NAME"],
                        )
                        json_obj = self.__load_summary_response(response, metadata)
                        print("111111111111111", json_obj)
                    summary_extraction_end = time.perf_counter()
                    print(
                        "Time taken for summary extraction : ",
                        summary_extraction_start - summary_extraction_end,
                    )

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
                            full_text, prompt_template, model_name="regllm_base_model"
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
                        response = self.generator.generate_response(
                            input_text,
                            model_name=self.config["GENERATOR"][
                                "CIRCULAR_NUMBER_MODEL_NAME"
                            ],
                        )
                        json_obj = self._process_circular_number_response(
                            response=response
                        )
                        return json_obj
                except Exception as e:
                    logging.warning(f"Error while processing text prompt for circulars/notifications : {str(e)}")
                    print("An error occurred:123", e, flush=True)
            else:
                return

        except Exception as e:
            logging.warning(f"Error while processing text prompt : {str(e)}")
            print("An error occurred:abc", e, flush=True)
        # return json_obj
    
    @trace
    def process_graph_prompt(self, file_text, metadata, prompt_name):
        if str(metadata["regulator_document_type"]) != "circulars":
            return
        pdf_text = file_text
        prompt = self.__get_graph_prompt(prompt_name=prompt_name)
        response_text = self._generate_json(
            pdf_text=pdf_text,
            final_prompt=prompt,
            model_name=self.config["GENERATOR"]["REFERENCES_CHANGES_MODEL_NAME"],
        )
        return response_text

    def _generate_json(self, pdf_text, final_prompt, model_name=None):
        try:    
            final_prompt = final_prompt.format(context=pdf_text)
            output = self.generator.generate_response(final_prompt, model_name=model_name)
            print("generate_json:-", output)
            response_text = output
            if "```" in response_text.strip():
                response_text = self.extract_json(response_text)
            return response_text
        except Exception as e:
            logging.warning(f"Error while generating json : {str(e)}")

    def _process_circular_number_response(self, response):
        try:    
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
        except Exception as e:
            logging.warning(f"Error while processing circular number response : {str(e)}")

    def __load_summary_response(self, response, metadata):
        try:
            summary_obj = json.loads(response)
            correct_circ_num = metadata.get("circular_number", None)
            if correct_circ_num is None:
                correct_circ_num = metadata.get("subject", "N/A")
            json_obj = self._process_circular_number_response(correct_circ_num)
            # json_obj["table_circular_number"] = correct_circ_num
            # norm_number = correct_circ_num.replace(" ", "")
            json_obj["summary"] = summary_obj["summary"]
            # json_obj["norm_number"] = norm_number
            return json_obj
        except Exception as e:
            logging.warning(f"Error while loading summary response : {str(e)}")

    def __process_meta_response(self, meta, metadata):
        try:    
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
            if prev_deadline == "N/A" or prev_deadline == "None" or prev_deadline is None:
                prev_deadline = "Not applicable"
            if new_deadline == "N/A" or new_deadline == "None" or new_deadline is None:
                new_deadline = "Not applicable"
            json_obj["PreviousDeadline"] = prev_deadline
            json_obj["NewDeadline"] = new_deadline
            return json_obj
        
        except Exception as e:
            logging.warning(f"Error while processing meta response : {str(e)}")
