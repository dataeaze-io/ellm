import json
from backend.non_functional_block.data_pipeline.core.node_resolver import DzNodeResolver

class DocumentIdentifierNodeResolver(DzNodeResolver):
    """
    A resolver class for identifying and updating document metadata based on provided JSON data.

    This class extends the DzNodeResolver and is designed to process JSON data, identify 
    document identifiers, and update the corresponding metadata by querying a text database.

    Attributes
    ----------
    text_db : object
        The text database object used to execute queries and retrieve document metadata.

    Methods
    -------
    resolve_nodes(**kwargs)
        Processes the provided JSON data to resolve document identifiers and update 
        the corresponding metadata from the text database.
    """
    def __init__(self, text_db) -> None:
        """
        Initializes the DocumentIdentifierNodeResolver with the provided text database object.

        Parameters
        ----------
        text_db : object
            The text database object used to execute queries and retrieve document metadata.
        """
        self.text_db = text_db

    def resolve_nodes(self, **kwargs):
        """
        Processes the provided JSON data to resolve document identifiers and update the corresponding metadata.

        This method extracts the 'referredDocuments' and 'changedDocuments' from the JSON data, normalizes 
        the document identifiers, queries the text database for matching metadata, and updates the JSON data 
        with the retrieved metadata.

        Parameters
        ----------
        **kwargs : dict
            A dictionary containing the JSON data with document identifiers to be resolved.

        Returns
        -------
        dict
            The updated JSON data with resolved document metadata.
        """
        json_data = json.loads(kwargs["json_data"])
        for refer_doc in json_data["referredDocuments"]:
            if "document_identifier" in refer_doc:
                ref_circ = refer_doc["document_identifier"]
                norm_ref_cir = ref_circ.replace(" ", "")
                norm_ref_cir = norm_ref_cir.replace("'", "")
                result = self.text_db.execute_query(f"""select id,meta from docmeta where meta ->> 'circular_number'='{norm_ref_cir}'""")
                if len(result)!=0:
                    result=result[0]["meta"]
                    refer_doc.update(result)
                if "circular_number" not in refer_doc:
                    refer_doc["circular_number"] = refer_doc.pop("document_identifier")
                else:
                    del refer_doc["document_identifier"]

        for change_doc in json_data["changedDocuments"]:
            if "document_identifier" in change_doc:
                change_cir = change_doc["document_identifier"]
                norm_change_cir = change_cir.replace(" ", "")
                norm_change_cir = norm_change_cir.replace("'", "")
                result = self.text_db.execute_query(f"""select id,meta from docmeta where meta ->> 'circular_number'='{norm_change_cir}'""")
                if len(result)!=0:
                    result=result[0]["meta"]
                    change_doc.update(result)
                if "circular_number" not in change_doc:
                    change_doc["circular_number"] = change_doc.pop("document_identifier")
                else:
                    del change_doc["document_identifier"]

        return json_data




