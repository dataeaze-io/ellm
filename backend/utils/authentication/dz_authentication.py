import importlib
from utils.authentication.google_auth import DZGoogleAuth
from utils.authentication.auth_decorator import login_required


class DZAuthentication:
    def __init__(self,cfg, app, audit, user_management, session):
        self.authentication_type = str(cfg['AUTHENTICATION']['GOOGLE']['AUTHENTICATION_CLASS_NAME'])
        self.authentication = getattr(importlib.import_module(__name__), self.authentication_type)
        self.authentication_obj = self.authentication(cfg, app, audit, user_management, session)

    def login(self, **kwargs):
        return self.authentication_obj.login(**kwargs)

    def logout(self, **kwargs):
        return self.authentication_obj.logout(**kwargs)

    def authorize(self, **kwargs):
        return self.authentication_obj.authorize(**kwargs)
    
    def register_routes(self):
        return self.authentication_obj.register_routes()
    
    # @staticmethod
    def login_required(self,f):
        return self.authentication_obj.login_required(f)

 

