from __future__ import annotations

from abc import ABC, abstractmethod

class AbstractDataScraper(ABC):
    
    @abstractmethod
    def get_new_df(self):
        pass
    