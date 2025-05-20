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

    def commit_document(self, document_data) -> bool:
        from sqlmodel import Session
        with Session(self.text_db.engine) as session:
            session.add(document_data)
            try:
                session.commit()
                return True
            except Exception:
                session.rollback()
                return False
