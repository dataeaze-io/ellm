HF_TOKEN="" \
WANDB_KEY="" \
LLM_PROVIDER_KEY="" \
python train.py --lora --log-wandb --bf16 \
--dataset-name dataset_to_use_in_conversation_format \
--model-name hf_model_name_you_want_to_finetune \
--save-dir your_save_directory \
--seed random_seed \
--num-epochs number_of_epochs \
--lr learning_rate \
--batch-size train_batch_size \
--log-freq log_frequency_in_steps \
--seq-length seq_len_for_one_datapoint \
--eval-freq your_evaluation_freq_in_steps \
--model your_judge_model \
--base-url base_url_for_your_llm_provider \
--temperature temperature_for_judge \
--max-completion-tokens max_completion_tokens_for_judge \
--top-p top_p_for_judge \
--eval-batch-size your_eval_batch_size \
--rank your_lora_rank \
--alpha your_lora_alpha \
--lora-dropout your_lora_dropout \
--lora-modules space_seperated_param_names \
--wandb-entity your_entity \
--save-strategy your_save_strategy \
--max-grad-norm your_max_grad_norm_for_gradient_clipping \
--weight-decay your_weight_decay_rate \ 
--lr-warmup-ratio learning_rate_warmup_ratio \
--attn-imp your_flash_attn_implementation 