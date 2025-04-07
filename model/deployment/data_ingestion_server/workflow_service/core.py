from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterable, Union

from fastapi import UploadFile


class WorkflowInterface(ABC):
    @abstractmethod
    def execute(self, file_paths: Iterable[Union[Path, str, UploadFile]]):
        pass
