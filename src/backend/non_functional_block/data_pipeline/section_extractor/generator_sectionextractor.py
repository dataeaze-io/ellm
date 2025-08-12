
import fitz  # Import PyMuPDF
import json
from tqdm import tqdm
import re
import os

from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.non_functional_block.data_pipeline.core.json_schemas import HeaderTextPair, HeaderSection
from pydantic import ValidationError
from src.backend.non_functional_block.data_pipeline.core.abstrct_sectionextractor import AbstractSectionextractor

class GeneratorSectionextractor(AbstractSectionextractor):
    def __init__(self, config, **kwargs) -> None:
        self.config = config
        self.all_responses = []

        required_keys = [
            'connector',
            'generator',
            'text_db',
            'save_dir',
            'string_match_prompt',
            'recreation_prompt'
        ]

        missing_keys = [key for key in required_keys if key not in kwargs]
        if missing_keys:
            raise ValueError(f"Missing required kwargs: {', '.join(missing_keys)}")

        self.connector = kwargs['connector']
        self.client = kwargs['generator']
        self.text_db = kwargs['text_db']
        self.save_dir = kwargs['save_dir']
        self.string_match_prompt = kwargs['string_match_prompt'] 
        self.recreation_prompt = kwargs['recreation_prompt']


    @trace_datapipeline(phase="data_ingestion")
    def process_pdf_in_chunks(self, file_path, chunk_size=25, remainder_threshold=10):
        all_texts = []
    # Open the PDF document
        pdf_document = fitz.open(file_path)
        
        total_pages = pdf_document.page_count
        
        if total_pages <= chunk_size + remainder_threshold:
            # Process all pages at once if the total pages are within the threshold
            all_text = ''
            for page_num in tqdm(range(total_pages)):
                page = pdf_document[page_num]
                # Get text from the page
                text = page.get_text()
                all_text += text
            all_texts.append(all_text)
        else:
            # Process the PDF in chunks
            for start_page in range(0, total_pages, chunk_size):
                end_page = min(start_page + chunk_size, total_pages)
                # Check if the remainder is within the threshold
                if start_page + chunk_size >= total_pages - remainder_threshold:
                    end_page = total_pages  # Include all remaining pages in the last chunk

                chunk_text = ''
                logger.bind(phase="data_ingestion").info(f"Processing pages {start_page + 1} to {end_page}")
                print(f"Processing pages {start_page + 1} to {end_page}")
                
                for page_num in tqdm(range(start_page, end_page)):
                    page = pdf_document[page_num]
                    # Get text from the page
                    text = page.get_text()
                    chunk_text += text
                all_texts.append(chunk_text)
                
                if end_page == total_pages:
                    break
            
        return all_texts
    
    @trace_datapipeline(phase="data_ingestion")
    def extract_json(self, output):
        logger.bind(phase="data_ingestion").info(f"In extract_json method for {output}")
        start_markers = ["##json format","#json format","#json","```json:", "```json", "```"]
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


    @trace_datapipeline(phase="data_ingestion")
    def extract_string_match(self, all_text):
        schema = json.dumps(HeaderSection.model_json_schema())
        final_prompt = self.string_match_prompt.format(all_text=all_text, schema=schema)

        # final_prompt = [{"role": "system", "content": "You are a Skilled Audit assistant."},
        #                 {"role": "user", "content": final_prompt}]
        # response = self.client.chat.completions.create(

        #         model="gpt-4o",  # model = "deployment_name".
        #         messages=final_prompt,
        #         temperature=0.01
        #     )                                                              #gpt
        # response_content = response.choices[0].message.content
        # response_content = self.client.generate_response(final_prompt, response_format="json") #claude
        max_retries = 2
        for attempt in range(max_retries + 1):
            response_content = self.client.generate_response(final_prompt, response_format="json", feature="CHECKLIST_CREATION")
            
            #Remove control characters 
            response_content = re.sub(r'[\x00-\x1f\x7f]', '', response_content)
            try:
                validated_response = HeaderSection.model_validate_json(response_content)
                response_content = json.dumps(validated_response.model_dump())
                break
            except ValidationError as v:
                logger.bind(phase="data_ingestion").error(
                    f"Validation error in relevancy response on attempt {attempt+1}: {v}")
                if attempt == max_retries:
                    logger.bind(phase="data_ingestion").error(
                        "Final validation failure for relevancy response.")

        logger.bind(phase="data_ingestion").info(f"Response content header 144: {response_content}")
        
        print(response_content)

        result = response_content#self.extract_json(response_content)
        logger.bind(phase="data_ingestion").info(f"Extracted result: {result}")
        try:
            result = json.loads(result)
            if isinstance(result, dict):
                if len(result.get('headers')) == 0:
                    result = [{"headers":[{"header": " ", "text": " "}]}]
                elif 'headers' not in result:
                    logger.bind(phase="data_ingestion").info("updating headers result to sections format")
                    result = [{"headers":[{"header": " ", "text": " "}]}]
                else:
                    result = [result]
                # result = [result]
        except Exception:
            result = [{"headers":[{"header": " ", "text": " "}]}]

        return result
    

    @trace_datapipeline(phase="data_ingestion")
    def verify_string_match(self, text_result, result):
        logger.bind(phase="data_ingestion").info(f"In verify_string_match method for {result}")
        latest_index = 0 
        result = result[0].get('headers') or result[0].get('sections')
        for item in result:
            header = item['header']
            index_string_original = item['text']
            # Replace matched characters with an empty string
            index_string = re.sub(r'[^\x00-\x7F]+', '', index_string_original).lower().rstrip('.').replace('"', "").replace("'", "")
            index = text_result.find(index_string)
            count = 0
            item['offset'] = 0
            schema = json.dumps(HeaderTextPair.model_json_schema())
            while index == -1:
                end_prompt = self.recreation_prompt.format(header=header, header_string=index_string, text_result=text_result[latest_index:], schema=schema)
                
                # test_response_content = self.client.generate_response(end_prompt, response_format="json")
                max_retries = 2
                for attempt in range(max_retries + 1):
                    test_response_content = self.client.generate_response(end_prompt, response_format="json", feature="CHECKLIST_CREATION")
                    
                    #Remove control characters 
                    test_response_content = re.sub(r'[\x00-\x1f\x7f]', '', test_response_content)
                    logger.bind(phase="data_ingestion").info(f"Test response content: {test_response_content}")
                    try:
                        validated_response = HeaderTextPair.model_validate_json(test_response_content)
                        test_response_content = json.dumps(validated_response.model_dump())
                        break
                    except ValidationError as v:
                        logger.bind(phase="data_ingestion").error(
                            f"Validation error in verify_string_match response on attempt {attempt+1}: {v}")
                        if attempt == max_retries:
                            logger.bind(phase="data_ingestion").error(
                                "Final validation failure for verify_string_match response. Skipping this chunk.")
                
                if 'header' not in json.loads(test_response_content) or 'text' not in json.loads(test_response_content):
                    logger.bind(phase="data_ingestion").info("Header or text not found in test_response_content.")
                    test_response_content = json.dumps({"header": " ", "text": " "})

                logger.bind(phase="data_ingestion").info(f"Test response content: {test_response_content}")

                logger.bind(phase="data_ingestion").info(f"In verify_string_match test_response_content: {test_response_content}")

                age_obj = test_response_content#self.extract_json(test_response_content)
                try:
                    age_obj = json.loads(age_obj)
                    new_header = age_obj['header']
                    new_text = age_obj['text']
                    count += 1
                    index_string = new_text.lower().rstrip('.').replace('"', "'")
                    index = text_result.find(index_string)
                    item['header'] = new_header
                    item['text'] = new_text
                    item['offset'] = len(index_string_original)
                except Exception:
                    count += 1
                if count > 9:
                    index = latest_index
                    item['offset'] = 0
            # print(index, "Verify index")
            latest_index = index

        return result


    @trace_datapipeline(phase="data_ingestion")
    def extract_action_from_section(self, all_sections, prompt, metadata, regulator=None):
        json_obj = {}
        correct_circ_num = metadata["subject"]
        json_obj["table_circular_number"] = correct_circ_num
        norm_number = correct_circ_num.replace(" ", "")
        
        json_obj["Status"] = "Unread"
        json_obj["norm_number"] = norm_number

        # print("Json Obj", json_obj)

        section_wise_prompt = prompt
        all_responses = []
        for section in all_sections:
            extracted_text = section['text']
            chapter_name = section['chapter_name']
            final_prompt = section_wise_prompt.format(text=extracted_text)

            # final_prompt = [{"role": "system", "content": "You are a Skilled Audit assistant."},
            #             {"role": "user", "content": final_prompt}]
            # response = self.client.chat.completions.create(

            #         model="gpt-4o",  # model = "deployment_name".
            #         messages=final_prompt,
            #         temperature=0.01
            #     )
            
            # response_content = response.choices[0].message.content
            response_content = self.client.generate_response(final_prompt, response_format="json", feature="CHECKLIST_CREATION")


            # print(response_content)

            response_json = response_content#self.extract_json(response_content)
            response_json = json.loads(response_json)
            response_json['chapter_name'] = chapter_name
            # print(response_json)
            all_responses.append(response_json)
        json_obj['auditor_checklist'] = all_responses

        if self.text_db is not None:
            self.text_db.update_metadata(id=str(metadata["id"]), updates=json_obj, regulator = regulator)

        if self.save_dir is not None:
            action_save_path = os.path.join(self.save_dir, 'audit_checklist')
            os.makedirs(action_save_path, exist_ok=True)
            final_section_path = os.path.join(action_save_path, f'{metadata["id"]}_audit_checklist.json')
            with open(final_section_path, 'w') as json_file:
                json.dump(all_responses, json_file, indent=4)

        return json_obj
    

    @trace_datapipeline(phase="data_ingestion")
    def extract_section(self, file_text, metadata=None, regulator=None, max_page_count=5):
        # all_texts = self.process_pdf_in_chunks(file_path)
        # page_count = self.connector.get_page_count(file_path)
        page_count_query_template = "select count(*) as count from docmeta where id like '{doc_id}%' and meta->>'doc_type'='page';"
        logger.bind(phase="data_ingestion").info(f"Processing extract section for {metadata}")
        print("Processing extract section for", metadata, flush=True)
        page_count_query = page_count_query_template.format(doc_id=metadata['id'])
        total_pages = self.text_db.execute_query(page_count_query)
        page_count = int(total_pages[0]['count'])
        all_sections = []
        if page_count <= max_page_count:
            all_text = file_text#self.connector.get_pdf_text(file_path)
            all_text = re.sub(r'[^\x00-\x7F]+', '', all_text)
            all_sections.append({'chapter_name': metadata['subject'], 'text': all_text})
        else:
            all_texts = self.process_long_pdf_in_chunks(doc_id=metadata['id'])#self.connector.process_long_pdf_in_chunks(file_path=file_path)
            for all_text in all_texts:
                all_text = re.sub(r'([a-zA-Z]+)\d+', r'\1', all_text)
                all_text = re.sub(r'[\n\s]+', ' ', all_text).lower()
                # Replace matched characters with an empty string
                all_text = re.sub(r'[^\x00-\x7F]+', '', all_text)
                all_text = all_text.replace("‘", "'").replace("’", "'").replace("“", "'").replace("”", "'").replace('"', "").replace("'", "")
                result = self.extract_string_match(all_text)
                result_items = self.verify_string_match(all_text, result)
                previous_index = 0
                for i in tqdm(range(len(result_items))):
                    start = result_items[i]['text']
                    start = re.sub(r'[^\x00-\x7F]+', '', start).lower().rstrip('.').replace('"', "").replace("'", "")
                    start_offset = len(result_items[i]['header']) + result_items[i]['offset']
                    try:
                        end = result_items[i+1]['text']
                        end = re.sub(r'[^\x00-\x7F]+', '', end).lower().rstrip('.').replace('"', "").replace("'", "")
                        end_offset = len(result_items[i+1]['header']) + result_items[i+1]['offset']
                    except IndexError:
                        end = None
                        end_offset = 0

                    extracted_text, previous_index = self.extract_text_block(start, end, all_text, previous_index, start_offset=start_offset, end_offset=end_offset)

                    if len(extracted_text) > int(self.config['SECTION_EXTRACTOR']['MAX_TEXT_LENGTH']):
                        result = self.extract_string_match(extracted_text)
                        result_items2 = self.verify_string_match(extracted_text, result)
                        previous_index2 = 0
                        for j in tqdm(range(len(result_items2))):
                            start2 = result_items2[j]['text']
                            start2 = re.sub(r'[^\x00-\x7F]+', '', start2).lower().rstrip('.').replace('"', "").replace("'", "")
                            start_offset2 = len(result_items2[i]['header']) + result_items2[i]['offset']
                            try:
                                end2 = result_items2[j+1]['text']
                                end2 = re.sub(r'[^\x00-\x7F]+', '', end2).lower().rstrip('.').replace('"', "").replace("'", "")
                                end_offset2 = len(result_items2[i+1]['header']) + result_items2[i+1]['offset']
                            except IndexError:
                                end2 = None
                                end_offset2 = 0

                            extracted_text2, previous_index2 = self.extract_text_block(start2, end2, extracted_text, previous_index2, start_offset=start_offset2, end_offset=end_offset2)
                            all_sections.append({'chapter_name': result_items2[j]['header'], 'text': extracted_text2})
                    else:
                        all_sections.append({'chapter_name': result_items[i]['header'], 'text': extracted_text})
        section_dict = {
            "sections": all_sections
        }

        # if self.text_db is not None:
        #     self.text_db.update_metadata(id=str(metadata["id"]), updates=section_dict, regulator = regulator)

        if self.save_dir is not None:
            save_path = os.path.join(self.save_dir, 'section_extracts')
            os.makedirs(save_path, exist_ok=True)
            final_section_path = os.path.join(save_path, f'{metadata["id"]}_section_extracts.json')
            with open(final_section_path, 'w') as json_file:
                json.dump(all_sections, json_file, indent=4)

        # section_dict = {metadata['id']:section_dict}
        return section_dict


    @trace_datapipeline(phase="data_ingestion")
    def process_long_pdf_in_chunks(self, doc_id):
        chunk_size = int(self.config["CHECKLIST_CHUNK_SIZE"])
        remainder_threshold = int(self.config["CHECKLIST_REMAINDER_THRESHOLD"])
        all_texts = []
        page_count_query_template = "select count(*) as count from docmeta where id like '{doc_id}%' and meta->>'doc_type'='page';"
        page_count_query = page_count_query_template.format(doc_id=doc_id)
        total_pages = self.text_db.execute_query(page_count_query)
        total_pages = int(total_pages[0]['count'])
            
        if total_pages <= chunk_size + remainder_threshold:
            # Process all pages at once if the total pages are within the threshold
            doc_text_template = "select text from doctext where id ='{doc_id}';"
            doc_text_query = doc_text_template.format(doc_id=doc_id)
            all_text = self.text_db.execute_query(doc_text_query)
            all_text = all_text[0]['text']
            all_texts.append(all_text)
        else:
            # Process the PDF in chunks
            for start_page in range(0, total_pages, chunk_size):
                end_page = min(start_page + chunk_size, total_pages)
                # Check if the remainder is within the threshold
                if start_page + chunk_size >= total_pages - remainder_threshold:
                    end_page = total_pages  # Include all remaining pages in the last chunk

                chunk_text = ''
                logger.bind(phase="data_ingestion").info(f"Processing pages {start_page + 1} to {end_page}")
                print(f"Processing pages {start_page + 1} to {end_page}")
                
                for page_num in tqdm(range(start_page, end_page)):
                    page_text_query_template = "select text from doctext where id ='{doc_id}-{page_num}';"
                    page_text_query = page_text_query_template.format(doc_id=doc_id, page_num=page_num)
                    text = self.text_db.execute_query(page_text_query)
                    text = text[0]['text']
                    chunk_text += text
                all_texts.append(chunk_text)
                
                if end_page == total_pages:
                    break
            
        return all_texts