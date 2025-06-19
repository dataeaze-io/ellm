"""Module to define roles for Flask-RBAC."""

from flask_rbac import RoleMixin


class Role(RoleMixin):
    """Represents a role in the Flask-RBAC system."""

    def __init__(self:"Role", name:str) -> None:
        """Initialize a Role object with a given name.

        Args:
        ----
            name (str): The name of the role.

        """
        self.name = name
