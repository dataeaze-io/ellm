
# common.py
def get_current_user():
    from flask import session
    print("---------------I'm in get_current_user function---------------",flush=True)
    username = session.get("email", None)
    print("#############################", username, flush=True)
    return username
