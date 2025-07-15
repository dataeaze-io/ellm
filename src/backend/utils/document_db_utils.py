from typing import Optional
from sqlmodel import Session

class DocumentDBUtils:
    def __init__(self, text_db):
        self.text_db = text_db

    def get_existing_binary(self, doc_id: str) -> Optional[bytes]:
        query = """
            SELECT binarycontent
            FROM DocCompare
            WHERE document_id = :document_id
            LIMIT 1;
        """
        result = self.text_db.execute_query(query, {'document_id': doc_id})
        if result:
            return result[0]['binarycontent']
        return None
    
    def get_by_filter(self, model_class, **filters):
        with Session(self.text_db.engine) as session:
            try:
                existing_record = session.query(model_class).filter_by(**filters).first()
                return existing_record
            except Exception:
                return None
            
    def commit_session(self, document_data) -> bool:
        with Session(self.text_db.engine) as session:
            session.add(document_data)
            try:
                session.commit()
                return True
            except Exception:
                session.rollback()
                return False
