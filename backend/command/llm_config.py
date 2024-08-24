import toml
from langchain_openai import ChatOpenAI


def create_llm():
    # Load the configuration files
    secrets = toml.load('backend/config/.secrets.toml')
    on_premise_config = toml.load('backend/config/on_premise_config.toml')

    # Retrieve the necessary values
    bedrock_openai_compatible_link = on_premise_config.get('bedrock_openai_compatible_link', 'http://default-link')
    bedrock_key = secrets.get('bedrock_key', 'default-key')
    bedrock_model_name = on_premise_config.get('bedrock_model_name', 'default-model')

    return ChatOpenAI(
        base_url=bedrock_openai_compatible_link,
        api_key=bedrock_key,
        model=bedrock_model_name,
        temperature=0.6,
        max_tokens=1000,
        stop=["<|start_header_id|>", "<|end_header_id|>", "<|eot_id|>", "<|reserved_special_token"]
    )
