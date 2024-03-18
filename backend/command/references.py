from backend.core.command import DZCommand
from flask import jsonify, request
import json
from typing import Optional

class References(DZCommand):
    """
    Represents a references command class.

    This class inherits from DZCommand and provides functionality to retrieve and format reference information.

    Attributes:
        None

    Methods:
        run: Executes the references command.
    """

    def run(self, context_document: Optional[str] = None, **kwargs):
        """
        Executes the references command.

        Retrieves the context document from the session and fetches reference information from the graph database.
        Formats the retrieved data into JSON format and returns it as a response.

        Args:
            context_document (Optional[str], optional): The normalized name of the circular document to use as context.
                Defaults to None. If not provided, the function attempts to retrieve the context document from the session.
            **kwargs (dict): Keyword arguments containing the graph database and session data.

        Returns:
            JSON response: A JSON formatted response containing reference information.
        """
        try:
            graph_db = kwargs["graph_db"]
            session = kwargs["session"]
            try:
                context_document = request.json["context_document"]
            except Exception:
                pass
            if context_document:
                context = context_document
            else:
                context = session.get('context_document', None)
            print(context, "Context before removing spaces", flush=True)
            context = context.replace(" ", "")
            print(context,"CONTEXT VARIABLE", flush=True)
            result_json = {
                "circular": [],
                "referredDocuments": [],
                "relationship": "refers to"
            }

            if context is None:
                return jsonify({"asstresponse": "Error: No context provided."})

            cypher_query = f"""
                MATCH (c:CIRCULAR {{normalized_name: '{context}'}})
                MATCH (c)-[:has_title]->(c_title)
                MATCH (c)-[r:refers_to]->(n)
                OPTIONAL MATCH (n)-[:has_title]->(n_title)
                RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName,
                n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName,
                r.explanation as Explanation, 
                n_title.subject AS ReferredSubject, labels(n) AS NodeLabels; """

            data = graph_db.run_query(cypher_query)
            print(data,"THIS IS THE DATA",flush=True)
            if len(data) >= 1:
                for record in data:
                    Explanation = record['Explanation'] if record['Explanation'] else "Explanation not provided"
                    referred_subject = record['ReferredSubject'] if record['ReferredSubject'] else "No alternative title"
                    current_document = {
                        "name": record["CircularName"],
                        "date": record["CurrDate"],
                        "norm_name": record["NormName"],
                        "CurrSubject": record['CircularSubject']
                    }
                    if record['Date'] is None:
                        referred_document = {
                            "document": record["Name"],
                            "date": record["Year"],
                            "norm_name": record["ChangeNormName"],
                            "explanation": Explanation,
                            "ReferredSubject": referred_subject,
                            "Nodelabel": record['NodeLabels']
                        }
                        result_json["referredDocuments"].append(referred_document)
                    elif record['Year'] is None:
                        referred_document = {
                            "document": record["Name"],
                            "date": record["Date"],
                            "norm_name": record["ChangeNormName"],
                            "explanation": Explanation,
                            "ReferredSubject": referred_subject,
                            "Nodelabel": record['NodeLabels']
                        }
                        result_json["referredDocuments"].append(referred_document)
                result_json['circular'].append(current_document)
                return jsonify(
                    {
                        "content_type":"DzReferencesUiComponent",
                        "content": json.dumps(result_json)}
                    )
            else:
                return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No relationships for this document [1]"}
                        }
                        )
        except KeyError as e:
            print(e, flush=True)
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No relationships for this document [2]"}
                        }
                        )
        except Exception as e:
            print(e, flush=True)
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No relationships for this document [3]"}
                        }
                        )

    def __init__(self, rule, methods, *args, **kwargs) -> None:
        """
        Initializes a new instance of the Changes class.

        Parameters:
        - cfg (Dynaconf): The configuration object.
        - app (DZApplication): The application object.
        - *args: Variable length argument list.
        - **kwargs: Arbitrary keyword arguments.

        Returns:
        None
        """
        self.cfg = kwargs['cfg']
        self.app = kwargs['app']
        super().__init__(*args, **kwargs)
        print("In references ", kwargs, flush=True)
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
