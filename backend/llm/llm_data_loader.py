import argparse  
import configparser
from app.data_onboarding.file_processor.llm_file_processor_vectoriser import LLMFileProcessorVectoriser
from app.data_onboarding.llm_data_loader_core import LLMDataLoaderCore
from app.core.vector_db_handler import VectorDBHandler
from app.core.rag_manager import RAGManager
from app.core.vector_creator import VectorCreator
# import app.config.config as cfg
from app.core.state_db_manager import StateDBManager
from app.support_functional_blocks.issue_handler import IssueHandler

from app.support_functional_blocks.similar_json_processor import SimilarJsonProcessor

sj = SimilarJsonProcessor('/home/user/LLM/dz/issue_test_db', '/home/user/LLM/dz/issue_timeline_test_db')

parser = argparse.ArgumentParser(description='LLM Data Loader CLI')
parser.add_argument('-c', '--conf', default='config', help='Configuration module', type = str)
args = parser.parse_args()

config = configparser.RawConfigParser()
config.read(args.conf)

details_dict = dict(config.items('DATA_LOADER'))
connector_type = details_dict['connector_type']  
source_location = details_dict['source_location'] 
archive_location = details_dict['archive_location'] 
add_new_docs = details_dict['add_new_docs'] 
create_new_vectorDB = details_dict['create_new_vectordb'] 
data_label = details_dict['data_label'] 
data_label_path = details_dict['data_label_path'] 
vector_db_path = details_dict['vector_db_path']
jq_schema = details_dict['jq_schema']
s3_bucket = details_dict['s3_bucket']
table_name = details_dict['table_name']
similar_issue = details_dict['similar_issue']
print(jq_schema, type(jq_schema))

llm_data = LLMDataLoaderCore(connector_type, source_location, archive_location, s3_bucket)
# llm_data.load_data_for_filepath()
archive_files = llm_data.connector_object.list_doc_dir(archive_location, True)


vc = VectorCreator()
ih = IssueHandler(vector_db_path)
vh = VectorDBHandler(vc.emb_model)
state_db = StateDBManager('postgresql://postgres:Test123@localhost', 'statedb')

if create_new_vectorDB == 'y':
    # v = VectorDBHandler(cfg.VEC_MODEL)
    if data_label == 'y':
        with open(data_label_path, mode="r") as f:
            doc_links = f.readlines()[1:-2]
            doc_links = [eval(eval(i)[0]) for i in doc_links]
        vh.upload_docs(archive_files, vc,state_db, vector_db_path, doc_links)
    elif jq_schema != 'n':
        ih.upload_jsons(archive_files, vc, state_db, vector_db_path, jq_schema, table_name)
        print('New Vector DB created sucessfully!!')
    else:
        vh.upload_docs(archive_files, vc, state_db, vector_db_path)
        print('New Vector DB created sucessfully!!')
elif similar_issue == 'y':
    archive_files = llm_data.connector_object.list_doc_dir(archive_location, True)
    sj.upload_json_similar_database(archive_files)



elif add_new_docs == 'y':
    # v = VectorDBHandler(cfg.VEC_MODEL)
    lv = LLMFileProcessorVectoriser()
    new=lv.get_new_document(archive_files)
    print(new)
    vh.upload_docs(new, vc, state_db, vector_db_path)
    print(f"{new} Uploaded in Vectorstore Successfully!!!!!!!!!")
else:
    print('')




