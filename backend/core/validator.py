from backend.core.handler import generator_handler,embedding_handler,\
                                              vectordb_handler,graphdb_handler, relationaldb_handler
                                              
import os 
                                        
def validation(config):  
    """
    Validate the configuration parameters and test connections to various services.

    Args:
        config (dict): Configuration parameters.

    Returns:
        bool: True if all validations pass and connections are successful, False otherwise.
    """
    print('Checking validation... wait for few seconds...')
    
    data_path = validate_data_paths(config)                                  
    # rdbms = relationaldb_handler(config=config).test_connection()
    generator = generator_handler(config=config).test_connection()
    embedder = embedding_handler(config=config).test_connection()
    vector = vectordb_handler(config=config,embedding=embedding_handler(config=config)).test_connection()
    graph = graphdb_handler(config=config).test_connection() 
    
        # Check if any connection test failed
    if not all([data_path,generator, embedder, vector, graph]):
        print("Connection test failed. Exiting...")
        return False
    else:
        # All connection tests passed, proceed with processing
        print("All connections successful. Proceeding with processing...")
        # Your processing code here
        return True
    
def validate_data_paths(config):
    """
    Validate the data paths specified in the configuration.

    Args:
        config (dict): Configuration parameters.

    Returns:
        bool: True if all data paths are valid, False otherwise.
    """
    
    def is_valid_path(path):
        # Check if the path exists
        return os.path.exists(path)

    # Track if any validation fails
    validation_failed = False
    
    if config['PLATFORM'] == 'ON_PREMISE':
        index_path = config['VECTOR']['INDEX_PATH'] + '/index.faiss'
        pkl_path = config['VECTOR']['INDEX_PATH'] + '/index.faiss'
        path_to_check = {'vector_index_path': index_path,'vector_pickle_path': pkl_path}
        for key, value in path_to_check.items():
            if isinstance(value, str) and is_valid_path(value):
                pass
                    # print(f"Path '{value}' in config section is valid.")
            else:
                print(f"Error in config section: '{value}' is not a valid path.")
                validation_failed = True 
                
    # Check paths in config section
    if 'DATA' in config:
        config_section = config['DATA']
        for key, value in config_section.items():
            if isinstance(value, str) and is_valid_path(value):
                pass
#                 print(f"Path '{value}' in config section is valid.")

            else:
                print(f"Error in config section: '{value}' is not a valid path.")
                validation_failed = True

    # If any validation failed, return False
    if validation_failed:
        return False
    
    # Validation passed for all paths
    print("All paths validation successful.")
    return True


    
                                 
                                        
