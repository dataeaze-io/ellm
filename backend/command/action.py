from flask import jsonify
from command.command import DZCommand

import pandas as pd

class Action(DZCommand):

    def run(self, **kwargs):
        session = kwargs["session"]
        circular_number = session.get('context_document', None)
        metadata_df = kwargs["metadata_df"]

        if circular_number is None:
            return jsonify({"asstresponse": "Error: No context provided."})

        filtered_data = metadata_df[metadata_df['Circular number'] == circular_number]
        action_required = filtered_data['ActionRequired'].values[0]
        previous_deadline = filtered_data['PreviousDeadline'].values[0]
        new_deadline = filtered_data['NewDeadline'].values[0]

        if not (pd.notnull(action_required) and action_required != ''):
            action_required = "No action mentioned"

        if not (pd.notnull(previous_deadline) and previous_deadline != ''):
            previous_deadline = "No Previous Deadline mentioned"
        
        if not (pd.notnull(new_deadline) and new_deadline != ''):
            new_deadline = "No New Deadline mentioned"

        return self.response_jsonify((action_required,previous_deadline,new_deadline))
    
    def response_jsonify(self,assistant_response):
        a = jsonify(
            {
                "action": assistant_response[0],
                "prevdeadline": assistant_response[1],
                "newdeadline": assistant_response[2]
            })
        return a