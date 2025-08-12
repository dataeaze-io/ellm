
from temporalio import activity
from src.backend.non_functional_block.user_management.user_management_handler import DZUserManagementHandler

class UserActivities:
    """User Activities class to handle user-related operations"""
    
    def __init__(self, cfg, session, user_db, text_db):
        """
        Initialize User Activities with dependencies
        
        Args:
            cfg: Configuration object
            session: Flask session object
            user_db: Database handler object
        """
        self.cfg = cfg
        self.session = session
        self.user_db = user_db
        self.text_db = text_db

    @activity.defn
    async def send_invitation_email(self, email_id):
        """
        Send invitation email to user.
        
        Args:
            email_id: User's email address
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            # Initialize user management handler with dependencies
            user_mgmt_handler = DZUserManagementHandler(
                session=self.session,
                cfg=self.cfg,
                user_db=self.user_db,
                text_db = self.text_db
            )
            
            # Send invitation email
            user_mgmt_handler.invite_user(
                invitee_email=email_id,
                firstname="-",
                lastname="-",
                invitation_status="Pending",
                lob=""
            )
            
            activity.logger.info("Invitation email sent")
            return True
        except Exception as e:
            activity.logger.error("Error sending invitation email:")
            return False

