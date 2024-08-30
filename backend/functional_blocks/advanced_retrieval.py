
from langchain.docstore.document import Document
class DZAdvancedRetrieval:
    def __init__(self, text_db, graph_db):
        self.text_db = text_db
        self.graph_db = graph_db

    def get_page_context(self, ret_response):
        texts = []
        ids = [i['metadata']['id'] for i in ret_response]
        print("page_content", ids, flush=True)
        page_ids = list({self.extract_document_id_and_page_no(i) for i in ids})
        print(page_ids, flush=True)
        if len(page_ids) > 0:
        # Batch query for text data
            text_id_placeholders = ', '.join([f"'{i}'" for i in page_ids])
            text_query = f"""SELECT d.id, d.text FROM doctext d WHERE d.id IN ({text_id_placeholders})"""
            text_metadatas = {row['id']: row['text'] for row in self.text_db.execute_query(text_query)}

            # Batch query for metadata
            doc_ids = {i.split('-')[0] for i in page_ids}
            doc_id_placeholders = ', '.join([f"'{i}'" for i in doc_ids])
            meta_query = f"""SELECT d.id, d.meta FROM docmeta d WHERE d.id IN ({doc_id_placeholders})"""
            doc_metadatas = {row['id']: row['meta'] for row in self.text_db.execute_query(meta_query)}

            chunk_meta_placeholders = ', '.join([f"'{i}'" for i in page_ids])
            chunk_meta_query = f"""SELECT d.id, d.meta FROM docmeta d WHERE d.id IN ({chunk_meta_placeholders})"""
            chunk_metadatas = {row['id']: row['meta'] for row in self.text_db.execute_query(chunk_meta_query)}
            
            # Combine results
            for page_id in page_ids:
                doc_id = page_id.split('-')[0]
                text_metadata = text_metadatas.get(page_id, None)
                doc_metadata = doc_metadatas.get(doc_id, None)
                chunk_metadata = chunk_metadatas.get(page_id, None)
                num_tokens = chunk_metadata.get('num_tokens', None)
                date = doc_metadata.get('date', None)
                if text_metadata and doc_metadata:
                    try:
                        text = f"Title: {doc_metadata['subject']}\n Date: {doc_metadata['date']}\n Page number: {int(page_id.split('-')[1]) + 1}\n {text_metadata} \n {'#' * 50} \n"
                        texts.append(Document(page_content=text, metadata={'id': page_id, 'num_tokens': num_tokens, 'date': date}))
                    except Exception:
                        text = f"Title: {doc_metadata['subject']}\n Date: {doc_metadata['date']}\n {text_metadata} \n {'#' * 50} \n"
                        texts.append(Document(page_content=text, metadata={'id': page_id, 'num_tokens': num_tokens, 'date': date})) 

            
            return texts
        else:
            return texts
    
    def get_parent_documents(self, ret_response):
        
        ids = [i['metadata']['id'] for i in ret_response]
        print(ids, flush=True)
        # page_ids = [self.extract_document_id_and_page_no(i) for i in ids]
        # doc_ids = [i.split('-')[0] for i in page_ids]
        unique_doc_ids = set()
        for id in ids:
            doc_id = id.split('-')[0]
            print(doc_id, flush=True)
            sql_query = f"""select d.meta from docmeta d where d.id = '{doc_id}'"""
            met = self.text_db.execute_query(sql_query)
            if met[0]['meta']['regulator_document_type'] == 'master_circular' or met[0]['meta']['regulator_document_type'] == 'master_direction':
                latest_version = met[0]['meta'].get('latest_version', None)
                print("Latest version: ",latest_version, flush=True)
                if latest_version:
                    components = id.split('-')
                    page_no = int(components[1])

                    new_ids = [
                        f"{latest_version}-{page_no}",
                        f"{latest_version}-{page_no + 1}",
                        f"{latest_version}-{page_no - 1}",
                        f"{latest_version}-{page_no + 2}",
                        f"{latest_version}-{page_no - 2}"
                    ]

                    for new_id in new_ids:
                        try:
                            sql_query = f"""select d.meta from docmeta d where d.id = '{new_id}'"""
                            verify = self.text_db.execute_query(sql_query)
                            if len(verify) >= 1:
                                unique_doc_ids.add(new_id)
                        except Exception:
                            print(f"ID {new_id} does not exist in the database.")
            else:
                cypher_query = f"""
                MATCH path = (n {{document_id: '{doc_id}'}})<-[:makes_changes_to|refers_to*]-(parent)
                WHERE NOT parent:MASTER
                RETURN DISTINCT n.document_id AS doc_id, nodes(path) AS path_nodes, parent.document_id AS parent_id
                """
                result = self.graph_db.run_query(cypher_query)
                
                for record in result:
                    for node in record['path_nodes'][1:]:
                        doc_id = node.get('document_id')
                        if doc_id is not None:
                            unique_doc_ids.add(doc_id)
                    # unique_doc_ids.add(record['doc_id'])
                    unique_doc_ids.add(record['parent_id'])
        unique_document_ids_list = list(unique_doc_ids)
        seen_ids = set()
        filtered_ret_response = []

        for i in ret_response:
            id_base = i['metadata']['id'].split('-')[0]
            id_full = f"{id_base}-{i['metadata']['id'].split('-')[1]}"
            if id_base not in unique_doc_ids and id_full not in unique_doc_ids and id_full not in seen_ids:
                filtered_ret_response.append(i)
                seen_ids.add(id_full)

        for doc_id in unique_document_ids_list:
            if doc_id not in seen_ids:
                new_entry = {
                    'metadata': {
                        'id': doc_id
                    }
                }
                filtered_ret_response.append(new_entry)
                seen_ids.add(doc_id)

        print("Unique doc ids:", unique_document_ids_list, flush=True)
        # for doc_id in unique_document_ids_list:
        #     sql_query = f"""SELECT d.text, doc.meta
        #                     FROM doctext d
        #                     JOIN docmeta doc ON d.id = doc.id
        #                     WHERE d.id = '{doc_id}'"""

        #     result = self.text_db.execute_query(sql_query)
        #     for i in result:
        #         text_metadata = i['text']
        #         doc_metadata = i['meta']
        #         texts.append(f"Date: {doc_metadata['date']}\n{text_metadata}")
        # print(len(texts), flush=True)
        print(filtered_ret_response, flush=True)
        # print(len(filtered_ret_response), flush=True)
        return filtered_ret_response
    def extract_document_id_and_page_no(self, id_string):
        parts = id_string.split('-')
        if len(parts) >= 2:
            document_id = parts[0]
            page_no = parts[1]
            return f"{document_id}-{page_no}"
        else:
            return id_string
