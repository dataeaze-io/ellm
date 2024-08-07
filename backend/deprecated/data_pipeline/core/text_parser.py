from abc import ABC, abstractmethod
from typing import List

from langchain_core.documents import Document


class DzTextParser(ABC):

    @abstractmethod
    def parse_text(self, text: Document) -> List[Document]:
        raise NotImplementedError
