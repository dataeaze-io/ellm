from app.core.state_db_manager import StateDBManager


class LLMFileProcessorVectoriser:
    
    def get_new_document(self, archive_list):
        state_db = StateDBManager('postgresql://postgres:Test123@localhost', 'statedb')
        query = "SELECT file_path FROM file;"
        docs = list(state_db.execute_query(query))
        docs = [path[0] for path in docs]
        new_docs = [new for new in archive_list if new not in docs]
        return new_docs















