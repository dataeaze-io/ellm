from functools import partial


class ExposeAPIMixin:

    def add_endpoint(self, rule, methods=None, endpoint=None, view_func=None, provide_automatic_options=None, **kwargs) -> None:
        if methods is None:
            methods = ["GET", "POST"]
        app = kwargs["app"]
        auth_handler = kwargs["auth_handler"]
        # cfg = kwargs["cfg"]
        _partial_view_func = partial(view_func, **kwargs)
        _partial_view_func.__name__ = f"{rule}_{view_func.__name__}"
        # if cfg["TOKEN"].lower() == "microsoft":
        #     license_manage = kwargs["license_manage"]
        #     app.route(rule, methods=methods)(license_manage.license_validator(auth_handler.login_or_token_required(_partial_view_func)))
        # else:
        #     app.route(rule, methods=methods)(auth_handler.login_or_token_required(_partial_view_func))
        # app.route(rule, methods=methods)(_partial_view_func)
        app.route(rule, methods=methods)(auth_handler.login_or_token_required(_partial_view_func))



