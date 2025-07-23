"""Various handler methods for code support."""
from __future__ import annotations

import importlib
import logging
import traceback
import pandas as pd
import urllib.parse
logging.basicConfig(level=logging.INFO)


def generator_handler(
    config: dict, 
    text_db=None, 
    subscription_id=None, 
    subscription_plan_id=None,
    application_type=None,
    **subscription_kwargs
) -> object:
    """Initialize and return a generator.

    Args:
    ----
        config (dict): Configuration parameters for initializing the generator.
        text_db: Database connection for token logging
        subscription_id: Subscription ID (for backward compatibility)
        subscription_plan_id: Subscription plan ID (for backward compatibility)
        application_type: ApplicationType enum for subscription handling
        **subscription_kwargs: Additional subscription parameters for specific application types

    Returns:
    -------
        obj: An instance of the generator class.
    """
    try:
        generator_name = "Dz" + str(config["GENERATOR"]["MODEL_API"])
        full_import_path = \
            f"src.backend.app_platform.{config['PLATFORM'].lower()}.generator"
        generator_class = getattr\
            (importlib.import_module(full_import_path), generator_name)
        
        # Create subscription handler if required parameters are provided
        subscription_handler = None
        if config['WORKSPACE']:
            print("Using workspace for generator", flush=True)
            
            # Check if we have application_type for new system
            if application_type is not None:
                from src.backend.core.subscription_handler import SubscriptionHandlerFactory
                
                # Merge all subscription parameters
                all_subscription_params = subscription_kwargs.copy()
                if subscription_id:
                    all_subscription_params['subscription_id'] = subscription_id
                if subscription_plan_id:
                    all_subscription_params['subscription_plan_id'] = subscription_plan_id
                
                subscription_handler = SubscriptionHandlerFactory.create_handler(
                    application_type=application_type,
                    text_db=text_db,  # Pass text_db to subscription handler
                    **all_subscription_params
                )
            
            # Use new constructor without text_db (only config and subscription_handler)
            return generator_class(config, subscription_handler)
        else:
            # Use new constructor without text_db (only config)
            return generator_class(config)
            
    except Exception as e:
        logging.exception("Exception in generator_handler")
        handle_gracefully(e)
        return False

def embedding_handler(config: dict) -> object:
    """Initialize and return an embedding model.

    Args:
    ----
        config (dict): Configuration parameters for initializing the embedding model.

    Returns:
    -------
        obj: An instance of the embedding model class.

    """
    try:
        embedding_model_name = "Dz" + str(config["EMBEDDING"]["MODEL_API"])
        full_import_path = \
            f"src.backend.app_platform.{config['PLATFORM'].lower()}.embedding"
        embedding_class = getattr\
            (importlib.import_module(full_import_path), embedding_model_name)
        return embedding_class(config)
    except Exception as e:
        logging.exception("Exception in embedding_handler")
        handle_gracefully(e)

        return False

def vectordb_handler(config: dict, embedding: object,regulator_list:list=["rbi"]) -> object:
    """Initialize and return a vector database handler.

    Args:
    ----
        config (dict): \
            Configuration parameters for initializing the vector database handler.
        embedding (obj): An instance of the embedding model class.
        regulator (str): Name of regulator selected through session.

    Returns:
    -------
        obj: An instance of the vector database handler class.

    """
    try:
        vectordb_model_name = "Dz" + str(config["VECTOR"]["VECTOR_STORE_API"])
        full_import_path = \
            f"src.backend.app_platform.{config['PLATFORM'].lower()}.vectordb"

        vectordb_class = getattr\
            (importlib.import_module(full_import_path), vectordb_model_name)

        # if config["VECTOR"]["LOCALHOST"] == "True":
        #     # index_name = regulator.lower() + "_index"
        #     index_name = [f"{i.lower()}_index" for i in regulator]

        #     return vectordb_class(config, embedding,index_name)
        
        index_list = [f"{i.lower()}_index" for i in regulator_list]
        return vectordb_class(config, embedding,index_list)


    except Exception as e:
        logging.exception("Exception in vectordb_handler:")
        # Print the entire call stack
        for line in traceback.format_stack():
            logging.error("Stack: %s", line.strip())
        # handle_gracefully(e)
        return False

def graphdb_handler(config: dict) -> object:
    """Initialize and return a graph database handler.

    Args:
    ----
        config (dict): \
            Configuration parameters for initializing the graph database handler.

    Returns:
    -------
        obj: An instance of the graph database handler class.

    """
    try:
        graphdb=config['GRAPH_DB'].upper() + "_GRAPH"
        graphdb_model_name = \
            "Dz" + str(config[graphdb]["GRAPH_DATABASE_API"])
        full_import_path = \
            f"src.backend.app_platform.{config['PLATFORM'].lower()}.graphdb"

        graphdb_class = getattr\
            (importlib.import_module(full_import_path), graphdb_model_name)
        return graphdb_class(config=config)
    except Exception as e:
        logging.exception("Exception in graphdb_handler:")
        handle_gracefully(e)
        return False

def relationaldb_handler(config:dict) -> object:
    """Initialize and return a relational database handler.

    Args:
    ----
        config (dict): Config file for inputs.

    Returns:
    -------
        obj: An instance of the relational database handler class.

    Raises:
    ------
        Exception: If an error occurs during initialization.

    """
    try:
        text_database_name=str(config["RDBMS"]["TEXTDB"]["CLASS_NAME"])
        full_import_path = "src.backend.core.database"
        textdb_class = \
            getattr(importlib.import_module(full_import_path), text_database_name)
        return textdb_class(config)
    except Exception as e:
        logging.exception("Exception in relationaldb_handler")
        handle_gracefully(e)
        return False
    
    
def userdb_handler(config: dict) -> object:
    """Initialize and return a relational database handler.

    Args:
    ----
        config (dict): Config file for inputs.

    Returns:
    -------
        obj: An instance of the relational database handler class.

    Raises:
    ------
        Exception: If an error occurs during initialization.
    """
    try:
        # Extract database connection parameters from the config
        user_database_name = str(config["RDBMS"]["USER"]["CLASS_NAME"])
        rdbms_name = str(config["RDBMS"]["USER"]["RDBMS_NAME"])
        username = str(config["RDBMS"]["USER"]["USERNAME"])
        password = str(config["RDBMS_PASSWORD"]["USER_PASSWORD"])
        host = str(config["RDBMS"]["USER"]["HOST"])
        port = int(config["RDBMS"]["USER"]["PORT"])
        database_name = str(config["RDBMS"]["USER"]["DATABASE_NAME"])

        # Encode the password for use in the connection string
        encoded_password = urllib.parse.quote_plus(password)

        # Construct the database connection URL
        user_database_link = f"{rdbms_name}://{username}:{encoded_password}@{host}:{port}/{database_name}"

        # Define the full import path to the module containing the database handler class
        full_import_path = "src.backend.functional_blocks.state_db_manager"

        # Dynamically import the class specified by user_database_name
        userdb_class = getattr(importlib.import_module(full_import_path), user_database_name)

        # Return an instance of the class with the constructed connection URL
        return userdb_class(user_database_link)

    except KeyError as e:
        # Handle missing keys in the config
        logging.exception(f"Missing key in configuration: {e}")
        handle_gracefully(e)
        return False
    except AttributeError as e:
        # Handle the case when the class cannot be found in the module
        logging.exception(f"Class not found in module: {e}")
        handle_gracefully(e)
        return False
    except Exception as e:
        # Log and handle any other exceptions that occur
        logging.exception("Exception in relationaldb_handler")
        handle_gracefully(e)
        return False

def command_handler(mode: str, **kwargs: dict) -> object:
    """Initialize and return a command handler.

    Args:
    ----
        mode (str): The mode of the command.
        **kwargs: Additional keyword arguments for initializing the command.

    Returns:
    -------
        obj: An instance of the command handler class.

    """
    mode = str(mode)
    full_import_path = f"src.backend.command.{mode.lower()}"
    command_class = getattr\
        (importlib.import_module(full_import_path),mode.capitalize())
    kwargs.get("generator")
    return command_class(**kwargs)

def metadata_handler(config: dict) -> pd.DataFrame:
    """Read metadata from a CSV file based on the provided configuration.

    Args:
    ----
        config (dict): Configuration parameters for reading metadata.

    Returns:
    -------
        pandas.DataFrame: A DataFrame containing the metadata.

    """
    try:
        regulator = config["REGULATOR"]
        file_name = regulator + "_GRAPH_METADATA_CSV_PATH"
        return pd.read_csv(config["DATA"][file_name])
    except Exception as e:
        logging.exception("Exception in metadata_handler")
        handle_gracefully(e)
        return False

def handle_gracefully(e: Exception) -> None:
    """Handle exceptions gracefully by logging them."""
    logging.exception("Exception in: %s",e)


def workflow_handler(**kwargs):
    config = kwargs.get("config")
    workflow = config["AGENT"]["WORKFLOW"]
    workflow_implemetation = config["AGENT"]["WORKFLOW_IMPLEMENTATION"]
    full_import_path = f"src.backend.functional_blocks.workflows.{workflow}.{workflow_implemetation}.workflow"
    workflow_class_name = "Dz" + workflow_implemetation.capitalize()
    workflow_class =  getattr\
        (importlib.import_module(full_import_path),workflow_class_name)
    return workflow_class(**kwargs)

def clause_extractor_handler(file_path, generator, temp_image_dir, cfg):
    """
    Returns an instance of the appropriate ClauseExtractor subclass based on file type.
    """
    try:
        extractor_module = "src.backend.non_functional_block.doc_comparator.pdfclauseextractor"
        extractor_class_name = "PDFClauseExtractor"
        module = importlib.import_module(extractor_module)
        extractor_class = getattr(module, extractor_class_name)
        return extractor_class(generator, file_path, temp_image_dir, cfg)
    except Exception as e:
        logging.error(f"Error creating clause extractor: {str(e)}")
        raise