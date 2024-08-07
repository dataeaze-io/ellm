import json
import os

import fitz
from fitz.fitz import Document
from fuzzywuzzy import fuzz
from tqdm import tqdm

from backend.core.database import CompliDataBase


def get_coordinates(target: str, doc: Document, page_num: int):
    try:
        max_similarity = 0
        closest_substring = ""
        page = doc[page_num]
        page_text = page.get_text()
        for i in range(len(page_text) - len(target) + 1):
            current_substring = page_text[i : i + len(target)]
            similarity = fuzz.ratio(target, current_substring)

            if similarity > max_similarity:
                max_similarity = similarity
                closest_substring = current_substring
        text_instances = page.search_for(closest_substring)
        if text_instances:
            text_instances = [list(i) for i in text_instances]
        else:
            text_instances = []
    except Exception:
        text_instances = []
    return text_instances


def main(first_run):
    metas_to_be_processed = []
    ids_to_be_processed = []
    database_link = "postgresql://postgres:pass@localhost:5432/rbi_text_db_complete"
    text_db = CompliDataBase(database_link=database_link)
    meta_query = "SELECT id, meta FROM docmeta d WHERE d.meta->>'doc_type' = 'chunk'"
    results = text_db.execute_query(meta_query)
    for res in results:
        id = res["id"]
        meta = res["meta"]
        if not meta.get("chunk_cors", None):
            metas_to_be_processed.append(meta)
            ids_to_be_processed.append(id)
    print(len(metas_to_be_processed))
    print(metas_to_be_processed[0])
    texts_to_be_processed = [
        text_db.get_text(id=i)["text"] for i in ids_to_be_processed
    ]
    print(ids_to_be_processed[0])
    print(texts_to_be_processed[0])
    pdf_folder_path = "/home/ubuntu/bankereaze_data/rbi_pdfs"
    # df = pd.read_csv("./bankereaze_data/rbi_chunk_ids.csv")
    save_path = (
        "/home/ubuntu/bankereaze_data/rbi_circular_chunks_coordinates_complete.json"
    )
    # for ind, j in tqdm(df.iterrows(), total=len(df), unit="chunk"):
    print(len(texts_to_be_processed) == len(ids_to_be_processed))
    for target, id, meta in tqdm(
        zip(texts_to_be_processed, ids_to_be_processed, metas_to_be_processed),
        total=len(texts_to_be_processed),
    ):
        page_num = id.split("-")[1]
        doc_id = id.split("-")[0]
        # print(id, page_num, doc_id)
        #     target = j["chunk_text"]
        #     doc_id = str(j["doc_id"])
        #     page_num = j["page_id"].split("-")[-1]
        pdf_path = os.path.join(pdf_folder_path, doc_id + ".pdf")
        if not os.path.isfile(pdf_path):
            print(f"{pdf_path} not found")
            continue
        doc = fitz.open(pdf_path)
        coordinates = get_coordinates(target=target, doc=doc, page_num=int(page_num))
        dic = {key: value for key, value in meta.items()}
        dic['id'] = id 
        dic["chunk_cors"] = coordinates
        with open(save_path, mode="a") as f:
            f.write(json.dumps(dic) + "\n")

if __name__ == "__main__":
    main(first_run = True)
