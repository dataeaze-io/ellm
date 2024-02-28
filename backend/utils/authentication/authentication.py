from abc import ABC, abstractmethod

class DZAbstractAuthentication(ABC):
    """
    Abstract base class for defining authentication methods.

    This class defines abstract methods for login, logout, authorization, and registering routes.

    Attributes:
        None

    Methods:
        login: Abstract method for user login.
        logout: Abstract method for user logout.
        authorize: Abstract method for user authorization.
        register_routes: Abstract method for registering authentication routes.
    """
    
    @abstractmethod
    def login(self, **kwargs):
        """
        Abstract method for user login.

        Args:
            **kwargs (dict): Keyword arguments containing necessary data for the login process.
        """

    @abstractmethod
    def logout(self, **kwargs):
        """
        Abstract method for user logout.

        Args:
            **kwargs (dict): Keyword arguments containing necessary data for the logout process.
        """

    @abstractmethod
    def authorize(self, **kwargs):
        """
        Abstract method for user authorization.

        Args:
            **kwargs (dict): Keyword arguments containing necessary data for the authorization process.
        """

    @abstractmethod
    def register_routes(self):
        """
        Abstract method for registering authentication routes.
        """

    @abstractmethod
    def login_required(self, f):
        """
        Decorator to enforce login requirement for accessing certain routes.

        This decorator checks if the 'profile' key exists in the session.
        If the 'profile' key exists, it allows access to the route by calling the original function.
        If the 'profile' key does not exist, it redirects the user to the 'index' route.

        Args:
            f (function): The function to be decorated.

        Returns:
            function: The decorated function.
        """
