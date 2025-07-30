"""Module for authentication handler."""
import importlib
from typing import Mapping


def authentication_handler(**kwargs: Mapping) -> object:
    """Initialize an authentication driver based on the configuration provided.

    Args:
    ----
        kwargs: Key word arguments.

    Returns:
    -------
        authentication_class: An instance of the authentication driver class
        based on the authentication type specified in the configuration.

    """
    auth_provider = str(kwargs['auth_provider'])
    authentication_type = str(kwargs["cfg"]["AUTHENTICATION"][auth_provider]
                              ["AUTHENTICATION_TYPE"])
    full_import_path = (f"src.backend.authentication.{authentication_type.lower()}.authentication")
    authentication_class_name = "Dz" + authentication_type.capitalize()+"Auth"
    authentication_class = getattr(importlib.import_module(full_import_path),
                                   authentication_class_name)
    return authentication_class(**{i:j for i,j in kwargs.items() if i != "auth_provider"})
