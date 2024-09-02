import importlib
import logging
logging.basicConfig(level=logging.INFO)


def data_loader_handler(config: dict, **kwargs) -> object:
    try:
        regulator_name = str(config["REGULATOR"]).capitalize() + "DataLoader"
        full_import_path = \
            f"backend.non_functional_block.data_pipeline.regulators.{config['REGULATOR'].lower()}.{config['REGULATOR'].lower()}_data_loader"
        generator_class = getattr\
            (importlib.import_module(full_import_path), regulator_name)
        return generator_class(**kwargs)
    except Exception as e:
        logging.exception("Exception in data_loader_handler")
        handle_gracefully(e)
        return False


def prompt_processor_handler(config, **kwargs):
    try:
        prompt_processor_name = str(config["REGULATOR"]).capitalize() + "PromptProcessor"
        full_import_path = \
            f"backend.non_functional_block.data_pipeline.regulators.{config['REGULATOR'].lower()}.{config['REGULATOR'].lower()}_prompt_processor"
        generator_class = getattr\
            (importlib.import_module(full_import_path), prompt_processor_name)
        return generator_class(**kwargs)
    except Exception as e:
        logging.exception("Exception in prompt_processor_handler")
        handle_gracefully(e)
        return False
     

def node_resolver_handler(config, **kwargs):
    try:
        node_resolver_name = str(config["REGULATOR"]).capitalize() + "NodeResolver"
        full_import_path = \
            f"backend.non_functional_block.data_pipeline.regulators.{config['REGULATOR'].lower()}.{config['REGULATOR'].lower()}_node_resolver"
        generator_class = getattr\
            (importlib.import_module(full_import_path), node_resolver_name)
        return generator_class(**kwargs)
    except Exception as e:
        logging.exception("Exception in node_resolver_handler")
        handle_gracefully(e)
        return False    

def prompt_factory_handler(config, **kwargs):
    try:
        prompt_factory_name = str(config["REGULATOR"]).capitalize() + "PromptFactory"
        full_import_path = \
            f"backend.non_functional_block.data_pipeline.regulators.{config['REGULATOR'].lower()}.{config['REGULATOR'].lower()}_prompt_factory"
        prompt_factory_class = getattr\
            (importlib.import_module(full_import_path), prompt_factory_name)
        return prompt_factory_class(**kwargs)
    except Exception as e:
        logging.exception("Exception in node_resolver_handler")
        handle_gracefully(e)
        return False  
    
def get_connector_handler(config)->object:
        
        try:
            full_import_path = \
                f"backend.non_functional_block.data_pipeline.connector.{config['DESTINATION_TYPE'].lower()}_connector"
            
            connector_class_name = f"{config['DESTINATION_TYPE'].capitalize()}Connector"
            connector_class = getattr\
                (importlib.import_module(full_import_path), connector_class_name)
            return connector_class(config=config)
        except Exception as e:
            logging.exception("Exception in get_connector:")
            handle_gracefully(e)
            return False
    
# def relationaldb_handler(config, **kwargs) -> object:
#     """Initialize and return a relational database handler.

#     Args:
#     ----
#         text_database_name (str): The name of the database handler class.
#         rdbms_name (str): The RDBMS name (e.g., 'mysql', 'postgresql').
#         username (str): Username for connecting to the database.
#         password (str): Password for connecting to the database.
#         host (str): Hostname or IP address of the database server.
#         port (int): Port number of the database server.
#         database_name (str): Name of the database.

#     Returns:
#     -------
#         obj: An instance of the relational database handler class.

#     Raises:
#     ------
#         Exception: If an error occurs during initialization.

#     """
#     try:
#         text_database_link  = (
#                                 f"{config['RDBMS']['TEXTDB']['RDBMS_NAME']}://"
#                                 f"{config['RDBMS']['TEXTDB']['USERNAME']}:"
#                                 f"{config['RDBMS']['TEXTDB']['PASSWORD']}@"
#                                 f"{config['RDBMS']['TEXTDB']['HOST']}:"
#                                 f"{config['RDBMS']['TEXTDB']['PORT']}/"
#                                 f"{config['RDBMS']['TEXTDB']['DATABASE_NAME']}"
#                             )
#         text_database_name = 'CompliDataBase'
#         full_import_path = "backend.core.database"
#         textdb_class = \
#             getattr(importlib.import_module(full_import_path), text_database_name)
#         return textdb_class(database_link=text_database_link)
#     except Exception as e:
#         logging.exception("Exception in relationaldb_handler")
#         handle_gracefully(e)
#         return False
    
def handle_gracefully(e: Exception) -> None:
    """Handle exceptions gracefully by logging them."""
    logging.exception("Exception in rbmbs_validator:%s",e)