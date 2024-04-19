from flask import session
from functools import wraps
from flask import redirect, url_for


def login_required(f):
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
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'profile' in session.keys():
            user = session['profile']
            print(user)
            return f(*args, **kwargs)
        else:
            return redirect(url_for('index'))
    return decorated_function