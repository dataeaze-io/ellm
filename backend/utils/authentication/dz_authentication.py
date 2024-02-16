import importlib
from utils.authentication.google_auth import DZGoogleAuth

class DZAuthentication:
    def __init__(self,cfg, app):
        self.authentication_type = str(cfg.AUTHENTICATION)
        self.authentication = getattr(importlib.import_module(__name__), self.authentication_type)
        self._authentication_obj = self.authentication(cfg, app)

    def login(self, **kwargs):
        return self._authentication_obj.login(**kwargs)

    def logout(self, **kwargs):
        return self._authentication_obj.logout(**kwargs)

    def authorize(self, **kwargs):
        return self._authentication_obj.authorize(**kwargs)

 

