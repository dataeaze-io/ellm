# from app.core.state_db_manager import StateDBManager
# # from app.core.vector_creator import VectorCreator
# from app.functional_blocks.search_similar_handler import SearchSimilarHandler

# s_db = StateDBManager("postgresql://postgres:Test123@localhost", "test")

# ss = SearchSimilarHandler()
# ss.Upload_document_for_similarity_search('a')
# SearchSimilarHandler.retrieve_document('a')

# from app.data_onboarding.file_processor.llm_file_processor_vectoriser import LLMFileProcessorVectoriser
# from app.data_onboarding.llm_data_loader_core import LLMDataLoaderCore
# from app.core.vector_db_handler import VectorDBHandler
# from app.core.rag_manager import RAGManager
# # connector_type, connector_object, reader_type, reader_object, source_location, archive_location
# llm_data = LLMDataLoaderCore('s3', '/home/user/LLM/dz/doc_analyser_test_mount', '/home/user/LLM/dz/archive')
# llm_data.load_data_for_filepath()

# files = llm_data.connector_object.list_doc_dir('/home/user/LLM/dz/archive', True)
# # lv = LLMFileProcessorVectoriser()
# # new=lv.get_new_document(files)
# # print(new)
# v = VectorDBHandler(files)
# v.upload_docs(new)
# a=RAGManager.retrieve_chunks('What is the Emergency telephone number?', db=v.vector_db_handler, ref=157)
# print(a)




from app.non_functional_block.browse.browse_documents import BrowseDocuments

bd = BrowseDocuments()

# result = bd.list_view_search_documents('closed', '', 'wifi')
# print(result)
print('@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@')

result = bd.list_view_semantic_search_documents('', '', '')
print(result)



























# from langchain.embeddings import HuggingFaceEmbeddings
# from langchain.vectorstores import FAISS
# import os
# from langchain.document_loaders import PyMuPDFLoader, DirectoryLoader
# from langchain.text_splitter import RecursiveCharacterTextSplitter
# #local import
# import app.config.config as cfg

# from sentence_transformers import SentenceTransformer

# def directory_splitter( path):
#         loader = DirectoryLoader(path, glob = '**/*.pdf', loader_cls=PyMuPDFLoader)
#         documents = loader.load()
#         text_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(chunk_size = 250,
#                                                     chunk_overlap = 25)
#         chunks = text_splitter.split_documents(documents)
#         for i in chunks:
#             i.metadata['pdf_name']=i.metadata['source'].split('/')[-1]  

#         return chunks


# def create_embedding( chunks):
#         '''Arguments, Context text to embed
#         Processing, Create embedding
#         Return, Embedding vector
#         '''
#         emb_model = VectorCreator.initialise_vector_embedding_model()
#         vectorstore = FAISS.from_documents(chunks, emb_model)
#         return vectorstore


# c = directory_splitter('/home/user/LLM/RFP_QA/class/rfps')

# v = create_embedding(c)
# v.save_local('/home/user/LLM/dz/rfp_db')

























