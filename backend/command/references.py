"""Module for References command functionality."""

import json
from typing import Mapping, Optional, Sequence

from flask import jsonify, request

from backend.core.command import DZCommand

import contextlib

from backend.core.command import DZCommand
from datetime import datetime 

class References(DZCommand):
    """Represent a references command class.

    This class inherits from DZCommand and provides
    functionality to retrieve and format reference information.

    Attributes
    ----------
        None

    Methods
    -------
        run: Executes the references command.

    """
    def convert_date_format(self, date_str):
    # Parse the date string into a datetime object
        if date_str is None:
            return None
        date_obj = datetime.strptime(date_str, "%d-%m-%Y")
        
        # Format the datetime object into the desired format
        new_date_str = date_obj.strftime("%d-%-m-%Y")
        
        return new_date_str

    def run(self: "References", context_document: Optional[str] = None,
            **kwargs: Mapping) -> jsonify:
        """Execute the references command.

        Retrieves the context document from the session and fetches
        reference information from the graph database.

        Args:
        ----
            context_document (Optional[str], optional): The normalized name
            of the circular document to use as context.
                Defaults to None. If not provided, the function attempts
                to retrieve the context document from the session.
            **kwargs (dict): Keyword arguments containing the graph
            database and session data.

        Returns:
        -------
            JSON response: A JSON formatted response containing reference information.

        """
        try:
            graph_db = kwargs["graph_db"]
            session = kwargs["session"]
            context_date = None
            with contextlib.suppress(Exception):
                context_document = request.json["context_document"]
            
            context = None
            user_input = kwargs.get('user_input', None)
            # print(user_input, flush=True)
            if user_input and len(user_input) > 1:
                # if len(user_input) > 1:
                context = " ".join(kwargs["user_input"][1:])
                # print('qqqqqqqqq', kwargs['user_input'], flush=True)
                # print('wwwwwwwww', context, flush=True)
            elif context_document:
                context = context_document
            else:
                context = session.get("context_document", None)
                context_date = session.get("context_date", None)
            context = context.replace(" ", "").replace("\n", "")
            result_json = {
                "circular": [],
                "referredDocuments": [],
                "relationship": "refers to",
                "relationship": "refers to",
            }

            if context is None:
                return jsonify({"asstresponse": "Error: No context provided."})
            if context_date is None:
                
                cypher_query = f"""
                    MATCH (c:CIRCULAR {{normalized_name: '{context}'}})
                    MATCH (c)-[:has_title]->(c_title)
                    MATCH (c)-[r:refers_to]->(n)
                    OPTIONAL MATCH (n)-[:has_title]->(n_title)
                    RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName,
                    n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName,
                    r.explanation as Explanation,
                    n_title.subject AS ReferredSubject, labels(n) AS NodeLabels; """
            else:
                cypher_query = f"""
                    MATCH (c:CIRCULAR {{normalized_name: '{context}', date: '{context_date}'}})
                    MATCH (c)-[:has_title]->(c_title)
                    MATCH (c)-[r:refers_to]->(n)
                    OPTIONAL MATCH (n)-[:has_title]->(n_title)
                    RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName,
                    n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName,
                    r.explanation as Explanation,
                    n_title.subject AS ReferredSubject, labels(n) AS NodeLabels; """

            data = graph_db.run_query(cypher_query)
            if len(data) < 1:
                context_date = self.convert_date_format(context_date)
                cypher_query = f"""
                    MATCH (c:CIRCULAR {{normalized_name: '{context}', date: '{context_date}'}})
                    MATCH (c)-[:has_title]->(c_title)
                    MATCH (c)-[r:refers_to]->(n)
                    OPTIONAL MATCH (n)-[:has_title]->(n_title)
                    RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName,
                    n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName,
                    r.explanation as Explanation,
                    n_title.subject AS ReferredSubject, labels(n) AS NodeLabels; """
                data = graph_db.run_query(cypher_query)
            if len(data) >= 1:
                for record in data:
                    Explanation = (
                        record["Explanation"]
                        if record["Explanation"]
                        else "Explanation not provided"
                    )
                    referred_subject = (
                        record["ReferredSubject"]
                        if record["ReferredSubject"]
                        else "No alternative title"
                    )
                    current_document = {
                        "name": record["CircularName"],
                        "date": record["CurrDate"],
                        "norm_name": record["NormName"],
                        "CurrSubject": record["CircularSubject"],
                    }
                    if record["Date"] is None:
                        referred_document = {
                            "document": record["Name"],
                            "date": record["Year"],
                            "norm_name": record["ChangeNormName"],
                            "explanation": Explanation,
                            "ReferredSubject": referred_subject,
                            "Nodelabel": record["NodeLabels"],
                        }
                        result_json["referredDocuments"].append(referred_document)
                    elif record["Year"] is None:
                        referred_document = {
                            "document": record["Name"],
                            "date": record["Date"],
                            "norm_name": record["ChangeNormName"],
                            "explanation": Explanation,
                            "ReferredSubject": referred_subject,
                            "Nodelabel": record["NodeLabels"],
                        }
                        result_json["referredDocuments"].append(referred_document)
                result_json["circular"].append(current_document)
                return jsonify(
                    {
                        "content_type": "DzReferencesUiComponent",
                        "content": json.dumps(result_json),
                    },
                )
            else:
                return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content": {
                            "asstresponse": "No relationships for this document [1]",
                        },
                    },
                )
        except KeyError as k:
            print(k, "THE KEY ERROR", flush =True)
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No relationships for this document [2]",
                    },
                },
            )
        except Exception as e:
            print(e, flush=True)
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No relationships for this document [3]",
                    },
                },
            )

    def __init__(self: "References", rule, methods,
                 *args: Sequence, **kwargs: Mapping) -> None:
        """Initialize a new instance of the Changes class.

        Parameters
        ----------
        - cfg (Dynaconf): The configuration object.
        - app (DZApplication): The application object.
        - *args: Variable length argument list.
        - **kwargs: Arbitrary keyword arguments.

        Returns
        -------
        None

        """
        self.cfg = kwargs["cfg"]
        self.app = kwargs["app"]
        super().__init__(*args, **kwargs)
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
