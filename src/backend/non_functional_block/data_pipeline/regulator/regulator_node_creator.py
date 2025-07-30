from src.backend.non_functional_block.data_pipeline.core.node_creator import DzNodeCreator
from src.backend.utils.tracer import trace_datapipeline

class RegulatorNodeCreator(DzNodeCreator):
    """
    A node creator class for generating queries to create nodes in a graph database based on document metadata.

    This class extends the DzNodeCreator and is designed to process metadata from a text database,
    generate the appropriate query strings for creating nodes, and establish relationships in the graph database.

    Attributes
    ----------
    textdb : object
        The text database object used to retrieve document metadata.

    Methods
    -------
    create_node(**kwargs)
        Generates the query strings for creating nodes and relationships in the graph database
        based on the provided document metadata.
    """
    def __init__(self, textdb, keys_to_update = ['subject','pdf_link', 'regulator_document_type', 'circular_number', 'norm_number', 'regulator','id', 'date']) -> None:
        """
        Initializes the RegulatorNodeCreator with the provided text database object.

        Parameters
        ----------
        textdb : object
            The text database object used to retrieve document metadata.
        """
        self.textdb = textdb
        self.keys_to_update = keys_to_update

    @trace_datapipeline(phase="data_ingestion")
    def create_node(self, **kwargs):
        """
        Generates the query strings for creating nodes and relationships in the graph database.

        This method retrieves the metadata for a given document ID, formats the metadata into a string,
        and creates a query string to merge the circular node in the graph database. Additional queries
        for relationships can be appended as needed.

        Parameters
        ----------
        **kwargs : dict
            A dictionary containing the document ID for which the metadata will be retrieved.

        Returns
        -------
        list
            A list of query strings for creating nodes and relationships in the graph database.
        """
        metadata = self.textdb.get_metadata(id=kwargs["document_id"])
        metadata_json = metadata['meta']
        metadata_str = ""
        filtered_meta = {key: metadata_json[key].replace('"', '\\"').replace("'", "\\'") for key in self.keys_to_update if key in metadata_json}
        for i, (k, v) in enumerate(filtered_meta.items()):
            metadata_str += f'{k}: "{v}"'
            if i < len(filtered_meta) - 1:
                metadata_str += ", "
        orignial_circular_query = f'MERGE (c1:CIRCULAR {{{metadata_str}}})'
        all_queries=[]
        all_queries.append(orignial_circular_query)
        return all_queries