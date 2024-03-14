from functools import partial


class ExposeAPIMixin:

    def add_endpoint(self, rule, methods=['GET', 'POST'], endpoint=None, view_func=None, provide_automatic_options=None, **kwargs):
        print("In add_endpoint")
        print(view_func)
        print("In mixin ", kwargs, flush=True)
        app = kwargs['app']
        _partial_view_func = partial(view_func, **kwargs)
        _partial_view_func.__name__ = f"{rule}_{view_func.__name__}"
        app.route(rule, methods=methods)(_partial_view_func)
        print("Done")
