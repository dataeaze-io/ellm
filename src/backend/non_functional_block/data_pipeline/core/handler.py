import importlib
import logging
import traceback
logging.basicConfig(level=logging.INFO)


def data_loader_handler(config: dict, **kwargs) -> object:
    try:
        regulator_name = str(config["REGULATOR"]).capitalize() + "DataLoader"
        full_import_path = \
            f"src.backend.non_functional_block.data_pipeline.regulators.{config['REGULATOR'].lower()}.{config['REGULATOR'].lower()}_data_loader"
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
            f"src.backend.non_functional_block.data_pipeline.regulators.{config['REGULATOR'].lower()}.{config['REGULATOR'].lower()}_prompt_processor"
        prompt_processor_class = getattr\
            (importlib.import_module(full_import_path), prompt_processor_name)
        print("Using prompt processor", prompt_processor_class, flush=True)
        return prompt_processor_class(config,**kwargs)
    except Exception as e:
        logging.exception("Exception in prompt_processor_handler")
        handle_gracefully(e)
        return False
     

def node_resolver_handler(config, **kwargs):
    try:
        node_resolver_name = str(config["REGULATOR"]).capitalize() + "NodeResolver"
        full_import_path = \
            f"src.backend.non_functional_block.data_pipeline.regulators.{config['REGULATOR'].lower()}.{config['REGULATOR'].lower()}_node_resolver"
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
            f"src.backend.non_functional_block.data_pipeline.regulators.{config['REGULATOR'].lower()}.{config['REGULATOR'].lower()}_prompt_factory"
        prompt_factory_class = getattr\
            (importlib.import_module(full_import_path), prompt_factory_name)
        return prompt_factory_class(**kwargs)
    except Exception as e:
        logging.exception("Exception in node_resolver_handler")
        handle_gracefully(e)
        return False  
    
def get_connector_handler(config, subscription_handler=None,**kwargs)->object: 
        try:
            full_import_path = \
                f"src.backend.non_functional_block.data_pipeline.connector.{config['DESTINATION_TYPE'].lower()}_connector"
            
            connector_class_name = f"{config['DESTINATION_TYPE'].capitalize()}Connector"
            connector_class = getattr\
                (importlib.import_module(full_import_path), connector_class_name)
            return connector_class(config=config,subscription_handler=subscription_handler, **kwargs)
        except Exception as e:
            print(f"Exception in get_connector_handler: {str(e)}", flush=True)
            # traceback.print_exc()
            logging.exception("Exception in get_connector:",e)
            handle_gracefully(e)

def get_section_extractor_handler(**kwargs)->object: 
        try:
            config = kwargs['config']
            extractor_name = config["SECTION_EXTRACTOR"]["SECTION_EXTRACTOR_NAME"]
            full_import_path = \
                f"src.backend.non_functional_block.data_pipeline.section_extractor.{extractor_name}_sectionextractor"
            sectionextractor_class_name = f"{extractor_name.capitalize()}Sectionextractor"
            sectionextractor_class = getattr\
                (importlib.import_module(full_import_path), sectionextractor_class_name)
            return sectionextractor_class(**kwargs)
        except Exception as e:
            logging.exception("Exception in get_section_extractor_handler:")
            handle_gracefully(e)
            return False
        
def get_data_processor_handler(config, **kwargs)->object:  
        try:
            full_import_path = \
                f"src.backend.non_functional_block.data_pipeline.regulators.{config['REGULATOR'].lower()}.{config['REGULATOR'].lower()}_data_processor"
            
            data_processor_class_name = f"{config['REGULATOR'].capitalize()}DataProcessor"
            data_processor_class = getattr\
                (importlib.import_module(full_import_path), data_processor_class_name)
            return data_processor_class(**kwargs)
        except Exception as e:
            logging.exception("Exception in get_connector:")
            handle_gracefully(e)
            return False
    
# def get_section_extractor_handler(**kwargs)->object: 
#         try:
#             # config = kwargs['config']
#             # full_import_path = \
#             #     "src.backend.non_functional_block.data_pipeline.section_extractor.docling_sectionextractor"
#             full_import_path = \
#                 "src.backend.non_functional_block.data_pipeline.section_extractor.ppstruct_sectionextractor"
#             # sectionextractor_class_name = "DoclingSectionextractor"
#             sectionextractor_class_name = "PpstructSectionextractor"
#             sectionextractor_class = getattr\
#                 (importlib.import_module(full_import_path), sectionextractor_class_name)
#             return sectionextractor_class(**kwargs)
#         except Exception as e:
#             logging.exception("Exception in get_section_extractor_handler:")
#             handle_gracefully(e)
#             return False

def get_file_processor_handler(file_type, **kwargs)->object:  
        try:
            full_import_path = \
                f"src.backend.non_functional_block.data_pipeline.file_processor.{file_type.lower()}_processor"
            
            file_processor_class_name = f"{file_type.capitalize()}Processor"
            file_processor_class = getattr\
                (importlib.import_module(full_import_path), file_processor_class_name)
            return file_processor_class(**kwargs)
        except Exception as e:
            logging.exception("Exception in get_connector:")
            handle_gracefully(e)
            return False
         
def handle_gracefully(e: Exception) -> None:
    """Handle exceptions gracefully by logging them."""
    logging.exception("Exception in rbmbs_validator:%s",e)