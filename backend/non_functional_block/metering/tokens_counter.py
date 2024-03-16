"""Module for counting tokens using the specified GPT model."""

import openai
import tiktoken


class DZTokenCounter:
    """A class for counting tokens using a specified GPT model and OpenAI API key.

    Attributes
    ----------
    encoding: The encoding for the specified GPT model.
    api_key: The OpenAI API key for making requests.

    Parameters
    ----------
    model_name : str
        The name of the GPT model to use for token counting.
    api_key : str
        The OpenAI API key for making requests.

    """

    def __init__(self: "DZTokenCounter", model_name: str, api_key: str) -> None:
        self.encoding = tiktoken.encoding_for_model(model_name)
        self.api_key = api_key
        openai.api_key = self.api_key

    def count_tokens(self: "DZTokenCounter", text: str) -> int:
        """Count the number of tokens in the given text using the specified GPT model.

        Parameters
        ----------
        text : str
            The input text for which token count is calculated.

        Returns
        -------
        int
            The number of tokens in the input text.

        """
        return len(self.encoding.encode(text))
