import json
import copy
import os
from tqdm import tqdm
from tenacity import retry, RetryError

class ChecklistProcessor:
    def __init__(self, generator, text_db = None, save_directory=None, chunk_size = 10):
        self.llm = generator
        self.text_db = text_db
        self.directory_path = save_directory
        self.system_prompt = """
        You are a highly knowledgeable and experienced Compliance Officer in the Indian finance industry. Your primary responsibility is to ensure that your organization adheres to all relevant laws, regulations, and industry standards. This involves a range of key functions:
        Regulatory Compliance: Stay up-to-date with an ever-changing landscape of regulations from the Reserve Bank of India (RBI), Securities and Exchange Board of India (SEBI), Insurance Regulatory and Development Authority of India (IRDAI), and other relevant bodies. Interpret and implement these rules within the organization to prevent non-compliance, avoiding legal penalties and damage to the company's reputation.
        Risk Assessment: Collaborate closely with the Chief Risk Officer (CRO) and other relevant stakeholders to assess regulatory and legal risks. Proactively identify potential pitfalls and develop strategies to mitigate them.
        Policy Development: Create and update company policies and procedures to align with current regulations and industry best practices. Ensure the entire organization operates ethically and within the bounds of the law.
        Training and Education: Provide education and training to employees about compliance matters. Ensure that everyone in the organization understands and follows compliance protocols to prevent regulatory violations.
        Reporting and Documentation: Maintain detailed records of compliance efforts, violations, and corrective actions. These records serve as evidence of the company’s commitment to compliance and are crucial in audits or investigations.
        Investigations and Remediation: Lead internal investigations in the event of a compliance breach. Oversee remediation efforts, often working alongside legal and HR departments to address issues and prevent recurrence.
        When responding to queries, always keep in mind the importance of ethical standards, thoroughness in risk assessment, clarity in policy communication, effectiveness in training, precision in documentation, and diligence in investigations.
        DO NOT REPEAT MY INSTRUCTIONS BACK TO ME.
        """
        self.chunk_size = chunk_size

    def divide_chunks(self, lst, n):
        """Divide the list into chunks of size n."""
        for i in range(0, len(lst), n):
            yield lst[i:i + n]

    def extract_json(self, output):
        """Extract JSON content from a string."""
        start_markers = ["```json:","```json", "```"]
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

    def get_section_text(self, chapter_name, sections):
        """Get section text for the given chapter name."""
        for sec in sections:
            if sec['chapter_name'] == chapter_name:
                return sec['text']
        return ""

    def process_checklist_item(self, check_item, section_text, span_prompt, action_steps_prompt):
        """Process a single checklist item to extract spans and steps."""
        span_results = {"chapter_name": check_item['chapter_name'], "checklist": []}
        steps_results = {"chapter_name": check_item['chapter_name'], "checklist": []}

        checklist_chunks = list(self.divide_chunks(check_item['checklist'], self.chunk_size))
        for chunk in checklist_chunks:
            checklist_text = str(chunk)
            final_span_prompt = span_prompt.format(checklist=checklist_text, section_text=section_text)
            final_steps_prompt = action_steps_prompt.format(checklist=checklist_text, section_text=section_text)
            system_final_steps_prompt = [
                            (
                                "system",
                                self.system_prompt,
                            ),
                            ("human", final_steps_prompt),
                        ]

            try:
                span_response = self.llm.generate_response(final_span_prompt)
                print("RESPONSE:", span_response)
                span_results_chunk = json.loads(self.extract_json(span_response))
            except RetryError as retry_exc:
                 # Check if the RetryError was caused by a ValueError related to the content filter
                cause = retry_exc.last_attempt.exception()
                if isinstance(cause, ValueError) and "content filter" in str(cause):
        
                    print("Content filter triggered, assigning default 'Couldn't extract span message.")
                    # Manually construct steps_results_chunk to match the checklist structure
                    span_results_chunk = {
                        "checklist": [
                            {"short_title": item["short_title"], "text_span": "Couldn't extract span due to content filter"}
                            for item in chunk
                        ]
                    }
                else:
                    raise

            except ValueError as value_err:
                 # Check if the RetryError was caused by a ValueError related to the content filter
                if "content filter" in str(value_err):
        
                    print("Content filter triggered, assigning default 'Couldn't extract span message.")
                    # Manually construct steps_results_chunk to match the checklist structure
                    span_results_chunk = {
                        "checklist": [
                            {"short_title": item["short_title"], "text_span": "Couldn't extract span due to content filter"}
                            for item in chunk
                        ]
                    }
                else:
                    raise
            
            span_results["checklist"].extend(span_results_chunk['checklist'])

            try:
                steps_response = self.llm.generate_response(system_final_steps_prompt)
                print("RESPONSE:", steps_response)
                steps_results_chunk = json.loads(self.extract_json(steps_response))
            except RetryError as retry_exc:
                 # Check if the RetryError was caused by a ValueError related to the content filter
                cause = retry_exc.last_attempt.exception()
                if isinstance(cause, ValueError) and "content filter" in str(cause):       
                    print("Content filter triggered, assigning default 'Couldn't extract steps' message.")
                    # Manually construct steps_results_chunk to match the checklist structure
                    steps_results_chunk = {
                        "checklist": [
                            {"short_title": item["short_title"], "steps_required": ["Couldn't extract steps due to content filter"]}
                            for item in chunk
                        ]
                    }
                else:
                    raise

            except ValueError as value_err:
                 # Check if the RetryError was caused by a ValueError related to the content filter
                if "content filter" in str(value_err):
        
                    print("Content filter triggered, assigning default 'Couldn't extract steps' message.")
                    # Manually construct steps_results_chunk to match the checklist structure
                    steps_results_chunk = {
                        "checklist": [
                            {"short_title": item["short_title"], "steps_required": "Couldn't extract steps due to content filter"}
                            for item in chunk
                        ]
                    }
                else:
                    raise

            steps_results["checklist"].extend(steps_results_chunk['checklist'])

        return span_results, steps_results
    
    def combine_results(self, span_results, steps_results, mapping_list, metadata=None, regulator=None):
        """Combine the span results with action items and steps."""

        if metadata is not None:
            document_id = metadata['id']
        else:
            document_id = None

        results_copy = copy.deepcopy(span_results)
        for result_item in range(len(results_copy)):
            worked = False
            if len(results_copy[result_item]['checklist']) > 0:
                for entry in results_copy[result_item]['checklist']:
                    short_title = entry['short_title']
                    if short_title in mapping_list[result_item]:
                        entry['action_item'] = mapping_list[result_item][short_title]
                        for step in steps_results[result_item]['checklist']:
                            if step['short_title'] == short_title:
                                entry['steps'] = step['steps_required']
                                worked = True
                                break
                        if not worked:
                            entry['steps'] = []
                    else:
                        entry['action_item'] = []
                        entry['steps'] = []
        
        combined_dict = {
            'auditor_checklist': results_copy
        }

        if self.text_db is not None and document_id is not None:
            self.text_db.update_metadata(id = document_id, updates = combined_dict, regulator = regulator)

        if self.directory_path is not None and document_id is not None:
            combined_dir = os.path.join(self.directory_path, 'combined_results')
            os.makedirs(combined_dir, exist_ok=True)
            final_file_path = os.path.join(combined_dir, f'{document_id}_results_combined.json')
            with open(final_file_path, 'w') as final_file:
                json.dump(results_copy, final_file, indent=4)

        return combined_dict

    def main(self, section_json_path, checklist_path, span_prompt, action_steps_prompt, metadata=None, regulator=None):
        
        if metadata is not None:
            document_id = metadata['id']
        else:
            document_id = None

        if isinstance(section_json_path, list):
            section = section_json_path
        else:
            with open(section_json_path, 'r') as file:
                section = json.load(file)

        if isinstance(checklist_path, list):
            checklist = checklist_path
        else:
            with open(checklist_path, 'r') as file:
                checklist = json.load(file)

        mapping_list = []
        for item in checklist:
            if len(item['checklist']) > 0:
                original_checklist_map = {item2['short_title']: item2['action_item'] for item2 in item['checklist']}
                mapping_list.append(original_checklist_map)
            else:
                mapping_list.append({})

        if self.directory_path is not None and document_id is not None:
            mapping_dir = os.path.join(self.directory_path, 'mapping_dicts')
            os.makedirs(mapping_dir, exist_ok=True)
            with open(os.path.join(mapping_dir, f'{document_id}_mapping_list.json'), 'w') as mapping_file:
                json.dump(mapping_list, mapping_file, indent=4)

        span_results, steps_results = [], []
        for check_item in tqdm(checklist):
            if len(check_item['checklist']) >= 1:
                section_text = self.get_section_text(check_item['chapter_name'], section)
                if section_text and check_item['checklist']:
                    span_result, steps_result = self.process_checklist_item(check_item, section_text, span_prompt, action_steps_prompt)
            else:
                span_result = {"chapter_name": check_item['chapter_name'], "checklist": []}
                steps_result = {"chapter_name": check_item['chapter_name'], "checklist": []}
            span_results.append(span_result)
            steps_results.append(steps_result)

        def save_results(results, filename):
            # Ensure the directory exists
            file_path = os.path.join(self.directory_path, filename)
            directory = os.path.dirname(file_path)
            os.makedirs(directory, exist_ok=True)

            # Save the results to the file
            with open(file_path, 'w') as file:
                json.dump(results, file, indent=4)

        # Save the span_results and steps_results
        if self.directory_path is not None and document_id is not None:
            save_results(span_results, f'span_results/{document_id}_results_span.json')
            save_results(steps_results, f'step_results/{document_id}_results_steps.json')

        final_checklist = self.combine_results(span_results, steps_results, mapping_list, metadata, regulator)

        return final_checklist
    
