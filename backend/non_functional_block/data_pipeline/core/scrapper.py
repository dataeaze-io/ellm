from abc import ABC, abstractmethod
from backend.non_functional_block.data_pipeline.core.datascraper_mixin import DzDataScraperMixin


class DzDataScrapper(ABC, DzDataScraperMixin):
    def __init__(self) -> None:
        pass

    @abstractmethod
    def run(self, **kwargs):
        pass