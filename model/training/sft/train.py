import argparse
import json
import logging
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
    LocalTimer,
    _load_and_preprocess_dataset,
    evaluate_checklists,
    evaluate_loss,
)


def main(LOGGER, args):
    # initialize torch seed, device, dtype
    if not os.environ.get("LLM_PROVIDER_KEY", None):
        LOGGER.critical(
            "llm provider api key not found in the environment, exiting....."
        )
        sys.exit(0)
    if not os.environ.get("WANDB_KEY", None):
        LOGGER.critical("wandb key not found in the environment, exiting.....")
        sys.exit(0)
    if not os.environ.get("HF_TOKEN", None):
        LOGGER.critical("huggingface token not found in the environment, exiting.....")
        sys.exit(0)

    dtype = torch.bfloat16
    device = torch.device("cuda")
    torch.manual_seed(args.seed)
    torch.cuda.manual_seed(args.seed)

    config = AutoConfig.from_pretrained(args.model_name, use_cache=True)
    # with device:  # device context manager to ensure that the model is loaded directly on GPU from the disk skipping the CPU
    model = AutoModelForCausalLM.from_pretrained(
        args.model_name, torch_dtype=dtype, device_map="auto"
    )
    tokenizer = AutoTokenizer.from_pretrained(args.model_name)
    tokenizer.pad_token = tokenizer.eos_token

    if args.lora:
        peft_config = LoraConfig(
            task_type=TaskType.CAUSAL_LM,
            inference_mode=False,
            r=args.rank,
            lora_alpha=args.alpha,
            lora_dropout=args.lora_dropout,
            target_modules="all-linear",
        )

        model = get_peft_model(model, peft_config)  # apply lora to the model

        model.print_trainable_parameters()
    LOGGER.info(f"num_paramters: {sum(p.numel() for p in model.parameters())}")
    LOGGER.info(
        f"num_trainable_parameters: {sum(p.numel() for p in model.parameters() if p.requires_grad)}"
    )

    dataset = datasets.load_dataset(args.dataset_name, trust_remote_code=True)
    train_data = dataset["train"]
    val_data = dataset["test"]
    train_data = _load_and_preprocess_dataset(args, train_data, config, tokenizer)
    LOGGER.info(f"num_datapoints: {len(train_data)}")

    # pytorch iterator
    train_loader = DataLoader(
        dataset=train_data,
        batch_size=args.batch_size,
        shuffle=True,
        drop_last=True,
        collate_fn=default_data_collator,
    )

    LOGGER.info(
        f"batch_size: {args.batch_size} | num_batches: {len(train_loader)} | num_epochs: {args.num_epochs}"
    )

    # pytorch optimizer
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)

    # pytorch lr scheduler
    # lr_scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
    #     optimizer, T_max=1000, eta_min=args.lr * 1e-2
    # )
    total_training_steps = args.num_epochs * len(train_loader)
    warmup_steps = int(total_training_steps * 0.10)
    lr_scheduler = get_cosine_schedule_with_warmup(
        optimizer=optimizer,
        num_training_steps=total_training_steps,
        num_warmup_steps=warmup_steps,
    )

    # set the exepriment directory
    exp_dir: Path = Path(args.save_dir) / Path(args.experiment_name)
    exp_dir.mkdir(exist_ok=True, parents=True)
    LOGGER.info(f"Saving the experiment to {exp_dir}")

    # setting up the experiment state

    state = {"epoch": 0, "global_step": 0, "epoch_step": 0, "running_loss": 0}

    # TODO Add resume functionality
    # setup the wandb logging
    wandb.login(key=os.environ.get("WANDB_KEY"), relogin=True)
    wandb.init(
        project="checklist_trainings",
        entity="atharva-inamdar",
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
    timers = {
        k: LocalTimer(device=device) for k in ["data", "forward", "backward", "update"]
    }

    for _ in range(state["epoch"], args.num_epochs):
        pbar = tqdm.auto.tqdm(total=len(train_loader))
        batches = iter(train_loader)

        for i_step in range(len(train_loader)):
            with timers["data"], torch.no_grad():
                batch = next(batches)
                batch = {k: v.to(device) for k, v in batch.items()}
            with timers["forward"]:
                outputs = model(**batch)
            with timers["backward"]:
                optimizer.zero_grad(set_to_none=True)
                outputs.loss.backward()
            with timers["update"]:
                optimizer.step()
                lr_scheduler.step()

            state["running_loss"] += outputs.loss.item()

            if state["global_step"] % args.log_freq == 0 and state["global_step"] != 0:
                tok_per_step = args.batch_size * args.seq_length
                ms_per_step = sum(t.avg_elapsed_ms() for t in timers.values())
                info = {
                    "train/global_step": state["global_step"],
                    "train/learning_rate": lr_scheduler.get_last_lr()[0],
                    "train/loss": state["running_loss"] / args.log_freq,
                    "train/epoch": state["epoch"],
                    "train/epoch_progress": state["epoch_step"] / len(train_loader),
                    "time/tok_per_s": 1000 * tok_per_step / ms_per_step,
                    "time/total": ms_per_step,
                    **{
                        f"time/{k}": timer.avg_elapsed_ms()
                        for k, timer in timers.items()
                    },
                }

                LOGGER.info(info)
                wandb.log(info, step=state["global_step"])

                state["running_loss"] = 0
                for t in timers.values():
                    t.reset()

            if state["global_step"] % args.eval_freq == 0 and state["global_step"] != 0:
                loss_report = evaluate_loss(
                    config=config,
                    model=model,
                    eval_dataset=val_data,
                    tokenizer=tokenizer,
                    logger=LOGGER,
                    args=args,
                )

                wandb.log(loss_report, step=state["global_step"])

                metrics_report = evaluate_checklists(
                    config=config,
                    model=model,
                    eval_dataset=val_data,
                    tokenizer=tokenizer,
                    logger=LOGGER,
                    args=args,
                )
                wandb.log(metrics_report, step=state["global_step"])

                macro_avg_f1_score = metrics_report["eval/f1"]
                if len(state["f1_scores"]) > 1:
                    max_f1 = max(state["f1_scores"])
                    if macro_avg_f1_score > max_f1:
                        print(f"saving best model with f1 {macro_avg_f1_score}")
                        model_name = "best_model"
                        save_path = str(
                            args.save_dir
                            / Path(args.experiment_name)
                            / Path(model_name)
                        )
                        model.save_pretrained(save_path)
                        with open(save_path / Path("state.json"), mode="w") as f:
                            f.write(json.dumps(state, indent=1))

                state.setdefault("f1_scores", [])
                state["f1_scores"].append(macro_avg_f1_score)
                state.setdefault("eval_losses", [])
                state["eval_losses"].append(loss_report["eval/loss"])

                model_name = "latest_model"
                save_path = str(
                    args.save_dir / Path(args.experiment_name) / Path(model_name)
                )
                model.save_pretrained(save_path)
                with open(save_path / Path("state.json"), mode="w") as f:
                    f.write(json.dumps(state, indent=1))

            state["global_step"] += 1
            state["epoch_step"] += 1
            pbar.update(1)

    state["epoch_step"] = 0
    state["epoch"] += 1


def _get_parser():
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-name", default=None, required=True)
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
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--alpha", type=int, default=16)
    parser.add_argument("--lora-dropout", type=float, default=0.0)
    parser.add_argument(
        "--lora", action="store_true", help="pass this flag for lora fine tuning"
    )
    return parser


if __name__ == "__main__":
    # configure the logger
    LOGGER = logging.getLogger(__name__)
    LOGGER.setLevel(logging.INFO)
    formatter = logging.Formatter("%(levelname)s:%(message)s")
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    LOGGER.addHandler(stream_handler)

    parser = _get_parser()
    args = parser.parse_args()
    for i, j in vars(args).items():
        print(f"{i} ---> {j}")
    start = input("\nAll good? (y/n):")
    if start.lower() == "y":
        main(LOGGER, args)
    else:
        pass
