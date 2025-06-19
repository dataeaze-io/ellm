from abc import ABC, abstractmethod

class ClauseExtractor(ABC):
    def __init__(self, generator, file_path):
        self.generator = generator
        self.file_path = file_path

    @abstractmethod
    def extract_clauses(self):
        """
        Abstract method to extract clauses from a document.
        Returns: Tuple[List[str], List[str]] - (clauses_list, headings_list)
        """
        pass