from torch import cuda, bfloat16
import transformers


def get_model(model_id, token, quant=False):
    print("Please wait while I load onto your gpu memory")
    model_config = transformers.AutoConfig.from_pretrained(
        model_id, use_auth_token=token
    )

    # bnb_config = transformers.BitsAndBytesConfig(
    #     load_in_4bit=True,
    #     bnb_4bit_quant_type="nf4",
    #     bnb_4bit_use_double_quant=True,
    #     bnb_4bit_compute_dtype=bfloat16,
    # )
    if quant:
        model = transformers.AutoModelForCausalLM.from_pretrained(
            model_id,
            trust_remote_code=True,
            config=model_config,
            device_map="auto",
            quantization_config=bnb_config,
            use_auth_token=token,
        )
    else:
        model = transformers.AutoModelForCausalLM.from_pretrained(
            model_id,
            trust_remote_code=True,
            config=model_config,
            device_map="auto",
            use_auth_token=token,
        )

    return model


def get_tokenizer(model_id, token):
    tokenizer = transformers.AutoTokenizer.from_pretrained(
        model_id, use_auth_token=token
    )
    return tokenizer
