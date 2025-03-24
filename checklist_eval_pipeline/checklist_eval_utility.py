import re
from collections import Counter
from tqdm import tqdm
import json

import argparse

from rapidfuzz import fuzz

from backend.core.handler import generator_handler
from dynaconf import Dynaconf

class LazyDecoder(json.JSONDecoder):
    def decode(self, s, **kwargs):
        regex_replacements = [
            # Remove trailing commas before closing brackets
            (re.compile(r',(\s*])'), r'\1'),

            # Convert LaTeX percentage uncertainty notation
            (re.compile(r'\$\\pm([0-9]+)\\ \\%\$'), r'±\1 %'),
            (re.compile(r'\$±([0-9]+) %\$'), r'±\1 %'),

            # Remove LaTeX commands with braces, keeping content inside
            (re.compile(r'\\[a-zA-Z]+\s*{([^}]*)}'), r'\1'),

            # Remove standalone LaTeX commands like \alpha, \beta, \sf, etc.
            (re.compile(r'\\[a-zA-Z]+\b'), ''),

            # Remove LaTeX math delimiters ($...$) while keeping the content
            (re.compile(r'\$(.*?)\$'), r'\1'),

            # Remove extra line breaks
            (re.compile(r'\s*\n\s*'), ' '),

            # Fix LaTeX-style percentages and remove all remaining backslashes
            (re.compile(r'\\%'), '%'),
            
            (re.compile(r'\\'), ''),

            # Fix incorrect escape sequences
            (re.compile(r'([^\\])\\([^\\])'), r'\1\\\\\2'),

        ]

        # Apply all regex replacements
        for regex, replacement in regex_replacements:
            s = regex.sub(replacement, s)

        return super().decode(s, **kwargs)

class ChecklistEvaluator:
    def __init__(self, judge_prompt, steps_judge_prompt, generator):
        
        self.judge_prompt = judge_prompt
        self.steps_judge_prompt = steps_judge_prompt

        self.generator = generator
        self.tp = self.fp = self.fn = self.tn = 0 

        self.steps_tp = self.steps_fp = self.steps_fn = self.steps_tn = 0

        self.span_tp = self.span_fp = self.span_fn = self.span_tn = 0

        self.all_judgements = []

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
    
    def _restructure_checklist(self, checklist):
        return {
            item['short_title']: {
                'steps': item['steps'] if 'steps' in item else [],
                'text_span': item['text_span'] if 'text_span' in item else 'NA'
            }
            for item in checklist
        }
    
    def _evaluate_item(self, system_prompt, user_input):
        messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}]
            
        try:
            response = self.generator.generate_response(messages)
            json_response = json.loads(self._extract_json(response), cls=LazyDecoder, strict = False)
            if isinstance(json_response, list):
                json_response = json_response[0]
            return json_response
        except Exception as e:
            print(f"Error processing item: {e}")
            return {"status": "failed"}
        
    def _calculate_metrics(self, tp, fp, fn, tn):
        print("\n")
        print("true positive:", tp)
        print("false positive:", fp)
        print("false negative:", fn)
        print("true negative:", tn)

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

        print("precision:", precision)
        print("recall:", recall)
        print("f1 score:", f1_score)
        print("\n")
    

    def evaluate_checklists(self, input_jsonl, output_file_path):

        with open(input_jsonl, "r") as file:
            data = [json.loads(line) for line in file]

        for entry in tqdm(data):
            steps_judgemets = []
            checklist_judgements = []
            gold_checklist = entry['gold_response']['checklist']
            predicted_checklist_actions = entry['predicted_response']['action_items']['checklist']

            steps_and_span = entry['predicted_response']['steps_and_span']['checklist']
            
            action_item_list = [action['action_item'] for action in predicted_checklist_actions]
            gold_action_item_list = [action['action_item'] for action in gold_checklist]

            if not gold_checklist and not steps_and_span:
                self.span_tn += 1
                self.steps_tn += 1

            if not gold_action_item_list and not action_item_list:
                self.tn += 1
                self.all_judgements.append({"checklist_judgments":checklist_judgements,"steps_judgements":steps_judgemets,"verdict":"True Negative"})
            elif not gold_action_item_list and action_item_list:
                self.fp += len(action_item_list)
                self.all_judgements.append({"checklist_judgments":checklist_judgements,"steps_judgements":steps_judgemets,"verdict":"False Positive"})
            elif gold_action_item_list and not action_item_list:
                self.fn += len(gold_action_item_list)

                gold_dict = self._restructure_checklist(gold_checklist)
                predicted_dict = self._restructure_checklist(steps_and_span)

                for key in gold_dict.keys():
                    gold_steps = gold_dict[key]['steps']
                    gold_numbered_list = [f"{index + 1}. {step}" for index, step in enumerate(gold_steps)]
                    gold_steps_str = "\n".join(gold_numbered_list)

                    gold_span = gold_dict[key]['text_span']
                    

                    predicted_steps = predicted_dict[key]['steps']
                    predicted_numbered_list = [f"{index + 1}. {step}" for index, step in enumerate(predicted_steps)] 
                    predicted_steps_str = "\n".join(predicted_numbered_list)

                    predicted_span = predicted_dict[key]['text_span']

                    json_response_steps = self._evaluate_item(self.steps_judge_prompt, "Gold standard steps:\n" + gold_steps_str + "\n\nGenerated steps:\n" + predicted_steps_str)

                    json_response_steps['generated_steps'] = predicted_steps
                    json_response_steps['gold_steps'] = gold_steps

                    if json_response_steps.get('status','').strip().lower() == 'pass':
                        self.steps_tp += 1
                    else:
                        self.steps_fn += 1

                    if predicted_span.lower().strip() in gold_span.lower().strip() or gold_span.lower().strip() in predicted_span.lower().strip():
                        self.span_tp += 1
                    elif fuzz.ratio(predicted_span, gold_span) >= 0.90:
                        self.span_tp += 1
                    else:
                        self.span_fn += 1
                    
                    steps_judgemets.append(json_response_steps)
                
                self.all_judgements.append({"checklist_judgments":checklist_judgements,"steps_judgements":steps_judgemets, "verdict":"False Negative"})

            elif gold_action_item_list and action_item_list:

                gold_dict = self._restructure_checklist(gold_checklist)
                predicted_dict = self._restructure_checklist(steps_and_span)

                for key in gold_dict.keys():

                    gold_steps = gold_dict[key]['steps']
                    gold_numbered_list = [f"{index + 1}. {step}" for index, step in enumerate(gold_steps)]
                    gold_steps_str = "\n".join(gold_numbered_list)

                    gold_span = gold_dict[key]['text_span']
                    

                    predicted_steps = predicted_dict[key]['steps']
                    predicted_numbered_list = [f"{index + 1}. {step}" for index, step in enumerate(predicted_steps)] 
                    predicted_steps_str = "\n".join(predicted_numbered_list)

                    predicted_span = predicted_dict[key]['text_span']

                    json_response_steps = self._evaluate_item(self.steps_judge_prompt, "Gold standard steps:\n" + gold_steps_str + "\n\nGenerated steps:\n" + predicted_steps_str)

                    json_response_steps['generated_steps'] = predicted_steps
                    json_response_steps['gold_steps'] = gold_steps

                    if json_response_steps.get('status','').strip().lower() == 'pass':
                        self.steps_tp += 1
                    else:
                        self.steps_fn += 1


                    if predicted_span.lower().strip() in gold_span.lower().strip() or gold_span.lower().strip() in predicted_span.lower().strip():
                        self.span_tp += 1
                    elif fuzz.ratio(predicted_span, gold_span) >= 0.90:
                        self.span_tp += 1
                    else:
                        self.span_fn += 1
                    steps_judgemets.append(json_response_steps)

                for item in gold_action_item_list:
                    checklist_json_response = self._evaluate_item(self.judge_prompt, "Expert checklist item:\n" + item + "\n\nGenerated checklist:\n" + "\n".join(action_item_list))

                    if checklist_json_response.get('status', '').strip().lower() == 'covered':

                        self.tp += 1
                    else:
                        self.fn += 1
                    checklist_judgements.append(checklist_json_response)
                self.all_judgements.append({"checklist_judgments":checklist_judgements,"steps_judgements":steps_judgemets, "verdict":"True Positive"})
            
            with open(output_file_path, 'w') as file:
                json.dump(self.all_judgements, file, indent=4)
        
        self._calculate_metrics(self.tp, self.fp, self.fn, self.tn)

        print("Steps metrics")

        self._calculate_metrics(self.steps_tp, self.steps_fp, self.steps_fn, self.steps_tn)

        print("Span metrics")

        self._calculate_metrics(self.span_tp, self.span_fp, self.span_fn, self.span_tn)
        

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input_jsonl", required=True, help="Input JSONL file path")
    parser.add_argument("--output_path", required=True, help="Output JSON file path")
    parser.add_argument("-m", "--model_type", choices=["phi_base_model", "gpt4o", "deepseek_v3"], required=True, help="The generator model to use" )
    parser.add_argument("-c", "--config", required=True, help="Path to the config file")
    parser.add_argument("-s", "--secret_config", required=False, help="Path to the secret config file")
    args = parser.parse_args()
    

    litlellm_config = Dynaconf(settings_files = [args.config])

    if args.model_type == "gpt4o":
        azure_config = args.config
        secret_config = args.secret_config

        cfg = Dynaconf(
            settings_files=[azure_config, secret_config]
        )
        generator = generator_handler(cfg)
    
    else:
        generator = generator_handler(config = litlellm_config, model_name = args.model_type)

    judge_prompt = """
    Compare an expert checklist point with a generated checklist and determine if the generated checklist captures the same information, providing detailed reasoning and structured JSON output.

    Guidelines for Comparison
    
    - Content Equivalence: Ensure the expert checklist point is covered in the generated checklist, either as individual points, combined points, or split across multiple points.
    - Information Retention: Verify that the content of the expert checklist item is conveyed in the generated checklist without assuming any information is already understood or obvious.
    - Reasoning for Coverage: Provide clear reasoning to understand if the generated checklist matches the expert checklist, including any additional information or context that supports the match.

    Steps
    
    1. Identify Points: Compare each expert checklist point with the points in the generated checklist.
    2. Analyze Coverage: Determine if the generated checklist point(s) convey the same information as the expert point.
        - Check for direct matches, paraphrased matches, combined points, or split points.
        - Ensure no critical information from the expert point is omitted.
    3. Provide Reasoning: Clearly explain why the generated checklist point(s) do or do not match the expert point.
    4. Determine Status: Assign a status of "Covered" if the expert point is adequately represented in the generated checklist, or "Not Covered" if it is not.

    OUTPUT FORMAT 

    ```
    {
    "expert_point": "The expert checklist point.",
    "generated_point": "A list of the generated checklist point(s).",
    "reasoning": "The reasoning behind how you determined if the generated checklist point contains the expert point.",
    "status": "Covered" or "Not Covered"
    }
    ```
    """


    steps_judge_prompt = """
    Compare a list of steps that are the gold standard with a list of steps generated by an LLM and decide if the generated steps at the very minimum contain the same information as the gold standard. Additional information in the generated steps is acceptable. Understand that these steps are subjective and evaluate accordingly.

    Steps
    
    Read and understand the gold standard steps.
    Read and understand the generated steps.
    Compare the generated steps with the gold standard steps to identify if all the information from the gold standard is present in the generated steps.
    Determine if the generated steps contain the same information as the gold standard steps, regardless of additional information.
    Document your reasoning and conclude with a status of "pass" or "fail".


    OUTPUT FORMAT.

    ```
    {
    "reasoning":"The reasoning which will help you decide whether the generated steps contains the same information as the gold standard steps.",
    "status":"pass or fail"
    }
    ```

    """

    checklist_evals = ChecklistEvaluator(judge_prompt, steps_judge_prompt, generator)

    checklist_evals.evaluate_checklists(args.input_jsonl, args.output_path)

