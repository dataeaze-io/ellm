import json
import os

class ChecklistRephraseProcessor:
    def __init__(self, generator, text_db=None, save_dir=None):
        self.generator = generator
        self.text_db = text_db
        self.save_dir = save_dir
        self.action_item_failures_file = 'action_item_failures.txt'
        self.action_steps_failures_file = 'action_steps_failures.txt'
        self.system_prompt = "You are an expert in Regulatory compliance"

        
    def load_checklist(self, checklist_json_path):
        with open(checklist_json_path) as f:
            return json.load(f)
        
    def extract_json(self, output):
        start_markers = ["```json", "```"]
        end_marker = "```"

        for start_marker in start_markers:
            start_index = output.lower().find(start_marker)
            if start_index != -1:
                start_index += len(start_marker)
                content_after_start = output[start_index:]
                end_index = content_after_start.find(end_marker)
                if end_index != -1:
                    result_text = content_after_start[:end_index].strip()
                    return result_text

        result_text = output
        return result_text

    def process_checklist(self, checklist_json_path,action_rephrase_prompt, step_rephrase_prompt, meta=None, regulator=None):
        with open(self.action_item_failures_file, 'a') as item_fail_log, \
             open(self.action_steps_failures_file, 'a') as steps_fail_log:
            if isinstance(checklist_json_path, list):
                checklist = checklist_json_path
            else:
                checklist = self.load_checklist(checklist_json_path)
            for item in checklist:
                print(item['chapter_name'])
                if len(item['checklist']) > 0:
                    new_checklist = []
                    for item2 in item['checklist']:
                        action_item = item2['action_item']
                        action_steps = str(item2['steps'])
                        
                        item2['action_item'] = self.process_action_item(action_item, item_fail_log, action_rephrase_prompt) # comment these two lines if you want to check 'Relevancy' of a checklist point
                        item2['steps'] = self.process_action_steps(action_steps, steps_fail_log, step_rephrase_prompt)

                        # action_item = item2['action_item']
                    #     relevancy = self.process_relevancy(action_item)

                    #     if relevancy.lower() != 'no':
                    #         new_checklist.append(item2)

                    # # Replace the original checklist with the new one
                    # item['checklist'] = new_checklist

            new_checklist = {
                "auditor_checklist": checklist
            }

            if self.text_db is not None:
                self.text_db.update_metadata(id=str(meta['id']), updates=new_checklist, regulator=regulator)

            if self.save_dir is not None:
                self.save_updated_checklist(checklist, meta['id'])
            
        return new_checklist
    
    def process_relevancy(self, checklist_point):
        relavancy = self.format_relevancy_prompt(checklist_point)
        final0 = [
                    (
                        "system",
                        self.system_prompt,
                    ),
                    ("human", relavancy),
                ]
        try:
            response = self.generator.generate_response(final0)
            json_response = json.loads(self.extract_json(response))

            return json_response.get('relevant', 'yes')
        except Exception:
            return 'yes'

    def process_action_item(self, action_item, log_file, action_rephrase_prompt):
        action_item_final_prompt = action_rephrase_prompt.format(checklist_point=action_item)
        final1 = [
                    (
                        "system",
                        self.system_prompt,
                    ),
                    ("human", action_item_final_prompt),
                ]
        
        try:
            response = self.generator.generate_response(final1)
            if '```' in response:
                response = self.extract_json(response)
            json_response = json.loads(response)
            return json_response.get('action_item', action_item)
        except Exception:
            print(response)
            log_file.write(f"Failed action_item: {action_item}\n")
            return action_item

    def process_action_steps(self, action_steps, log_file, step_rephrase_prompt):
        action_steps_final_prompt = step_rephrase_prompt.format(action_steps=action_steps)
        final2 = [
                    (
                        "system",
                        self.system_prompt,
                    ),
                    ("human", action_steps_final_prompt),
                ]
        try:
            response = self.generator.generate_response(final2)
            if '```' in response:
                response = self.extract_json(response)
            json_response = json.loads(response)
            return json_response.get('action_steps', action_steps)
        except Exception:
            print(response)
            log_file.write(f"Failed action_steps: {action_steps}\n")
            return action_steps

    def format_action_item_prompt(self, checklist_point):
        return f"""
        Example 1:
        From the checklist point generated for a specifc document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee. Wrap the json response in triple backticks (```).
        Checklist point:
        Ensure that finance is extended to borrowers who propose to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation.
        Rephrased point:
        ```json
        {{
        "action_item":"Review loan records to verify that finance was extended only to borrowers who intended to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation."
        }}
        ```

        Example 2:
        From the checklist point generated for a specifc document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee. Wrap the json response in triple backticks (```).
        Checklist point:
        Ensure that a copy of the sanctioned plan by a competent authority is obtained before sanctioning a home loan for construction on a plot owned by the applicant.
        Rephrased point:
        ```json
        {{
        "action_item":"Verify that a copy of the sanctioned plan from a competent authority is on file before the home loan for construction on a plot owned by the applicant is sanctioned."
        }}
        ```

        From the checklist point generated for a specifc document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee.
        Wrap the json response in triple backticks (```). 
        Checklist point:
        {checklist_point}
        Rephrased point:
        """

    def format_action_steps_prompt(self, action_steps):
        return f"""
        Example 1:
        From the action steps generated for a specific document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee.
        Wrap the json response in triple backticks (```).
        Action steps:
        [Ensure that finance is extended to borrowers who propose to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation.]
        Rephrased action steps:
        ```json
        {{
            "action_steps":["Review loan records and verify that finance is only extended to borrowers who propose to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation."]
        }}
        ```

        Example 2:
        From the action steps generated for a specific document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee. Wrap the json response in triple backticks (```).
        Action steps:
        ["Ensure that the loan application clearly states the intended use of the property.", "Verify that the property is meant for residential use.", "Ensure no loans are given if the applicant intends to use the residential property for commercial purposes."]
        Rephrased action steps:
        ```json
        {{
            "action_steps":["Review loan applications to confirm that the intended use of the property is clearly stated.","Verify that the stated intended use of the property aligns with residential purposes.", "Confirm that no loans have been approved for applicants intending to use the residential property for commercial purposes."]
        }}
        ```

        From the action steps generated for a specific document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee. Wrap the json response in triple backticks (```).
        Action steps:
        {action_steps}
        Rephrased action steps:
        """
    
    def format_relevancy_prompt(self, checklist_point):
        return f"""
        Can you go through the following checklist point and determine whether it is relevant to an auditor who is verifying complaince with regulations. Duties to be performed by Government organizations are not relevant to an auditor.

        Please respond only in the prescribed JSON format. Wrap the JSON response in triple backticks (```).
        {{
            "relevant":"yes or no depending on your conlusion"
            }}

        Checklist point:
        {checklist_point}
        """

    def save_updated_checklist(self, checklist, doc_id):
        os.makedirs(self.save_dir, exist_ok=True)
        updated_file_path = os.path.join(self.save_dir, f'{doc_id}.json')
        with open(updated_file_path, 'w') as updated_file:
            json.dump(checklist, updated_file, indent=4)
