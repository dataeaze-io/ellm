from flask import session
from functools import wraps
from flask import redirect, url_for
from app.functional_blocks.conversation_handler import ConversationHandler

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # if 'profile' in ConversationHandler.session.keys():
        #     user = ConversationHandler.session['profile']
        #     return f(*args, **kwargs)
        if 'profile' in session.keys():
            user = session['profile']
            return f(*args, **kwargs)
        else:
            return redirect(url_for('index'))
    return decorated_function
