from abc import ABC, abstractmethod

class DZAbstractBrowseDocument(ABC):

    @abstractmethod
    def list_view_search_documents(self, **kwargs):
        pass

    @abstractmethod
    def list_view_semantic_search_documents(self, **kwargs):
        pass