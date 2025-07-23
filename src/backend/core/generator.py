"""An abstract base class defining the interface for response generation."""

from __future__ import annotations
from abc import ABC, abstractmethod
from sqlmodel import Session
from typing import List, Optional, Union, Any
import asyncio
from itertools import islice
import base64
import httpx
from pathlib import Path
from langchain_core.messages import HumanMessage

# Import your validation functions
from src.backend.core.schema_validator import validate_json_response, clean_json_response
from pydantic import BaseModel

class Generator(ABC):
    """An abstract base class defining the interface for response generation.

    This class defines a common interface for generating responses from input text
    and handles common functionality like token logging, image processing, and
    batch generation across all generator implementations.

    Attributes:
    -----------
        _config (dict): Configuration dictionary containing platform and model settings
        _text_db: Database connection for logging token usage
        _subscription_id: ID of the user's subscription
        _subscription_plan_id: ID of the user's subscription plan
    """

    def __init__(
        self, 
        config: dict, 
        text_db=None, 
        subscription_id=None, 
        subscription_plan_id=None
    ) -> None:
        """Initialize common attributes for all generators.
        
        Args:
        ----
            config (dict): Configuration dictionary containing platform and model settings
            text_db: Optional database connection for logging token usage
            subscription_id: Optional ID of the user's subscription
            subscription_plan_id: Optional ID of the user's subscription plan
        """
        self._config = config
        self._text_db = text_db
        self._subscription_id = subscription_id
        self._subscription_plan_id = subscription_plan_id

    @abstractmethod
    def _invoke_model(self, data: Any, response_format: Optional[dict] = None) -> Any:
        """Platform-specific model invocation.
        
        Args:
        ----
            data: The processed input data (text or messages)
            response_format: Optional response format specification
            
        Returns:
        -------
            The response object from the model
        """
        pass

    @abstractmethod
    async def _async_invoke(self, text: str) -> Any:
        """Async model invocation for concurrent processing.
        
        Args:
        ----
            text (str): Input text for generation
            
        Returns:
        -------
            The response object from the model
        """
        pass

    @abstractmethod
    def _set_model(self, model_name: str) -> None:
        """Set the model name for the generator.
        
        Args:
        ----
            model_name (str): Name of the model to use
        """
        pass

    def _validate_input(
        self, 
        input_text: str, 
        input_image_url: Optional[str] = None, 
        input_image_data: Optional[str] = None
    ) -> None:
        """Validate input parameters.
        
        Args:
        ----
            input_text (str): The input text
            input_image_url (str, optional): URL for an image
            input_image_data (str, optional): Base64 encoded image data
            
        Raises:
        ------
            ValueError: If input validation fails
        """
        if input_text is None:
            raise ValueError("Input text cannot be None; please provide a valid string input.")
        
        if input_image_url is not None and input_image_data is not None:
            raise ValueError("You can either specify input_image_data or input_image_url, but not both.")

    def _process_image_content(
        self, 
        input_text: str, 
        input_image_url: Optional[str] = None, 
        input_image_data: Optional[str] = None
    ) -> Union[str, HumanMessage]:
        """Process image content and return appropriate message format.
        
        Args:
        ----
            input_text (str): The text prompt
            input_image_url (str, optional): URL for an image
            input_image_data (str, optional): Base64 encoded image data
            
        Returns:
        -------
            Union[str, HumanMessage]: Either plain text or a structured message with image
        """
        # Text-only case
        if input_image_url is None and input_image_data is None:
            return input_text
        
        # Image URL processing
        elif input_image_url is not None:
            if isinstance(input_image_url, str):
                if Path(input_image_url).exists():
                    # Local file path
                    with open(input_image_url, "rb") as image_file:
                        encoded_image = base64.b64encode(image_file.read()).decode('utf-8')
                else:
                    # Remote URL
                    image_response = httpx.get(input_image_url)
                    encoded_image = base64.b64encode(image_response.content).decode("utf-8")
            
            return HumanMessage(content=[
                {"type": "text", "text": input_text},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{encoded_image}"}},
            ])
        
        # Image data processing (already base64 encoded)
        elif input_image_data is not None:
            return HumanMessage(content=[
                {"type": "text", "text": input_text},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{input_image_data}"}},
            ])

    def _log_tokens(self, response: Any) -> None:
        """Helper method to log token usage if database is available.
        
        Args:
        ----
            response: The response object from the model containing token usage metadata
        """
        try:
            if self._text_db is not None:
                token_usage = response.response_metadata.get('token_usage', {})
                
                # Create doc_row with subscription info if available
                doc_row = dict(
                    plan_id=getattr(self, '_subscription_plan_id', [None])[0] if hasattr(self, '_subscription_plan_id') and self._subscription_plan_id else None,
                    subscription_id=getattr(self, '_subscription_id', [None])[0] if hasattr(self, '_subscription_id') and self._subscription_id else None,
                    input=token_usage.get('prompt_tokens', 0),
                    output=token_usage.get('completion_tokens', 0),
                )
                print("doc_row", doc_row, flush=True)
                
                # Create and save the token record
                doctoken = self._text_db.DocToken(**doc_row)

                with Session(self._text_db.engine) as session:
                    session.add(doctoken)
                    session.commit()
                    print("Tokens logged successfully", flush=True)

                # Signal workflow if subscription info is available
                if hasattr(self, '_subscription_id') and self._subscription_id:
                    output_tokens = token_usage.get('completion_tokens', 0)
                    self._signal_token_increment(output_tokens)
                    
            else:
                print("No database connection found or DocToken not available", flush=True)
                
        except Exception as e:
            print(f"Error logging tokens: {str(e)}", flush=True)

    def _signal_token_increment(self, output_tokens: int) -> None:
        """Signal workflow to increment token count.
        
        Args:
        ----
            output_tokens (int): Number of output tokens to increment
        """
        try:
            from src.backend.temporal_workflows.temporal_utils import TemporalUtils
            temporal_utils = TemporalUtils()
            temporal_utils.signal_workflow(
                self._subscription_id[0],
                "increment_token_count",
                output_tokens
            )
            print(f"Signaled workflow for subscription {self._subscription_id[0]} to increment tokens by {output_tokens}", flush=True)
        except Exception as e:
            print(f"Error signaling workflow: {str(e)}", flush=True)

    def generate_response(
        self,
        input_text: str = "",
        messages: List = None,
        model_name: Optional[str] = None,
        input_image_url: Optional[str] = None,
        input_image_data: Optional[str] = None,
        response_format: Optional[dict] = None,
        batched: bool = False,
        json_mode: bool = False,
        schema_model: Optional[type[BaseModel]] = None
    ) -> Union[str, List[str], dict]:
        """Generate a response for the given input text and optional images.

        Args:
        ----
            input_text (str): The input text for which response needs to be generated
            messages (List, optional): List of messages for conversation context
            model_name (str, optional): Specific model name to use
            input_image_url (str, optional): URL for an image input
            input_image_data (str, optional): Base64 encoded image data
            response_format (dict, optional): Response format specification
            batched (bool): Whether to process as batch (input_text should be list)
            json_mode (bool): Whether to enable JSON validation
            schema_model (type[BaseModel], optional): Pydantic model for JSON validation

        Returns:
        -------
            Union[str, List[str], dict]: The generated response(s) from the model

        Raises:
        ------
            ValueError: If input validation fails or JSON validation fails
        """
        # Handle batched processing
        if batched:
            if isinstance(input_text, str):
                raise ValueError("Input text should be a list of strings for batched inference")
            return asyncio.run(self.generate_concurrent_responses(input_texts=input_text))

        # Validate input
        self._validate_input(input_text, input_image_url, input_image_data)
        
        # Set model if specified
        self._set_model(model_name)
        
        # Process content (text + optional image)
        processed_content = self._process_image_content(input_text, input_image_url, input_image_data)
        
        # Invoke the model
        response = self._invoke_model(processed_content, response_format)

        clean_json = clean_json_response(response.content)
        print(clean_json)
        # Log tokens
        self._log_tokens(response)
        
        # Handle JSON mode validation - SIMPLIFIED CALL
        if json_mode and schema_model is not None:
            validation_result = validate_json_response(clean_json, schema_model)
            
            if not validation_result.is_valid:
                error_msg = f"JSON validation failed: {'; '.join(validation_result.errors)}"
                print(f"❌ {error_msg}", flush=True)
                raise ValueError(error_msg)
            
            print("✅ JSON validation passed", flush=True)
            return {
                "content": clean_json,
                "validated_data": validation_result.data,
                "validation_status": "success"
            }
        
        return clean_json

    async def generate_concurrent_responses(self, input_texts: List[str]) -> List[str]:
        """Generate concurrent responses for multiple inputs.
        
        Args:
        ----
            input_texts (List[str]): List of input texts to process
            
        Returns:
        -------
            List[str]: List of generated responses
        """
        tasks = []
        for text in input_texts:
            task = self._async_invoke(text)
            tasks.append(task)
        
        responses = await asyncio.gather(*tasks)
        
        # Log tokens for all responses
        [self._log_tokens(response) for response in responses]
        
        return [response.content for response in responses]

    async def batched_generation(
        self, 
        input_texts: List[str], 
        batch_size: int = 6, 
        delay: float = 0.1
    ) -> List[str]:
        """Generate responses in batches with delays between batches.
        
        Args:
        ----
            input_texts (List[str]): List of input texts to process
            batch_size (int): Number of concurrent requests per batch
            delay (float): Delay in seconds between batches
            
        Returns:
        -------
            List[str]: List of all generated responses
        """
        def chunked(iterable, size):
            """Helper function to chunk iterable into batches."""
            iterator = iter(iterable)
            while chunk := list(islice(iterator, size)):
                yield chunk
        
        all_responses = []
        for batch in chunked(input_texts, batch_size):
            if len(all_responses) > 0:
                await asyncio.sleep(delay)
            batch_responses = await self.generate_concurrent_responses(batch)
            all_responses.extend(batch_responses)
        
        return all_responses

    def test_connection(self) -> bool:
        """Test the connection to the model.

        Returns:
        -------
            bool: True if connection succeeded, False otherwise
        """
        try:
            result = self.generate_response("What is AI?")
            return bool(result)
        except Exception as e:
            print(f"Connection test failed: {str(e)}", flush=True)
            return False
