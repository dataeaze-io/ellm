import logging
    
def get_user_lob_info(session, rbac_handler, user_management_handler):
    """
    Helper function to get user LOB info and superadmin status.
    """
    email = session.get("email")
    is_super_admin = rbac_handler.check_super_admin()
    lob_list = []

    if not is_super_admin:
        lob_str = user_management_handler.get_user_lob(email)
        logging.info(f"LOB: {lob_str}")
        lob_list = [lob.strip() for lob in lob_str.split(",")] if lob_str else []

    return is_super_admin, lob_list