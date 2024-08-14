# from backend.non_functional_block.data_pipeline.regulators.sebi.prompt_factory import kgraph_prompt, checklist_prompt, action_plan_prompt
from backend.non_functional_block.data_pipeline.core.prompt_processor import DZPromptProcessor
from backend.non_functional_block.data_pipeline.core.master_document_parser import MasterDocumentParser
import os
import json
from datetime import datetime

class RegulatorGenericPromptProcessor(DZPromptProcessor):
    def __init__(self, generator, prompts, connector) -> None:
        self.generator=generator
        self.prompts = prompts
        self.connector = connector
        self.master_parser = MasterDocumentParser(generator=generator, connector=connector)

    def __get_text_prompt(self, prompt_name):
        if prompt_name in self.prompts["textdb"]:
            return self.prompts["textdb"][prompt_name]
        
    def __get_graph_prompt(self, prompt_name):
        if prompt_name in self.prompts["graphdb"]:
            return self.prompts["graphdb"][prompt_name]
        
    # def __get_pdf_text(self,file):
    #     try:
    #         doc = fitz.open(file)
    #         full_text = ""
    #         for page_num in range(doc.page_count):
    #             page = doc.load_page(page_num)
    #             text = page.get_text()
    #             full_text += text
    #     except Exception as e:
    #         print("An error occurred:", e)
    #     finally:
    #         doc.close()
    #     return full_text
    def extract_action_from_section(self, all_sections, prompt, metadata):
        json_obj = {}
        correct_circ_num = metadata.get("subject", " ")
        json_obj["table_circular_number"] = correct_circ_num
        norm_number = correct_circ_num.replace(" ", "")
        
        json_obj["Status"] = "Unread"
        json_obj["norm_number"] = norm_number

        section_wise_prompt = prompt
        all_responses = []
        for section in all_sections:
            extracted_text = section['text']
            chapter_name = section['chapter_name']
            final_prompt = section_wise_prompt.format(context=extracted_text)

            response_content = self.generator.invoke(final_prompt).content

            response_json = self.extract_json(response_content)
            response_json = json.loads(response_json)
            response_json['chapter_name'] = chapter_name
            all_responses.append(response_json)
        json_obj['auditor_checklist'] = all_responses
        # self.text_db.update_metadata(id=str(metadata["id"]), updates=json_obj)

        return json_obj


    def process_text_prompt(self, file_path, metadata, prompt_name):
        # try:
            if str(metadata["regulator_document_type"]) == "master_circulars" or str(metadata["regulator_document_type"]) == "master_directions":
                if prompt_name == "create_checklist_prompt":
                    print("in create_checklist_prompt", file_path,flush=True)
                    all_sections = self.master_parser.extract_section(file_path)
                    new_file_path = os.path.splitext(file_path)[0] + ".json"

                    # Extract just the file name from the new file path
                    file_name = os.path.basename(new_file_path)

                    output_file_path = self.connector.master_pdf_section_path +"/"+ file_name
                    self.connector.save_json(all_sections=all_sections, file_location=output_file_path)
                    # if prompt_name == "create_checklist_prompt":
                    prompt_template = self.__get_text_prompt(prompt_name)
                    json_obj = self.extract_action_from_section(all_sections=all_sections, prompt=prompt_template, metadata=metadata)
                    return json_obj
                elif prompt_name == "circular_number":
                    prompt_template = self.__get_text_prompt(prompt_name)
                    pdf_text = self.connector.get_pdf_first_page(file_path=file_path)
                    input_text = prompt_template.format(context=pdf_text)
                    response = self.generator.generate_response(input_text)
                    json_obj = self.__process_circular_number_response(response=response)
                    return json_obj

            elif str(metadata["regulator_document_type"]) == "circulars":
                full_text = self.connector.get_pdf_text(file_path=file_path)
                if prompt_name == "action_summary":
                    prompt_template = self.__get_text_prompt(prompt_name)
                    json_obj = self.__generate_json(full_text, prompt_template)
                    json_obj = self.__process_meta_response(meta=json_obj, metadata=metadata)
                    return json_obj
                elif prompt_name == "circular_number":
                    prompt_template = self.__get_text_prompt(prompt_name)
                    pdf_text = self.connector.get_pdf_first_page(file_path=file_path)
                    input_text = prompt_template.format(context=pdf_text)
                    response = self.generator.generate_response(input_text)
                    json_obj = self.__process_circular_number_response(response=response)
                    return json_obj
            else:
                return
            # print("prompt:-", prompt_name, flush=True)
            # full_text = self.connector.get_pdf_text(file_path=file_path)
            # if prompt_name == "action_summary":
            #     prompt_template = self.__get_text_prompt(prompt_name)
            #     json_obj = self.__generate_json(full_text, prompt_template)
            #     json_obj = self.__process_meta_response(meta=json_obj, metadata=metadata)
            # elif prompt_name == "circular_number":
            #     prompt_template = self.__get_text_prompt(prompt_name)
            #     pdf_text = self.connector.get_pdf_text(file_path=file_path)
            #     input_text = prompt_template.format(context=pdf_text)
            #     response = self.generator.generate_response(input_text)
            #     json_obj = self.__process_circular_number_response(response=response)
            # elif prompt_name == "create_checklist_prompt":

        # except Exception as e:
        #     print("An error occurred:", e)
        # return json_obj
    
    def process_graph_prompt(self, file_path, metadata, prompt_name):
        if str(metadata["regulator_document_type"]) != "circulars":
            return
        pdf_text = self.connector.get_pdf_text(file_path=file_path)
        prompt = self.__get_graph_prompt(prompt_name=prompt_name)
        response_text = self.__generate_json(pdf_text=pdf_text, final_prompt=prompt)
        return response_text
    


    def __generate_json(self, pdf_text, final_prompt):
        final_prompt = final_prompt.format(context=pdf_text)
        output = self.generator.generate_response(final_prompt)
        print("generate_json:-",output)
        response_text = output
        if "```" in response_text.strip():
            response_text = self.extract_json(response_text)
        return response_text
    
    def __process_circular_number_response(self, response):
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

