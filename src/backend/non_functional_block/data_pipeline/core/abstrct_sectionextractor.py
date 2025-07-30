from __future__ import annotations

from abc import ABC, abstractmethod

class AbstractSectionextractor(ABC):
    
    @abstractmethod
    def extract_section(self):
        pass
    