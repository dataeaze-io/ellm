## Overview

This `ChecklistGenerator` is designed to generate audit checklists based on input section texts. It processes JSONL files and extracts checklist items, text spans, and required steps. The script supports both gold-standard checklist generation and predicted checklist generation.

## Features

- Supports multiple generator models, including GPT-4o, RegLLM, and other custom models.
- Outputs results in a structured JSONL format.
- Tracks token usage and time taken for processing.

## Dependencies

Ensure the following dependencies are installed before running the script:

```
pip install dynaconf tqdm json argparse re copy litellm[proxy]
```

## Start LiteLLM

litellm --config litellm_server_config.yml

## Components

### 1. `LazyDecoder` Class

- A custom JSON decoder that cleans up JSON strings by removing LaTeX formatting and extra line breaks before parsing.
- Handles errors gracefully and logs any malformed JSON content.

### 2. `ChecklistGenerator` Class

- Manages the process of generating checklist items, text spans, and steps.
- Key Methods:
    - `_extract_text_after_marker(text, marker)` → Extracts text after a given marker.
    - `_extract_json(output)` → Extracts JSON content from a response.
    - `_generate_json_response(system_prompt, user_prompt, generators, task)` → Generates a response from an AI model.
    - `_combine_results(span_results, steps_results, checklist_result)` → Merges generated span and steps with the checklist.
    - `create_jsonl_from_sections(sections, output_file)` → Converts section texts into JSONL format required for processing.
    - `generate_checklist_items(input_jsonl, output_jsonl, checklist_type, generators)` → Main function for generating checklists.

## Usage

### Example

```
python -m checklist_eval_pipeline.checklist_gen_utility -t gold --input_jsonl input.jsonl --output_jsonl output.jsonl -m regllm -c config.yaml
```

### Command-Line Arguments

| Argument | Description |
| --- | --- |
| `-t`, `--task` | Task type: `gold` or `predicted` . |
| `--input_jsonl` | Path to the input JSONL file. |
| `--output_jsonl` | Path to the output JSONL file. |
| `-m`, `--model_type` | Model type to use (e.g., `gpt4o`, `regllm`, `phi_base_model`). |
| `-c`, `--config` | Path to the main configuration file. |
| `-s`, `--secret_config` | (Optional) Path to a secret configuration file.  |

## Config Templates

For gpt4o -  Config and secret config we use in prod

For Regllm and models accessed though Litellm:

[Litellm Config](https://drive.google.com/file/d/1LFPq3A8zMRgwfD-s3qWTVtAjoTmRVQmt/view?usp=sharing)

[Main Config](https://drive.google.com/file/d/1ucubW2DY9ZCDF2FczyhN0FxsdxWI8QWf/view?usp=sharing)

### Example of Input and output JSONL Formats

### Creating gold dataset

[Input:](https://drive.google.com/file/d/1-k6XLtKYJG5-MUbKh87U6ecu32sBJZ0T/view?usp=sharing) 

```json
{"section_text": "..."}
.
.
.
```

[Output:](https://drive.google.com/file/d/1FhzZk95c-WKSHi44stwga-frbKyf8vhi/view?usp=sharing)

```json
{
    "gold_response": { 
        "checklist": [{ 
            "short_title": "...", 
            "action_item": "...", 
            "text_span": "...", 
            "steps": ["...", "..."] 
        }] 
    },
    "section_text": "...",
    "gold_token_count": { "input": "...", "output": "..." },
    "gold_time_taken": "..."
}
.
.
.
```

### Appending to gold dataset.

[Input:](https://drive.google.com/file/d/1Uv9kP-plVhTJh3dvyUZXsS2XUvFOgWTn/view?usp=sharing)

```json

{
    "gold_response": { 
        "checklist": [{ 
            "short_title": "...", 
            "action_item": "...", 
            "text_span": "...", 
            "steps": ["...", "..."] 
        }] 
    },
    "section_text": "...",
    "gold_token_count": { "input": "...", "output": "..." },
    "gold_time_taken": "..."
}

.
.
.
{"section_text": "..."}
.
.
.
```

[Output:](https://drive.google.com/file/d/16jzN_YJoj0IJk3OlRqPasInwbUFw6BE1/view?usp=sharing)

```json
{
    "gold_response": { 
        "checklist": [{ 
            "short_title": "...", 
            "action_item": "...", 
            "text_span": "...", 
            "steps": ["...", "..."] 
        }] 
    },
    "section_text": "...",
    "gold_token_count": { "input": "...", "output": "..." },
    "gold_time_taken": "..."
}
.
.
.
```

### Generating Predicted dataset:

[Input:](https://drive.google.com/file/d/17CD0JZxnh5MhBgXKrQ5tuzrmwLt7gi60/view?usp=sharing)

```json
{
    "gold_response": { 
        "checklist": [{ 
            "short_title": "...", 
            "action_item": "...", 
            "text_span": "...", 
            "steps": ["...", "..."] 
        }] 
    },
    "section_text": "...",
    "gold_token_count": { "input": "...", "output": "..." },
    "gold_time_taken": "..."
}
.
.
.
```

[Output:](https://drive.google.com/file/d/1fNOpjrTMPOr-Fyud2uqTsoEL5Ifu8X5Y/view?usp=sharing)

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

## Model Handling

- The script initializes AI models via `generator_handler`.
- Different models are used based on the `-model_type` argument.
- Supported models:
    - `gpt4o`: Uses Azure OpenAI configuration.
    - `regllm`: Uses specific models for checklist, span, and steps.
    - Other models: Models configured via litellm