"""An abstract base class defining the interface for application."""

from abc import ABC, abstractmethod
from typing import Mapping

from flask import Flask


class DZApplication(ABC):
    """Custom Flask application class for DZComplieaze."""

    @abstractmethod
    def __init__(self: "DZApplication", import_name : str,
                 config_file: str, secret_config_file: str,
            static_folder: str="frontend/build",
            static_url_path: str="/", **kwargs: Mapping) -> None:
        """Initialize the Application object.

        Args:
        ----
            import_name (str): The name of the application package.
            config_file (str): The path to the main configuration file.
            secret_config_file (str): The path to the secret configuration file.
            static_folder (str, optional): The path to the static folder.
            static_url_path (str, optional): The URL path for static files.
            **kwargs: Additional keyword arguments.

        Returns:
        -------
        None

        """

    @abstractmethod
    def run_app(self: "DZApplication") -> Flask:
        """Run the application.

        This method executes the main functionality of the application.

        Returns
        -------
            Output of the run method.

        """
