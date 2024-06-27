
from tqdm import tqdm as tqdm

from backend.core.database import CompliDataBase

text_db = CompliDataBase(
    database_link="postgresql://postgres:pass@localhost:5432/rbi_text_db_complete_tony"
)
# config_file = "backend/config/aws_config.toml"
# secret_config_file = "backend/config/.secrets.toml"
# cfg = Dynaconf(settings_files=[config_file, secret_config_file])
# generator = generator_handler(config=cfg)
# template = """Give me a short concise summary of the RBI notification provided to you below. The response should be in a paragraph, not point wise.
# {context}"""
# summary_prompt = PromptTemplate(input_variables=["context"], template=template)
# FROM CSV TO DB


# with open(
#     "/home/ubuntu/bankereaze_data/rbi_circular_chunks_coordinates_complete.json"
# ) as f:
#     chunk_cors = f.readlines()
#     chunk_cors = [eval(i) for i in chunk_cors]

# get_not_chunk_cors_query = (
#     """SELECT d.id, d.meta FROM docmeta d WHERE d.meta->>'chunk_cors' IS NULL;"""
# )
# get_chunk_cors_query = """SELECT d.id FROM docmeta d;"""
# chunk_no_cors = text_db.execute_query(get_not_chunk_cors_query)
# chunk_no_cors_ids = [i["id"] for i in chunk_no_cors]
# # print(type(chunk_no_cors_ids[0]))
# print(len(chunk_no_cors_ids), len(chunk_cors))
# # print(len(set(chunk_no_cors_ids)))
# chunk_ids = [
#     "12456-7-38-500",
#     "12504-126-752-500",
#     "12278-124-752-500",
#     "12484-28-130-500",
# ]
# chunk_ids = ["9838-12-70-500", "12300-16-97-500", "9696-9-54-500", "11040-8-40-500"]
# chunk_meta = [text_db.get_metadata(i) for i in chunk_ids]
# print(chunk_meta[0]["meta"].get("chunk_cors", "[]"))
# meta = [eval(str(i["meta"].get("chunk_cors", "[]"))) for i in chunk_meta]
# print(meta[0])
# print(type(meta[0]))
# # text_instances = [eval(i["meta"].get("chunk_cors", "[]")) for i in chunk_meta]
# # print(text_instances[0])
# # print(type(text_instances[0]))
# # count = 0
# # for i in enumerate(chunk_cors):
# #     chunk_id = i[1]["id"]
# #     chunk_cor = i[1]["chunk_cors"]
# #     if chunk_id not in chunk_no_cors_ids:
# #         count += 1
# # print(count)


# count = 0
# for chunk_cor in tqdm(chunk_cors, total=len(chunk_cors)):
#     break
#     id = chunk_cor["id"]
#     meta = chunk_cor
    # print(id, meta)
    # print(type(id), type(meta))
    # text_db.update_metadata(id=id, updates=meta)
# df = pd.read_csv("/home/ubuntu/bankereaze_data/metadata/rbi_metadata/rbi_metadata_v6.csv")

# print(df.columns)
# print(df.shape)
# for index, row in df.iterrows():
#     # print(row['docid'])
#     print(str(int(row['docid'])))
#     doc_id = str(int(row['docid']))
#     table_circular_number = str(row['Circular number'])
#     Status = str(row['Status'])
#     norm_number = str(row['norm_number'])
#     PreviousDeadline = str(row['PreviousDeadline'])
#     NewDeadline = str(row['NewDeadline'])
#     sender = str(row['sender'])
#     action = str(row['ActionRequired'])
#     dict = {
#         "table_circular_number":table_circular_number,
#         "ActionRequired":action,
#         "Status" :Status,
#         "norm_number":norm_number,
#         "PreviousDeadline":PreviousDeadline,
#         "NewDeadline":NewDeadline,
#         "Sender" : sender
#     }
#     # print(dict)
#     try:
#         text_db.update_metadata(id = doc_id,updates = dict)
#     except Exception as e:
#         print(e)
#         pass
# metadatas = text_db.execute_query(f"""SELECT d.meta FROM docmeta d WHERE d.meta->>'id' = '{doc_id}';""")
# print(metadatas)


# FIXING DEADLINE DATE FORMAT

# metadatas = text_db.execute_query("""SELECT d.meta FROM docmeta d WHERE d.meta->>'table_circular_number' IS NOT NULL;""")
# metadatas = text_db.execute_query(""" SELECT d.meta from docmeta d WHERE d.meta->>'rbi_document_type' = 'master_direction' OR d.meta->>'rbi_document_type' = 'master_circular';""")
# for i in metadatas:
#     # print(i['meta']['id'])
#     docid = i['meta']['id']
#     # deadline = i['meta']['NewDeadline']
#     # print(i['meta']['NewDeadline'])
#     date = i['meta']['date']
#     print(date)
#     try:
#         # date_obj = datetime.strptime(date, "%B %d, %Y") #for deadlines
#         date_obj = datetime.strptime(date, "%b %d, %Y")
#         # formatted_date = date_obj.strftime("%d-%m-%Y") # for deadlines
#         formatted_date = date_obj.strftime("%d.%-m.%Y")
#         print(formatted_date)
#         update_dict = {
#             "date":formatted_date,
#         }
#         text_db.update_metadata(id = docid, updates = update_dict)
#     except Exception as e:
#         print(e)
#         pass


# ADDING SUMMAIRES TO OLDER CIRCULARS


# metadatas = text_db.execute_query("""SELECT d.meta FROM docmeta d WHERE d.meta->>'table_circular_number' IS NOT NULL;""")
# print(len(metadatas))
# pdf_path = '../../bankereaze_data/rbi_pdfs'
# count = 0
# anti_count = 0
# for i in metadatas:
#     docid = i['meta']['id']
#     already_summary = i['meta'].get('summary', '')
#     if already_summary:
#         count += 1
#     else:
#         anti_count += 1
#         file_path = os.path.join(pdf_path, f"{docid}.pdf")
#         print(file_path)
#         doc = fitz.open(file_path)
#         text = ""

#         # Iterate through the pages of the document
#         for page_index in range(len(doc)):
#             # Get the page object
#             page = doc[page_index]

#             # Get the text from the page
#             page_text = page.get_text()

#             # Append the page text to the overall text
#             text += page_text
#         # print(text)
#         # Close the document
#         doc.close()

#         # Define the summary_prompt with the extracted text
#         final_prompt = summary_prompt.format(context=text)
#         # print(final_prompt)
#         summary = generator.generate_response(final_prompt)
#         print("new", summary)
#         dic = {
#             "summary": summary
#         }
#         # print("Dict", dic)
#         # print(docid)
#         text_db.update_metadata(id=str(docid), updates=dic)
# print(count, anti_count)

# FIXING THE DEADLINES AND ACTION COLUMNS FORMAT

# metadatas = text_db.execute_query("""SELECT d.meta FROM docmeta d WHERE d.meta->>'table_circular_number' IS NOT NULL AND d.meta->>'PreviousDeadline' IS NULL;""")
# print(len(metadatas))
# for metadata in metadatas:
#     doc_id = metadata['meta']['id']
#     print(doc_id)
#     dic = {
#         'NewDeadline': 'Not Applicable'
#     }
#     text_db.update_metadata(id=str(doc_id), updates=dic)


# old_text_db = CompliDataBase(
#     database_link="postgresql://postgres:pass@localhost:5432/rbi_text_db"
# )
# metadtas = old_text_db.execute_query("""SELECT d.meta FROM docmeta d WHERE d.meta->>'summary' IS NOT NULL;""")
# for metadata in tqdm(metadtas, total=len(metadtas)):
#     doc_id = metadata['meta']['id']
#     summary = metadata['meta']['summary']
#     print(doc_id)
#     dic = {
#         "summary":summary
#     }
#     try:
#         text_db.update_metadata(id=str(doc_id), updates=dic)
#     except Exception as e:
#         print(doc_id, e)


# ADDING NORM_SUBJECT

# metadatas = text_db.execute_query(""" SELECT d.meta from docmeta d WHERE d.meta->>'rbi_document_type' = 'master_direction' OR d.meta->>'rbi_document_type' = 'master_circular';""")
# for i in metadatas:
#     # print(i['meta']['id'])
#     docid = i['meta']['id']
#     # deadline = i['meta']['NewDeadline']
#     # print(i['meta']['NewDeadline'])
#     subject = i['meta']['subject']
#     norm_subject = subject.replace(" ","")
#     print(subject)
#     print(norm_subject)
#     dic = {
#         "norm_subject":norm_subject
#     }
#     text_db.update_metadata(id=str(docid), updates=dic)


# ADDING RBI_DOCUMENT_TYPE TO 24 CIRCULARS (FEB, MARCH).

# metadatas = text_db.execute_query("SELECT * FROM docmeta d WHERE d.meta->>'rbi_document_type' IS NULL and d.meta->>'table_circular_number' IS NOT NULL;")
# print(len(metadatas))
# for meta in metadatas:
#     docid = meta['meta']['id']
#     dic = {
#         "rbi_document_type":"circulars"
#     }
#     text_db.update_metadata(id=str(docid), updates=dic)


# ADDING AUDIT CHECKLIST

# import json

# eval_json = json.load(open('/home/ubuntu/complieaze_develop_test/audit_78docs_master.json', 'r'))
# # print(len(eval_json))
# for i in eval_json:
#     # print(i)
#     id = i['id']
#     meta = i['meta']

#     text_db.update_metadata(id=id, updates=meta)

