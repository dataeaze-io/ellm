"""Module for References command functionality."""

import json
from typing import Mapping, Optional, Sequence

from flask import jsonify, request

from backend.core.command import DZCommand

import contextlib

from backend.core.command import DZCommand
from datetime import datetime 
from backend.command.changes import Changes
from backend.command.action import Action
from backend.command.references import References



class Circular(DZCommand,  ):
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

    def run(self: "Circular", context_document: Optional[str] = None, context_date: Optional[str] = None,
            **kwargs: Mapping) -> jsonify:
        try:
            text_db = kwargs['text_db']
            print(context_document, flush=True)
            user_input = kwargs.get('user_input', None)
            if user_input and len(user_input) > 1:
                context_document = " ".join(kwargs["user_input"][1:])
                context_document = context_document.replace(" ",'').strip()
            print(context_document, flush=True)
            metadatas =  text_db.execute_query(f"""SELECT d.meta FROM docmeta d WHERE d.meta->>'norm_number' = '{context_document}';""")
            print(metadatas, flush=True)
            circular_number = metadatas[0]['meta']['table_circular_number']
            subject = metadatas[0]['meta']['subject']
            date = metadatas[0]['meta']['date']
            try:
                summary = metadatas[0]['meta']['summary']
            except Exception:
                summary = ''
            metadta_dic = {
                    'name':circular_number,
                    'date':date,
                    'subject':subject,
                    'summary':summary
                }
            action_response = self.action.run(context_document, context_date,**kwargs)
            references_response = self.references.run(context_document, context_date, **kwargs)
            changes_response = self.changes.run(context_document, context_date, **kwargs)
            # print(dir(action_response), flush=True)
            # print(action_response.data, flush = True)
            # print(action_response.get_data(), flush=True)
            action_response_str = action_response.data.decode("utf-8")
            references_response_str = references_response.data.decode("utf-8")
            changes_response_str = changes_response.data.decode("utf-8")
            action_response_json = json.loads(action_response_str)
            references_response_json = json.loads(references_response_str)
            changes_response_json = json.loads(changes_response_str)
            circular_response = {
                "content":{
                "circular_metadata":metadta_dic,
                "action" :  action_response_json,
                "changes": changes_response_json,
                "references": references_response_json,
                },
                "content_type": "DzCircularUiComponent"
            }
            print(circular_response, flush=True)
            return jsonify(circular_response)
        
        except KeyError as k:
            print(k, "Key error", flush=True)
            return jsonify(
                    {
                        "content_type": "DzCircularUiComponent",
                        "content":{"asstresponse": "Circular not processed yet"},
                        },
                        )

        except Exception as e:
            print(e, "Exception", flush=True)
            return jsonify(
                    {
                        "content_type": "DzCircularUiComponent",
                        "content":{"asstresponse": "Circular not processed yet"},
                        },
                    )
        
        
    def __init__(self: "Circular", rule, methods, action, changes, references,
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
        self.action = action
        self.changes = changes
        self.references = references
        self.app = kwargs["app"]
        super().__init__(*args, **kwargs)
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
