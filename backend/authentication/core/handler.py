import importlib
# from backend.utils.authentication.google_auth import DZGoogleAuth


def authentication_handler(cfg, app, audit, user_management, session):
    authentication_type = str(cfg['AUTHENTICATION']['GOOGLE']['AUTHENTICATION_TYPE'])
    full_import_path = f"backend.authentication.{authentication_type.lower()}.authentication"
    authentication_class_name = 'Dz' + authentication_type.capitalize()+"Auth"
    authentication_class = getattr(importlib.import_module(full_import_path), authentication_class_name)
    driver = authentication_class(cfg, app, audit, user_management, session)
    return driver

# class DZAuthentication:
#     """
#     Class for handling authentication.

#     This class dynamically loads the specified authentication class based on the configuration.
#     It provides methods for login, logout, authorization, and registering routes.

#     Attributes:
#         cfg (dict): Configuration data containing authentication settings.
#         app: The Flask application instance.
#         audit: The audit instance.
#         user_management: The user management instance.
#         session: The session instance.

#     Methods:
#         __init__: Initializes the authentication class based on the configuration.
#         login: Executes the login method of the authentication class.
#         logout: Executes the logout method of the authentication class.
#         authorize: Executes the authorize method of the authentication class.
#         register_routes: Executes the register_routes method of the authentication class.
#     """
#     def __init__(self,cfg, app, audit, user_management, session):
#         """
#         Initializes the authentication class based on the configuration.

#         Args:
#             cfg (dict): Configuration data containing authentication settings.
#             app: The Flask application instance.
#             audit: The audit instance.
#             user_management: The user management instance.
#             session: The session instance.
#         """

#         self.authentication_type = str(cfg['AUTHENTICATION']['GOOGLE']['AUTHENTICATION_CLASS_NAME'])
#         self.authentication = getattr(importlib.import_module(__name__), self.authentication_type)
#         self.authentication_obj = self.authentication(cfg, app, audit, user_management, session)

#     def login(self, **kwargs):
#         """
#         Executes the login method of the authentication class.

#         Args:
#             **kwargs (dict): Keyword arguments containing necessary data for the login process.

#         Returns:
#             Any: The result of the login process, depends on the authentication class implementation.
#         """
#         return self.authentication_obj.login(**kwargs)

#     def logout(self, **kwargs):
#         """
#         Executes the logout method of the authentication class.

#         Args:
#             **kwargs (dict): Keyword arguments containing necessary data for the logout process.

#         Returns:
#             Any: The result of the logout process, depends on the authentication class implementation.
#         """
#         return self.authentication_obj.logout(**kwargs)

#     def authorize(self, **kwargs):
#         """
#         Executes the authorize method of the authentication class.

#         Args:
#             **kwargs (dict): Keyword arguments containing necessary data for the authorization process.

#         Returns:
#             Any: The result of the authorization process, depends on the authentication class implementation.
#         """
#         return self.authentication_obj.authorize(**kwargs)
    
#     def register_routes(self):
#         """
#         Executes the register_routes method of the authentication class.

#         Returns:
#             Any: The result of the route registration process, depends on the authentication class implementation.
#         """
#         return self.authentication_obj.register_routes()
    
#     def login_required(self, f):
#         """
#         Decorator to enforce login requirement for accessing certain routes.

#         This decorator checks if the 'profile' key exists in the session.
#         If the 'profile' key exists, it allows access to the route by calling the original function.
#         If the 'profile' key does not exist, it redirects the user to the 'index' route.

#         Args:
#             f (function): The function to be decorated.

#         Returns:
#             function: The decorated function.
#         """
#         return self.authentication_obj.login_required(f)
    

 

