from openai import OpenAI

from generate.generate import DZAbstractGenerate


class ChatOpenAI(DZAbstractGenerate):
    """Concrete class for creating ChatOpenAI instances."""

    def __init__(self):
        super().__init__()
        self.openai_api_key = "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"
        self.organization_id = "org-EF2WIoQvY7Pt3k0ejIZzUQCS"
        self.model_name = "gpt-3.5-turbo-16k"
        self.max_tokens = 512
        self.temperature = 0.7
        self.llm = OpenAI(
            api_key=self.openai_api_key,
            organization=self.organization_id
        )

    def generate_response(self, requirement, **kwargs):
        query_string = requirement["query_string"]
        response = self.llm.chat.completions.create(
            model = self.model_name,
            messages = [{"role":"user","content":query_string}],
            max_tokens = self.max_tokens,
            temperature = self.temperature
        )
        return response.choices[0]
