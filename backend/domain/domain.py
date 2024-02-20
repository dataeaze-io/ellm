from abc import ABC, abstractmethod


class DZDomain(ABC):

    @abstractmethod
    def get_vector_db(self, session,vector_db, embedding_model):
        pass