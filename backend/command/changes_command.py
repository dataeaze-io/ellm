

from command.command import DZCommand

import pandas as pd
import json
import config.config as cfg
from neo4j import GraphDatabase

neo4j_driver = GraphDatabase.driver(cfg.NEO4J_URI, auth=(cfg.NEO4J_USERNAME, cfg.NEO4J_PASSWORD))


class DZChangesCommand(DZCommand):

    def run(self, **kwargs):
        context = kwargs["context"]
        print(context)

        if context is None:
            return "Error: No context provided."
        result_json = {
        "circular": [],
        "referredDocuments": [],
        "relationship" : "makes changes to"
            }

        cypher_query = f"""
        MATCH (c:Circulars {{normalized_name: '{context}'}})
        MATCH (c)-[:has_title]->(c_title)
        MATCH (c)-[d:makes_changes_to]->(n)
        OPTIONAL MATCH (n)-[:has_title]->(n_title)
        RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName,
        n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName, 
        d.explanation as Explanation, 
        n_title.subject AS ReferredSubject, labels(n) AS NodeLabels;
        """
        with neo4j_driver.session() as neo_session:
            result = neo_session.run(cypher_query)
            data = result.data()
            if len(data) >= 1:
                for record in data:
                    Explanation = record['Explanation'] if record['Explanation'] else "Explanation not provided"
                    #Portion = record['Portion'] if record['Portion'] else "Specific part not provided"
                    referred_subject = record['ReferredSubject'] if record['ReferredSubject'] else "No alternative title"
                    current_document = {
                        "name": record["CircularName"],
                        "date": record["CurrDate"],
                        "norm_name": record["NormName"],
                        "CurrSubject": record['CircularSubject']
                    }
                    if record['Date'] is None:
                        #return_changes += f"Changed document: {record['Name']}, Year: {record['Year']}, Change: {Change}, Portion : {Portion} <br> "
                        change_documents = {
                        "document": record["Name"],
                        "date": record["Year"],
                        "explanation": Explanation,
                        "norm_name": record["ChangeNormName"],
                        # "specificPart": Portion,
                        "ReferredSubject": referred_subject,
                        "Nodelabel": record['NodeLabels']
                    }
                        result_json["referredDocuments"].append(change_documents)
                    elif record['Year'] is None:
                        #return_changes += f"Changed document: {record['Name']}, Date: {record['Date']}, Change: {Change}, Portion : {Portion} <br> "
                        change_documents = {
                        "document": record["Name"],
                        "date": record["Date"],
                        "explanation": Explanation,
                        "norm_name": record["ChangeNormName"],
                        # "specificPart": Portion,
                        "ReferredSubject": referred_subject,
                        "Nodelabel": record['NodeLabels']
                    }
                        result_json["referredDocuments"].append(change_documents)
                result_json['circular'].append(current_document)        
                return json.dumps(result_json)
            else:
                return "No changes mentioned"