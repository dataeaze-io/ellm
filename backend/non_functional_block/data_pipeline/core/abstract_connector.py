from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

class AbstractConnector(ABC):
    
    @abstractmethod
    def ensure_csv_extension(self):
        pass
    
    @abstractmethod
    def path_exists(self):
        pass
    
    @abstractmethod
    def read_csv(self):
        pass
    
    @abstractmethod
    def save_csv(self):
        pass
    
    @abstractmethod    
    def get_destination_folder_path(self):
        pass
    
    @abstractmethod
    def get_destination_pdf_folder_path(self):
        pass
    
    @abstractmethod
    def get_csv_file_path(self):
        pass
    
    @abstractmethod
    def create_folder_if_not_exists(self,folder_path):
        pass
    