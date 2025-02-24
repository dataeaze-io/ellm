
import json
import re
import argparse
import copy
from dynaconf import Dynaconf
from backend.core.handler import generator_handler
from tqdm import tqdm

import time


class LazyDecoder(json.JSONDecoder):
    def decode(self, s, **kwargs):
        try:
            regex_replacements = [
                # Remove trailing commas before closing brackets
                (re.compile(r',(\s*])'), r'\1'),

                # Convert LaTeX percentage uncertainty notation
                (re.compile(r'\$\\pm([0-9]+)\\ \\%\$'), r'±\1 %'),
                (re.compile(r'\$±([0-9]+) %\$'), r'±\1 %'),

                # Remove LaTeX math delimiters ($...$) while keeping the content
                (re.compile(r'\$(.*?)\$'), r'\1'),

                # Remove LaTeX commands with braces, keeping content inside
                (re.compile(r'\\[a-zA-Z]+\s*{([^{}]*)}'), r'\1'),

                # Remove standalone LaTeX commands like \alpha, \beta, \sf, etc.
                (re.compile(r'\\[a-zA-Z]+\b'), ''),

                # Remove extra line breaks
                (re.compile(r'\s*\n\s*'), ' '),
            ]


            # Apply all regex replacements
            for regex, replacement in regex_replacements:
                s = regex.sub(replacement, s)
            s = s.replace(r"\\%", "%")
            s = re.sub(r'\\.', '', s)
            return super().decode(s, **kwargs)
        except json.JSONDecodeError as e:
            print(f"JSON Decode Error: {e}")
            print("Modified JSON String:", s)
            raise



class ChecklistGenerator:
    def __init__(self, checklist_prompt_template, checklist_system_prompt, 
                 span_prompt_template, span_system_prompt, steps_prompt_template, steps_system_prompt):
        
        self.checklist_prompt_template = checklist_prompt_template
        self.checklist_system_prompt = checklist_system_prompt

        self.span_system_prompt = span_system_prompt
        self.span_prompt_template = span_prompt_template

        self.steps_system_prompt = steps_system_prompt
        self.steps_prompt_template = steps_prompt_template

        self.input_tokens = 0
        self.output_tokens = 0

    def _extract_text_after_marker(self, text, marker="### TEXT:"):
        """
        Extracts everything after the given marker from the input text.
        """
        match = re.search(rf'{re.escape(marker)}\s*(.*)', text, re.DOTALL)
        return match.group(1) if match else ""

    def _extract_json(self, output):
        start_markers = ["```json:", "```json", "```", "###"]
        end_marker = "```"

        for start_marker in start_markers:
            if start_marker == "###":
                end_marker = "###"
            start_index = output.lower().find(start_marker)
            if start_index != -1:
                start_index += len(start_marker)
                content_after_start = output[start_index:]
                end_index = content_after_start.find(end_marker)
                if end_index != -1:
                    return content_after_start[:end_index].strip()

        return output
    

    def _generate_json_response(self, system_prompt, user_prompt, generators, task):

        generator = generators.get(task) if isinstance(generators, dict) else generators
        if generator is None:
            raise ValueError(f"No generator found for task: {task}")

        if system_prompt:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},]
        else:
            messages = [
                {"role": "user", "content": user_prompt},]
        entry_start = time.perf_counter()
        response = generator.generate_response(messages, with_metadata = True)
        entry_stop = time.perf_counter()
        entry_time_taken = entry_stop - entry_start
        response_content = response.content
        response_input_tokens = response.response_metadata.get('token_usage',{}).get('prompt_tokens',0)
        response_output_tokens = response.response_metadata.get('token_usage',{}).get('completion_tokens',0)
        try:
            return json.loads(self._extract_json(response_content), cls=LazyDecoder, strict = False), response_input_tokens, response_output_tokens, entry_time_taken
        except Exception as e:
            print(response_content)
            return None, response_input_tokens, response_output_tokens, entry_time_taken

    def _combine_results(self, span_results, steps_results, checklist_result):
        results_copy = copy.deepcopy(checklist_result)
        
        span_mapping = {item['short_title']: item['text_span'] for item in span_results['checklist']} if span_results else {}
        steps_mapping = {item['short_title']: item['steps_required'] for item in steps_results['checklist']} if steps_results else {}
        
        for entry in results_copy['checklist']:
            short_title = entry['short_title']
            entry['text_span'] = span_mapping.get(short_title, "Could not extract text span")
            entry['steps'] = steps_mapping.get(short_title, [])
        
        return results_copy
    

    def create_jsonl_from_sections(self, sections, output_file):
        with open(output_file, "a") as file:
            for section in sections:
                file.write(json.dumps({
                    "section_text": section,
                }) + "\n")

    def generate_checklist_items(self, input_jsonl, output_jsonl, checklist_type, generators):
        with open(input_jsonl, "r") as file:
            data = [json.loads(line) for line in file]

        with open(output_jsonl, "a") as file:
            for entry in tqdm(data):
                
                section_text = entry.get('section_text')

                if section_text is None:
                    raise ValueError(f"Can only create gold checklist if sections are provided.")


                checklist_prompt = self.checklist_prompt_template.format(context = section_text)
                gold_checklist = entry.get('gold_response', None)

                if checklist_type == 'predicted' and gold_checklist is None:
                    raise ValueError(f"Can only create predictions if gold checklist is present")
                
                elif checklist_type == 'gold' and gold_checklist is not None:
                    file.write(json.dumps(entry) + "\n")
                
                else:
                    checklist, checklist_input_tokens, checklist_output_tokens, checklist_time = self._generate_json_response(self.checklist_system_prompt, checklist_prompt, generators, "checklist")
                    if checklist_type == 'gold':
                        if checklist is None:
                            raise ValueError(f"Error generating checklist for {checklist_type} checklist.")
                        
                        if len(checklist['checklist']) > 0:
                        
                            span_prompt = self.span_prompt_template.format(context=section_text, checklist=json.dumps(checklist['checklist'], indent=2))
                            steps_prompt = self.steps_prompt_template.format(context=section_text, checklist=json.dumps(checklist['checklist'], indent=2))

                            span_results, span_input_tokens, span_output_tokens, span_time = self._generate_json_response(self.span_system_prompt, span_prompt, generators, "span")
                            steps_results, steps_input_tokens, steps_output_tokens, steps_time = self._generate_json_response(self.steps_system_prompt, steps_prompt, generators, "steps")
                            final_results = self._combine_results(span_results, steps_results, checklist)
                            entry_input_tokens = checklist_input_tokens + span_input_tokens + steps_input_tokens
                            entry_output_tokens = checklist_output_tokens + span_output_tokens + steps_output_tokens
                            entry_time_taken = checklist_time + span_time + steps_time
                        else:
                            final_results = {"checklist": []}
                            entry_input_tokens = checklist_input_tokens
                            entry_output_tokens = checklist_output_tokens
                            entry_time_taken = checklist_time
                    
                        eval_dataset = {"gold_response":final_results,
                                        "section_text":section_text,
                                        "gold_token_count":{"input":entry_input_tokens, "output":entry_output_tokens},
                                        "gold_time_taken":entry_time_taken
                                        }
                    
                    if checklist_type == 'predicted':
                        gold_checklist_items = {"checklist":[{key: d[key] for key in ['short_title', 'action_item']} for d in gold_checklist['checklist']]}
                        if len(gold_checklist_items["checklist"]) > 0:
                            span_prompt = self.span_prompt_template.format(context=section_text, checklist=json.dumps(gold_checklist_items["checklist"], indent=2))
                            steps_prompt = self.steps_prompt_template.format(context=section_text, checklist=json.dumps(gold_checklist_items["checklist"], indent=2))
                            span_results, span_input_tokens, span_output_tokens, span_time = self._generate_json_response(self.span_system_prompt, span_prompt, generators, "span")
                            steps_results, steps_input_tokens, steps_output_tokens, steps_time = self._generate_json_response(self.steps_system_prompt, steps_prompt, generators, "steps")
                            final_results = self._combine_results(span_results, steps_results, gold_checklist_items)
                            entry_input_tokens = checklist_input_tokens + span_input_tokens + steps_input_tokens
                            entry_output_tokens = checklist_output_tokens + span_output_tokens + steps_output_tokens
                            entry_time_taken = checklist_time + span_time + steps_time
                        else:
                            final_results = {"checklist": []}
                            entry_input_tokens = checklist_input_tokens
                            entry_output_tokens = checklist_output_tokens
                            entry_time_taken = checklist_time

                        eval_dataset = {"gold_response":gold_checklist,
                                        "predicted_response":{"action_items":checklist, "steps_and_span":final_results},
                                        "section_text":section_text,
                                        "gold_token_count":{"input":entry.get('gold_token_count',{}).get('input',0), "output":entry.get('gold_token_count',{}).get('output',0)},
                                        "gold_time_taken":entry.get('gold_time_taken',0),
                                        "predicted_token_count":{"input":entry_input_tokens, "output":entry_output_tokens},
                                        "predicted_time_taken":entry_time_taken
                                        }
                    self.input_tokens += entry_input_tokens
                    self.output_tokens += entry_output_tokens
                    file.write(json.dumps(eval_dataset) + "\n")

        return self.input_tokens, self.output_tokens
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-t", "--task", choices=["gold", "predicted"], required=True, help="Task to perform")
    parser.add_argument("--input_jsonl", required=True, help="Input JSONL file path")
    parser.add_argument("--output_jsonl", required=True, help="Output JSONL file path")
    parser.add_argument("-m", "--model_type", choices=["regllm", "phi_base_model", "gpt4o", "deepseek_v3"], required=True, help="The generator model to use" )
    parser.add_argument("-c", "--config", required=True, help="Path to the config file")
    parser.add_argument("-s", "--secret_config", required=False, help="Path to the secret config file")
    args = parser.parse_args()
    
    checklist_system_prompt = """
    You are an expert at generating Audit checklists
    """
   
    checklist_prompt_template = """
    ### BACKGROUND
    An auditor is supposed to verify compliance with rules, terms, conditions and policies stated in the given text. 

    ### TASK
    Generate an audit checklist from the given text to help an auditor do the same. 

    ### INSTRUCTIONS
    - If the text provided is part of the periliminary or inroduction of a document, return an empty list.
    - Make sure the checklist is very granular and captures all relevant information necessary for auditing processes. 
    - Extract each action item as a seperate entry in the list.
    - The checklist should be so detailed that the auditor does not need to go through the text again.
    - Make sure you extract only actions items that are relevant to an auditor who is tasked with ensuring compliance for their organization. 
    - Duties to be performed by Governments, their agencies, or government officials are not relevant to an auditor.
    - If the given chapters/sections do not contain ANY audit-relevant information or actionable items, return an empty list. 
    - Make sure the action items are phrased from the perspective of an auditor, avoid usage of terms like "ensure" and use "review, verify, check" instead.
    - Wrap the JSON response in triple backticks (```)

    ### RESPONSE FORMAT
    {{
        "checklist":[
            {{
                "short_title": "This will be a short title for the action item",
                "action_item": "A detailed description of the action item, what the auditor is supposed to do. Include all the relevant information."
            }}
        ]
    }}
    Text:
    {context}

    """

    span_prompt_template = """
    From the audit checklist items mentioned below, extract the subsection that contains the span of text corresponding to each of these checklist items from the given section provided. Make sure to include the parts that can help you identify the subsection like 1), 2), 3), a), b), c), i), ii), iii) etc. 
    Audit checklist:

    {checklist} 

    Section:

    {context}

    Respond in the following JSON format, wrap the json response in ```json:

    {{
    "checklist": [
            {{
            "short_title":"title of the checklist action item",
            "text_span": "the complete span of text corresponding to the checklist item. It should be a proper sentence."
            }}
        ]
    }}
    """

    steps_system_prompt = """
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

    steps_prompt_template = """
    From the audit checklist items mentioned below, generate a list of steps for each of the checklist item that a compliance officer should take to make sure the checklist points are being complied with. Make sure the action steps are phrased from the perspective of an auditor, avoid usage of terms like "ensure" and use "review, verify, check" instead.
    Audit checklist:

    {checklist} 

    Here is the relevant section from the circular, keep the steps grounded to this:

    {context}

    Respond in the following JSON format, wrap the json response in ```json:

    {{
    "checklist": [
            {{
            "short_title":"title of the action item",
            "steps_required": ['step1','step2',etc]
            }}
        ]
    }}

    """

    litlellm_config = Dynaconf(settings_files = [args.config])

    if args.model_type == "gpt4o":
        azure_config = args.config
        secret_config = args.secret_config

        cfg = Dynaconf(
            settings_files=[azure_config, secret_config]
        )
        generators = generator_handler(cfg)
        
    elif args.model_type == 'regllm':
        checklist_gen = generator_handler(config = litlellm_config, model_name = "regllm_checklist_model")
        audit_steps_gen = generator_handler(config = litlellm_config, model_name = "regllm_audit_model")
        audit_span_gen = generator_handler(config = litlellm_config, model_name = "regllm_span_model")

        generators = {
            "checklist": checklist_gen,
            "steps" : audit_steps_gen,
            "span": audit_span_gen
        }
    
    else:

        generators = generator_handler(config = litlellm_config, model_name = args.model_type)


    checklist_generator = ChecklistGenerator(checklist_prompt_template, checklist_system_prompt, span_prompt_template, None, steps_prompt_template, steps_system_prompt)
    input_tokens, output_tokens = checklist_generator.generate_checklist_items(args.input_jsonl, args.output_jsonl, args.task, generators)
