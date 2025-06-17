import sys
import os
sys.path.append(os.path.abspath(os.path.dirname(__file__) + "/../../.."))
print(os.path.abspath(os.path.dirname(__file__)), flush=True)

from flask import session, request, jsonify
import re
from dynaconf import Dynaconf
from temporalio import activity
from backend.non_functional_block.user_management.user_management_handler import DZUserManagementHandler
from backend.core.handler import userdb_handler

config_file = ""
secret_config_file = ""
secret_config_file = re.sub(r'[^a-zA-Z0-9\-_.\/]', '', secret_config_file)
cfg = Dynaconf(settings_files=[config_file,secret_config_file])
user_db = userdb_handler(config=cfg)

@activity.defn
async def send_invitation_email(email_id):
# def send_invitation_email(email_id: str) -> bool:
    """
    Send invitation email to user.
    
    Args:
        email_id: User's email address
        
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        # Using your existing user management handler
        DZUserManagementHandler(session=session,cfg=cfg,user_db=user_db).invite_user(invitee_email= email_id,firstname="-",lastname="-",invitation_status="Pending",lob="")
        activity.logger.info(f"Invitation email sent to {email_id}")
        return True
    except Exception as e:
        activity.logger.error(f"Error sending invitation email: {e}")
        return False

#for example usage
if __name__ == "__main__":
    #print code path in directory
    send_invitation_email(email_id="<>")
