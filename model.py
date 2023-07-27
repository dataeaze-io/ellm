from torch import cuda, bfloat16 
import transformers
import timeit
import argparse

model_id = 'meta-llama/Llama-2-7b-chat-hf'
device = f'cuda:{cuda.current_device()}' if cuda.is_available() else 'cpu'

# BnB config for quantization
bnb_config = transformers.BitsAndBytesConfig(
    load_in_4bit= True,
    bnb_4bit_quant_type='nf4',
    bnb_4bit_use_double_quant=True,
    bnb_4bit_compute_dtype=bfloat16
)
# Hugguing face authentication
hf_auth = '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'
model_config = transformers.AutoConfig.from_pretrained(
    model_id,
    use_auth_token = hf_auth
)

# Defining the model 
model = transformers.AutoModelForCausalLM.from_pretrained(
    model_id,
    trust_remote_code = True,
    config = model_config,
    #quatization_config = bnb_config,
    device_map = 'auto',
    use_auth_token = hf_auth
)
# Defining the tokenizer 
tokenizer = transformers.AutoTokenizer.from_pretrained(
    model_id,
    use_auth_token = hf_auth
)

# Text generation 
generate_text = transformers.pipeline(
    model=model, tokenizer=tokenizer,
    return_full_text=True,  # langchain expects the full text
    task='text-generation',
    # we pass model parameters here too
    #stopping_criteria=stopping_criteria,  # without this model rambles during chat
    temperature=0.0,  # 'randomness' of outputs, 0.0 is the min and 1.0 the max
    max_new_tokens=512,  # mex number of tokens to generate in the output
    repetition_penalty=1.1  # without this output begins repeating
)

if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    
    parser.add_argument('query',
                        type = str,
                        default = 'Hello',
                        help = 'Enter the query you have')
    
    args = parser.parse_args()

    model.eval()
    print('Loading model.....')
    print(f'Model loaded on {device}')
    print('Generating output')
    print(generate_text(args.query))