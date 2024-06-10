from openai import AzureOpenAI
import fitz  # Import PyMuPDF
import json
from tqdm import tqdm
import re
from backend.core.handler import graphdb_handler, generator_handler
from dynaconf import Dynaconf
import os
from openai import OpenAI
from backend.core.database import CompliDataBase
import requests
from bs4 import BeautifulSoup
from datetime import datetime


class MasterDocumentParser():
    def __init__(self, generator, text_db, graph_db) -> None:

        self.all_responses = []
        self.client = generator
        self.text_db = text_db
        self.graph_db = graph_db
        self.string_match_prompt = """
        Extract the headers for all the MAIN sections that are present in the body of the provided text.
        For each of the headers get a short chunk of text, that is unique from under it, that is not the header itself, that can be used for string matching in the original text. 
        Return your response in the prescribed json format.
        Wrap the json in ```.
        JsonFormat:
        {{
        "actual header (include the complete header)": "short chunk of text to match the header by."
        }}

        Text:
        {all_text}
        """

        # self.string_match_prompt = """
        #     Exctract all the section headers from the document. For each of the headers get a very short chunk of text, that is not the header itself, that can be used for string matching in the original text. I intend to extract blocks of texts from the original text using this.
        #     Return your response in the prescribed json format. Ignore the sections that are the Introduction, preliminary or is part of the annex.

        #     JsonFormat:
        #     {{
        #     "actual header (include the complete header)": "short text chunk to match the header by."

        #     }}

        #     Document:
        #     {all_text}

        #     """
 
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
    def get_id(self, url):
        id_ind = url.find("id=")
        if id_ind != -1:
            id = url[id_ind+3:]
            if "#" in id:
                id = id[:id.find("#")]
            if "&" in id:
                id = id[:id.find("&")]
            return id
        else:
            return None
        
    def convert_date_format(self, date_str):
    # Parse the date string into a datetime object
        if date_str is None:
            return None
        try:
            date_obj = datetime.strptime(date_str, "%d-%m-%Y")
            # Format the datetime object into the desired format
            return date_obj.strftime("%d-%-m-%Y")
        except Exception:
            return date_str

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
        final_prompt = [{"role": "system", "content": "You are a Skilled Audit assistant."},
                        {"role": "user", "content": final_prompt}]
        response = self.client.chat.completions.create(

                model="gpt-4o",  # model = "deployment_name".
                messages=final_prompt,
                temperature=0.01
            )                                                              #gpt
        response_content = response.choices[0].message.content
        # response_content = self.client.invoke(final_prompt).content #claude
        
        print(response_content)

        result = self.extract_json(response_content)
        try:
            result = json.loads(result)
        except Exception as e:
            result = {}

        return result
    
    def verify_string_match(self, text_result, result):
        result_items = list(result.items())
        latest_index = 0 
        for i in range(len(result_items)):
            index_string = result_items[i][1].lower().rstrip('.').replace('"',"'")
            index = text_result.find(index_string)
            count =0
            while index == -1:
                # print("latest_index", latest_index)
                # print(result_items[i][0], "Section")
                # print(index_string, "String")
                end_prompt = self.recreation_prompt.format(header=result_items[i][0],header_string=index_string, text_result=text_result[latest_index:])
                end_prompt = [{"role": "system", "content": "You are good at extracting text exactly from the provided text"},
                        {"role": "user", "content": end_prompt}]
                
                test_response = self.client.chat.completions.create(

                        model="gpt-4o",  # model = "deployment_name".
                        messages=end_prompt,
                        temperature=0.01
                    )
                
                test_response_content = test_response.choices[0].message.content
                # test_response_content = self.client.invoke(end_prompt).content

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
            # print(index, "Verify index")
            latest_index = index

        return result_items


    def extract_action_from_section(self, all_sections, prompt, metadata):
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
            final_prompt = [{"role": "system", "content": "You are a Skilled Audit assistant."},
                        {"role": "user", "content": final_prompt}]
            response = self.client.chat.completions.create(

                    model="gpt-4o",  # model = "deployment_name".
                    messages=final_prompt,
                    temperature=0.01
                )
            
            response_content = response.choices[0].message.content
            # response_content = self.client.invoke(final_prompt).content

            # print(response_content)

            response_json = self.extract_json(response_content)
            response_json = json.loads(response_json)
            response_json['chapter_name'] = chapter_name
            # print(response_json)
            all_responses.append(response_json)
        json_obj['auditor_checklist'] = all_responses
        self.text_db.update_metadata(id=str(metadata["id"]), updates=json_obj)

        return json_obj
    def match_canonical_name(self, metadata):
        url = metadata['html_link']
        response = requests.get(url)
        links_list =[]
        if response.status_code == 200:  # Check if the request was successful
            # Parse the HTML content
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find all 'a' tags with 'href' attribute
            href_tags = soup.find_all('a', href=True)
            
            # Print all href values
            for tag in href_tags:
                if "mas" in tag['href'].lower():
                    # print(tag['href'], "What is problem", flush = True)
                    uri = tag['href']
                    id = self.get_id(uri)
                    og_name_meta = self.text_db.execute_query(f"SELECT d.meta from docmeta d WHERE d.meta->>'id' = '{id}';")
                    try:
                        og_name = og_name_meta[0]['meta']['subject']
                        text = tag.get_text()
                        links_list.append({'uri': uri, 'text': text, 'og_name': og_name})
                    except:
                        pass
                if "noti" in tag['href'].lower():
                    uri = tag['href']
                    id = self.get_id(uri)
                    og_name_meta = self.text_db.execute_query(f"SELECT d.meta from docmeta d WHERE d.meta->>'id' = '{id}';")
                    try:
                        og_name = og_name_meta[0]['meta']['norm_number']
                        text = tag.get_text()
                        links_list.append({'uri': uri, 'text': text, 'og_name': og_name})
                    except:
                        pass
        return links_list
    def extract_ref_from_section(self, all_sections, prompt, metadata):
        c = 1
        all_queries = []
        links_list = self.match_canonical_name(metadata)
        print(links_list, "LINKS LIST")
        prompt_template = prompt
        current_circular = metadata["subject"].replace('"', "").replace("'","")
        print(current_circular, "Table circular number ")
        curr_date = metadata["date"].replace(".", "-")
        norm_curr_circ = current_circular.replace(" ", "")
        cur_doc_id = metadata.get('id',' ')
        orignial_circular_query = f'MERGE (c{c}:MASTER {{name: "{current_circular}", normalized_name: "{norm_curr_circ}", date: "{curr_date}", document_id: "{cur_doc_id}"}})'
        print("original", orignial_circular_query)
        all_queries.append(orignial_circular_query)
        for section in all_sections:
            full_text = section['text']
            final_prompt = prompt_template.format(text=full_text)
            final_prompt = [{"role": "system", "content": "You are a Skilled Audit assistant."},
                        {"role": "user", "content": final_prompt}]
            response = self.client.chat.completions.create(

                    model="gpt-4o",  # model = "deployment_name".
                    messages=final_prompt,
                    temperature=0.01
                )
            
            response_content = response.choices[0].message.content
            print(response_content)
            # print(type(json_data), flush=True)
            # print(json_data, flush=True)
            
            try:
                json_data = self.extract_json(response_content)
                json_data = json.loads(json_data)
                for refer_doc in json_data["referredDocuments"]:
                    c += 1
                    ref_circ = refer_doc["document_identifier"]
                    # print(ref_circ, "claude ref")
                    for entry in links_list:
                        if ref_circ in entry['text']:
                            ref_circ = entry['og_name']
                    # print(ref_circ, "final ref")
                    norm_ref_cir = ref_circ.replace(" ", "").replace('"', "").replace("'","")
                    ref_date = refer_doc["date"].replace(".", "-")
                    ref_date_search = self.convert_date_format(ref_date).replace("-", ".")
                    refer_upper_case = (
                        refer_doc["document_type"]
                        .upper()
                        .replace(" ", "")
                        .replace(".", "")
                        .replace('"', "")
                        .replace("'", "")
                    )
                    ref_metdatata = self.text_db.execute_query(f"SELECT d.meta from docmeta d where d.meta->>'norm_number'='{norm_ref_cir}' and d.meta->>'date'='{ref_date_search}';")
                    if len(ref_metdatata) < 1:
                        ref_metdatata = self.text_db.execute_query(f"SELECT d.meta from docmeta d where d.meta->>'subject'='{ref_circ}';")
                    if len(ref_metdatata) > 1:
                        ref_doc_id = ref_metdatata[0]['meta'].get('id','')
                    else:
                        ref_doc_id = None
                    if ref_doc_id:
                        refer_circular_query = f'MERGE (c{c}:{refer_upper_case} {{name: "{ref_circ}", normalized_name: "{norm_ref_cir}", date: "{ref_date}", document_id:"{ref_doc_id}"}})'
                    else:
                        refer_circular_query = f'MERGE (c{c}:{refer_upper_case} {{name: "{ref_circ}", normalized_name: "{norm_ref_cir}", date: "{ref_date}"}})'
                    ref_explanation = refer_doc["explanation"].replace('"', "")
                    refer_rela_query = f'MERGE (c1)-[:refers_to {{explanation: "{ref_explanation}"}}]->(c{c})'
                    all_queries.extend([refer_circular_query, refer_rela_query])

                for change_doc in json_data["changedDocuments"]:
                    c += 1
                    change_cir = change_doc["document_identifier"]
                    for entry in links_list:
                        if change_cir in entry['text']:
                            change_cir = entry['og_name']
                    norm_change_cir = change_cir.replace(" ", "").replace('"', "").replace("'","")
                    change_date = change_doc["date"].replace(".", "-")
                    change_date_search = self.convert_date_format(change_date).replace("-", ".")
                    change_upper_case = (
                        change_doc["document_type"]
                        .upper()
                        .replace(" ", "")
                        .replace(".", "")
                        .replace('"', "")
                        .replace("'", "")
                    )
                    change_metdatata = self.text_db.execute_query(f"SELECT d.meta from docmeta d where d.meta->>'norm_number'='{norm_change_cir}' and d.meta->>'date'='{change_date_search}';")
                    if len(change_metdatata) < 1:
                        change_metdatata = self.text_db.execute_query(f"SELECT d.meta from docmeta d where d.meta->>'subject'='{change_cir}';")
                    if len(change_metdatata) > 1:
                        change_doc_id = change_metdatata[0]['meta'].get('id','')
                    else:
                        change_doc_id = None
                    if change_doc_id:
                        change_circular_query = f'MERGE (c{c}:{change_upper_case} {{name: "{change_cir}", normalized_name: "{norm_change_cir}", date: "{change_date}", document_id:"{change_doc_id}"}})'
                    else:
                        change_circular_query = f'MERGE (c{c}:{change_upper_case} {{name: "{change_cir}", normalized_name: "{norm_change_cir}", date: "{change_date}"}})'
                    change_rela_query = f"MERGE (c1)-[:makes_changes_to]->(c{c})"
                    all_queries.extend([change_circular_query, change_rela_query])
            except Exception as e:
                print(e)
        all_queries_string = "\n".join(all_queries)
        self.execute_cypher_queries(all_queries_string)
        return all_queries_string
    
    def execute_cypher_queries(self, all_queries_string):
        # driver = GraphDatabase.driver(
        #     self.neo4j_uri, auth=(self.neo4j_username, self.neo4j_password)
        # )
        graph_db = self.graph_db
        failed_queries = []
        count = 0
        failed_count = 0

        split_queries = self.separate_merge_queries(all_queries_string)
        for i in range(1, len(split_queries), 2):
            execute = (
                split_queries[0] + "\n" + split_queries[i] + "\n" + split_queries[i + 1]
            )
            # with driver.session() as session:
            try:
                result = graph_db.run_query(execute)
                print(result)
                count += 1
            except Exception as e:
                print(e)
                failed_count += 1
                failed_queries.append(execute)
        with open("failed_queries.json", "w") as json_file:
            json.dump({"failed_queries": failed_queries}, json_file)

    def separate_merge_queries(self, query):
        """
        This function separates a large Cypher query with multiple MERGE statements
        into a list of individual queries.

        Args:
            query (str): The original Cypher query string.

        Returns:
            list: A list containing each individual MERGE statement from the original query.
        """
        queries = []
        current_query = ""
        for line in query.splitlines():
            line = line.strip()  # Remove leading/trailing whitespace

            # Check if the line starts with MERGE (case-insensitive)
            if line.lower().startswith("merge"):
                # If a previous query was building, append it to the list
                if current_query:
                    queries.append(current_query)
                # Start a new query string
                current_query = line
            else:
                # If the line doesn't start with MERGE, append it to the current query string
                current_query += "\n" + line

        # Append the last query if it exists
        if current_query:
            queries.append(current_query)

        return queries
    
    def extract_section(self, file_path):
        all_texts = self.process_pdf_in_chunks(file_path)
        all_sections = []
        for all_text in all_texts:
            result = self.extract_string_match(all_text)
            all_text = re.sub(r'\b[a-zA-Z]+\d+\b', '', all_text)
            all_text = re.sub(r'[\n\s]+', ' ', all_text).lower()
            all_text = all_text.replace("‘","'").replace("’","'").replace("“","'").replace("”","'")
            # print(all_text)
            result_items = self.verify_string_match(all_text, result)
            previous_index = 0
            for i in tqdm(range(len(result_items))):
                start = result_items[i][1]
                # print(start)
                start = start.lower().rstrip('.').replace('"',"'")
                try:
                    end = result_items[i+1][1]
                    # print(end)
                    end = end.lower().rstrip('.').replace('"',"'")
                except:
                    end = None
                # print(text_de[23000:])
                extracted_text, previous_index = self.extract_text_block(start, end, all_text, previous_index, start_offset=100, end_offset=50)
                if len(extracted_text) > 25000:
                    # print(result_items[i][0], "Sectionagain")
                    result = self.extract_string_match(extracted_text)
                    result_items2 = self.verify_string_match(extracted_text, result)
                    previous_index2 = 0
                    for j in tqdm(range(len(result_items2))):
                        start2 = result_items2[j][1]
                        # print(start2)
                        start2 = start2.lower().rstrip('.').replace('"',"'")
                        try:
                            end2 = result_items2[j+1][1]
                            # print(end2)
                            end2 = end2.lower().rstrip('.').replace('"',"'")
                        except:
                            end2 = None
                        # print(text_de[23000:])
                        extracted_text2, previous_index2 = self.extract_text_block(start2, end2, extracted_text, previous_index2, start_offset=100, end_offset=50)
                        all_sections.append({'chapter_name':result_items2[j][0], 'text': extracted_text2}) #'chapter_name': result_items[i][0]
                else:
                    all_sections.append({'chapter_name': result_items[i][0], 'text': extracted_text})
        return all_sections


if __name__ == "__main__":
    create_checklist_prompt = """
    An audit checklist is a tool used during the conduct of an audit. Defined broadly, audit is an inspection or a systematic, independent and documented review of an organisation's financial activities or management systems.
    A process audit checklist is a list of questions that you can use to evaluate performance across departments to determine whether processes are functioning effectively.
    Generate a comprehensive process audit checklist from the given text. Ensure each action item is clear and concise, capturing critical details necessary for auditing processes. If the given chapters/sections do not contain ANY audit-relevant information or actionable items, return an empty list.
    Return it in the following json format:
    {{
        "checklist":[
            {{
                short_title: This will be a short title for the action item
                action_item: The description of the action item, what the auditor is supposed to do.
            }}
        ]
    }}
    Text:
    {text}
    
        """
    
    kgraph_template = """
    Extract the required information from the given circular and respond in the JSON markdown format specified below.
    Wrap the JSON response in ```
    ##JSON FORMAT
    {{
    "referredDocuments":
    [
        {{
        "document_type": "Whether the referred document is an Act, Regulation, Master_Direction, Circular or Master_Circular",
        "document_identifier": "reference number or the name of the Circular, Act or regulation being referred"
        "date": "date associated with the referenced circular/direction in DD-MM-YYYY format, year in the case of Acts or Regulations",
        "explanation": "This attribute should detail the specific section or clause of the referenced document and provide a concise context or rationale for its reference. The explanation should illuminate the relevance of the referred document in the current circular's context, elucidating the reasons or implications of the reference. If an explanation is not available add a 'Not available' message"
        }}
    ],
    "changedDocuments":
    [
        {{
        "document_type": "Whether the changed document is an Act, Regulation, Master_Direction, Circular or Master_Circular",
        "document_identifier": "reference number or the name of the Circular, Act or regulation being referred"
        "date": "date associated with the changed circular/direction in DD-MM-YYYY format, year in the case of Acts or Regulations"
        }}
        ]
    }}

    referredDocuments relationship should be established when the current circular references another act, regulation, master direction, circular or master circular. Return an empty list for this relationship if there are no refered documents. 
    changedDocuments relationship is to be established exclusively when the current circular enacts modifications to any acts, regulations, or other circulars mentioned within it. Return an empty list for this relationship if there are no changed documents. 
    
    Text:
    {text}
    """
    config_file = "backend/config/aws_config.toml"
    secret_config_file = "backend/config/.secrets.toml"
    cfg = Dynaconf(settings_files=[config_file, secret_config_file])
    os.environ["OPENAI_API_KEY"] = cfg['OPENAI']['OPENAI_API_KEY']
    generator = generator_handler(config=cfg)
    graph_db = graphdb_handler(config=cfg)
    text_db = CompliDataBase(database_link="postgresql://postgres:postgresPass@localhost:5432/rbi_text_db_complete")
    openai_client = OpenAI()
    
    checklist_creator = MasterDocumentParser(openai_client, text_db, graph_db)
    
    directory_path = "/home/user/Downloads/Repository for ABC Use Case"
    
    for filename in os.listdir(directory_path):
        if filename.lower().endswith('.pdf'):

            file_path = os.path.join(directory_path, filename)
            print(file_path)
            all_sections = checklist_creator.extract_section(file_path)

            print(len(all_sections))
            # print(all_sections[0])
            output_filename = filename.lower().replace(".pdf", ".json")
            output_file_path = os.path.join("/home/user/Downloads/Repository for ABC Use Case/section_extracts", output_filename)

            # Write the list of dictionaries to a file in JSON format
            with open(output_file_path, 'w') as json_file:
                json.dump(all_sections, json_file, indent=4)

    # directory = "/home/user/Downloads/master_directions_section_extract/gpt4o_attempt1"

    # for filename in os.listdir(directory):
    #     if filename.lower().endswith('.json'):
    #         doc_id = filename.split('.')[0]
    #         print(doc_id)
    #         sql_query = f"""SELECT d.meta from docmeta d where d.id = '{doc_id}'"""
    #         metadatas = text_db.execute_query(sql_query)
    #         # auditor_checklist = metadatas[0]['meta'].get('auditor_checklist','')
    #         file_path = os.path.join(directory, filename)
    #         with open(file_path, 'r') as file:
    #             data = json.load(file)
    #         # if not auditor_checklist:
    #         #     print(doc_id)
    #         # actions = checklist_creator.extract_action_from_section(data, create_checklist_prompt, metadatas[0]['meta'])
    #         references = checklist_creator.extract_ref_from_section(data, kgraph_template, metadatas[0]['meta'])
            # else:
            #     references = checklist_creator.extract_ref_from_section(data, kgraph_template, metadatas[0]['meta'])
        
    # query = """Select * from docmeta d where d.meta->>'rbi_document_type' = 'master_direction' OR d.meta->>'rbi_document_type' = 'master_circular'"""
    # metadatas = text_db.execute_query(query)
    # directory = "/home/user/bankereaze_data/rbi_pdfs"
    # done_docs = ['10394','10476','10999','12427','12473','12534']
    # for i in tqdm(range(len(metadatas))):
    #     doc_id = metadatas[i]['id']
    #     metadata = metadatas[i]['meta']
    #     audit_checklist = metadatas[i]['meta'].get('auditor_checklist','')
    #     if not audit_checklist:
    #         print("Document Id", doc_id)
    #         filename = doc_id + ".pdf"
    #         file_path = os.path.join(directory, filename)
    #         all_sections = checklist_creator.extract_section(file_path)
    #         output_filename = filename.lower().replace(".pdf", ".json")
    #         output_file_path = os.path.join("/home/user/section_extract_master_gpt4o", output_filename)
    #         with open(output_file_path, 'w') as json_file:
    #             json.dump(all_sections, json_file, indent=4)
    #         actions = checklist_creator.extract_action_from_section(all_sections, create_checklist_prompt, metadata)


