"""Represents a user in the Flask-RBAC system."""

from __future__ import annotations

from flask_rbac import UserMixin

if False:
    from src.backend.non_functional_block.ACL.set_role import Role

class User(UserMixin):
    """Represents a user in the Flask-RBAC system."""

    def __init__(self: User, username: str) -> None:
        """Initialize a User object with a given username.

        Args:
        ----
            username (str): The username of the user.

        """
        self.username = username
        self.roles = []

    def add_role(self: User, role: str) -> None:
        """Add a role to the user.

        Args:
        ----
            role: The role to add.

        """
        if role not in self.roles:
            self.roles.append(role)

    def has_role(self: User, role_name: str) -> bool:
        """Check if the user has a specific role.

        Args:
        ----
            role_name (str): The name of the role to check.

        Returns:
        -------
            bool: True if the user has the role, False otherwise.

        """
        return any(role.name == role_name for role in self.roles)

    @property
    def role(self: User) -> Role | None:
        """Get the primary role of the user.

        Returns
        -------
            Role | None: The primary role of the user,
            or None if no roles are assigned.

        """
        return self.roles[0] if self.roles else None
