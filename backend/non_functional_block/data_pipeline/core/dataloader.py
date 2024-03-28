from abc import ABC, abstractmethod
from typing import Dict

from backend.core.database import DzTextDB
from backend.core.graphdb import AbstractGraphDB
from backend.non_functional_block.data_pipeline.core.dataloader_utils_mixin import \
    DataLoaderUtilsMixin
from backend.non_functional_block.data_pipeline.core.dataprocessor import \
    DzDocumentProcessor


class DzDataLoader(ABC, DataLoaderUtilsMixin):

    def __init__(
        self,
        landing_folder: str,
        destination_folder: str,
        text_db: DzTextDB,
        graph_db: AbstractGraphDB,
        processor: DzDocumentProcessor,
    ) -> None:
        self.landing_folder = landing_folder
        self.destination_folder = destination_folder

    @abstractmethod
    def ingest_file_text_db(
        self, file_path: str, file_type: str, metadata: Dict[str, str]
    ) -> bool:
        pass

    @abstractmethod
    def ingest_file_graph_db(
        self, file_path: str, file_type: str, metadata: Dict[str, str]
    ) -> bool:
        pass
