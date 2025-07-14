import logging

def get_regulators(session, cfg=None):
    """
    Extract regulator information from the session object.
    If no regulators are specified, defaults to 'rbi'.
    
    Args:
        session: The session object containing topic information
        
    Returns:
        str: A comma-separated string of regulators, each surrounded by single quotes
    """
    try:
        # Default regulator if none specified
        default_regulator = ["rbi"]
        
        # Get regulator list from session, or use default
        regulator_list = None
        if session is not None and "topics" in session:
            regulator_list = session["topics"]
            
        # Use default if regulator_list is None or empty
        if regulator_list is None or len(regulator_list) == 0:
            regulator_list = default_regulator
        else:
            # Sort the list if it has multiple items
            if len(regulator_list) > 1:
                regulator_list.sort()
                
            # Format all items: replace spaces with underscores and convert to lowercase
            regulator_list = [item.replace(" ", "_").lower() for item in regulator_list]
        
        # Create comma-separated string surrounded by single quotes
        if cfg and cfg['DEPLOYMENT'] == 'SAAS':
            print("SAAS deployment  in get regulators---------", flush=True)
            username = session.get("email")
            saas_workspace = f'{username.lower()}_workspace'
            regulator_list = [saas_workspace]
        regulators = "', '".join(regulator_list)
        
        return regulators
    except Exception as e:
        logging.error(f"Error in get_regulators: {e}")
        return "', '".join(default_regulator)  # Return default in case of error