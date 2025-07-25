HF_TOKEN="" \
WANDB_KEY="" \
python train_unsloth.py --quantize --lora --pack --log-wandb \
--model-name unsloth/phi-4-unsloth-bnb-4bit \
--dataset-name dataeaze/checklist_train_dataset_llama3_3_70b \
--seed random_seed \
--batch-size train_batch_size \
--seq-length seq_len_for_one_datapoint \
--log-freq log_frequency_in_steps \
--eval-freq your_evaluation_freq_in_steps \
--rank your_lora_rank \
--alpha your_lora_alpha \
--lora-dropout your_lora_dropout \
--num-epochs number_of_epochs \
--grad-accum-steps gradient_accumulation_steps \
--warmup-steps warmup_steps_for_scheduler \
--lr learning_rate \
--lr-scheduler linear \
--weight-decay weight_decay \
--experiment-prefix prefix_before_run_name \
--lora-modules space_seperated_param_names \
--wandb-entity your_entity \
--save-strategy your_save_strategy \
--save-dir your_save_directory \