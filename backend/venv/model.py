import torch
from torch import cuda, bfloat16
import transformers
import config as cfg 
from langchain.llms import VLLMOpenAI
from langchain.chat_models import ChatOpenAI
from langchain.llms import HuggingFaceTextGenInference



def get_model(model_id, token, quant=True):
    print("Please wait while I load onto your gpu memory")
    model_config = transformers.AutoConfig.from_pretrained(
        model_id, use_auth_token=token
    )

    if quant:
        bnb_config = transformers.BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=bfloat16,
        )
        model = transformers.AutoModelForCausalLM.from_pretrained(
            model_id,
            trust_remote_code=True,
            config=model_config,
            device_map="auto",
            quantization_config=bnb_config,
            use_auth_token=token,
            torch_dtype=torch.bfloat16,
        )
    else:
        model = transformers.AutoModelForCausalLM.from_pretrained(
            model_id,
            trust_remote_code=True,
            config=model_config,
            device_map="auto",
            use_auth_token=token,
            torch_dtype=torch.bfloat16,
        )

    return model

def get_tokenizer(model_id, token):
    tokenizer = transformers.AutoTokenizer.from_pretrained(
        model_id, use_auth_token=token
    )
    return tokenizer

def get_llm():
    llm = None
    match cfg.MODEL_API:
        case "VLLM":
            llm = VLLMOpenAI(
                openai_api_key= "EMPTY",
                openai_api_base= f"{cfg.SERVE_URL}/v1",
                model_name= cfg.MODEL_PATH,
                max_tokens=512,
                )

        case "ChatOpenAI":
            llm = ChatOpenAI(
                model_name=cfg.MODEL_PATH,
                temperature=0.01,
                openai_api_key=cfg.OPEANAI_KEY,
                openai_organization = cfg.ORG_ID,
                max_tokens=512,
            )
        
        case "TGI":
            llm = HuggingFaceTextGenInference(
                inference_server_url = cfg.SERVE_URL,
                max_new_tokens=512,
                top_k=10,
                top_p=0.95,
                typical_p=0.95,
                temperature=0.01,
                repetition_penalty=1.03,
                streaming=True,
                )

        case _:
            llm = ChatOpenAI(
                model_name="gpt-3.5-turbo-16k",
                temperature=0.01,
                openai_api_key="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",
                max_tokens=512,
            )
    return llm