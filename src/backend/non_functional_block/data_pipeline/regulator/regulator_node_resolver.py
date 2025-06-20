import json
from src.backend.non_functional_block.data_pipeline.core.node_resolver import DzNodeResolver
from dateutil import parser
from src.backend.utils.tracer import trace_datapipeline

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
    def __init__(self, text_db, keys_to_update = ['subject', 'pdf_link', 'regulator_document_type', 'Sender', 'circular_number', 'norm_number', 'regulator','id','date']) -> None:
        """
        Initializes the DocumentIdentifierNodeResolver with the provided text database object.

        Parameters
        ----------
        text_db : object
            The text database object used to execute queries and retrieve document metadata.
        """
        self.text_db = text_db
        self.keys_to_update = keys_to_update 

    @trace_datapipeline(phase="data_ingestion")
    def convert_date_format(self, date_str):
        try:
            # Check if the date_str is just a year
            if len(date_str) == 4 and date_str.isdigit():
                return str(date_str)

            # Attempt to parse the date string
            date_obj = parser.parse(date_str,dayfirst=True)
            
            # Convert to DD-MM-YYYY format
            return str(date_obj.strftime('%d-%m-%Y'))
        except ValueError:
            # If it doesn't match any expected format, return date
            return date_str

    @trace_datapipeline(phase="data_ingestion")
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
                date = refer_doc["date"]
                date = self.convert_date_format(date_str=date)
                refer_doc["date"] = date
                # norm_ref_cir = norm_ref_cir.replace("'", "")
                result = self.text_db.execute_query(query="""select id,meta from docmeta where meta ->> 'norm_number'=:norm_ref_cir and meta->>'date'=:date""",params={"norm_ref_cir":norm_ref_cir,"date":date})
                if len(result)<1:
                    result = self.text_db.execute_query(query="""select id,meta from docmeta where meta ->> 'norm_number'=:norm_ref_cir order by to_date(meta->>'date', 'DD-MM-YYYY') desc;""", params={"norm_ref_cir":norm_ref_cir})
                if len(result)!=0:
                    result=result[0]["meta"]
                    filtered_meta = {key: result[key].replace('"', '\\"').replace("'", "\\'") for key in self.keys_to_update if key in result}
                    refer_doc.update(filtered_meta)
                if "circular_number" not in refer_doc:
                    refer_doc["circular_number"] = refer_doc.pop("document_identifier")
                else:
                    del refer_doc["document_identifier"]

        for change_doc in json_data["changedDocuments"]:
            if "document_identifier" in change_doc:
                change_cir = change_doc["document_identifier"]
                date = change_doc["date"]
                date = self.convert_date_format(date_str=date)
                change_doc["date"] = date
                norm_change_cir = change_cir.replace(" ", "")
                # norm_change_cir = norm_change_cir.replace("'", "")
                result = self.text_db.execute_query(query="""select id,meta from docmeta where meta ->> 'norm_number'=:norm_change_cir and meta->>'date'=:date""",params={"norm_change_cir":norm_change_cir,"date":date})
                if len(result)<1:
                    result = self.text_db.execute_query(query = """select id,meta from docmeta where meta ->> 'norm_number'=:norm_change_cir order by to_date(meta->>'date', 'DD-MM-YYYY') desc;""", params ={"norm_change_cir":norm_change_cir})
                if len(result)!=0:
                    result=result[0]["meta"] 
                    filtered_meta = {key: result[key].replace('"', '\\"').replace("'", "\\'") for key in self.keys_to_update if key in result}
                    change_doc.update(filtered_meta)
                if "circular_number" not in change_doc:
                    change_doc["circular_number"] = change_doc.pop("document_identifier")
                else:
                    del change_doc["document_identifier"]

        return json_data




