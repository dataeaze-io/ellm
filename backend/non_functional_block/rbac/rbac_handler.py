"""Module for Role Based Access Control."""
from __future__ import annotations

import functools
from functools import wraps
from typing import TYPE_CHECKING
import urllib.parse

from backend.functional_blocks.state_db_manager import DZStateDBManager
from backend.non_functional_block.rbac.set_role import Role
from backend.non_functional_block.rbac.set_user import User
from flask import Flask, abort, session
from flask_rbac import RBAC
from sqlalchemy.exc import SQLAlchemyError

if TYPE_CHECKING:
    from dynaconf import Dynaconf

check_admin_query = "SELECT * FROM rbac_admins WHERE admin_username = '{username}'"

class RBACHandler:
    """Handler for Role-Based Access Control (RBAC)."""

    def __init__(self: RBACHandler, app: Flask,
                 session: session,
                 cfg: Dynaconf) -> None:
        """Initialize the RBACHandler.

        - app: Flask application instance.
        - session: Dictionary representing the current session.
        - cfg: Configuration dictionary.
        """
        try:
            self.app = app
            self.session = session
            self.cfg = cfg
            self.rbac = RBAC(app)
            self.rbac.set_role_model(Role)
            self.rbac.set_user_loader(self.get_current_user)

            self.app.config["RBAC_USE_WHITE"] = True
            self.ROLES = {
                "admin": Role("admin"),
                "user": Role("user"),
            }

            rdbms_name = cfg["RDBMS.USER"]["RDBMS_NAME"]
            username = cfg["RDBMS.USER"]["USERNAME"]
            password = cfg["RDBMS_PASSWORD"]["USER_PASSWORD"]
            host = cfg["RDBMS.USER"]["HOST"]
            database_name = cfg["RDBMS.USER"]["DATABASE_NAME"]
            encoded_password = urllib.parse.quote_plus(password)
            self.RDBMS_USER_MANAGEMENT_URL = (
                f"{rdbms_name}://{username}:{encoded_password}@{host}"
            )
            self.RDBMS_USER_MANAGEMENT_DB = database_name

            self.db_manager = DZStateDBManager(
                self.RDBMS_USER_MANAGEMENT_URL,
                self.RDBMS_USER_MANAGEMENT_DB,
            )
            self.current_user = None
        except SQLAlchemyError as e:
            error_message = "Error initializing RBACHandler."
            raise RuntimeError(error_message) from e

    def get_current_user(self: RBACHandler) -> User | None:
        """Retrieve the current user based on the session information.

        - return: User object if the user is found, None otherwise.
        """
        try:
            username = self.session.get("profile", {}).get("email")
            if not username:
                return None
            admin_record = self._execute_admin_check_query(username)
            user = User(username)
            if admin_record:
                user.add_role(self.ROLES["admin"])
            else:
                user.add_role(self.ROLES["user"])
            self.current_user = user  # Moved to the else block
            return self.current_user
        except SQLAlchemyError as e:
            error_message = "Error getting current user."
            raise RuntimeError(error_message) from e


    def _execute_admin_check_query(self: RBACHandler, username: str) -> dict | None:
        """Execute the query to check if the user is an admin.

        - username: The username to check in the admin table.
        - return: Dictionary containing the admin record if found, None otherwise.
        """
        try:
            check_query = check_admin_query.format(username=username)
            return self.db_manager.execute_query(check_query)
        except SQLAlchemyError as e:
            error_message = "Error executing admin check query."
            raise RuntimeError(error_message) from e

    def admin_required(self: RBACHandler, view_func: callable) -> callable:
        """Decorate to ensure that the user is an admin to access the view function.

        - view_func: The view function to be wrapped.
        - return: The wrapped view function if the user is an admin,
            403 error otherwise.
        """
        @functools.wraps(view_func)
        def wrapper(*args: tuple, **kwargs: dict) -> callable:
            try:
                user = self.get_current_user()
                if user and user.has_role("admin"):
                    @self.rbac.allow(
                        ["admin"], methods=["GET", "POST", "PUT", "DELETE"],
                    )
                    @wraps(view_func)
                    def inner_wrapper(*args: tuple, **kwargs: dict) -> callable:
                        return view_func(*args, **kwargs)
                    return inner_wrapper(*args, **kwargs)
                return abort(403)
            except SQLAlchemyError as e:
                error_message = "Error in admin_required decorator."
                raise RuntimeError(error_message) from e
        return wrapper
