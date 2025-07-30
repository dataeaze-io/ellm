import json
from src.backend.non_functional_block.data_pipeline.core.edge_creator import DzEdgeCreator
from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

class RegulatorEdgeCreator(DzEdgeCreator):
    """
    An edge creator class for generating and executing queries to create edges in a graph database based on document relationships.

    This class extends the DzEdgeCreator and is designed to process JSON data,
    generate the appropriate query strings for creating edges, and execute these queries in the graph database.

    Attributes
    ----------
    graph_db : object
        The graph database object used to execute queries.
    failed_queries : list
        A list to store failed queries for debugging purposes.

    Methods
    -------
    create_edges(**kwargs)
        Generates and executes the query strings for creating edges in the graph database.
    create_reference_queries(json_data, all_queries)
        Generates query strings for creating 'refers_to' relationships between documents.
    create_changes_queries(json_data, all_queries)
        Generates query strings for creating 'makes_changes_to' relationships between documents.
    execute_cypher_queries(all_queries_string, graph_db)
        Executes the generated Cypher queries in the graph database and logs any failed queries.
    separate_merge_queries(query)
        Separates the given query string into individual MERGE queries.
    """
    def __init__(self, graph_db) -> None:
        """
        Initializes the RegulatorEdgeCreator with the provided graph database object.

        Parameters
        ----------
        graph_db : object
            The graph database object used to execute queries.
        """
        self.graph_db = graph_db
        self.failed_queries = []

    @trace_datapipeline(phase="data_ingestion")
    def create_edges(self, **kwargs):
        """
        Generates and executes the query strings for creating edges in the graph database.

        This method processes the provided JSON data, generates query strings for creating
        'refers_to' and 'makes_changes_to' relationships, and executes these queries in the graph database.

        Parameters
        ----------
        **kwargs : dict
            A dictionary containing the JSON data and the initial list of queries.

        Returns
        -------
        str
            A string of concatenated query strings for creating edges in the graph database.
        """
        all_queries = self.create_reference_queries(json_data=kwargs["json_data"], all_queries = kwargs["all_queries"])
        all_queries = self.create_changes_queries(json_data=kwargs["json_data"], all_queries=all_queries)
        all_queries_string = "\n".join(all_queries)
        logger.bind(phase="data_ingestion").info("All queries: %s", all_queries_string)
        self.execute_cypher_queries(all_queries_string, self.graph_db)
        return all_queries_string

    @trace_datapipeline(phase="data_ingestion")
    def create_reference_queries(self, json_data, all_queries):
        """
        Generates query strings for creating 'refers_to' relationships between documents.

        This method processes the referred documents in the JSON data, normalizes the metadata,
        and generates query strings for creating 'refers_to' relationships in the graph database.

        Parameters
        ----------
        json_data : dict
            The JSON data containing the referred documents.
        all_queries : list
            The initial list of queries to be extended with new queries.

        Returns
        -------
        list
            An extended list of query strings for creating 'refers_to' relationships.
        """
        c=1

        for refer_doc in json_data["referredDocuments"]:
            c += 1

            refer_upper_case = (
                refer_doc["document_type"]
                .upper()
                .replace(" ", "")
                .replace(".", "")
                .replace('"', "")
                .replace("'", "")
                .replace("-","")
            )
            if "document_type" in refer_doc:
                del refer_doc["document_type"]
            
            if "explanation" in refer_doc:
                ref_explanation = refer_doc["explanation"].replace('"', '\\"').replace("'", "\\'")
                del refer_doc["explanation"]
            metadata_str = ""
            for i, (k, v) in enumerate(refer_doc.items()):
                metadata_str += f'{k}: "{v}"'
                if i < len(refer_doc) - 1:
                    metadata_str += ", "
            refer_circular_query = f'MERGE (c{c}:{refer_upper_case} {{{metadata_str}}})'
            refer_rela_query = f'MERGE (c1)-[:refers_to {{explanation: "{ref_explanation}"}}]->(c{c})'
            all_queries.extend([refer_circular_query, refer_rela_query]) 
            logger.bind(phase="data_ingestion").info("references all_queries query: %s", all_queries)
        return all_queries 
 
    @trace_datapipeline(phase="data_ingestion")
    def create_changes_queries(self, json_data, all_queries):
        """
        Generates query strings for creating 'makes_changes_to' relationships between documents.

        This method processes the changed documents in the JSON data, normalizes the metadata,
        and generates query strings for creating 'makes_changes_to' relationships in the graph database.

        Parameters
        ----------
        json_data : dict
            The JSON data containing the changed documents.
        all_queries : list
            The initial list of queries to be extended with new queries.

        Returns
        -------
        list
            An extended list of query strings for creating 'makes_changes_to' relationships.
        """
        c = 1
        # try:
        # json_data = json.loads(json_data)
        for change_doc in json_data["changedDocuments"]:
            c += 1
            # change_cir = change_doc["document_identifier"]
            # norm_change_cir = change_cir.replace(" ", "")
            # change_date = change_doc["date"].replace(".", "-")
            
            change_upper_case = (
                change_doc["document_type"]
                .upper()
                .replace(" ", "")
                .replace(".", "")
                .replace('"', "")
                .replace("'", "")
                .replace("-","")
            )
            if "document_type" in change_doc:
                del change_doc["document_type"]
            
            if "explanation" in change_doc:
                chg_explanation = change_doc["explanation"].replace('"', '\\"').replace("'", "\\'")
                del change_doc["explanation"]
            metadata_str = ""
            for i, (k, v) in enumerate(change_doc.items()):
                metadata_str += f'{k}: "{v}"'
                if i < len(change_doc) - 1:
                    metadata_str += ", "
            change_circular_query = f'MERGE (c{c}:{change_upper_case} {{{metadata_str}}})'
            change_rela_query = f'MERGE (c1)-[:makes_changes_to {{explanation: "{chg_explanation}"}}]->(c{c})'
            all_queries.extend([change_circular_query, change_rela_query]) 
            logger.bind(phase="data_ingestion").info("changes all_queries query: %s", all_queries) 
        return all_queries
        # except Exception as e:
        #     print("Exception", e)
        #     return f"Exception {e}"          

    @trace_datapipeline(phase="data_ingestion")
    def execute_cypher_queries(self, all_queries_string, graph_db):
        """
        Executes the generated Cypher queries in the graph database and logs any failed queries.

        This method splits the concatenated query string into individual queries,
        executes them in the graph database, and logs any queries that fail.

        Parameters
        ----------
        all_queries_string : str
            The concatenated query strings to be executed in the graph database.
        graph_db : object
            The graph database object used to execute queries.
        """
        graph_db = graph_db
        
        count = 0
        failed_count = 0

        split_queries = self.separate_merge_queries(all_queries_string)
        if len(split_queries) == 1:
            execute = split_queries[0]
            try:
                result = graph_db.run_query(execute)
                print(result)
                count += 1
            except Exception:
                print("Error")
                failed_count += 1
                self.failed_queries.append(execute)
        else:
            for i in range(1, len(split_queries), 2):
                execute = (
                    split_queries[0] + "\n" + split_queries[i] + "\n" + split_queries[i + 1]
                )
                try:
                    result = graph_db.run_query(execute)
                    print(result)
                    count += 1
                except Exception:
                    print("Error")
                    failed_count += 1
                    self.failed_queries.append(execute)
        with open("failed_queries.json", "w") as json_file:
            json.dump({"failed_queries": self.failed_queries}, json_file)

    @trace_datapipeline(phase="data_ingestion")
    def separate_merge_queries(self, query):
        """
        Separates the given query string into individual MERGE queries.

        This method splits the concatenated query string into individual MERGE queries
        to facilitate their execution in the graph database.

        Parameters
        ----------
        query : str
            The concatenated query string to be separated.

        Returns
        -------
        list
            A list of individual MERGE queries.
        """
        queries = []
        current_query = ""
        for line in query.splitlines():
            line = line.strip()
            if line.lower().startswith("merge"):
                if current_query:
                    queries.append(current_query)
                current_query = line
            else:
                current_query += "\n" + line

        if current_query:
            queries.append(current_query)

        return queries
