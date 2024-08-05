from abc import ABC, abstractmethod
from typing import Dict

from backend.non_functional_block.data_pipeline.core.dataloader_utils_mixin import \
    DataLoaderUtilsMixin

class DzDataLoader(ABC, DataLoaderUtilsMixin):


    @abstractmethod
    def run(self, files_to_be_processed, metas_to_be_processed):
        pass


