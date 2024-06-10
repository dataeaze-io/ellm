import json
class DZAdvancedRetrieval:
    def __init__(self, text_db, graph_db):
        self.text_db = text_db
        self.graph_db = graph_db

    def get_page_context(self, ret_response):
        texts = []
        ids = [i['metadata']['id'] for i in ret_response]
        print("page_content", ids, flush=True)
        page_ids = [self.extract_document_id_and_page_no(i) for i in ids]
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
            
            # Combine results
            for page_id in page_ids:
                doc_id = page_id.split('-')[0]
                text_metadata = text_metadatas.get(page_id, None)
                doc_metadata = doc_metadatas.get(doc_id, None)
                if text_metadata and doc_metadata:
                    texts.append(f"Date: {doc_metadata['date']}\n{text_metadata}")
            
            return texts
        else:
            return texts
    
    def get_parent_documents(self, ret_response):
        print(ret_response, flush=True)
        print(len(ret_response), flush=True)
        # texts = []
        ids = [i['metadata']['id'] for i in ret_response]
        page_ids = [self.extract_document_id_and_page_no(i) for i in ids]
        doc_ids = [i.split('-')[0] for i in page_ids]
        unique_doc_ids = set()
        # doc_ids = ['12312','12572','12456']
        for id in doc_ids:
            cypher_query = f"""MATCH path = (n {{document_id: '{id}'}})<-[:makes_changes_to|refers_to*]-(parent) RETURN path, n, parent"""
            result = self.graph_db.run_query(cypher_query)
            # processed_results = []
            for record in result:
                path = record['path']
                n = record['n']
                parent = record['parent']

                # Extract nodes and relationships from the path
                # nodes = [{'name': node.get('name'), 'document_id': node.get('document_id')} for node in path.nodes]
                # relationships = [{'type': rel.type, 'start': rel.start_node.get('document_id'), 'end': rel.end_node.get('document_id')} for rel in path.relationships]
                for node in path.nodes:
                    unique_doc_ids.add(node.get('document_id'))
                    unique_doc_ids.add(n.get('document_id'))
                    unique_doc_ids.add(parent.get('document_id'))

                # Create a JSON structure
                # path_json = {
                #     'nodes': nodes,
                #     'relationships': relationships
                # }

                # processed_results.append({
                #     'parent_name': parent.get('name'),
                #     'parent_document_id': parent.get('document_id'),
                #     'child_name': n.get('name'),
                #     'child_document_id': n.get('document_id'),
                #     'path_length': len(path),
                #     'path': path_json
                # })

            # print(json.dumps(processed_results, indent=2), flush=True)
            # break
        unique_document_ids_list = list(unique_doc_ids)
        filtered_ret_response = [i for i in ret_response if i['metadata']['id'].split('-')[0] not in unique_doc_ids]

        for doc_id in unique_document_ids_list:
            new_entry = {
                'metadata': {
                    'id': doc_id
                }}
            filtered_ret_response.append(new_entry)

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
        print(len(filtered_ret_response), flush=True)
        return filtered_ret_response
    def extract_document_id_and_page_no(self, id_string):
        parts = id_string.split('-')
        if len(parts) >= 2:
            document_id = parts[0]
            page_no = parts[1]
            return f"{document_id}-{page_no}"
        else:
            return id_string