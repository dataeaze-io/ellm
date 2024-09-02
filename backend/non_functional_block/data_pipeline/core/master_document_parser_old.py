import json
from tqdm import tqdm
import re

class MasterDocumentParser():
    def __init__(self, generator, connector) -> None:
        self.client = generator
        self.connector = connector
        # self.text_db = text_db
        self.string_match_prompt = """
        Extract the headers for all the MAIN sections that are present in the body of the provided text.
        For each of the headers get a short chunk of text that is unique from under the headers section, that is not the header itself, that can be used for string matching in the original text. 
        Return your response in the prescribed json format.
        Wrap the json in ```.
        JsonFormat:
        {{
        "actual header (include the complete header)": "short chunk of text to match the header by."
        }}

        Text:
        {all_text}
        """


        self.recreation_prompt = """
        Find the header that matches the actual header '{header}' in the provided text. 
        I tried to perform string matching with '{header_string}' under the header in the original text, but it did not work. Try not using the full string or extract another short string to match the header by.
        It does not have to be a complete sentence. 
        Wrap the json in ```.
        JsonFormat:
        {{
          "{header}": "short string to match the header by."      
        }}

        Text:
        {text_result}
        """
        

    # def process_pdf_in_chunks(self, file_path, chunk_size=25, remainder_threshold=10):
    #     all_texts = []
    # # Open the PDF document
    #     pdf_document = fitz.open(file_path)
        
    #     total_pages = pdf_document.page_count
        
    #     if total_pages <= chunk_size + remainder_threshold:
    #         # Process all pages at once if the total pages are within the threshold
    #         all_text = ''
    #         for page_num in tqdm(range(total_pages)):
    #             page = pdf_document[page_num]
    #             # Get text from the page
    #             text = page.get_text()
    #             all_text += text
    #         all_texts.append(all_text)
    #     else:
    #         # Process the PDF in chunks
    #         for start_page in range(0, total_pages, chunk_size):
    #             end_page = min(start_page + chunk_size, total_pages)
    #             # Check if the remainder is within the threshold
    #             if start_page + chunk_size >= total_pages - remainder_threshold:
    #                 end_page = total_pages  # Include all remaining pages in the last chunk

    #             chunk_text = ''
    #             print(f"Processing pages {start_page + 1} to {end_page}")
                
    #             for page_num in tqdm(range(start_page, end_page)):
    #                 page = pdf_document[page_num]
    #                 # Get text from the page
    #                 text = page.get_text()
    #                 chunk_text += text
    #             all_texts.append(chunk_text)
                
    #             if end_page == total_pages:
    #                 break
            
        # return all_texts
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

    def extract_text_block(self, start, end, text, previous_index, start_offset=500, end_offset=50):
        start_pattern = start
        end_pattern = end

        # Find the start index
        start_index = text.find(start_pattern)
        # print(start_index)

        if start_index != -1:
            # Adjust the start index based on the start_offset
            adjusted_start_index = max(0, start_index - start_offset)
            start_index = adjusted_start_index

        if end_pattern:
            # Find the end index
            end_index = text.find(end_pattern)
            # print(end_index)

            if end_index != -1:
                # Adjust the end index based on the end_offset
                adjusted_end_index = min(len(text), end_index - end_offset)
                end_index = adjusted_end_index
        else:
            end_index = len(text)

        if start_index != -1 and end_index != -1:
            if start_index <= end_index:
                return text[start_index:end_index].strip(), end_index
            else:
                return text[start_index:].strip(), start_index
        elif start_index != -1 and end_index == -1:
            return text[start_index:].strip(), start_index
        elif start_index == -1 and end_index != -1:
            return text[previous_index:end_index].strip(), end_index
        else:
            return text[previous_index:].strip(), previous_index

    def extract_string_match(self, all_text):

        final_prompt = self.string_match_prompt.format(all_text=all_text)

        response_content = self.client.invoke(final_prompt).content #claude
        
        print(response_content)

        result = self.extract_json(response_content)
        try:
            result = json.loads(result)
        except Exception:
            result = {}

        return result
    
    def verify_string_match(self, text_result, result):
        result_items = list(result.items())
        latest_index = 0 
        for i in range(len(result_items)):
            index_string = result_items[i][1]
            index_string = re.sub(r'[^\x00-\x7F]+', '', index_string).lower().rstrip('.').replace('"',"").replace("'","")
            index = text_result.find(index_string)
            count =0
            while index == -1:
                end_prompt = self.recreation_prompt.format(header=result_items[i][0],header_string=index_string, text_result=text_result[latest_index:])

                test_response_content = self.client.invoke(end_prompt).content

                print(test_response_content)

                age_obj = self.extract_json(test_response_content)
                try:
                    age_obj = json.loads(age_obj)
                    list_val = list(age_obj.values())
                    count += 1
                    index_string = list_val[0].lower().rstrip('.').replace('"',"'")
                    index = text_result.find(index_string)
                    result_items[i] = (result_items[i][0], list_val[0])
                except Exception:
                    count += 1
                if count > 9:
                    index = latest_index

            latest_index = index

        return result_items


    # def extract_action_from_section(self, all_sections, prompt, metadata):
    #     json_obj = {}
    #     correct_circ_num = metadata.get("subject", " ")
    #     json_obj["table_circular_number"] = correct_circ_num
    #     norm_number = correct_circ_num.replace(" ", "")
        
    #     json_obj["Status"] = "Unread"
    #     json_obj["norm_number"] = norm_number

    #     section_wise_prompt = prompt
    #     all_responses = []
    #     for section in all_sections:
    #         extracted_text = section['text']
    #         chapter_name = section['chapter_name']
    #         final_prompt = section_wise_prompt.format(text=extracted_text)

    #         response_content = self.client.invoke(final_prompt).content

    #         response_json = self.extract_json(response_content)
    #         response_json = json.loads(response_json)
    #         response_json['chapter_name'] = chapter_name
    #         all_responses.append(response_json)
    #     json_obj['auditor_checklist'] = all_responses
    #     self.text_db.update_metadata(id=str(metadata["id"]), updates=json_obj)

    #     return json_obj
    
    def extract_section(self, file_path):
        all_texts = self.connector.process_long_pdf_in_chunks(file_path=file_path)
        all_sections = []
        for all_text in all_texts:
            all_text = re.sub(r'\b[a-zA-Z]+\d+\b', '', all_text)
            all_text = re.sub(r'[\n\s]+', ' ', all_text).lower()
            all_text = re.sub(r'[^\x00-\x7F]+', '', all_text)
            all_text = all_text.replace("‘","'").replace("’","'").replace("“","'").replace("”","'").replace('"',"").replace("'","")
            result = self.extract_string_match(all_text)
            result_items = self.verify_string_match(all_text, result)
            previous_index = 0
            for i in tqdm(range(len(result_items))):
                start = result_items[i][1]
                start = re.sub(r'[^\x00-\x7F]+', '', start).lower().rstrip('.').replace('"',"").replace("'","")
                try:
                    end = result_items[i+1][1]
                    end = re.sub(r'[^\x00-\x7F]+', '', end).lower().rstrip('.').replace('"',"").replace("'","")
                except Exception:
                    end = None
                extracted_text, previous_index = self.extract_text_block(start, end, all_text, previous_index, start_offset=100, end_offset=50)

                if len(extracted_text) > 30000:

                    result = self.extract_string_match(extracted_text)
                    result_items2 = self.verify_string_match(extracted_text, result)
                    previous_index2 = 0
                    for j in tqdm(range(len(result_items2))):
                        start2 = result_items2[j][1]
                        start2 = re.sub(r'[^\x00-\x7F]+', '', start2).lower().rstrip('.').replace('"',"").replace("'","")
                        try:
                            end2 = result_items2[j+1][1]
                            end2 = re.sub(r'[^\x00-\x7F]+', '', end2).lower().rstrip('.').replace('"',"").replace("'","")
                        except Exception:
                            end2 = None
                        extracted_text2, previous_index2 = self.extract_text_block(start2, end2, extracted_text, previous_index2, start_offset=100, end_offset=50)
                        all_sections.append({'chapter_name':result_items2[j][0], 'text': extracted_text2})
                else:
                    all_sections.append({'chapter_name': result_items[i][0], 'text': extracted_text})
        return all_sections


# if __name__ == "__main__":
#     # create_checklist_prompt = """
#     # An audit checklist is a tool used during the conduct of an audit. Defined broadly, audit is an inspection or a systematic, independent and documented review of an organisation's financial activities or management systems.
#     # A process audit checklist is a list of questions that you can use to evaluate performance across departments to determine whether processes are functioning effectively.
#     # Generate a comprehensive process audit checklist from the given text. Ensure each action item is clear and concise, capturing critical details necessary for auditing processes. If the given chapters/sections do not contain ANY audit-relevant information or actionable items, return an empty list.

#     # Extract only actions relevant to an auditor. Extract each action item as a seperate entry in the list. You can return an empty list if you do not find any actions as specified.

#     # Return it in the following json format:
#     # {{
#     #     "checklist":[
#     #         {{
#     #             short_title: This will be a short title for the action item
#     #             action_item: A detailed description of the action item, what the auditor is supposed to do. Include all the relevant information.
#     #         }}
#     #     ]
#     # }}
#     # Text:
#     # {text}
    
#     #     """
    
#     config_file = "backend/config/aws_config.toml"
#     secret_config_file = "backend/config/.secrets.toml"
#     cfg = Dynaconf(settings_files=[config_file, secret_config_file])

#     generator = generator_handler(config=cfg)
#     # graph_db = graphdb_handler(config=cfg)
# #     text_db = CompliDataBase(
# #     database_link="postgresql://postgres:postgresPass@localhost:5432/test004"
# # )
    

#     checklist_creator = MasterDocumentParser(generator)
    
#     directory_path = "/home/user/complieaze_3.0/SEBI/testing/master"
    
#     for filename in os.listdir(directory_path):
#         if filename.lower().endswith('.pdf'):

#             file_path = os.path.join(directory_path, filename)
#             print(file_path)
#             all_sections = checklist_creator.extract_section(file_path)

#             print(len(all_sections))
#             output_filename = filename.lower().replace(".pdf", ".json")
#             output_file_path = os.path.join("/home/user/complieaze_3.0/SEBI/testing/section_json", output_filename)

#             with open(output_file_path, 'w') as json_file:
#                 json.dump(all_sections, json_file, indent=4)



