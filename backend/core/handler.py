import importlib
import pandas as pd

def generator_handler(config):
    """
    Initialize and return a generator based on the provided configuration.

    Args:
        config (dict): Configuration parameters for initializing the generator.

    Returns:
        obj: An instance of the generator class.
    """
    generator_name = "Dz" +  str(config['GENERATOR']['MODEL_API'])
    full_import_path = f"backend.app_platform.{config['PLATFORM'].lower()}.generator"
    generator_class = getattr(importlib.import_module(full_import_path), generator_name)
    generator = generator_class(config)
    return generator

def embedding_handler(config):
    """
    Initialize and return an embedding model based on the provided configuration.

    Args:
        config (dict): Configuration parameters for initializing the embedding model.

    Returns:
        obj: An instance of the embedding model class.
    """
    embedding_model_name = "Dz" +  str(config['EMBEDDING']['MODEL_API'])
    full_import_path = f"backend.app_platform.{config['PLATFORM'].lower()}.embedding"
    embedding_class = getattr(importlib.import_module(full_import_path), embedding_model_name)
    embedding_model = embedding_class(config)
    return embedding_model 

def vectordb_handler(config,embedding):
    """
    Initialize and return a vector database handler based on the provided configuration and embedding model.

    Args:
        config (dict): Configuration parameters for initializing the vector database handler.
        embedding (obj): An instance of the embedding model class.

    Returns:
        obj: An instance of the vector database handler class.
    """
    vectordb_model_name = "Dz" +  str(config['VECTOR']['VECTOR_STORE_API'])
    full_import_path = f"backend.app_platform.{config['PLATFORM'].lower()}.vectordb"
    vectordb_class = getattr(importlib.import_module(full_import_path), vectordb_model_name)
    vectordb =vectordb_class(config,embedding)
    return vectordb

def graphdb_handler(config):
    """
    Initialize and return a graph database handler based on the provided configuration.

    Args:
        config (dict): Configuration parameters for initializing the graph database handler.

    Returns:
        obj: An instance of the graph database handler class.
    """
    graphdb_model_name = "Dz" +  str(config['GRAPH']['GRAPH_DATABASE_API'])
    full_import_path = f"backend.app_platform.{config['PLATFORM'].lower()}.graphdb"
    graphdb_class = getattr(importlib.import_module(full_import_path), graphdb_model_name)
    graphdb =graphdb_class(config=config)
    return graphdb

def relationaldb_handler(config):
    """
    Initialize and return a relational database handler based on the provided configuration.

    Args:
        config (dict): Configuration parameters for initializing the relational database handler.

    Returns:
        obj: An instance of the relational database handler class.
    """
    text_database_name = str(config['RDBMS']["TEXT_DATABASE_NAME"])
    text_database_link = str(config['RDBMS']['TEXT_DATABASE_LINK'])
    full_import_path = "backend.core.database"
    textdb_class = getattr(importlib.import_module(full_import_path), text_database_name)
    textdb = textdb_class(text_database_link)
    return textdb 

def command_handler(mode, **kwargs):
    """
    Initialize and return a command handler based on the provided mode and keyword arguments.

    Args:
        mode (str): The mode of the command.
        **kwargs: Additional keyword arguments for initializing the command.

    Returns:
        obj: An instance of the command handler class.
    """
    mode = str(mode)
    full_import_path = f"backend.command.{mode.lower()}"
    command_class = getattr(importlib.import_module(full_import_path),
                            mode.capitalize())
    generator = kwargs.get('generator')
    print(f"Type of generator inside command handler: {type(generator)}")
    command = command_class(**kwargs)
    return command

def metadata_handler(config):
    """
    Read metadata from a CSV file based on the provided configuration.

    Args:
        config (dict): Configuration parameters for reading metadata.

    Returns:
        pandas.DataFrame: A DataFrame containing the metadata.
    """

    
    regulator = config['REGULATOR']
    file_name = regulator + "_GRAPH_METADATA_CSV_PATH"
    metadata_df = pd.read_csv(config['DATA'][file_name])
    return metadata_df

    

