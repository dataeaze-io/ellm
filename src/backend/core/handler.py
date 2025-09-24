"""Various handler methods for code support."""
from __future__ import annotations

import importlib
import logging
import traceback
import pandas as pd
import urllib.parse
from src.backend.license_manager.billing_spike_guard import saas_billing_spike_guard, marketplace_billing_spike_guard
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.core.subscription_handler import SubscriptionHandler
from typing import Optional
from pydantic import ValidationError

logger = logger.bind(phase="application")

def generator_handler(
    config: dict, 
    subscription_handler: Optional[SubscriptionHandler] = None
) -> object:
    """Initialize and return a generator.

    Args:
    ----
        config (dict): Configuration parameters for initializing the generator.
        subscription_handler: Optional subscription handler for token logging

    Returns:
    -------
        obj: An instance of the generator class.
    """
    try:
        billing_guard = get_billing_decorator(config)
        if "GENERATOR" in config:
            generator_config = dict(config["GENERATOR"])    
        else:
            generator_config = dict(config["QUESTION_ANSWERING"])


        generator_name = "Dz" + str(generator_config["MODEL_API"])
        full_import_path = \
            f"src.backend.app_platform.{config['PLATFORM'].lower()}.generator"
        
        logger.info(f"Loading generator: {generator_name} from {full_import_path}")
        
        generator_class = getattr(
            importlib.import_module(full_import_path), 
            generator_name
        )
      
        generator_instance = generator_class(config, subscription_handler)
    
        # Apply billing decorator using setattr to bypass Pydantic validation
        original_method = generator_instance.generate_response
        guarded_method = billing_guard(original_method)
        
        # Use object.__setattr__ to bypass Pydantic's validation
        object.__setattr__(generator_instance, 'generate_response', guarded_method)
        
        return generator_instance
        
        # Simply pass the subscription handler to the generator
        # return generator_class(class_config, subscription_handler)
            
    except Exception as e:
        logging.exception("Exception in generator_handler")
        handle_gracefully(e)
        import traceback
        traceback.print_exc()  # logger the full traceback to stderr
        raise   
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

def vectordb_handler(config: dict, embedding: object,regulator_list:list=[]) -> object:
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
        if not regulator_list:
            regulator_list = [config["PUBLIC_REGULATORS"][0].lower()]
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


    except Exception:
        logging.exception("Exception in vectordb_handler:")
        # logger the entire call stack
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
    
    
def get_billing_decorator(config):
    """
    Returns the appropriate billing decorator based on deployment configuration.
    
    Args:
        config (dict): Configuration dictionary containing deployment information
        
    Returns:
        function: The appropriate billing decorator (saas_billing_spike_guard or marketplace_billing_spike_guard)
        
    Usage:
        # Case 1: Direct decoration (applied at class definition time)
        class MyService:
            @get_billing_decorator(config)
            def upload_docs(self):
                pass
                
            @billing_guard 
            def process_data(self):
                pass
    """
    
    def _get_deployment_type():
        """Extract deployment type from configuration."""
        try:
            # Check various possible config paths
            if "DEPLOYMENT" in config:
                return config["DEPLOYMENT"].lower()
            elif "SAAS_DEPLOYMENT" in config:
                return "saas"
            elif "MARKETPLACE_DEPLOYMENT" in config:
                return "marketplace"
            else:
                # Check nested deployment config
                deployment_type = config.get("deployment", {}).get("type", "saas").lower()
                return deployment_type
        except (KeyError, AttributeError, TypeError) as e:
            logger.bind(phase="billing_handler").warning(
                f"Could not determine deployment type: {e}. Defaulting to 'saas'"
            )
            return "saas"
    
    deployment_type = _get_deployment_type()
    
    if deployment_type == "marketplace":
        logger.bind(phase="billing_handler").info("Returning marketplace billing decorator")
        return marketplace_billing_spike_guard
    else:  # Default to saas
        logger.bind(phase="billing_handler").info("Returning SaaS billing decorator") 
        return saas_billing_spike_guard


def ui_component_handler(component):
    """Initialize and validate a UI component dynamically.

    Args:
    ----
        component (Dict[str, Any]): The component data containing content_type and other fields.

    Returns:
    -------
        Tuple[bool, Union[Dict[str, Any], str]]: A tuple containing:
            - bool: True if validation successful, False otherwise
            - Union[Dict[str, Any], str]: Validated component dict or error message

    """
    content_type = component.get('content_type')
    
    if not content_type:
        return False, "Missing content_type in component"
    
    try:
        # FIXED: Import from the correct module where UI components are defined
        full_import_path = "src.backend.non_functional_block.chat_history.chat_history_schema"          
        # Import the module and get the component class
        ui_module = importlib.import_module(full_import_path)
        component_class = getattr(ui_module, content_type)
        
        # Validate by instantiating the component
        validated = component_class(**component)
        
        # Handle both Pydantic v1 and v2
        if hasattr(validated, 'model_dump'):
            return True, validated.model_dump()
        else:
            return True, validated.dict()
        
    except AttributeError:
        return False, f"Unknown content_type: {content_type}"
    except ModuleNotFoundError:
        return False, "Could not import UI components module"
    except ValidationError as e:
        return False, str(e)
    except Exception as e:
        return False, f"Unexpected error validating component: {str(e)}"

