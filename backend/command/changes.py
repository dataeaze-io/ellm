from backend.core.command import DZCommand
from flask import jsonify
import json
from typing import Optional

class Changes(DZCommand):
    """
    A class representing a command to retrieve changes made to circular documents.
    Inherits from DZCommand.
    """

    def run(self, context_document: Optional[str] = None, **kwargs):
        """
        Executes the command to retrieve changes made to circular documents.

        Args:
        **kwargs: Arbitrary keyword arguments. Expected to contain 'graph_db' and 'session'.

        Returns:
        JSON response containing information about changes made to circular documents.
        """
        try:
            graph_db = kwargs["graph_db"]
            session = kwargs["session"]
            if context_document:
                context = context_document
            else:
                context = session.get('context_document', None)

            if context is None:
                return jsonify({"asstresponse": "Error: No context provided."})
            result_json = {
                "circular": [],
                "referredDocuments": [],
                "relationship": "makes changes to"
            }
            print(f'context:{context}',flush=True)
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
            print(type(graph_db), flush=True)
            result = graph_db.run_query(cypher_query)
            if len(result) >= 1:
                for record in result:
                    print(record, flush=True)
                    Explanation = record['Explanation'] if record['Explanation'] else "Explanation not provided"
                    referred_subject = record['ReferredSubject'] if record['ReferredSubject'] else "No alternative title"
                    current_document = {
                        "name": record["CircularName"],
                        "date": record["CurrDate"],
                        "norm_name": record["NormName"],
                        "CurrSubject": record['CircularSubject']
                    }
                    if record['Date'] is None:
                        change_documents = {
                            "document": record["Name"],
                            "date": record["Year"],
                            "explanation": Explanation,
                            "norm_name": record["ChangeNormName"],
                            "ReferredSubject": referred_subject,
                            "Nodelabel": record['NodeLabels']
                        }
                        result_json["referredDocuments"].append(change_documents)
                    elif record['Year'] is None:
                        change_documents = {
                            "document": record["Name"],
                            "date": record["Date"],
                            "explanation": Explanation,
                            "norm_name": record["ChangeNormName"],
                            "ReferredSubject": referred_subject,
                            "Nodelabel": record['NodeLabels']
                        }
                        result_json["referredDocuments"].append(change_documents)
                result_json['circular'].append(current_document)
                print("********************8", result_json, flush=True)
                result = json.dumps(result_json)
                print(result)
            
                return jsonify(
                    {
                        "content_type":"DzChangesUiComponent",
                        "content": result}
                    )
            else:
                return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No changes found"}
                        }
                        )
        except KeyError as e:
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No changes found"}
                                                })
        except Exception as e:
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No changes found"}
                        }
                        )