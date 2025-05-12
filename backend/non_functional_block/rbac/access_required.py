from backend.non_functional_block.rbac.rbac_handler import RBACManager
import functools
from flask import session, jsonify, request
from dynaconf import Dynaconf
import re
from backend.core.handler import (
    userdb_handler,
    relationaldb_handler
)

# Load configuration files
config_file = "/home/azureuser/new/ellm/config/azure_config.toml"

secret_config_file = "/home/azureuser/new/ellm/config/.secrets.toml"
secret_config_file = re.sub(r'[^a-zA-Z0-9\-_.\/]', '', secret_config_file)

cfg = Dynaconf(settings_files=[config_file, secret_config_file])
user_db = userdb_handler(config=cfg)
text_db = relationaldb_handler(config=cfg)

rbac_manager = RBACManager(session=session, user_db=user_db,cfg=cfg, text_db=text_db)

def access_required():
    """Decorator to enforce access control."""
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            if hasattr(f, '__qualname__'):
                command = f.__qualname__.split('.')[0].lower()
            else:
                command = f.__name__.lower()
            print(f"Function being checked: {command}", flush=True)
            print("In decorator...", flush=True)
            session["command"] = command

            access_result = rbac_manager.check_access(command)

            if isinstance(access_result, dict) and "error" in access_result:
                print(f"Access check failed: {access_result['error']}", flush=True)
                return jsonify({"error": "Internal server error", "status": 500}), 500
            elif not access_result:
                print("Access denied", flush=True)
                return jsonify({"error": "Access denied", "status": 403}), 403

            return f(*args, **kwargs)
        return decorated_function
    return decorator

def api_access_required():
    """Decorator to enforce access control for API endpoints."""
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            command = request.endpoint if request and request.endpoint else f.__name__.lower()
            print(f"Command (API endpoint): {command}", flush=True)
            print("In decorator...", flush=True)

            access_result = rbac_manager.check_access(command)

            if isinstance(access_result, dict) and "error" in access_result:
                print(f"Access check failed: {access_result['error']}", flush=True)
                return jsonify({"error": "Internal server error", "status": 500}), 500
            elif not access_result:
                print("Access denied", flush=True)
                return jsonify({"error": "Access denied", "status": 403}), 403

            return f(*args, **kwargs)
        return decorated_function
    return decorator
