from abc import ABC, abstractmethod
from src.backend.non_functional_block.data_pipeline.core.dataloader_utils_mixin import DataLoaderUtilsMixin

class DZPromptProcessor(ABC, DataLoaderUtilsMixin):
    
    @abstractmethod
    def process_text_prompt(self, file_text, metadata, prompt_name):
        pass

    @abstractmethod
    def process_graph_prompt(self, file_text, metadata, prompt_name):
        pass
