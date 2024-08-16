import boto3
from langchain_community.chat_models import BedrockChat
import time
import json
from openai import AzureOpenAI
import copy
import os
from tqdm import tqdm
from groq import Groq


class ChecklistProcessor:
    def __init__(self, llm, llm_type):
        self.llm = llm
        self.llm_type = llm_type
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
        self.chunk_size = 10

    def divide_chunks(self, lst, n):
        """Divide the list into chunks of size n."""
        for i in range(0, len(lst), n):
            yield lst[i:i + n]

    def extract_json(self, output):
        """Extract JSON content from a string."""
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

    def use_llm(self, prompt):
        """Use the specified LLM to get a response."""
        if self.llm_type == 'gpt4o':
            final_prompt = [{"role": "system", "content": self.system_prompt},
                            {"role": "user", "content": prompt}]
            response = self.llm.chat.completions.create(model="checklist-granularity", messages=final_prompt, temperature=0.01)
            response = response.choices[0].message.content
        elif self.llm_type == 'claude':
            response = self.llm.invoke(prompt).content

        response_json = json.loads(self.extract_json(response))
        
        return response_json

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
            system_final_steps_prompt = "System: \n" + self.system_prompt + "\n User: \n" + final_steps_prompt


            span_results_chunk = self.use_llm(final_span_prompt)
            span_results["checklist"].extend(span_results_chunk['checklist'])

            steps_results_chunk = self.use_llm(system_final_steps_prompt)
            steps_results["checklist"].extend(steps_results_chunk['checklist'])

        return span_results, steps_results
    
    def combine_results(self, span_results, steps_results, mapping_list, directory_path, llm_type, document_id):
        """Combine the span results with action items and steps."""
        results_copy = copy.deepcopy(span_results)
        worked = False
        for result_item in range(len(results_copy)):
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

        final_file_path = os.path.join(directory_path, f'combined_results/{llm_type}_{document_id}_results_combined.json')
        with open(final_file_path, 'w') as final_file:
            json.dump(results_copy, final_file, indent=4)

    def main(self, section_json_path, checklist_path, directory_path, span_prompt, action_steps_prompt, document_id):

        with open(section_json_path, 'r') as file:
            section = json.load(file)

        with open(checklist_path, 'r') as file:
            checklist = json.load(file)

        mapping_list = []
        for item in checklist:
            if len(item['checklist']) > 0:
                original_checklist_map = {item2['short_title']: item2['action_item'] for item2 in item['checklist']}
                mapping_list.append(original_checklist_map)
            else:
                mapping_list.append({})

        with open(os.path.join(directory_path, f'mapping_dicts/{document_id}_mapping_list.json'), 'w') as mapping_file:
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
            with open(os.path.join(directory_path, filename), 'w') as file:
                json.dump(results, file, indent=4)

        save_results(span_results, f'span_results/{self.llm_type}_{document_id}_results_span.json')
        save_results(steps_results, f'step_results/{self.llm_type}_{document_id}_results_steps.json')

        self.combine_results(span_results, steps_results, mapping_list, directory_path, self.llm_type, document_id)
