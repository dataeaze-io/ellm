import json
import os
from typing import Dict, Tuple

import fitz
import pandas as pd
from langchain.chains import LLMChain
from langchain.chat_models import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain_core.documents import Document
from neo4j import GraphDatabase
from pydantic import BaseModel, computed_field, field_validator, validator
from sqlmodel import Session

from backend.core.database import DzTextDB
from backend.core.graphdb import AbstractGraphDB
from backend.non_functional_block.data_pipeline.core.dataloader import \
    DzDataLoader
from backend.non_functional_block.data_pipeline.core.dataprocessor import \
    DzDocumentProcessor


class RbiDataLoader(DzDataLoader):
    def __init__(
        self,
        landing_folder: str,
        destination_folder: str,
        text_db: DzTextDB,
        graph_db: AbstractGraphDB,
        processor: DzDocumentProcessor,
        llm,
        model,
        generation_config,
        kgraph_prompt,
        action_prompt,
    ) -> None:
        self.landing_folder = landing_folder
        self.destination_folder = destination_folder
        self.text_db = text_db
        self.graph_db = graph_db
        self.processor = processor
        self.llm = llm
        self.model = model
        self.generation_config = generation_config
        self.kgraph_prompt = kgraph_prompt
        self.action_prompt = action_prompt
        

    def ingest_file_text_db(
        self, file_path: str, file_type: str, metadata: Dict[str, str]
    ) -> bool:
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
            with Session(self.text_db.engine) as session:
                session.add(tex)
                session.add(meta)
                session.add(relation)
                try:
                    session.commit()
                except Exception as e:
                    log_text = f"Skipped chunk:{str(ind)} from page:{str(chunk.metadata['page'])} from docuement:{document_id} as the following exception occured {e}"
                    print(log_text)
                    with open("ingest_logs.txt", mode="a") as f:
                        f.write(log_text + "\n")
                    session.rollback()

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
    

    def ingest_action_table(self, file_path: str, metadata: Dict[str, str]):
        try:
            df = pd.read_csv("/home/ubuntu/complieaze/bankereaze/frontend/src/circular_filenames_rbi_sebi_v6.csv")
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

            json_obj = self.generate_action_json(full_text,prompt_template)
            print(type(json_obj))
            json_obj = json.loads(json_obj)
            print(type(json_obj))
            correct_circ_num = metadata["circular_number"].split("\n")[1]
            norm_number = correct_circ_num.replace(' ', '')
            json_obj['table_circular_number'] = correct_circ_num
            # json_obj['Subject'] = metadata['subject']
            # correct_date = self.add_leading_zero(metadata['date'])
            # json_obj['Date'] = metadata['date'] #correct_date
            # json_obj['recipients'] = metadata['meant_for']
            json_obj['Status'] = "Unread"
            json_obj['norm_number'] = norm_number
            json_obj['PreviousDeadline'] = json_obj.get('PreviousDeadline','')
            json_obj['NewDeadline'] = json_obj.get('NewDeadline','')
            append_dic = [{
                "Circular number" : correct_circ_num,
                "File Name": metadata['id'] + '.pdf',
                "norm_number": norm_number,
                "Date": metadata['date'].replace('.','-') 
            }]
            append_df = pd.DataFrame.from_dict(data=append_dic)
            print(append_dic)
            df = pd.concat([df, append_df], ignore_index=True)
            df.drop_duplicates(inplace=True)
            df.reset_index(inplace=True, drop=True)
            # df.drop(columns=["level_0","index"], inplace=True)
            df.to_csv("/home/ubuntu/complieaze/bankereaze/frontend/src/circular_filenames_rbi_sebi_v6.csv", index=False)

                # Commit the changes
                # json_obj['docid'] = metadata['doc_id']

                # new_row = pd.DataFrame([json_obj])
                # self.action_df = pd.concat([self.action_df, new_row], ignore_index=True)
                # self.action_df.fillna('Not Applicable', inplace=True)
                # self.count += 1
                # self.action_df.to_csv(self.output_csv_path, index=False)
            print(json_obj)
        
            self.text_db.update_metadata(id = str(metadata['id']),updates = json_obj) 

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

    def generate_cypher(self, full_text, metadata):
        c = 1
        all_queries = []
        prompt_template = self.kgraph_prompt
        json_data = self.generate_json(full_text, prompt_template)
        if "\n" in metadata["circular_number"]:
            current_circular = metadata["circular_number"].split("\n")[1]
        else:
            current_circular = metadata["circular_number"]
        curr_date = metadata["date"].replace(".", "-")
        norm_curr_circ = current_circular.replace(" ", "")
        subject = metadata["subject"].replace('"', "")
        orignial_circular_query = f'MERGE (c{c}:CIRCULAR {{name: "{current_circular}", normalized_name: "{norm_curr_circ}", date: "{curr_date}"}})'
        subject_query = f'MERGE (subj:SUBJECT {{subject: "{subject}"}})'
        subject_rel_query = "MERGE (c1)-[:has_title]->(subj)"
        all_queries.append(orignial_circular_query)
        all_queries.append(subject_query)
        all_queries.append(subject_rel_query)
        try:
            for refer_doc in json_data["referredDocuments"]:
                c += 1
                ref_circ = refer_doc["document_identifier"]
                norm_ref_cir = ref_circ.replace(" ", "")
                ref_date = refer_doc["date"].replace(".", "-")
                refer_upper_case = (
                    refer_doc["document_type"]
                    .upper()
                    .replace(" ", "")
                    .replace(".", "")
                    .replace('"', "")
                    .replace("'", "")
                )
                refer_circular_query = f'MERGE (c{c}:{refer_upper_case} {{name: "{ref_circ}", normalized_name: "{norm_ref_cir}", date: "{ref_date}"}})'
                ref_explanation = refer_doc["explanation"].replace('"', "")
                refer_rela_query = f'MERGE (c1)-[:refers_to {{explanation: "{ref_explanation}"}}]->(c{c})'
                all_queries.extend([refer_circular_query, refer_rela_query])

            for change_doc in json_data["changedDocuments"]:
                c += 1
                change_cir = change_doc["document_identifier"]
                norm_change_cir = change_cir.replace(" ", "")
                change_date = change_doc["date"].replace(".", "-")
                change_upper_case = (
                    change_doc["document_type"]
                    .upper()
                    .replace(" ", "")
                    .replace(".", "")
                    .replace('"', "")
                    .replace("'", "")
                )
                change_circular_query = f'MERGE (c{c}:{change_upper_case} {{name: "{change_cir}", normalized_name: "{norm_change_cir}", date: "{change_date}"}})'
                change_rela_query = f"MERGE (c1)-[:makes_changes_to]->(c{c})"
                all_queries.extend([change_circular_query, change_rela_query])
            all_queries_string = "\n".join(all_queries)
            self.execute_cypher_queries(all_queries_string)
            return all_queries_string
        except Exception as e:
            return f"Exception {e}"

    def generate_action_json(self, pdf_text, final_prompt):
        final_prompt = final_prompt.format(context=pdf_text)
        output = self.model.generate_content(final_prompt, generation_config=self.generation_config)
        response_text = output.text
        if response_text.strip().startswith("```"):
            response_text = self.extract_json(response_text)
        return response_text
    
    def generate_json(self, text, prompt_template):

        prompt = prompt_template
        chain = LLMChain(llm=self.llm, prompt=prompt)
        output = chain.run({"context": text})
        result_text = self.extract_json(output)
        try:
            result_dict = json.loads(result_text)
            return result_dict
        except Exception:
            print("Didn't work")
            return {}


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
