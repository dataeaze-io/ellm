import argparse
import multiprocessing
import os
from datetime import datetime
from pathlib import Path

import pytz
import torch
import wandb
from datasets import load_dataset
from transformers import TrainingArguments
from trl import SFTTrainer
from unsloth import FastLanguageModel, is_bfloat16_supported


def _get_parser():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-name", type = str, required = True)
    parser.add_argument("--dataset-name", default=None, required=True)
    parser.add_argument("--seed", default=0, type=int)
    parser.add_argument("--batch-size", default=1, type=int)
    parser.add_argument("--seq-length", type = int, required = True)
    parser.add_argument("--log-freq", type=int, required = True)
    parser.add_argument("--eval-freq", type=int, required = True)
    parser.add_argument("--quantize", action = "store_true")
    parser.add_argument("--pack", action = "store_true")
    parser.add_argument( "--lora", action="store_true", help="pass this flag for lora fine tuning")
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--alpha", type=int, default=16)
    parser.add_argument("--lora-dropout", type=float, default=0.0)
    parser.add_argument("--num-epochs", default=1, type=int)
    parser.add_argument("--grad-accum-steps", type=int, default= 2)
    parser.add_argument("--warmup-steps", type=int, default=20)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--lr-scheduler", type=str, default= "linear")
    parser.add_argument("--weight-decay", type=float, default= 0.01)
    parser.add_argument("--experiment-prefix", type = str, required= True)
    parser.add_argument(
        '--lora-modules',  
        nargs='+',  
        type=str,   
        help='A list of weights to apply lora and train',
        default= ["o_proj", "k_proj", "v_proj", "q_proj", "down_proj", "up_proj", "gate_proj"]
    )
    parser.add_argument("--log-wandb", action = "store_true")
    parser.add_argument("--wandb-entity", type=str, required = True)
    parser.add_argument("--save-dir", type=str, required = True)
    parser.add_argument("--save-strategy", type=str, default = "steps")
    return parser


def _load_and_preprocess_dataset(data, tokenizer):
    column_names = data.column_names
    conversation_column_name = ( "messages" if "messages" in column_names else column_names[0])

    # tokenize the dataset
    def tokenize_function(examples):
        text = tokenizer.apply_chat_template(
            conversation=examples[conversation_column_name],
            tokenize=False,
            add_generation_prompt = False
            )
        return {"text" : text}

    text_dataset = data.map(
        tokenize_function,
        # batched=True,
        remove_columns=column_names,
        num_proc=multiprocessing.cpu_count(),
        load_from_cache_file=True,
        desc="Tokenizing the dataset",
    )
    return text_dataset

def main(LOGGER, args):

    # set save directory
    exp_name = f"{args.experiment_prefix}_{args.experiment_name}"
    exp_dir: Path = Path(args.save_dir) / Path(exp_name)
    exp_dir.mkdir(exist_ok=True, parents=True)

    # load model and tokenizer
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name = args.model_name,
        max_seq_length = args.seq_length,
        dtype = None,
        load_in_4bit = args.quantize,
    )

    # apply lora
    if args.lora:
        model = FastLanguageModel.get_peft_model(
            model,
            r = args.rank, 
            target_modules = args.lora_modules,
            lora_alpha = args.alpha,
            lora_dropout = args.lora_dropout,
            bias = "none",  
            use_gradient_checkpointing = True,
            random_state = args.seed,
            use_rslora = False, 
            loftq_config = None,
        )

    # load conversation dataset
    dataset = load_dataset(args.dataset_name, trust_remote_code=True)

    train_data = dataset["train"]
    # train_data = train_data.select(range(100)) # debugging
    val_data = dataset["eval"]
    # val_data = val_data.select(range(400)) # debugging
    test_data = dataset["test"]
    # test_data = test_data.select(range(10)) # debugging
    # get the text dataset
    train_data = _load_and_preprocess_dataset(data=train_data, tokenizer=tokenizer)
    # import code; code.interact(local = locals())

    if args.log_wandb:
        wandb.login(key=os.environ.get("WANDB_KEY"), relogin=True)
        wandb.init(
            project=args.save_dir,
            entity=args.wandb_entity,
            dir=exp_dir,
            name=exp_name,
            id=exp_name,
            save_code=True,
            config={
                "args": vars(args),
                "training_data_size": len(train_data),
            },
        )

    trainer = SFTTrainer(
        model = model,
        tokenizer = tokenizer,
        train_dataset = train_data,
        dataset_text_field = "text",
        max_seq_length = args.seq_length,
        dataset_num_proc = multiprocessing.cpu_count(),
        packing = args.pack, # Can make training 5x faster for short sequences.
        args = TrainingArguments(
            per_device_train_batch_size = args.batch_size,
            gradient_accumulation_steps = args.grad_accum_steps,
            warmup_steps = args.warmup_steps,
            save_steps = args.eval_freq,
            # eval_steps = 2,
            # eval_strategy= "steps",
            save_strategy= args.save_strategy,
            num_train_epochs = args.num_epochs, # Set this for 1 full training run.
            # max_steps = 5,
            learning_rate = args.lr,
            fp16 = not is_bfloat16_supported(),
            bf16 = is_bfloat16_supported(),
            logging_steps = args.log_freq,
            optim = "adamw_8bit",
            weight_decay = args.weight_decay,
            lr_scheduler_type = args.lr_scheduler,
            seed = args.seed,
            output_dir = str(exp_dir),
            # load_best_model_at_end = True 
            report_to = "wandb" if args.log_wandb else None
            # run_name = args.experiment_name
        ),
    )

    trainer_stats = trainer.train()
    model_save_path = exp_dir / Path("model")
    tokenizer_save_path = exp_dir / Path("tokenizer")
    model.save_pretrained(str(model_save_path))
    tokenizer.save_pretrained(str(tokenizer_save_path))
    return trainer_stats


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