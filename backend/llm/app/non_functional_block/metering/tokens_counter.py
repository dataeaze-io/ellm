import tiktoken
import openai

class TokenCounter:
    def __init__(self, model_name, api_key):
        self.encoding = tiktoken.encoding_for_model(model_name)
        self.api_key = api_key
        openai.api_key = self.api_key

    def count_tokens(self, text):
        return len(self.encoding.encode(text))