import importlib
import pandas as pd

def generator_handler(config):
    generator_name = "Dz" +  str(config['GENERATOR']['MODEL_API'])
    full_import_path = f"backend.app_platform.{config['PLATFORM'].lower()}.generator"
    generator_class = getattr(importlib.import_module(full_import_path), generator_name)
    generator = generator_class(config)
    return generator

def embedding_handler(config):
    embedding_model_name = "Dz" +  str(config['EMBEDDING']['MODEL_API'])
    full_import_path = f"backend.app_platform.{config['PLATFORM'].lower()}.embedding"
    embedding_class = getattr(importlib.import_module(full_import_path), embedding_model_name)
    embedding_model = embedding_class(config)
    return embedding_model 

def vectordb_handler(config,embedding):
    vectordb_model_name = "Dz" +  str(config['VECTOR']['VECTOR_STORE_API'])
    full_import_path = f"backend.app_platform.{config['PLATFORM'].lower()}.vectordb"
    vectordb_class = getattr(importlib.import_module(full_import_path), vectordb_model_name)
    vectordb =vectordb_class(config,embedding)
    return vectordb

def graphdb_handler(config):
    graphdb_model_name = "Dz" +  str(config['GRAPH']['GRAPH_DATABASE_API'])
    full_import_path = f"backend.app_platform.{config['PLATFORM'].lower()}.graphdb"
    graphdb_class = getattr(importlib.import_module(full_import_path), graphdb_model_name)
    graphdb =graphdb_class(config=config)
    return graphdb

def relationaldb_handler(config):
    text_database_name = str(config['RDBMS']["TEXT_DATABASE_NAME"])
    text_database_link = str(config['RDBMS']['TEXT_DATABASE_LINK'])
    full_import_path = "backend.core.database"
    textdb_class = getattr(importlib.import_module(full_import_path), text_database_name)
    textdb = textdb_class(text_database_link)
    return textdb 

def command_handler(mode, **kwargs):
    mode = str(mode)
    full_import_path = f"backend.command.{mode.lower()}"
    command_class = getattr(importlib.import_module(full_import_path),
                            mode.capitalize())
    generator = kwargs.get('generator')
    print(f"Type of generator inside command handler: {type(generator)}")
    command = command_class(**kwargs)
    return command

def metadata_handler(config):
    
    regulator = config['REGULATOR']
    file_name = regulator + "_GRAPH_METADATA_CSV_PATH"
    metadata_df = pd.read_csv(config['DATA'][file_name])
    return metadata_df

    

