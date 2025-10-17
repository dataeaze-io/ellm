
from langchain.docstore.document import Document
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger


class DZAdvancedRetrieval:
    def __init__(self, text_db, graph_db):
        self.text_db = text_db
        self.graph_db = graph_db

    def get_page_context(self, ret_response):
        texts = []
        # Filter out None ids safely
        ids = [i["metadata"].get("id") for i in ret_response if i.get("metadata") and i["metadata"].get("id")]
        if not ids:
            logger.warning("No valid IDs found in ret_response for get_page_context")
            return texts

        logger.bind(phase="application").info("page_content", ids)
        #page_ids = list({self.extract_document_id_and_page_no(i) for i in ids})
        page_ids = list(set(ids))
        logger.bind(phase="application").info(page_ids)
        if len(page_ids) > 0:
            try:
                # Batch query for text data
                text_id_placeholders = ", ".join([f"'{i}'" for i in page_ids if i])
                text_query = f"""SELECT d.id, d.text FROM doctext d WHERE d.id IN ({text_id_placeholders})"""
                text_metadatas = {row["id"]: row["text"] for row in self.text_db.execute_query(text_query)}

                # Batch query for metadata
                doc_ids = {i.split("-")[0] for i in page_ids if i}
                doc_id_placeholders = ", ".join([f"'{i}'" for i in doc_ids if i])
                meta_query = f"""SELECT d.id, d.meta FROM docmeta d WHERE d.id IN ({doc_id_placeholders})"""
                doc_metadatas = {row["id"]: row["meta"] for row in self.text_db.execute_query(meta_query)}

                chunk_meta_placeholders = ", ".join([f"'{i}'" for i in page_ids if i])
                chunk_meta_query = f"""SELECT d.id, d.meta FROM docmeta d WHERE d.id IN ({chunk_meta_placeholders})"""
                chunk_metadatas = {row["id"]: row["meta"] for row in self.text_db.execute_query(chunk_meta_query)}

                # Combine results
                for page_id in page_ids:
                    if not page_id:
                        continue
                    doc_id = page_id.split("-")[0]
                    text_metadata = text_metadatas.get(page_id)
                    doc_metadata = doc_metadatas.get(doc_id, {})
                    chunk_metadata = chunk_metadatas.get(page_id, {})
                    num_tokens = chunk_metadata.get("num_tokens")
                    date = doc_metadata.get("date")

                    if text_metadata and doc_metadata:
                        try:
                            text = (
                                f"Title: {doc_metadata.get('subject', 'Unknown')}\n"
                                f"Date: {doc_metadata.get('date', 'Unknown')}\n"
                                f"Page number: {int(page_id.split('-')[1]) + 1}\n"
                                f"{text_metadata}\n{'#' * 50}\n"
                            )
                            texts.append(Document(page_content=text, metadata={"id": page_id, "num_tokens": num_tokens, "date": date}))
                        except Exception as e:
                            logger.error(f"Error formatting text for {page_id}: {e}")
                            text = (
                                f"Title: {doc_metadata.get('subject', 'Unknown')}\n"
                                f"Date: {doc_metadata.get('date', 'Unknown')}\n"
                                f"{text_metadata}\n{'#' * 50}\n"
                            )
                            texts.append(Document(page_content=text, metadata={"id": page_id, "num_tokens": num_tokens, "date": date}))
            except Exception as e:
                logger.error(f"Error in get_page_context: {e}")

        return texts

    def get_parent_documents(self, ret_response,cfg):
        try:
            ids = [i["metadata"].get("id") for i in ret_response if i.get("metadata") and i["metadata"].get("id")]
            if not ids:
                logger.warning("No valid IDs found in ret_response for get_parent_documents")
                return ret_response

            print(ids, flush=True)
            unique_doc_ids = set()
            for id in ids:
                if not id:
                    logger.warning("Skipping None id in get_parent_documents")
                    continue
                doc_id = id.split("-")[0]
                try:
                    sql_query = f"""select d.meta from docmeta d where d.id = '{doc_id}'"""
                    met = self.text_db.execute_query(sql_query)
                    regulator_document_type = cfg["VECTOR"]["REGULATOR_DOCUMENT_TYPE"]
                    if met and met[0]["meta"].get("regulator_document_type") in regulator_document_type:
                        latest_version = met[0]["meta"].get("id", None)
                        if latest_version:
                            components = id.split("-")
                            if len(components) > 1:
                                try:
                                    page_no = int(components[1])
                                except ValueError:
                                    logger.warning(f"Invalid page number in id {id}")
                                    continue

                                new_ids = [
                                    f"{latest_version}-{page_no}",
                                    f"{latest_version}-{page_no + 1}",
                                    f"{latest_version}-{page_no - 1}",
                                    f"{latest_version}-{page_no + 2}",
                                    f"{latest_version}-{page_no - 2}",
                                ]

                                for new_id in new_ids:
                                    try:
                                        sql_query = f"""select d.meta from docmeta d where d.id = '{new_id}'"""
                                        verify = self.text_db.execute_query(sql_query)
                                        if verify:
                                            unique_doc_ids.add(new_id)
                                    except Exception:
                                        logger.warning(f"ID {new_id} does not exist in the database.")
                    else:
                        # cypher_query = f"""
                        # MATCH path = (n {{id: '{doc_id}'}})<-[:makes_changes_to|refers_to*]-(parent)
                        # WHERE NOT parent:MASTER
                        # RETURN DISTINCT n.id AS doc_id, nodes(path) AS path_nodes, parent.id AS parent_id
                        # """
                        cypher_query = f"""
                        MATCH path = (n {id: '{doc_id}'})<-[:makes_changes_to|refers_to*]-(parent)
                        WHERE NOT (
                            parent:MASTERCIRCULAR OR
                            parent:MASTER_CIRCULAR OR
                            parent:MASTERDIRECTION OR
                            parent:MASTER_DIRECTION OR
                            parent:MASTERDIRECTIONS OR
                            parent:MASTERGUIDELINES OR
                            parent:MASTERPOLICY OR
                            parent:MASTERCIRCULARORGUIDELINES OR
                            parent:MASTERCIRCULARORPRODUCTFILINGGUIDELINES OR
                            parent:MASTERNOTIFICATION OR
                            parent:MASTER_POLICY OR
                            parent:MASTERDIRECTIVE
                            OR toLower(parent.regulator_document_type) CONTAINS 'master'
                        )
                        RETURN DISTINCT n.id AS doc_id, nodes(path) AS path_nodes, parent.id AS parent_id
                        """
                        try:
                            result = self.graph_db.run_query(cypher_query)
                            for record in result:
                                for node in record.get("path_nodes", [])[1:]:
                                    doc_id = node.get("document_id")
                                    if doc_id:
                                        unique_doc_ids.add(doc_id)
                                if record.get("parent_id"):
                                    unique_doc_ids.add(record["parent_id"])
                        except Exception as e:
                            logger.error(f"Error running Cypher query for {doc_id}: {e}")
                except Exception as e:
                    logger.error(f"Error in get_parent_documents for id {id}: {e}")

            unique_document_ids_list = list(unique_doc_ids)
            seen_ids = set()
            filtered_ret_response = []

            for i in ret_response:
                id_val = i["metadata"].get("id")
                if not id_val:
                    continue
                id_base = id_val.split("-")[0]
                id_full = f"{id_base}-{id_val.split('-')[1]}" if "-" in id_val else id_base
                if id_base not in unique_doc_ids and id_full not in unique_doc_ids and id_full not in seen_ids:
                    filtered_ret_response.append(i)
                    seen_ids.add(id_full)

            for doc_id in unique_document_ids_list:
                if doc_id and doc_id not in seen_ids:
                    new_entry = {"metadata": {"id": doc_id}}
                    filtered_ret_response.append(new_entry)
                    seen_ids.add(doc_id)

            print("Unique doc ids:", unique_document_ids_list, flush=True)
            return filtered_ret_response
        except Exception as e:
            logger.error(f"Error in get_parent_documents: {e}")
            return ret_response

    def extract_document_id_and_page_no(self, id_string):
        if not id_string or not isinstance(id_string, str):
            logger.warning(f"Invalid id_string in extract_document_id_and_page_no: {id_string}")
            return ""
        parts = id_string.split("-")
        if len(parts) >= 2:
            document_id = parts[0]
            page_no = parts[1]
            return f"{document_id}-{page_no}"
        return id_string
