import sys
import os
sys.path.append(os.path.abspath(os.path.dirname(__file__) + "/../.."))
print(os.path.abspath(os.path.dirname(__file__)), flush=True)

from temporalio import activity
from non_functional_block.user_management.user_management_handler import DZUserManagementHandler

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
        DZUserManagementHandler().invite_user(invitee_email= email_id,firstname="-",lastname="-",invitation_status="Pending",lob="")
        activity.logger.info(f"Invitation email sent to {email_id}")
        return True
    except Exception as e:
        activity.logger.error(f"Error sending invitation email: {e}")
        return False

#for example usage
if __name__ == "__main__":
    #print code path in directory
    send_invitation_email(email_id="<>")
