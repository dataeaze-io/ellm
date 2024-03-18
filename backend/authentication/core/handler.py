"""Module for authentication handler."""
import importlib
from dynaconf import Dynaconf
from flask import Flask, session
from backend.non_functional_block.user_management.user_management \
    import DZUserManagement
from backend.non_functional_block.audit.llm_audit_manager import DZLLMAuditManager

def authentication_handler(cfg: Dynaconf, app: Flask, audit: DZLLMAuditManager, \
                           user_management: DZUserManagement, session: session):
    """Initialize an authentication driver based on the configuration provided.

    Args:
    ----
        cfg (dict): Configuration settings containing authentication details.
        app: The application object.
        audit: The audit logger object.
        user_management: The user management object.
        session: The session object.

    Returns:
    -------
        authentication_class: An instance of the authentication driver class
        based on the authentication type specified in the configuration.
    """
    authentication_type = str(cfg["AUTHENTICATION"]["GOOGLE"]["AUTHENTICATION_TYPE"])
    full_import_path = f"backend.authentication.{authentication_type.lower()}.authentication"
    authentication_class_name = "Dz" + authentication_type.capitalize()+"Auth"
    authentication_class = getattr(importlib.import_module(full_import_path), \
                                   authentication_class_name)
    driver = authentication_class(cfg, app, audit, user_management, session)
    return driver
