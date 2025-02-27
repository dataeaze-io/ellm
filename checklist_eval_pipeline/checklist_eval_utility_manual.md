# **Overview**

The `ChecklistEvaluator` script is takes the final output JSONL file from the `ChecklistGenerator` class and calculates the TP, TN, FP, FN for action items, steps and spans. The judgements are stored in an output JSON file

## **Features**

- **Detailed Metrics**: Calculates precision, recall, and F1 scores for overall checklist items, steps, and spans.
- **Judge Responses**: Stores the judge responses for further evaluation.

## **Dependencies**

Ensure the following Python packages are installed:

```bash
pip install re tqdm json argparse rapidfuzz dynaconf litellm[proxy]
```

## **Components**

### **1. `LazyDecoder` Class**

- A custom JSON decoder that cleans up JSON strings by removing LaTeX formatting and extra line breaks before parsing.
- Handles errors gracefully and logs any malformed JSON content.

### **2. `ChecklistEvaluator` Class**

Manages the evaluation process of generated checklists against gold standards.

### **Key Methods:**

- **`_extract_json(output)`**: Extracts JSON content from a given string.
- **`_restructure_checklist(checklist)`**: Converts a checklist into a dictionary format for easier comparison.
- **`_evaluate_item(system_prompt, user_input)`**: Evaluates the entry based on provided prompts.
- **`_calculate_metrics(tp, fp, fn, tn)`**: Computes and displays precision, recall, and F1 scores.
- **`evaluate_checklists(input_jsonl, output_file_path)`**: Processes the input JSONL file and outputs evaluation results.

## Evaluation Process:

The action items and steps are evaluated using LLM as a judge.

Span evaluation is conducted using string matching and Fuzzy string match scores.

## **Usage**

| **Argument** | **Description** | **Required** |
| --- | --- | --- |
| `--input_jsonl` | Path to the input JSONL file containing the checklists to be evaluated | Yes |
| `--output_path` | Path to save the output JSON file with evaluation results | Yes |
| `-m`,`--model_type` | Specifies the generator model to use (`phi_base_model`,`gpt4o`,`deepseek_v3`) | Yes |
| `-c`,`--config` | Path to the main configuration file | Yes |
| `-s`,`--secret_config` | Path to the secret configuration file | No |

### **Example Usage**

```bash
python checklist_eval_pipeline.checklist_eval_utility --input_jsonl path/to/input.jsonl --output_path path/to/output.json -m gpt4o -c path/to/config.yaml -s path/to/secret_config.yaml
```

### [**Input JSONL Format**](https://drive.google.com/file/d/1Lb6KX7fJqvI1tU2aAlgmdjnDDe9Q3N4K/view?usp=sharing)

Each line in the input JSONL file should be a JSON object with the following structure:

```json
{
    "gold_response": { "checklist": [{ ... }] },
    "predicted_response": {
        "action_items": { "checklist": [{ ... }] },
        "steps_and_span": { "checklist": [{ ... }] }
    },
    "section_text": "...",
    "gold_token_count": { "input": "...", "output": "..." },
    "gold_time_taken": "...",
    "predicted_token_count": { "input": "...", "output": "..." },
    "predicted_time_taken": "..."
}
```

### [**Output JSON Format**](https://drive.google.com/file/d/10EIUNW02PO94674JN8I0VF7Z2YERRaN-/view?usp=sharing)

The output JSON file will contain a list of evaluation results for each entry, structured as follows:

```json
[
    {
        "checklist_judgments": [
            {
                "expert_point": "Expert checklist item",
                "generated_point": [
                    "Generated checklist item(s)"
                ],
                "reasoning": "Detailed reasoning for the judgment",
                "status": "Covered"
            }
        ],
        "steps_judgments": [
            {
                "reasoning": "Detailed reasoning for steps evaluation",
                "status": "pass"
            }
        ],
        "verdict": "True Positive"
    }
]
```

## Model Handling

- The script initializes AI models via `generator_handler`.
- Different models are used based on the `-model_type` argument.
- Supported models:
    - `gpt4o`: Uses Azure OpenAI configuration.
    - `regllm`: Uses specific models for checklist, span, and steps.
    - Other models: Models configured via litellm