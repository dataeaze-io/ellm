import json
from datetime import datetime
from typing import Dict, Tuple

import fitz
import requests
from backend.core.database import DzTextDB
from backend.core.generator import AbstractGenrator
from backend.core.graphdb import AbstractGraphDB
from backend.core.vectordb import AbstractVectorDB
from backend.non_functional_block.data_pipeline.core.dataloader import DzDataLoader
from backend.non_functional_block.data_pipeline.core.dataprocessor import (
    DzDocumentProcessor,
)
from backend.non_functional_block.data_pipeline.regulators.rbi import utils
from bs4 import BeautifulSoup
from langchain_core.documents import Document
from sqlmodel import Session


class RbiDataLoader(DzDataLoader):
    def __init__(
        self,
        text_db: DzTextDB,
        graph_db: AbstractGraphDB,
        vector_db: AbstractVectorDB,
        processor: DzDocumentProcessor,
        landing_folder: str,
        destination_folder: str,
        generator: AbstractGenrator,
    ) -> None:
        self.text_db = text_db
        self.graph_db = graph_db
        self.vector_db = vector_db
        self.processor = processor
        self.generator = generator
        self.landing_folder = landing_folder
        self.destination_folder = destination_folder
        self.kgraph_prompt = utils.get_kgraph_prompt()
        self.action_prompt = utils.get_action_prompt()
        self.checklist_prompt = utils.get_checklist_prompt()
        self.failed_queries = []

    def convert_date_format(self, date_str):
        # Parse the date string into a datetime object
        if date_str is None:
            return None
        try:
            date_obj = datetime.strptime(date_str, "%d-%m-%Y")
            # Format the datetime object into the desired format
            return date_obj.strftime("%d-%m-%Y")


        except Exception:
            return date_str

    def ingest_file_text_db(
        self, file_path: str, file_type: str, metadata: Dict[str, str]
    ) -> bool:
        print("METDATA ID", metadata["id"])
        try:
            document_id = str(metadata["id"])
        except KeyError:
            raise Exception("Document should have a valid id")
        except Exception as e:
            raise Exception(f"Document should have a valid id -> {e}")

        pages = self.processor.read_file_pages(file_path=file_path)
        chunks = self.processor.parse_file_pages(pages)

        # Insert document in the database
        doc_text = [i.page_content for i in pages]
        doc_text = "\n".join(doc_text)
        doc_row = dict(id=document_id, text=doc_text)
        metadata["doc_type"] = "document"
        meta_row = dict(id=document_id, meta=metadata)

        tex = self.text_db.DocText(**doc_row)
        meta = self.text_db.DocMeta(**meta_row)

        # Add rows to the tables
        with Session(self.text_db.engine) as session:
            session.add(tex)
            session.add(meta)
            try:
                session.commit()
            except Exception as e:
                print(f"Skipped document {document_id}")
                session.rollback()
                with open("ingest_logs.txt", mode="a") as f:
                    f.write(
                        f"Skipped document {document_id} due to exception {e}" + "\n"
                    )

                # Do not go further if document is not inserted
                return

        # Insert pages into the database
        for page in pages:
            tex, relation, meta = self.get_page_entries(
                page=page, document_id=document_id
            )
            with Session(self.text_db.engine) as session:
                session.add(tex)
                session.add(meta)
                session.add(relation)
                try:
                    session.commit()
                except Exception as e:
                    log_text = f"Skipped page:{str(page.metadata['page'])} from docuement:{document_id} as the following exception occured {e}"
                    print(log_text)
                    with open("ingest_logs.txt", mode="a") as f:
                        f.write(log_text + "\n")
                    session.rollback()

        # Insert chunks into the database
        for ind, chunk in enumerate(chunks):
            tex, relation, meta = self.get_chunk_entries(
                chunk=chunk, document_id=document_id, ind=str(ind)
            )
            texts = [tex.text]
            meta_vect = dict(meta)["meta"]
            meta_vect["id"] = tex.id
            meta_vect = [dict(meta_vect)]
            with Session(self.text_db.engine) as session:
                session.add(tex)
                session.add(meta)
                session.add(relation)
                try:
                    session.commit()
                    # print("doing chunks")
                except Exception as e:
                    log_text = f"Skipped chunk:{str(ind)} from page:{str(chunk.metadata['page'])} from docuement:{document_id} as the following exception occured {e}"
                    print(log_text)
                    with open("ingest_logs.txt", mode="a") as f:
                        f.write(log_text + "\n")
                    session.rollback()

            # print("TEXTS", texts)
            # print("METAS", meta_vect)
            if self.vector_db:
                self.vector_db.update_vectordb(texts=texts, metadata=meta_vect)

    def get_page_entries(
        self,
        page: Document,
        document_id,
    ) -> Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]:
        page_id = document_id + "-" + str(page.metadata["page"])
        page_text = page.page_content
        page_meta_data = {i: j for i, j in page.metadata.items() if i != "source"}
        page_meta_data["doc_type"] = "page"

        DocTextRow = dict(id=page_id, text=page_text)
        DocRelationRow = dict(id=page_id, parent_id=document_id)
        DocMetaRow = dict(id=page_id, meta=page_meta_data)
        doc_text = self.text_db.DocText(**DocTextRow)
        doc_relation = self.text_db.DocRelation(**DocRelationRow)
        doc_meta = self.text_db.DocMeta(**DocMetaRow)
        return doc_text, doc_relation, doc_meta

    def get_chunk_entries(
        self,
        chunk: Document,
        document_id: str,
        ind: str = None,
    ) -> Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]:
        chunk_id = (
            document_id
            + "-"
            + str(chunk.metadata["page"])
            + "-"
            + str(ind)
            + "-"
            + str(self.processor.chunk_size)
        )
        chunk_text = chunk.page_content
        chunk_meta_data = {i: j for i, j in chunk.metadata.items() if i != "source"}
        chunk_meta_data["doc_type"] = "chunk"

        DocTextRow = dict(id=chunk_id, text=chunk_text)
        DocRelationRow = dict(
            id=chunk_id, parent_id=document_id + "-" + str(chunk.metadata["page"])
        )
        DocMetaRow = dict(id=chunk_id, meta=chunk_meta_data)

        doc_text = self.text_db.DocText(**DocTextRow)
        doc_relation = self.text_db.DocRelation(**DocRelationRow)
        doc_meta = self.text_db.DocMeta(**DocMetaRow)
        return doc_text, doc_relation, doc_meta

    def ingest_audit_table(self, section_list, metadata: Dict[str, str]):
        try:
            json_obj = {}
            correct_circ_num = metadata["subject"]
            json_obj["table_circular_number"] = correct_circ_num
            norm_number = correct_circ_num.replace(" ", "")

            json_obj["Status"] = "Unread"
            json_obj["norm_number"] = norm_number

            print("Json Obj", json_obj)

            prompt_template = self.checklist_prompt

            all_responses = []
            for section in section_list:
                full_text = section['text']
                chapter_name = section['chapter_name']

                response_json = self.generate_json(full_text, prompt_template)
                # print(type(json_obj))
                response_json = json.loads(response_json)
                # print(type(json_obj))
                response_json['chapter_name'] = chapter_name
                all_responses.append(response_json)

            json_obj['auditor_checklist'] = all_responses
            self.text_db.update_metadata(id=str(metadata["id"]), updates=json_obj)

        except Exception as e:
            # self.failed += 1
            print("An error occurred:", e)

    def ingest_action_table(self, file_path: str, metadata: Dict[str, str]):
        try:
            # df = pd.read_csv(
            #     "/home/ubuntu/complieaze/bankereaze/frontend/src/circular_filenames_rbi_sebi_v6.csv"
            # )
            # if 'level_0' in df.columns:
            #     df.drop(columns='level_0', inplace=True)  # Drop 'level_0' if it exists

            # if 'index' in df.columns:
            #     df.drop(columns='index', inplace=True)
            doc = fitz.open(file_path)
            full_text = ""
            prompt_template = self.action_prompt
            for page_num in range(doc.page_count):
                page = doc.load_page(page_num)
                text = page.get_text()
                full_text += text

            json_obj = self.generate_json(full_text, prompt_template)
            # print("Inside Action", json_obj)
            json_obj = json.loads(json_obj)
            # print(type(json_obj))
            if "\n" in metadata["circular_number"]:
                correct_circ_num = metadata["circular_number"].strip().split("\n")
                correct_circ_num = [element.strip() for element in correct_circ_num]
                correct_circ_num = "".join(correct_circ_num[1:])
            else:
                correct_circ_num = metadata["circular_number"]
            norm_number = correct_circ_num.replace(" ", "")
            json_obj["table_circular_number"] = correct_circ_num
            # subject = metadata['subject']
            # json_obj['norm_subject'] = subject.replace(" ","")
            # json_obj['Subject'] = metadata['subject']
            # correct_date = self.add_leading_zero(metadata['date'])
            # json_obj['Date'] = metadata['date'] #correct_date
            # json_obj['recipients'] = metadata['meant_for']
            json_obj["Status"] = "Unread"
            json_obj["norm_number"] = norm_number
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
            # append_dic = [
            #     {
            #         "Circular number": correct_circ_num,
            #         "File Name": metadata["id"] + ".pdf",
            #         "norm_number": norm_number,
            #         "Date": metadata["date"].replace(".", "-"),
            #     }
            # ]
            # append_df = pd.DataFrame.from_dict(data=append_dic)
            # print(append_dic)
            # df = pd.concat([df, append_df], ignore_index=True)
            # df.drop_duplicates(inplace=True)
            # df.reset_index(inplace=True, drop=True)
            # # df.drop(columns=["level_0","index"], inplace=True)
            # df.to_csv(
            #     "/home/ubuntu/complieaze/bankereaze/frontend/src/circular_filenames_rbi_sebi_v6.csv",
            #     index=False,
            # )

            # Commit the changes
            # json_obj['docid'] = metadata['doc_id']

            # new_row = pd.DataFrame([json_obj])
            # self.action_df = pd.concat([self.action_df, new_row], ignore_index=True)
            # self.action_df.fillna('Not Applicable', inplace=True)
            # self.count += 1
            # self.action_df.to_csv(self.output_csv_path, index=False)
            # print("Json Obj", json_obj)

            self.text_db.update_metadata(id=str(metadata["id"]), updates=json_obj)

        except Exception as e:
            # self.failed += 1
            print("An error occurred:", e)

    def ingest_file_graph_db(
        self, file_path: str, file_type: str, metadata: Dict[str, str]
    ) -> bool:
        doc = fitz.open(file_path)
        full_text = ""
        for page_num in range(doc.page_count):
            page = doc.load_page(page_num)
            text = page.get_text()
            full_text += text
        cypher_query = self.generate_cypher(full_text, metadata)
        if not cypher_query:
            print(f"No cypher query generated for document with id {metadata['id']}")


    # def ingest_section_graph_db(
    #     self, sections, metadata: Dict[str, str]
    # ) -> bool:
    #     cypher_query = self.generate_cypher_master(sections, metadata)
    #     if not cypher_query:
    #         print(f"No cypher query generated for document with id {metadata['id']}")


    def get_id(self, url):
        id_ind = url.find("id=")
        if id_ind != -1:
            id = url[id_ind + 3 :]
            if "#" in id:
                id = id[: id.find("#")]
            if "&" in id:
                id = id[: id.find("&")]
            return id
        else:
            return None

    def match_canonical_name(self, metadata):
        try:
            url = metadata['html_link']
        except KeyError:
            url = metadata['link']
        response = requests.get(url)
        links_list = []
        if response.status_code == 200:  # Check if the request was successful
            # Parse the HTML content
            soup = BeautifulSoup(response.text, "html.parser")

            # Find all 'a' tags with 'href' attribute
            href_tags = soup.find_all("a", href=True)

            # Print all href values
            for tag in href_tags:
                if "mas" in tag["href"].lower():
                    # print(tag['href'], "What is problem", flush = True)
                    uri = tag["href"]
                    id = self.get_id(uri)
                    og_name_meta = self.text_db.execute_query(
                        f"SELECT d.meta from docmeta d WHERE d.meta->>'id' = '{id}';"
                    )
                    try:
                        og_name = og_name_meta[0]["meta"]["subject"]
                        text = tag.get_text()
                        links_list.append({'uri': uri, 'text': text, 'og_name': og_name})

                    except Exception:

                        pass
                if "noti" in tag["href"].lower():
                    uri = tag["href"]
                    id = self.get_id(uri)
                    og_name_meta = self.text_db.execute_query(
                        f"SELECT d.meta from docmeta d WHERE d.meta->>'id' = '{id}';"
                    )
                    try:
                        og_name = og_name_meta[0]['meta']['norm_number']
                        text = tag.get_text()
                        links_list.append({'uri': uri, 'text': text, 'og_name': og_name})
                    except Exception:
                        pass
        return links_list
    
    # def generate_cypher_master(self, section_text_list, metadata):
    #     c = 1
    #     all_queries = []
    #     links_list = self.match_canonical_name(metadata)
    #     print(links_list, "LINKS LIST")
    #     prompt_template = self.kgraph_prompt
    #     current_circular = metadata["subject"].replace('"', "").replace("'","")
    #     print(current_circular, "Table circular number ")
    #     curr_date = metadata["date"].replace(".", "-")
    #     norm_curr_circ = current_circular.replace(" ", "")
    #     cur_doc_id = metadata.get('id',' ')
    #     orignial_circular_query = f'MERGE (c{c}:CIRCULAR {{name: "{current_circular}", normalized_name: "{norm_curr_circ}", date: "{curr_date}", document_id: "{cur_doc_id}"}})'
    #     all_queries.append(orignial_circular_query)
    #     for section in section_text_list:
    #         full_text = section['text']
    #         json_data = self.generate_json(full_text, prompt_template)
    #         # print(type(json_data), flush=True)
    #         # print(json_data, flush=True)
    #         try:
    #             json_data = json.loads(json_data)
    #             for refer_doc in json_data["referredDocuments"]:
    #                 c += 1
    #                 ref_circ = refer_doc["document_identifier"]
    #                 # print(ref_circ, "claude ref")
    #                 for entry in links_list:
    #                     if ref_circ in entry['text']:
    #                         ref_circ = entry['og_name']
    #                 # print(ref_circ, "final ref")
    #                 ref_circ_escape = ref_circ.replace("'", "''")
    #                 norm_ref_cir = ref_circ.replace(" ", "")
    #                 norm_ref_cir_escape = norm_ref_cir.replace("'", "''")
    #                 ref_date = refer_doc["date"].replace(".", "-")
    #                 ref_date_search = self.convert_date_format(ref_date).replace("-", ".")
    #                 refer_upper_case = (
    #                     refer_doc["document_type"]
    #                     .upper()
    #                     .replace(" ", "")
    #                     .replace(".", "")
    #                     .replace('"', "")
    #                     .replace("'", "")
    #                 )

    #                 ref_metdatata = self.text_db.execute_query(f"""SELECT d.meta from docmeta d where d.meta->>'norm_number'='{norm_ref_cir_escape}' and d.meta->>'date'='{ref_date_search}';""")
    #                 print("REF METDA", ref_metdatata, flush=True)
    #                 if len(ref_metdatata) < 1:
    #                     ref_metdatata = self.text_db.execute_query(f"SELECT d.meta from docmeta d where d.meta->>'subject'='{ref_circ_escape}';")
    #                 if len(ref_metdatata) > 1:
    #                     ref_doc_id = ref_metdatata[0]['meta'].get('id','')
    #                 else:
    #                     ref_doc_id = None
    #                 if ref_doc_id:
    #                     refer_circular_query = f'MERGE (c{c}:{refer_upper_case} {{name: "{ref_circ}", normalized_name: "{norm_ref_cir}", date: "{ref_date}", document_id:"{ref_doc_id}"}})'
    #                 else:
    #                     refer_circular_query = f'MERGE (c{c}:{refer_upper_case} {{name: "{ref_circ}", normalized_name: "{norm_ref_cir}", date: "{ref_date}"}})'
    #                 ref_explanation = refer_doc["explanation"].replace('"', "")
    #                 refer_rela_query = f'MERGE (c1)-[:refers_to {{explanation: "{ref_explanation}"}}]->(c{c})'
    #                 all_queries.extend([refer_circular_query, refer_rela_query])

    #             for change_doc in json_data["changedDocuments"]:
    #                 c += 1
    #                 change_cir = change_doc["document_identifier"]
    #                 for entry in links_list:
    #                     if change_cir in entry['text']:
    #                         change_cir = entry['og_name']
    #                 change_cir_escape = change_cir.replace("'", "''")
    #                 norm_change_cir = change_cir.replace(" ", "")
    #                 norm_change_cir_escape = norm_change_cir.replace("'", "''")
    #                 change_date = change_doc["date"].replace(".", "-")
    #                 change_date_search = self.convert_date_format(change_date).replace("-", ".")
    #                 change_upper_case = (
    #                     change_doc["document_type"]
    #                     .upper()
    #                     .replace(" ", "")
    #                     .replace(".", "")
    #                     .replace('"', "")
    #                     .replace("'", "")
    #                 )
    #                 change_metdatata = self.text_db.execute_query(f"SELECT d.meta from docmeta d where d.meta->>'norm_number'='{norm_change_cir_escape}' and d.meta->>'date'='{change_date_search}';")
    #                 print("change_metdatata", change_metdatata, flush=True)
    #                 if len(change_metdatata) < 1:
    #                     change_metdatata = self.text_db.execute_query(f"SELECT d.meta from docmeta d where d.meta->>'subject'='{change_cir_escape}';")
    #                 if len(change_metdatata) > 1:
    #                     change_doc_id = change_metdatata[0]['meta'].get('id','')
    #                 else:
    #                     change_doc_id = None
    #                 if change_doc_id:
    #                     change_circular_query = f'MERGE (c{c}:{change_upper_case} {{name: "{change_cir}", normalized_name: "{norm_change_cir}", date: "{change_date}", document_id:"{change_doc_id}"}})'
    #                 else:
    #                     change_circular_query = f'MERGE (c{c}:{change_upper_case} {{name: "{change_cir}", normalized_name: "{norm_change_cir}", date: "{change_date}"}})'
    #                 change_rela_query = f"MERGE (c1)-[:makes_changes_to]->(c{c})"
    #                 all_queries.extend([change_circular_query, change_rela_query])
    #             all_queries_string = "\n".join(all_queries)
    #             self.execute_cypher_queries(all_queries_string)
    #         except Exception as e:
    #             print(e)
    #             return f"Exception {e}"
    #     return all_queries_string
        
    def generate_cypher(self, full_text, metadata):

        c = 1
        all_queries = []
        links_list = self.match_canonical_name(metadata)
        prompt_template = self.kgraph_prompt
        current_circular = metadata["subject"].replace('"', "").replace("'","")
        print(current_circular, "Table circular number ")
        curr_date = metadata["date"].replace(".", "-")
        norm_curr_circ = current_circular.replace(" ", "")
        cur_doc_id = metadata.get('id',' ')
        orignial_circular_query = f'MERGE (c{c}:CIRCULAR {{name: "{current_circular}", normalized_name: "{norm_curr_circ}", date: "{curr_date}", document_id: "{cur_doc_id}"}})'
        all_queries.append(orignial_circular_query)
        for section in section_text_list:
            full_text = section['text']
            json_data = self.generate_json(full_text, prompt_template)
            # print(type(json_data), flush=True)
            # print(json_data, flush=True)
            try:
                json_data = json.loads(json_data)
                for refer_doc in json_data["referredDocuments"]:
                    c += 1
                    ref_circ = refer_doc["document_identifier"]
                    # print(ref_circ, "claude ref")
                    for entry in links_list:
                        if ref_circ in entry['text']:
                            ref_circ = entry['og_name']
                    # print(ref_circ, "final ref")
                    norm_ref_cir = ref_circ.replace(" ", "")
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
                    ref_metdatata = self.text_db.execute_query(f"SELECT d.meta from docmeta d where d.meta->>'norm_name'='{norm_ref_cir}' and d.meta->>'date'='{ref_date_search};")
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
                    norm_change_cir = change_cir.replace(" ", "")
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
                    change_metdatata = self.text_db.execute_query(f"SELECT d.meta from docmeta d where d.meta->>'norm_name'='{norm_change_cir}' and d.meta->>'date'='{change_date_search};")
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
                all_queries_string = "\n".join(all_queries)
                self.execute_cypher_queries(all_queries_string)
            except Exception as e:
                print(e)
                return f"Exception {e}"
        return all_queries_string
        
    def generate_cypher(self, full_text, metadata):
        c = 1
        all_queries = []
        links_list = self.match_canonical_name(metadata)
        prompt_template = self.kgraph_prompt
        json_data = self.generate_json(full_text, prompt_template)
        # print(type(json_data), flush=True)
        # print(json_data, flush=True)

        # print(metadata["circular_number"], "Og circular Number")
        if "\n" in metadata["circular_number"]:
            current_circular = metadata["circular_number"].strip().split("\n")
            current_circular = [element.strip() for element in current_circular]
            current_circular = "".join(current_circular[1:])
        else:
            current_circular = metadata["circular_number"]
        # print(current_circular, "Table circular number ")
        curr_date = metadata["date"].replace(".", "-")
        norm_curr_circ = current_circular.replace(" ", "")
        subject = metadata["subject"].replace('"', "").replace("'", "")
        cur_doc_id = metadata.get("id", " ")
        orignial_circular_query = f"""MERGE (c{c}:CIRCULAR {{name: "{current_circular}", normalized_name: "{norm_curr_circ}", date: "{curr_date}", document_id: "{cur_doc_id}"}})"""
        subject_query = f"""MERGE (subj:SUBJECT {{subject: "{subject}"}})"""
        subject_rel_query = """MERGE (c1)-[:has_title]->(subj)"""
        all_queries.append(orignial_circular_query)
        all_queries.append(subject_query)
        all_queries.append(subject_rel_query)

        try:
            json_data = json.loads(json_data)
            for refer_doc in json_data["referredDocuments"]:
                c += 1
                ref_circ = refer_doc["document_identifier"]
                # print(ref_circ, "claude ref")
                for entry in links_list:
                    if ref_circ in entry["text"]:
                        ref_circ = entry["og_name"]
                # print(ref_circ, "final ref")
                # ref_circ_escape = ref_circ.replace("'", "''")
                norm_ref_cir = ref_circ.replace(" ", "")
                # norm_ref_cir_escape= norm_ref_cir.replace("'", "''")
                ref_date = refer_doc["date"].replace(".", "-")

                refer_upper_case = (
                    refer_doc["document_type"]
                    .upper()
                    .replace(" ", "")
                    .replace(".", "")
                    .replace('"', "")
                    .replace("'", "")
                )

                # ref_metdatata = self.text_db.execute_query(f"SELECT d.meta from docmeta d where d.meta->>'norm_number'='{norm_ref_cir_escape}' and d.meta->>'date'='{ref_date_search}';")
                # if len(ref_metdatata) < 1:
                #     ref_metdatata = self.text_db.execute_query(f"SELECT d.meta from docmeta d where d.meta->>'subject'='{ref_circ_escape}';")
                # if len(ref_metdatata) > 1:
                #     ref_doc_id = ref_metdatata[0]['meta'].get('id','')
                # else:
                #     ref_doc_id = None
                # if ref_doc_id:
                #     refer_circular_query = f'MERGE (c{c}:{refer_upper_case} {{name: "{ref_circ}", normalized_name: "{norm_ref_cir}", date: "{ref_date}", document_id:"{ref_doc_id}"}})'
                # else:
                refer_circular_query = f'MERGE (c{c}:{refer_upper_case} {{name: "{ref_circ}", normalized_name: "{norm_ref_cir}", date: "{ref_date}"}})'

                ref_explanation = refer_doc["explanation"].replace('"', "")
                refer_rela_query = f"""MERGE (c1)-[:refers_to {{explanation: "{ref_explanation}"}}]->(c{c})"""
                all_queries.extend([refer_circular_query, refer_rela_query])

            for change_doc in json_data["changedDocuments"]:
                c += 1
                change_cir = change_doc["document_identifier"]
                for entry in links_list:
                    if change_cir in entry['text']:
                        change_cir = entry['og_name']
                # change_cir_escape = change_cir.replace("'", "''")
                norm_change_cir = change_cir.replace(" ", "")
                # norm_change_cir_escape = norm_change_cir.replace("'", "''")
                change_date = change_doc["date"].replace(".", "-")

                # change_date_search = self.convert_date_format(change_date).replace("-", ".")

                change_upper_case = (
                    change_doc["document_type"]
                    .upper()
                    .replace(" ", "")
                    .replace(".", "")
                    .replace('"', "")
                    .replace("'", "")
                )

                # change_metdatata = self.text_db.execute_query(f"SELECT d.meta from docmeta d where d.meta->>'norm_number'='{norm_change_cir_escape}' and d.meta->>'date'='{change_date_search}';")
                # if len(change_metdatata) < 1:
                #     change_metdatata = self.text_db.execute_query(f"SELECT d.meta from docmeta d where d.meta->>'subject'='{change_cir_escape}';")
                # if len(change_metdatata) > 1:
                #     change_doc_id = change_metdatata[0]['meta'].get('id','')
                # else:
                #     change_doc_id = None
                # if change_doc_id:
                #     change_circular_query = f'MERGE (c{c}:{change_upper_case} {{name: "{change_cir}", normalized_name: "{norm_change_cir}", date: "{change_date}", document_id:"{change_doc_id}"}})'
                # else:
                change_circular_query = f'MERGE (c{c}:{change_upper_case} {{name: "{change_cir}", normalized_name: "{norm_change_cir}", date: "{change_date}"}})'
                change_rela_query = f"MERGE (c1)-[:makes_changes_to]->(c{c})"
                all_queries.extend([change_circular_query, change_rela_query])
            all_queries_string = "\n".join(all_queries)
            self.execute_cypher_queries(all_queries_string)
            return all_queries_string
        except Exception as e:
            print("Exception", e)
            return f"Exception {e}"

    def generate_json(self, pdf_text, final_prompt):
        # print(pdf_text, flush=True)
        final_prompt = final_prompt.format(context=pdf_text)

        # final_prompt = [{"role": "system", "content": "You are a Skilled Audit assistant."},
        #                 {"role": "user", "content": final_prompt}]
        # response = self.generator.chat.completions.create(

        #         model="gpt-4o",  # model = "deployment_name".
        #         messages=final_prompt,
        #         temperature=0.01
        #     )                                                              #gpt
        # output = response.choices[0].message.content
        output = self.generator.generate_response(final_prompt)

        # print("generato output", output, flush=True)
        # print(output)
        response_text = output
        if "```" in response_text.strip():
            response_text = self.extract_json(response_text)
        return response_text

    # def generate_json(self, text, prompt_template):

    #     prompt = prompt_template
    #     chain = LLMChain(llm=self.llm, prompt=prompt)
    #     output = chain.run({"context": text})
    #     result_text = self.extract_json(output)
    #     try:
    #         result_dict = json.loads(result_text)
    #         return result_dict
    #     except Exception:
    #         print("Didn't work")
    #         return {}

    def execute_cypher_queries(self, all_queries_string):
        # driver = GraphDatabase.driver(
        #     self.neo4j_uri, auth=(self.neo4j_username, self.neo4j_password)
        # )
        graph_db = self.graph_db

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
                # print(result)
                count += 1
            except Exception as e:
                print(e)
                failed_count += 1
                self.failed_queries.append(execute)
        with open("failed_queries.json", "w") as json_file:
            json.dump({"failed_queries": self.failed_queries}, json_file)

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
    
    def update_document_id(self):
    
        query = "select * from docmeta where meta->>'doc_type'='document'"
        metadatas = self.text_db.execute_query(query)
        for i in metadatas:
            id = i['id']
            metadata = i['meta']
            norm_number = metadata.get('norm_number', '')
            subject = metadata.get('subject', '')
            date = metadata.get('date', '').replace(".", "-")
            formatted_date = self.convert_date_format(date)
            print(id, norm_number, subject, formatted_date)
            result = []
            if norm_number:
                norm_number_query = """
                MATCH (n)
                WHERE n.date = $formatted_date AND n.normalized_name CONTAINS $norm_number AND n.document_id IS NULL
                SET n.document_id = $id
                RETURN n;"""
                result = self.graph_db.run_query(norm_number_query, parameters = {'formatted_date':formatted_date, 'norm_number':norm_number, 'id':id})
                print(result)
            if len(result)<1:
                subject_query = """
                MATCH (n {{name: $subject}})
                WHERE n.date = $formatted_date
                and n.document_id IS NULL
                SET n.document_id = $id
                RETURN n;
                """
                result = self.graph_db.run_query(subject_query, parameters = {'formatted_date':formatted_date, 'subject':subject, 'id':id})
                print(result)
