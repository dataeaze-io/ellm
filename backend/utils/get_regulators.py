import logging

def get_regulators(session):
    """
    Extract regulator information from the session object.
    If no regulators are specified, defaults to 'rbi'.
    
    Args:
        session: The session object containing topic information
        
    Returns:
        str: A comma-separated string of regulators
    """
    try:
        # Default regulator if none specified
        default_regulator_list = ["rbi"]
        
        if session is None:
            # Case 1: No session provided
            regulator_list = default_regulator_list
        else:
            # Case 2: Session exists but might not have topics
            if "topics" not in session:
                session["topics"] = None
                regulator_list = default_regulator_list
            else:
                # Case 3: Session has topics but might be empty
                regulator_list = session["topics"]
                if regulator_list is None or len(regulator_list) == 0:
                    regulator_list = default_regulator_list
                else:
                    # Case 4: Valid topics exist
                    # Sort the list if it has multiple items
                    if len(regulator_list) > 1:
                        regulator_list.sort()
                    
                    # Format all items: replace spaces with underscores and convert to lowercase
                    regulator_list = [i.replace(" ", "_").lower() for i in regulator_list]
        
        # Create comma-separated string surrounded by single quotes
        regulators = "', '".join(regulator_list)
        
        return regulators
    except Exception as e:
        logging.error(f"Error in get_regulators: {e}")
   