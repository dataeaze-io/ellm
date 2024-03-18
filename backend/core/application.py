from abc import ABC, abstractmethod


class DZApplication(ABC):
    """Custom Flask application class for DZComplieaze."""

    @abstractmethod
    def __init__(self, import_name, config_file, secret_config_file,
            static_folder="frontend/build", static_url_path="/", **kwargs) -> None:
        """Initialize the Application object.

        Parameters
        ----------
        - import_name (str): The name of the application package.
        - config_file (str): The path to the main configuration file.
        - secret_config_file (str): The path to the secret configuration file.
        - static_folder (str, optional): The path to the static folder. Defaults to "frontend/build".
        - static_url_path (str, optional): The URL path for static files. Defaults to "/".
        - **kwargs: Additional keyword arguments.

        Returns
        -------
        None

        """

    @abstractmethod
    def run_app(self):
        """Run the application.

        This method executes the main functionality of the application.

        Returns
        -------
            Output of the run method.

        """
