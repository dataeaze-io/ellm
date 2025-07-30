from src.backend.non_functional_block.rbac.rbac_handler import RBACManager
import functools
from flask import session, jsonify, request
from dynaconf import Dynaconf
import re
from src.backend.core.handler import (
    userdb_handler,
    relationaldb_handler
)

# Load configuration files
config_file = "/home/azureuser/config/on_premise_config.toml"

secret_config_file = "/home/azureuser/config/.secrets.toml"
secret_config_file = re.sub(r'[^a-zA-Z0-9\-_.\/]', '', secret_config_file)

cfg = Dynaconf(settings_files=[config_file, secret_config_file])
user_db = userdb_handler(config=cfg)
text_db = relationaldb_handler(config=cfg)

rbac_manager = RBACManager(session=session, user_db=user_db,cfg=cfg,text_db=text_db)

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

            # Step 2: Check token limit after RBAC check
            if cfg["DEPLOYMENT"] == "MARKETPLACE":
                token_check_result = token_limit_checker()
                print("Token check result:", token_check_result, flush=True)
                if token_check_result:
                    # If token limit check fails, return the error response
                    return token_check_result
            print("Access granted", access_result,flush=True)  # Return error if token limit exceeded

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

            if cfg["DEPLOYMENT"] == "MARKETPLACE":
                token_check_result = token_limit_checker()
                print("Token check result:", token_check_result, flush=True)
                if token_check_result:
                    # If token limit check fails, return the error response
                    return token_check_result
            print("Access granted", access_result,flush=True)
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def check_global_limit():
    try:
        # Get global limit
        global_limit = rbac_manager.get_global_token_limit()
        print(f"Global token limit: {global_limit}", flush=True)
        if global_limit is None:
            return jsonify({
                "error": "System configuration error: global token limit is not set. Please report this issue to the system administrator."
            }), 500
        
        
        global_usage = rbac_manager.get_global_token_usage()
        print(f"Global token usage: {global_usage}", flush=True)
        print(f"Global token limit: {global_limit}", flush=True)
        
        # Handle case where global_usage might be a dict (same as tokens_used)
        if isinstance(global_usage, dict):
            # Default to 'total' tokens if no specific metric is configured
            actual_global_usage = global_usage.get('total', 0)
        else:
            actual_global_usage = global_usage
        
        print(f"Actual global usage: {actual_global_usage}", flush=True)
        
        if actual_global_usage >= global_limit:
            return jsonify({
                "content": {
                    "asstresponse": "The organization-wise token quota has been reached. Please contact your administrator to increase the limit or wait until the quota resets."
                },
                "content_type": "DzTextUiComponent"
            })
        return None
    except Exception as e:
        print(f"Error in check_global_limit: {str(e)}", flush=True)
        return jsonify({
            "error": "Error checking global token limit",
            "status": 500
        }), 500
    
def token_limit_checker():
    try:
        # Check if the function is a method of a class
        # Get user usage, limit and state
        is_super_admin = rbac_manager.check_super_admin()
        print(f"Is super admin: {is_super_admin}", flush=True)
        
        if is_super_admin:
            return check_global_limit()
        
        tokens_used = rbac_manager.get_user_token_usage()
        print(f"User Tokens used: {tokens_used}", flush=True)
        token_limit, state = rbac_manager.get_user_token_limit_and_state()
        print(f"Token limit: {token_limit}, State: {state}", flush=True)
        
        if token_limit is None:
            return jsonify({
                "content": {
                    "asstresponse": "Please contact your administrator to set your token usage quota."
                },
                "content_type": "DzTextUiComponent"
            })
        
        if state != 'resume':
            return jsonify({
                "content": {
                    "asstresponse": "Your account is currently paused. Please contact support or your administrator to resume access."
                },
                "content_type": "DzTextUiComponent"
            })
        
        # Handle case where tokens_used might be a dict
        if isinstance(tokens_used, dict):
            # Default to 'total' tokens if no specific metric is configured
            actual_tokens_used = tokens_used.get('total', 0)
        else:
            actual_tokens_used = tokens_used
        
        print(f"Actual tokens used: {actual_tokens_used}", flush=True)
        print(f"Token limit: {token_limit}", flush=True)
        # Check user token limit exceeded
        if actual_tokens_used >= token_limit:
            return jsonify({
                "content": {
                    "asstresponse": "You have reached your token quota. Please wait until your quota resets or contact your administrator for an increase."
                },
                "content_type": "DzTextUiComponent"
            })
        
        return check_global_limit()
    except Exception as e:
        print(f"Error in token_limit_checker: {str(e)}", flush=True)
        return jsonify({
            "content": {
                "asstresponse": "Error checking token limits"
            },
            "content_type": "DzTextUiComponent"
        }), 500