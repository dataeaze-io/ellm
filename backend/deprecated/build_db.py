import pickle
import logging
import config
import argparse
import os
import json
import faiss
import langchain
from langchain.vectorstores import FAISS
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.document_loaders import PyPDFLoader, DirectoryLoader
from langchain.embeddings import HuggingFaceEmbeddings
from sentence_transformers import SentenceTransformer
logging.getLogger().setLevel(logging.INFO)
def run_db_build():
    loader = DirectoryLoader(config.DATA_PATH, glob = '**/*.pdf', loader_cls=PyPDFLoader)
    documents = loader.load()
    text_splitter = RecursiveCharacterTextSplitter(chunk_size = config.CHUNK_SIZE,
                                                   chunk_overlap = config.CHUNK_OVERLAP)
    texts = text_splitter.split_documents(documents)
    embeddings = HuggingFaceEmbeddings(model_name = config.EMB_MODEL_NAME,
                                       model_kwargs = {"device" : "cpu"})
    vectorstore = FAISS.from_documents(texts, embeddings)
    vectorstore.save_local(config.DB_FAISS_PATH)

    
def load_directory(
    path: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
    save: bool = True,
    save_path: str = None
    ):

  if not os.path.exists(path): 
    raise Exception(f"Path {path} doesn't exist")

  loader = DirectoryLoader(
      path,
      glob = '**/*.pdf',
      loader_cls=PyPDFLoader,
      show_progress=True,
      use_multithreading=True,
      silent_errors=True
      )

  logging.info("Splitting the documents in pages")
  pages = loader.load()
  logging.info("Page splitting done")


  logging.info("Splitting the pages into smaller chunks")
  text_splitter = RecursiveCharacterTextSplitter(
  chunk_size = chunk_size,
  chunk_overlap = chunk_overlap
  )
  chunks = text_splitter.split_documents(pages)
  logging.info("Chunking done!!")

  # Storing extra metadata
  # Storing the metadata
  unique_docs = []
  chunk_number = 0
  for ind, chunk in enumerate(chunks):
    chunk_text = chunk.page_content
    doc_name = os.path.basename(chunk.metadata['source'])
    doc_name = os.path.splitext(doc_name)[0]
    page_num = chunk.metadata['page']
    chunk_length = len(chunk_text)
    if doc_name not in unique_docs:
      unique_docs.append(doc_name)
      chunk_number = 0
      chunk_start = 0

    chunk_info = {
        # 'text' : chunk_text,
        'doc_name' : doc_name,
        'page_num' : page_num,
        'chunk_num' : chunk_number,
        'chunk_start' : chunk_start,
        'chunk_length' : chunk_length
    }
    chunks[ind].metadata = chunk_info
    chunk_number += 1
    chunk_start += (chunk_length + 1)

  if save_path:
    if not os.path.exists(save_path): 
      os.makedirs(save_path)
    chunk_path = os.path.join(save_path, 'chunks.pkl')
    with open(chunk_path, 'wb') as f:
    # file_chunks = open(chunk_path, 'wb')
      pickle.dump(chunks, f)
      logging.info(f"Saved the documents at {save_path}")
  elif save:
    with open('./chunks.pkl', 'wb') as f:
      pickle.dump(chunks, f)
      logging.info(f"Saving the documents at {os.getcwd()}")
  else: 
    pass

  return chunks


def create_index(
    chunks: list = None,
    emb_model_name: str = 'sentence-transformers/all-minilm-l6-v2',
    index_type = 'indexflatl2',
    save_path: str = None
    ):

  if not chunks: 
    raise Exception("Please provide chunks to create the index")
  elif isinstance(chunks[0], langchain.schema.document.Document):
    chunk_texts = [i.page_content for i in chunks]
  else:
    chunk_texts = chunks
  if not save_path: 
    raise Exception("Please provide a path to save the index eg. save_path = /content/path_to_index")
  if not os.path.exists(save_path): 
    os.makedirs(save_path)
  # Converting chunks to vectors
  logging.info("Creating chunk vectors")
  model = SentenceTransformer(emb_model_name)
  chunk_vectors = model.encode(chunk_texts)
  logging.info("Chunk vectors created")

  dimension = chunk_vectors.shape[1]
  if index_type == 'IndexFlatL2': 
    index = eval(f'faiss.{index_type}')(dimension)
  elif index_type == 'IndexHNSWFlat': 
    index = eval(f'faiss.{index_type}')(dimension, dimension//4)
  else: 
    pass
  # index = faiss.IndexLSH(384, 384*4)
  # index = index_factory(384, 'IMI2x9')

  if index.is_trained: 
    logging.info("Index is trained")
  else:
    logging.info("Training the index")
    index.train()
    logging.info("Index is trained")

  logging.info("Creating the index")
  index.add(chunk_vectors)
  logging.info("Index created")

  if save_path:
    index_path = os.path.join(save_path, 'index.faiss')
    faiss.write_index(index, index_path)
    logging.info(f"Index saved at {index_path}")
  else: 
    logging.info("Index not saved")

  index_info = {
      'index_type' : index_type,
      'emb_model_name' : emb_model_name,
      'index_dim' : dimension
  }

  info_path = os.path.join(save_path, 'index_info.json')
  with open(info_path, "w") as outfile:
    json.dump(index_info, outfile)

  return index


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf_dir_path", type=str, required=True, help = 'Path to the directory containing pdfs')
    parser.add_argument("--chunk_size", type=int, default=500)
    parser.add_argument("--chunk_overlap", type=int, default=50)
    parser.add_argument("--index_type", type=str, default='IndexFlatL2')
    parser.add_argument("--save_dir_path", type=str, default=os.getcwd())
    parser.add_argument("--emb_model_name", type=str,  default="sentence-transformers/all-minilm-l6-v2")
    return parser.parse_args()


if __name__ == "__main__":
#    run_db_build()
    args = parse_args()
    chunks = load_directory(
        path = args.pdf_dir_path,
        chunk_size = args.chunk_size,
        chunk_overlap = args.chunk_overlap,
        save_path = args.save_dir_path
    )
#    print(chunks)
    index = create_index(
        chunks,
        emb_model_name = args.emb_model_name,
        index_type = args.index_type,
        save_path = args.save_dir_path
    )
        
        

