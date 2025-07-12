import json
import inspect
import multiprocessing
import os
import re
import time
import traceback
from collections import defaultdict
from datetime import datetime
from itertools import chain

import datasets
from typing import Union
import pytz
import requests
import torch
from torch.utils.data import DataLoader
from transformers import (
    AutoConfig,
    AutoModelForCausalLM,
    AutoTokenizer,
    default_data_collator,
)

import litellm

# timer class
class LocalTimer:
    def __init__(self, device: torch.device):
        if device.type == "cpu":
            self.synchronize = lambda: torch.cpu.synchronize(device=device)
        elif device.type == "cuda":
            self.synchronize = lambda: torch.cuda.synchronize(device=device)
        self.measurements = []
        self.start_time = None

    def __enter__(self):
        self.synchronize()
        self.start_time = time.perf_counter()
        return self

    def __exit__(self, type, value, traceback):
        if traceback is None:
            self.synchronize()
            end_time = time.perf_counter()
            self.measurements.append(end_time - self.start_time)
        self.start_time = None

    def avg_elapsed_ms(self):
        return 1000 * (sum(self.measurements) / len(self.measurements))

    def reset(self):
        self.measurements = []
        self.start_time = None



# azure generator 
class LiteLLMGenerator:
    def __init__(self,model, api_base, api_version, api_key):
        self.model = model
        self.api_base = api_base
        self.api_version = api_version 
        self.api_key = api_key 
    def generate(self, messages):
        response = litellm.completion(
            model = self.model,
            api_base = self.api_base, 
            api_version = self.api_version,
            api_key = self.api_key,
            messages = messages
        )
        try:
            tokens_used = response.json()["usage"]["total_tokens"]
            res = response.json()["choices"][0]["message"]["content"]
            return res, tokens_used
            # return dict(id = id, messages = messages, status_code = response.status_code, ip = self.ip, timestamp = timestamp)
        except Exception as e:
            print(f"Error in generate function of LiteLLMGenerator: {e}")
            return None, None

# generator class
class Generator:
    def __init__(
        self,
        api_key,
        model,
        base_url,
        temperature,
        max_completion_tokens,
        seed,
        top_p,
        stream=False,
    ):
        self.limits = {
            "requests": {"minute": (30 - 5), "hour": (900 - 5), "day": 14400},
            "tokens": {
                "minute": (60000 - 4000),
                "hour": (1000000 - 4000),
                "day": 1000000,
            },
        }
        self.usage = defaultdict(
            lambda: defaultdict(int)
        )  # usage["requests"]["minute"]
        self.last_reset_time = {
            "minute": time.time(),
            "hour": time.time(),
            "day": time.time(),
        }
        self.api_key = api_key
        self.model = model
        self.base_url = base_url
        self.temperature = temperature
        self.max_completion_tokens = max_completion_tokens
        self.seed = seed
        self.top_p = top_p
        self.stream = stream
        self.tokens = 0
        self.discontinue = False

    def reset_counters(self):
        current_time = time.time()
        for period, interval in [("minute", 60), ("hour", 3600), ("day", 86400)]:
            if current_time - self.last_reset_time[period] >= interval:
                self.usage["requests"][period] = 0
                self.usage["tokens"][period] = 0
                self.last_reset_time[period] = current_time
        # print("Counters reset for all periods.")

    def wait_for_reset(self, period, limit_type):
        current_time = time.time()
        interval = {"minute": 60, "hour": 3600, "day": 86400}[period]
        time_to_wait = interval - (current_time - self.last_reset_time[period])
        if time_to_wait > 0:
            # print( f"{limit_type.capitalize()} limit exceeded for {period}. Waiting for {time_to_wait:.2f} seconds to reset...")
            while time_to_wait > 0:
                # print(f"Time remaining for {period} reset: {time_to_wait:.2f} seconds")
                time.sleep(min(60, time_to_wait))
                time_to_wait = interval - (time.time() - self.last_reset_time[period])
        # print(f"{period.capitalize()} {limit_type} limit has been reset.")
        self.reset_counters()

    def check_and_update_usage(self, tokens_used):
        for period in ["minute", "hour", "day"]:
            period_usage_requests = self.usage["requests"][period]
            period_limit_requests = self.limits["requests"][period]
            period_usage_tokens = self.usage["tokens"][period]
            period_limit_tokens = self.limits["tokens"][period]

            if period_usage_requests >= period_limit_requests:
                if period in ["hour", "day"]:
                    self.discontinue = True
                    return
                self.wait_for_reset(period, "request")

            if (period_usage_tokens + tokens_used) > period_limit_tokens:
                if period in ["hour", "day"]:
                    self.discontinue = True
                    return
                self.wait_for_reset(period, "token")

            self.usage["requests"][period] += 1
            self.usage["tokens"][period] += tokens_used

        # print(f"Usage so far for node with api key: {self.api_key}")
        # for period in ["minute", "hour", "day"]:
        #     print(f"{period.capitalize()}:", end=" ")
        #     print(f"Tokens: {self.usage['tokens'][period]}", end=" ")
        #     print(f"Requests: {self.usage['requests'][period]}", end="\n")

    def generate(self, messages: list):
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + self.api_key,
        }

        json_data = {
            "model": self.model,
            "stream": self.stream,
            "messages": messages,
            "temperature": self.temperature,
            "max_completion_tokens": self.max_completion_tokens,
            "seed": self.seed,
            "top_p": self.top_p,
        }

        # self.check_and_update_usage(tokens_used = tokens)
        if not self.discontinue:
            response = requests.post(self.base_url, headers=headers, json=json_data)
        else:
            # print("Hour/Day limit reached, discontinuing ....")
            return None

        if response.status_code == 200:
            tokens_used = response.json()["usage"]["total_tokens"]
            self.check_and_update_usage(tokens_used=tokens_used)
            res = response.json()["choices"][0]["message"]["content"]
            dic = dict(role="assistant", content=res)
            messages.append(dic)
            indian_timezone = pytz.timezone("Asia/Kolkata")
            indian_time = datetime.now(indian_timezone)
            timestamp = indian_time.strftime("%Y%m%d%H%M%S")
            return dic["content"], tokens_used
            # return dict(id = id, messages = messages, status_code = response.status_code, ip = self.ip, timestamp = timestamp)
        else:
            indian_timezone = pytz.timezone("Asia/Kolkata")
            indian_time = datetime.now(indian_timezone)
            timestamp = indian_time.strftime("%Y%m%d%H%M%S")
            dic = dict(
                id=id,
                status_code=response.status_code,
                reason=response.reason,
                timestamp=timestamp,
            )
            return None, None


class LazyDecoder(json.JSONDecoder):
    def decode(self, s, **kwargs):
        regex_replacements = [
            (re.compile(r"([^\\])\\([^\\])"), r"\1\\\\\2"),
            (re.compile(r",(\s*])"), r"\1"),
            (re.compile(r"\$\\pm([0-9]+)\\ \\%\$"), r"±\1 %"),
            (re.compile(r"\$±([0-9]+) %\$"), r"±\1 %"),
        ]
        for regex, replacement in regex_replacements:
            s = regex.sub(replacement, s)
        return super().decode(s, **kwargs)


def extract_json(output):
    """Extract JSON content from model output enclosed in code blocks."""
    start_markers = ["```json", "```"]
    end_marker = "```"

    for start_marker in start_markers:
        start_index = output.lower().find(start_marker)
        if start_index != -1:
            start_index += len(start_marker)
            content_after_start = output[start_index:]
            end_index = content_after_start.find(end_marker)
            if end_index != -1:
                return content_after_start[:end_index].strip()
    return output


def evaluate_checklist(
    generator,
    gold_checklist: list[dict],
    pred_checklist: Union[list[dict], None],
    judge_prompt,
    output_file_path,
):
    """Compare gold and predicted results, compute metrics, and save judgments."""

    if pred_checklist is None: 
        return None

    pred_len = len(pred_checklist)
    gold_len = len(gold_checklist)
    tp, fp, tn, fn, toks = 0, 0, 0, 0, 0

    all_judgements = []
    gold_checklist_points = [action["action_item"] for action in gold_checklist]
    pred_checklist_points = [action["action_item"] for action in pred_checklist]

    # Handle different cases
    if gold_len == 0 and pred_len == 0:
        tn += 1
    elif gold_len == 0 and pred_len != 0:
        fp += len(pred_checklist_points)
    elif gold_len != 0  and pred_len == 0:
        fn += len(gold_checklist_points)
    elif gold_len !=0 and pred_len != 0:
        for item in gold_checklist_points:
            messages = [
                {
                    "role": "system",
                    "content": judge_prompt,
                },
                {
                    "role": "user",
                    "content": "Expert checklist item:\n"
                    + item
                    + "\n\nGenerated checklist:\n"
                    + "\n".join(pred_checklist_points),
                },
            ]
            try:
                response, tokens = generator.generate(messages)
                # import code; code.interact(local = locals(), banner="Inside `evaluate_checklist`")
                if response and tokens:
                    json_response = json.loads(
                        extract_json(response), cls=LazyDecoder, strict=False
                    )
                    if json_response.get("status").strip().lower() == "covered":
                        tp += 1
                    else:
                        fn += 1
                    toks += tokens
                else:
                    json_response = {
                    "status": "FAILED",
                    "expert_point": item,
                    "reason": "api failed"}
            except Exception:
                reason = traceback.format_exc()
                # print(f"Failed with error: {e}")
                # import code; code.interact(local = locals(), banner="Inside `evaluate_checklist`")
                json_response = {
                    "status": "FAILED",
                    "expert_point": item,
                    "reason": reason,
                }
            all_judgements.append(json_response)
    # with open(output_file_path, "w") as file:
    #     json.dump(all_judgements, file, indent=4)

    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn, "all_judgements": all_judgements, "tokens_used" : toks}


# generator = object
# gold_result = [{}]  # should be a list of jsons with keys chapter_name and checklist.
# llm_result = [{}]  # should be a list of jsons with keys chapter_name and checklist.
judge_prompt = """
Compare an checklist point created by an expert with a generated checklist and identify if the generated checklist captures the same information. If it does, provide a structured JSON output that captures this information along with the reasoning.

Guidelines for Comparison

Content Equivalence: Ensure the expert checklist points is covered in the generated checklist, either as individual points, combined points, or split across multiple points.
Information Retention: Make sure the content of the expert checklist item is somehow conveyed in the generated checklist, but do not assume any information is already understood or obvious.
Reasoning for Coverage: Provide a clear reasoning to understand if the generated checklist matches the expert checklist, including any additional information or context that supports the match.


OUTPUT FORMAT 
```
{
"expert_point": "The expert checklist point.",
"generated_point": "The generated checklist point.",
"reasoning": "The reasoning steps explaining how you determined if the generated checklist point contains the expert point.",
"status": "Covered" or "Not Covered"
}
```
"""


# output_file_path = "test_func.json"
# results = evaluate_results(
#     generator, gold_result, llm_result, judge_prompt, output_file_path
# )
def get_section_text_from_new_prompt(user_prompt):
    section_text_start = user_prompt.find("### TEXT:")
    section_text = user_prompt[section_text_start+12:]
    return section_text

def format_messages_regllm(section_text, tokenizer):
    system_prompt = """You are an expert at creating an audit checklist from a section of a compliance document released by a regulator.\nAn audit checklist is a tool used during the conduct of an audit. Defined broadly, audit is an inspection or a systematic, independent and documented review of an organisation's activities, or management systems.\nA process audit checklist is a list of questions that you can use to evaluate performance across departments and at an organizational level to determine whether processes are functioning effectively.\nGenerate a comprehensive process audit checklist from the given text. Ensure each action item is clear and concise, capturing critical details necessary for auditing processes. If the given chapters/sections do not contain ANY audit-relevant information or actionable items, return an empty list.\nExtract only actions relevant to an auditor. Duties to be performed by Governments are not relevant to an auditor. Extract each action item as a seperate entry in the list. You can return an empty list if you do not find any actions as specified. The action items should be phrased from the perspective of an auditor.\n## Format instructions:\nYour response should contain only the json adhering to the schema given below:\n{\n"$schema": "http://json-schema.org/draft-07/schema#",\n"type": "object",\n"checklist": {\n  "type": "array",\n  "properties": {\n    "action_item": {\n      "type": "string"\n    },\n    "short_title": {\n      "type": "string"\n    }\n  }\n}\n}\nYour response should strictly contain only the json without any preamble or epilogue."""
    user_prompt = "Section text:\n{text}"
    user_prompt = user_prompt.format(text = section_text)
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
        ]
    return messages
    # inps = tokenizer.decode(tokenizer.apply_chat_template(messages, add_generation_prompt = True))

def tokenize_function_infer_regllm(examples, tokenizer):
    tokenizer.pad_token = tokenizer.eos_token
    user_prompts = [i[1]["content"] for i in examples]
    section_texts = [get_section_text_from_new_prompt(i) for i in user_prompts]
    regllm_examples = [format_messages_regllm(i, tokenizer) for i in section_texts]
    # messages = examples["messages"]
    # messages = [i[0:2] for i in messages]
    chat_text = tokenizer.apply_chat_template(
        conversation=regllm_examples,
        tokenize=True,
        add_generation_prompt=True,
        padding=True,
        return_tensors="pt",
    )
    # return tokenizer(return_tensors = "pt", truncation=True, padding = True,max_length= 4)
    return chat_text

def tokenize_function_infer(examples, tokenizer):
    tokenizer.pad_token = tokenizer.eos_token
    # messages = examples["messages"]
    # messages = [i[0:2] for i in messages]
    chat_text = tokenizer.apply_chat_template(
        conversation=examples,
        tokenize=True,
        add_generation_prompt=True,
        padding=True,
        return_tensors="pt",
    )
    # return tokenizer(return_tensors = "pt", truncation=True, padding = True,max_length= 4)
    return chat_text


def get_pred_checklists(messages, tokenizer, model, regllm:bool = False, max_tokens:int = 2048):
    tokenizer.pad_token_id = tokenizer.eos_token_id
    input_messages = [j[0:2] for j in messages]
    if regllm:
        input_tokenized = tokenize_function_infer_regllm(input_messages, tokenizer)
    else:
        input_tokenized = tokenize_function_infer(input_messages, tokenizer)
    model_responses = model.generate(input_tokenized.to(model.device), max_new_tokens=max_tokens)
    start_ind = input_tokenized.shape[1]
    out = model_responses[:, start_ind:]
    responses_decoded = tokenizer.batch_decode(out, skip_special_tokens=True)
    pred_checklists = []
    for i in responses_decoded:
        try:
            pred_checklist = extract_json(i)
            pred_checklist = json.loads(pred_checklist, cls=LazyDecoder, strict=False)
            pred_checklist = pred_checklist["checklist"]
            pred_checklists.append(pred_checklist)
        except Exception as e:
            print(f"pred checklist invalid: {e}")
            pred_checklists.append(None)
    return pred_checklists


def get_gold_checklists(messages):
    gold_checklists = []
    for j in messages:
        try:
            gold_answer = j[2]
            gold_checklist = gold_answer["content"]
            gold_checklist = extract_json(gold_checklist)
            gold_checklist = json.loads(gold_checklist, cls=LazyDecoder, strict=False)
            gold_checklist = gold_checklist["checklist"]
            gold_checklists.append(gold_checklist)
        except Exception:
            # print(e)
            gold_checklists.append(None)
    return gold_checklists


def evaluate_loss(config: AutoConfig, model: AutoModelForCausalLM, eval_dataset: datasets.Dataset, tokenizer: AutoTokenizer, logger, args,):
    model.eval()
    total_loss = 0
    eval_data = _load_and_preprocess_dataset(args, eval_dataset, config, tokenizer)
    eval_loader = DataLoader(dataset=eval_data, batch_size=args.batch_size, shuffle=True, drop_last=True, collate_fn=default_data_collator)
    batches = iter(eval_loader)
    # pbar = tqdm(total=len(eval_loader))

    logger.info(f"num_datapoints: {len(eval_dataset)} | batch_size: {args.batch_size} | num_steps: {len(eval_loader)}")
    log_loss = 0
    for i_step in range(len(eval_loader)):
        t1 = time.perf_counter()
        batch = next(batches)
        batch = {k: v.to(model.device) for k, v in batch.items()}
        with torch.no_grad():
            outputs = model(**batch)
        loss = outputs.loss.item()
        total_loss += loss
        log_loss += loss
        # pbar.update(1)
        t2 = time.perf_counter()
        time_per_step = t2 - t1
        if i_step % args.log_freq == 0:
            avg_log_loss = log_loss / args.log_freq
            logger.info(f"step: {i_step} | loss: {avg_log_loss:.4f} | time_per_step: {time_per_step:.2f}")
            log_loss = 0

    avg_loss = total_loss / len(eval_loader)

    return {"eval/loss": avg_loss}


def evaluate_checklists(
    config: AutoConfig,
    model: AutoModelForCausalLM,
    eval_dataset: datasets.Dataset,
    tokenizer: AutoTokenizer,
    logger,
    args,
):
    model.eval()
    tps = 0
    tns = 0
    fps = 0
    fns = 0
    invalid = 0
    generator = Generator(
        model=args.model,
        api_key=os.environ["LLM_PROVIDER_KEY"],
        base_url=args.base_url,
        temperature=args.temperature,
        max_completion_tokens=args.max_completion_tokens,
        seed=args.seed,
        top_p=args.top_p,
    )
    bs = args.eval_batch_size
    # pbar = tqdm(total=len(eval_dataset), desc="Evaluation")
    logger.info(f"num_datapoints: {len(eval_dataset)} | batch_size: {bs} | num_steps: {len(eval_dataset) // bs}")
    for i in range(0, len(eval_dataset), bs):
        t1 = time.perf_counter()
        batch = eval_dataset[i : i + bs]
        messages = batch["messages"] 
        gold_checklists = get_gold_checklists(messages)
        t2 = time.perf_counter()
        pred_checklists = get_pred_checklists(messages, model=model, tokenizer=tokenizer)
        t3 = time.perf_counter()
        for gold_checklist, pred_checklist in zip(gold_checklists, pred_checklists):
            if gold_checklist is not None and pred_checklist is not None:
                report = evaluate_checklist(
                    generator=generator,
                    pred_checklist=gold_checklist,
                    gold_checklist=pred_checklist,
                    judge_prompt=judge_prompt,
                    output_file_path="test.json",
                )
                tps += report["tp"]
                tns += report["tn"]
                fps += report["fp"]
                fns += report["fn"]
            else:
                invalid += 1
        t4 = time.perf_counter()
        pred_time = t3 - t2
        judge_time = t4 - t3
        time_per_step = t4 - t1
        logger.info(f"step: {i//bs} | tps: {tps} | fps:{fps} | tns: {tns} | fns: {fns} | invalid: {invalid} | pred_time: {pred_time:.2f} | judge_time {judge_time:.2f} | time_per_step: {time_per_step:.2f}")
        # pbar.update(bs)
    try:
        precision = tps / (tps + fps)
    except Exception as e:
        print(f"Error in precision calculation: {e}")
        precision = 0
    
    try:
        recall = tps / (tps + fns)
    except Exception as e:
        print(f"Error in recall calculation: {e}")
        recall = 0
    try:
        f1 = (2 * precision * recall) / (precision + recall)
    except Exception as e:
        print(f"Error in f1 calculation: {e}")
        f1 = 0
    final_report = {
        "eval/fps": fps,
        "eval/tps": tps,
        "eval/tns": tns,
        "eval/fns": fns,
        "eval/f1": f1,
        "eval/precision": precision,
        "eval/recall": recall,
        "eval/invalid": invalid,
    }

    return final_report


def _load_and_preprocess_dataset(args, data, config, tokenizer):
    column_names = data.column_names
    conversation_column_name = (
        "messages" if "messages" in column_names else column_names[0]
    )

    # tokenize the dataset
    def tokenize_function(examples):
        return tokenizer(
            tokenizer.apply_chat_template(
                conversation=examples[conversation_column_name], tokenize=False
            )
        )

    tokenized_datasets = data.map(
        tokenize_function,
        batched=True,
        remove_columns=column_names,  # remove all the columns from the dataset just keep the tokenized data
        num_proc=multiprocessing.cpu_count(),
        load_from_cache_file=True,
        desc="Tokenizing the dataset",
    )

    seq_length = (
        args.seq_length or tokenizer.model_max_length
    )  # if seq_length provided stick to that or else take from config
    if seq_length > config.max_position_embeddings:
        seq_length = min(1024, config.max_position_embeddings)

    # pack the dataset
    def group_texts(
        examples,
    ):  # map function for packing the examples to the seq_length
        concatenated_examples = {k: list(chain(*examples[k])) for k in examples.keys()}
        total_length = len(concatenated_examples[list(examples.keys())[0]])
        if (
            total_length > seq_length
        ):  # we divide the examples in the equal lens of seq_len and discard the remainder
            total_length = (total_length // seq_length) * seq_length

        result = {
            k: [t[i : i + seq_length] for i in range(0, total_length, seq_length)]
            for k, t in concatenated_examples.items()
        }
        result["labels"] = result[
            "input_ids"
        ].copy()  # setting the labels as inputs -> causal language modelling
        return result

    lm_datasets = tokenized_datasets.map(
        group_texts,
        batched=True,
        num_proc=multiprocessing.cpu_count(),
        load_from_cache_file=True,
        desc="Packing the tokenized dataset",
    )

    return lm_datasets

def get_optimizer(logger, model, weight_decay, learning_rate, device):
    param_dict = {pn : p for pn, p in model.named_parameters()}
    param_dict = {pn : p for pn, p in param_dict.items() if p.requires_grad}

    decay_params = [p for n,p in param_dict.items() if p.dim() >= 2]
    nodecay_params = [p for n,p in param_dict.items() if p.dim() < 2]

    optim_groups = [
        {'params': decay_params, 'weight_decay' : weight_decay},
        {'params': nodecay_params, 'weight_decay' : 0.0}
    ]
    num_decay_params = sum(p.numel() for p in decay_params)
    num_nodecay_params = sum(p.numel() for p in nodecay_params)

    logger.info(f"num_decay_params: {num_decay_params}")
    logger.info(f"num_nodecay_params: {num_nodecay_params}")

    fused_available = "fused" in inspect.signature(torch.optim.AdamW).parameters
    use_fused = fused_available and device.type == "cuda"

    logger.info(f"using fused adam: {use_fused}")
    optimizer = torch.optim.AdamW(optim_groups, lr = learning_rate, betas = (0.9, 0.95), eps = 1e-8, fused = use_fused)

    return optimizer