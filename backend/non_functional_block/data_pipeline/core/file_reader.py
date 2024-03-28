from abc import ABC, abstractmethod
from typing import Dict, List

from langchain_core.documents import Document


class DzFileReader(ABC):

    @abstractmethod
    def read_file(self, file_path: str, metadata: Dict[str, str]) -> List[Document]:
        raise NotImplementedError
