import argparse
import json

import os
import sys
from pathlib import Path



import datasets
import torch
import tqdm
import wandb
from peft import LoraConfig, TaskType, get_peft_model
from torch.utils.data import DataLoader
from transformers import (
    AutoConfig,
    AutoModelForCausalLM,
    AutoTokenizer,
    default_data_collator,
    get_cosine_schedule_with_warmup,
)
from utils import (
    get_optimizer,
    LocalTimer,
    _load_and_preprocess_dataset,
    evaluate_checklists,
    evaluate_loss,
)


def main(LOGGER, args):
    # initialize torch seed, device, dtype
    if not os.environ.get("LLM_PROVIDER_KEY", None):
        LOGGER.critical( "llm provider api key not found in the environment, exiting.....")
        sys.exit(0)
    if args.log_wandb:
        if not os.environ.get("WANDB_KEY", None):
            LOGGER.critical("wandb key not found in the environment, exiting.....")
            sys.exit(0)
    if not os.environ.get("HF_TOKEN", None):
        LOGGER.critical("huggingface token not found in the environment, exiting.....")
        sys.exit(0)

    dtype = torch.bfloat16
    device_type = "cuda"
    device = torch.device(device_type)

    # set the seeds
    torch.manual_seed(args.seed)
    torch.cuda.manual_seed(args.seed)

    # load the model
    config = AutoConfig.from_pretrained(args.model_name, use_cache=True)
    if args.attn_imp == "flash":
        model = AutoModelForCausalLM.from_pretrained(args.model_name, torch_dtype=dtype, device_map="auto", attn_implementation="flash_attention_2")
    elif args.attn_imp == "sdpa":
        model = AutoModelForCausalLM.from_pretrained(args.model_name, torch_dtype=dtype, device_map="auto")
    model = torch.compile(model)

    # load the tokenizer
    tokenizer = AutoTokenizer.from_pretrained(args.model_name)
    tokenizer.pad_token = tokenizer.eos_token # set pad to eos

    # use lora if specified
    if args.lora:
        # create lora config
        peft_config = LoraConfig(
            task_type=TaskType.CAUSAL_LM,
            inference_mode=False,
            r=args.rank,
            lora_alpha=args.alpha,
            lora_dropout=args.lora_dropout,
            target_modules= args.lora_modules,
        )

        model = get_peft_model(model, peft_config)  # get model with lora adapters
        # model.print_trainable_parameters() 

    LOGGER.info(f"num_paramters: {sum(p.numel() for p in model.parameters())}")
    LOGGER.info(f"num_trainable_parameters: {sum(p.numel() for p in model.parameters() if p.requires_grad)}")

    # load the dataset
    dataset = datasets.load_dataset(args.dataset_name, trust_remote_code=True)
    train_data = dataset["train"]
    # train_data = train_data.select(range(4000)) # debugging
    val_data = dataset["eval"]
    # val_data = val_data.select(range(400)) # debugging
    test_data = dataset["test"]
    # test_data = test_data.select(range(10)) # debugging

    # pre-process the train data
    LOGGER.info(f"num_datapoints before pre-processing: {len(train_data)}")
    train_data = _load_and_preprocess_dataset(args, train_data, config, tokenizer)
    LOGGER.info(f"num_datapoints after pre-processing: {len(train_data)}")

    # define the train dataloader 
    train_loader = DataLoader(dataset=train_data, batch_size=args.batch_size, shuffle=True, drop_last=True, collate_fn=default_data_collator)
    LOGGER.info(f"batch_size: {args.batch_size} | num_batches: {len(train_loader)} | num_epochs: {args.num_epochs}")

    # pytorch optimizer
    optimizer = get_optimizer(logger = LOGGER, model = model, learning_rate=args.lr, device = device, weight_decay = args.weight_decay)

    # setup lr scheduler
    total_training_steps = args.num_epochs * len(train_loader)
    warmup_steps = int(total_training_steps * args.lr_warmup_ratio)
    lr_scheduler = get_cosine_schedule_with_warmup(optimizer=optimizer, num_training_steps=total_training_steps, num_warmup_steps=warmup_steps)

    # set the exepriment directory
    exp_dir: Path = Path(args.save_dir) / Path(args.experiment_name)
    exp_dir.mkdir(exist_ok=True, parents=True)
    LOGGER.info(f"Saving the experiment to {exp_dir}")

    # setting up the experiment state
    state = {"epoch": 0, "global_step": 0, "epoch_step": 0, "running_loss": 0, "grad_norm": 0}

    # setup the wandb logging
    if args.log_wandb:
        wandb.login(key=os.environ.get("WANDB_KEY"), relogin=True)
        wandb.init(
            project=args.save_dir,
            entity=args.wandb_entity,
            dir=exp_dir,
            name=args.experiment_name,
            id=args.experiment_name,
            save_code=True,
            config={
                "args": vars(args),
                "training_data_size": len(train_data),
                "num_batches": len(train_loader),
            },
        )

    # create objects of timer classes to time different aspects of the training loop
    timers = {k: LocalTimer(device=device) for k in ["data", "forward", "backward", "update"]}

    for _ in range(state["epoch"], args.num_epochs):
        # pbar = tqdm.tqdm(total=len(train_loader))
        batches = iter(train_loader)

        for i_step in range(len(train_loader)):
            with timers["data"], torch.no_grad():
                batch = next(batches)
                batch = {k: v.to(device) for k, v in batch.items()}
            with timers["forward"]:
                if args.bf16:
                    with torch.autocast(device_type = device_type, dtype = torch.bfloat16):
                        outputs = model(**batch)
                else:
                    outputs = model(**batch)
            with timers["backward"]:
                optimizer.zero_grad(set_to_none=True)
                outputs.loss.backward()
            norm = torch.nn.utils.clip_grad_norm_(model.parameters(), args.max_grad_norm)  
            with timers["update"]:
                optimizer.step()
                lr_scheduler.step()
            state["grad_norm"] += norm 
            state["running_loss"] += outputs.loss.item()

            if state["global_step"] % args.log_freq == 0 and state["global_step"] != 0:
                tok_per_step = args.batch_size * args.seq_length
                ms_per_step = sum(t.avg_elapsed_ms() for t in timers.values())
                info = {
                    "train/global_step": state["global_step"],
                    "train/learning_rate": lr_scheduler.get_last_lr()[0],
                    "train/loss": state["running_loss"] / args.log_freq,
                    "train/grad_norm": state["grad_norm"] / args.log_freq,
                    "train/epoch": state["epoch"],
                    "train/epoch_progress": state["epoch_step"] / len(train_loader),
                    "time/tok_per_s": 1000 * tok_per_step / ms_per_step,
                    "time/total": ms_per_step,
                    **{
                        f"time/{k}": timer.avg_elapsed_ms()
                        for k, timer in timers.items()
                    },
                }

                info_str = f"epoch: {info['train/epoch']} | step: {info['train/global_step']} | loss: {info['train/loss']:.4f} | lr: {info['train/learning_rate']:.7f} | tok_per_sec: {info['time/tok_per_s']:.1f} | time_per_step: {info['time/total']:.1f} | norm: {info['train/grad_norm']:.4f}"
                LOGGER.info(info_str)
                if args.log_wandb:
                    wandb.log(info, step=state["global_step"])

                state["running_loss"] = 0
                state["grad_norm"] = 0
                for t in timers.values():
                    t.reset()

            if state["global_step"] % args.eval_freq == 0 and state["global_step"] != 0:
                LOGGER.info("Evaluating loss.......")
                loss_report = evaluate_loss(
                    config=config,
                    model=model,
                    eval_dataset=val_data,
                    tokenizer=tokenizer,
                    logger=LOGGER,
                    args=args,
                )
                if args.log_wandb:
                    wandb.log(loss_report, step=state["global_step"])

                if args.eval_metrics:
                    LOGGER.info("Evaluating metrics.......")
                    metrics_report = evaluate_checklists(
                        config=config,
                        model=model,
                        eval_dataset=test_data,
                        tokenizer=tokenizer,
                        logger=LOGGER,
                        args=args,
                    )
                    if args.log_wandb:
                        wandb.log(metrics_report, step=state["global_step"])

                LOGGER.info("Evaluation complete")
                eval_loss = loss_report["eval/loss"] 

                if args.eval_metrics:
                    eval_log_str = f"loss: {eval_loss:.4f} | invalids : {metrics_report['eval/invalid']} | f1 : {metrics_report['eval/f1']:.4f} | recall : {metrics_report['eval/recall']:.4f} | precison : {metrics_report['eval/precision']:.4f} | fns : {metrics_report['eval/fns']} | fps : {metrics_report['eval/fps']} | tps : {metrics_report['eval/tps']} | tns : {metrics_report['eval/tns']}"
                else:
                    eval_log_str = f"loss: {eval_loss:.4f}"
                LOGGER.info(eval_log_str)
                if args.eval_metrics:
                    macro_avg_f1_score = metrics_report["eval/f1"]
                    state.setdefault("f1_scores", [])
                state.setdefault("eval_losses", [])
                
                if args.save_strategy == "loss":
                    if len(state["eval_losses"]) > 1:
                        min_loss = min(state["eval_losses"])
                        if eval_loss < min_loss:
                            LOGGER.info(f"Saving best model with eval loss {eval_loss}")
                            model_name = "best_model"
                            save_path = str(
                                args.save_dir
                                / Path(args.experiment_name)
                                / Path(model_name)
                            )
                            model.save_pretrained(save_path)
                            with open(save_path / Path("state.json"), mode="w") as f:
                                f.write(json.dumps(state, indent=1))

                elif args.save_strategy == "f1":
                   if len(state["f1_scores"]) > 1:
                        max_f1 = max(state["f1_scores"])
                        if macro_avg_f1_score > max_f1:
                            LOGGER.info(f"Saving best model with f1 {macro_avg_f1_score}")
                            model_name = "best_model"
                            save_path = str(
                                args.save_dir
                                / Path(args.experiment_name)
                                / Path(model_name)
                            )
                            model.save_pretrained(save_path)
                            with open(save_path / Path("state.json"), mode="w") as f:
                                f.write(json.dumps(state, indent=1)) 
                
                elif args.save_strategy == "all":
                   model_name = f"model_{state['global_step']}"
                   save_path = str(args.save_dir / Path(args.experiment_name) / Path(model_name))
                   model.save_pretrained(save_path)
                   with open(save_path / Path("state.json"), mode="w") as f:
                       f.write(json.dumps(state, indent=1))  

                if args.eval_metrics:
                    state["f1_scores"].append(macro_avg_f1_score)
                state["eval_losses"].append(eval_loss)

                model_name = "latest_model"
                save_path = str( args.save_dir / Path(args.experiment_name) / Path(model_name))
                if args.eval_metrics:
                    LOGGER.info(f"Saving latest model with f1 {macro_avg_f1_score} and loss {eval_loss}")
                else:
                    LOGGER.info(f"Saving latest model with loss {eval_loss}")
                model.save_pretrained(save_path)
                with open(save_path / Path("state.json"), mode="w") as f:
                    f.write(json.dumps(state, indent=1))
                
                LOGGER.info("Resumed training")
            state["global_step"] += 1
            state["epoch_step"] += 1
            # pbar.update(1)

        state["epoch_step"] = 0
        state["epoch"] += 1


def _get_parser():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-name", default=None, required=True)
    parser.add_argument("--model-name", default=None, required=True)
    parser.add_argument("--save-dir", default="../outputs")
    parser.add_argument("--seed", default=0, type=int)
    parser.add_argument("--num-epochs", default=100, type=int)
    parser.add_argument("--lr", default=3e-5, type=float)
    parser.add_argument("--batch-size", default=1, type=int)
    parser.add_argument("--log-freq", default=100, type=int)
    parser.add_argument("--seq-length", default=1024, type=int)
    parser.add_argument("--eval-freq", default=500, type=int)
    parser.add_argument("--model", default="llama-3.3-70b", type=str)
    parser.add_argument(
        "--base-url", default="https://api.cerebras.ai/v1/chat/completions", type=str
    )
    parser.add_argument("--temperature", default=0.01, type=float)
    parser.add_argument("--max-completion-tokens", default=2048, type=int)
    parser.add_argument("--top-p", default=1, type=int)
    parser.add_argument("--eval-batch-size", type=int, required=True)
    parser.add_argument("--wandb-entity", type=str, required = True)
    parser.add_argument("--log-wandb", action = "store_true")
    parser.add_argument( "--lora", action="store_true", help="pass this flag for lora fine tuning")
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--alpha", type=int, default=16)
    parser.add_argument("--lora-dropout", type=float, default=0.0)
    parser.add_argument(
        '--lora-modules',  
        nargs='+',  
        type=str,   
        help='A list of weights to apply lora and train',
        default= [ "o_proj", "k_proj", "v_proj", "q_proj", "down_proj", "up_proj", "gate_proj" ]
    )
    parser.add_argument( "--eval-metrics", action="store_true", help="pass this flag to enable metrics evaluation")
    parser.add_argument("--save-strategy", type = str, default = "eval_loss")
    parser.add_argument("--attn-imp", type = str, default = "sdpa", help = "attention implementation to use")
    parser.add_argument("--bf16", action = "store_true", help = "bf16 for mixed precision training")
    parser.add_argument("--max-grad-norm", type = float, help = "max norm for gradient clipping")
    parser.add_argument("--weight-decay", type = float, help = "weight decay rate")
    parser.add_argument("--lr-warmup-ratio", type = float, help = "learning rate warmup ratio")
    return parser


if __name__ == "__main__":
    import logging
    from datetime import datetime
    import pytz

    # timestamp
    indian_timezone = pytz.timezone('Asia/Kolkata')
    indian_time = datetime.now(indian_timezone)
    timestamp = indian_time.strftime('%Y%m%d%H%M%S')

    # configure the logger
    LOGGER = logging.getLogger(__name__)
    LOGGER.setLevel(logging.INFO)
    stdout_formatter = logging.Formatter("%(message)s")
    file_formatter = logging.Formatter("%(asctime)s:%(levelname)s:%(message)s")
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(stdout_formatter) 
    LOGGER.addHandler(stream_handler)
    

    parser = _get_parser()
    args = parser.parse_args()
    save_path = Path(f"{args.save_dir}/{timestamp}")
    save_path.mkdir(exist_ok=True, parents=True)
    log_save_path = save_path / Path(f"{timestamp}.log")
    file_handler = logging.FileHandler(str(log_save_path))
    file_handler.setFormatter(file_formatter)
    LOGGER.addHandler(file_handler)

    args.experiment_name = timestamp
    for i, j in vars(args).items():
        print(f"{i} ---> {j}")
    start = input("\nAll good? (y/n):")
    if start.lower() == "y":
        main(LOGGER, args)
    else:
        pass
