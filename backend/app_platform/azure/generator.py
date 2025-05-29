# """A class for interacting with the Azure Chat OpenAI model."""
# from __future__ import annotations

# from langchain_community.chat_models.azure_openai import AzureChatOpenAI
# from backend.core.generator import AbstractGenrator
# from backend.core.mixin_text_connection import MixinTestConnection
# from tenacity import retry, stop_after_attempt, wait_random_exponential
# import base64
# import httpx
# from sqlmodel import Session
# from langchain_core.messages import HumanMessage
# from pydantic.v1 import PrivateAttr
# from openai import BadRequestError


# from backend.license_manager.billing_spike_guard import BillingSpikeGuard, BillingSpikeException
# billing_guard = BillingSpikeGuard()
# from flask import Flask, Response, jsonify, request, send_file, session

# class DzAzureChatOpenAI(AbstractGenrator, MixinTestConnection, AzureChatOpenAI):
#     """A class for interacting with the Azure Chat OpenAI model.

#     This class handles generating responses for text as well as for image-based inputs,
#     with support for JSON mode responses when required.
#     """
#     _text_db: any = PrivateAttr(default=None)
#     _session:any = PrivateAttr(default=None)

#     def __init__(self: DzAzureChatOpenAI, config: dict, text_db=None, session=None) -> None:
#         # print("SSSSSSSSSSSSSSSSSSS-----------------> ", flask_session.get("email"), flush=True)


#         platform_name:str  = str(config["PLATFORM"])
#         azure_endpoint:str = str(config["GENERATOR"]["AZURE_ENDPOINT"])
#         azure_key:str = str(config[platform_name]["AZURE_GENERATOR_KEY"])
#         azure_deployment:str = str(config["GENERATOR"]["AZURE_DEPLOYMENT"])
#         openai_api_version:str = str(config["GENERATOR"]["OPENAI_API_VERSION"])
#         temperature:float = float(config["GENERATOR"]["TEMPERATURE"])
#         max_tokens:int = int(config["GENERATOR"]["MAX_TOKENS"])

#         super().__init__(
#             azure_endpoint=azure_endpoint,
#             api_key=azure_key,
#             azure_deployment=azure_deployment,
#             openai_api_version=openai_api_version,
#             temperature=temperature,
#             max_tokens=max_tokens,
#         )
#         self._text_db = text_db
#         self._session=session

#     def _invoke(self, data, response_format):
#         """Helper method to decide which invocation mode to use."""
#         if response_format is not None:
#             json_llm = self.bind(response_format={"type": "json_object"})
#             return json_llm.invoke(data)
#         else:
#             return self.invoke(data)

#     def _log_tokens(self, response):
#         """Helper method to log token usage if database is available."""
#         if self._text_db is not None:
#             token_usage = response.response_metadata.get('token_usage', {})
#             doc_row = dict(
#                 input=token_usage.get('prompt_tokens', 0),
#                 output=token_usage.get('completion_tokens', 0),
#             )
#             doctoken = self._text_db.DocToken(**doc_row)
#             with Session(self._text_db.engine) as session:
#                 session.add(doctoken)
#                 session.commit()
#         else:
#             print("No database connection found", flush=True)
    
#     @billing_guard.limit_check_decorator()
#     @retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(10))
#     def generate_response(
#         self: DzAzureChatOpenAI,
#         input_text: str,
#         input_image_url: str = None,
#         input_image_data=None,
#         response_format=None,
#     ) -> str:
#         """Generate a response for the input text (and optionally images) using the Azure Chat OpenAI model.

#         Args:
#             input_text (str): The text prompt.
#             input_image_url (str, optional): URL for an image. Defaults to None.
#             input_image_data (optional): Base64 image data. Defaults to None.
#             response_format (optional): If set, triggers JSON response mode.

#         Returns:
#             str: The generated response content.
#         """
#         try:
#             if self._session:
#                 print("se*************", self._session,flush=True)
#             if input_text is None:
#                 raise ValueError("Input text cannot be None; please provide a valid string input.")

#             # Error if both image URL and image data are provided.
#             if input_image_url is not None and input_image_data is not None:
#                 print("You can either specify input_image_data or input_image_url, but not both.", flush=True)
#                 return None

#             # Text-only branch.
#             if input_image_url is None and input_image_data is None:
#                 response = self._invoke(input_text, response_format)
                
#                 if self._text_db is not None:
#                     user_name = self._session.get("email")
                    
#                     doc_row = dict(input= response.response_metadata.get('token_usage',{}).get('prompt_tokens',0),
#                         output= response.response_metadata.get('token_usage',{}).get('completion_tokens',0),
#                         user_name=user_name)
#                     # user_name=user_name
                    
#                     doctoken = self._text_db.DocToken(**doc_row)
#                     with Session(self._text_db.engine) as session:
#                         session.add(doctoken)
#                         session.commit()
#                 else:
#                     print("No database connection found", flush=True)


#             # Image URL branch.
#             elif input_image_url is not None:
#                 image_response = httpx.get(input_image_url)
#                 encoded_image = base64.b64encode(image_response.content).decode("utf-8")
#                 message = HumanMessage(content=[
#                     {"type": "text", "text": input_text},
#                     {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{encoded_image}"}},
#                 ])
#                 response = self._invoke([message], response_format)
                
#                 if self._text_db is not None:
#                     user_name = self._session.get("email")
#                     doc_row = dict(input= response.response_metadata.get('token_usage',{}).get('prompt_tokens',0),
#                         output= response.response_metadata.get('token_usage',{}).get('completion_tokens',0),
#                         user_name=user_name),
#                     # user_name=user_name
                    
#                     doctoken = self._text_db.DocToken(**doc_row)
#                     with Session(self._text_db.engine) as session:
#                         session.add(doctoken)
#                         session.commit()
#                 else:
#                     print("No database connection found", flush=True)

#             # Image Data branch (assuming data is already in base64).
#             elif input_image_data is not None:
#                 message = HumanMessage(content=[
#                     {"type": "text", "text": input_text},
#                     {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{input_image_data}"}},
#                 ])
#                 response = self._invoke([message], response_format)
                
#                 if self._text_db is not None:
#                     user_name = self._session.get("email")
#                     doc_row = dict(input= response.response_metadata.get('token_usage',{}).get('prompt_tokens',0),
#                         output= response.response_metadata.get('token_usage',{}).get('completion_tokens',0),
#                         user_name=user_name),
#                     # user_name=user_name
                    
#                     doctoken = self._text_db.DocToken(**doc_row)
#                     with Session(self._text_db.engine) as session:
#                         session.add(doctoken)
#                         session.commit()
#                 else:
#                     print("No database connection found", flush=True)

#             # Log the token usage.
#             self._log_tokens(response)
#             return response.content
        
#         except BillingSpikeException as e:
#             print(f"[BillingGuard Exception] {e}", flush=True)
#             raise  # Propagate it up to Flask or calling context


#         except BadRequestError:
#             return None

#     def test_connection(self: DzAzureChatOpenAI) -> bool:
#         """Test the connection to the Azure Chat OpenAI model."""
#         return bool(self.invoke("What is aws?"))
    


















# """A class for interacting with the Azure Chat OpenAI model."""
# from __future__ import annotations

# from langchain_community.chat_models.azure_openai import AzureChatOpenAI
# from backend.core.generator import AbstractGenrator
# from backend.core.mixin_text_connection import MixinTestConnection
# from tenacity import retry, stop_after_attempt, wait_random_exponential
# import base64
# import httpx
# from sqlmodel import Session
# from langchain_core.messages import HumanMessage
# from pydantic.v1 import PrivateAttr
# from openai import BadRequestError


# class DzAzureChatOpenAI(AbstractGenrator, MixinTestConnection, AzureChatOpenAI):
#     """A class for interacting with the Azure Chat OpenAI model.

#     This class handles generating responses for text as well as for image-based inputs,
#     with support for JSON mode responses when required.
#     """
#     _text_db: any = PrivateAttr(default=None)

#     def __init__(self: DzAzureChatOpenAI, config: dict, text_db=None, session=None) -> None:

#         platform_name:str  = str(config["PLATFORM"])
#         azure_endpoint:str = str(config["GENERATOR"]["AZURE_ENDPOINT"])
#         azure_key:str = str(config[platform_name]["AZURE_GENERATOR_KEY"])
#         azure_deployment:str = str(config["GENERATOR"]["AZURE_DEPLOYMENT"])
#         openai_api_version:str = str(config["GENERATOR"]["OPENAI_API_VERSION"])
#         temperature:float = float(config["GENERATOR"]["TEMPERATURE"])
#         max_tokens:int = int(config["GENERATOR"]["MAX_TOKENS"])

#         super().__init__(
#             azure_endpoint=azure_endpoint,
#             api_key=azure_key,
#             azure_deployment=azure_deployment,
#             openai_api_version=openai_api_version,
#             temperature=temperature,
#             max_tokens=max_tokens,
#         )
#         self._text_db = text_db

#     def _invoke(self, data, response_format):
#         """Helper method to decide which invocation mode to use."""
#         if response_format is not None:
#             json_llm = self.bind(response_format={"type": "json_object"})
#             return json_llm.invoke(data)
#         else:
#             return self.invoke(data)

#     def _log_tokens(self, response):
#         """Helper method to log token usage if database is available."""
#         if self._text_db is not None:
#             token_usage = response.response_metadata.get('token_usage', {})
#             doc_row = dict(
#                 input=token_usage.get('prompt_tokens', 0),
#                 output=token_usage.get('completion_tokens', 0),
#             )
#             doctoken = self._text_db.DocToken(**doc_row)
#             with Session(self._text_db.engine) as session:
#                 session.add(doctoken)
#                 session.commit()
#         else:
#             print("No database connection found", flush=True)
            
#     @retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(10))
#     def generate_response(
#         self: DzAzureChatOpenAI,
#         input_text: str,
#         input_image_url: str = None,
#         input_image_data=None,
#         response_format=None,
#     ) -> str:
#         """Generate a response for the input text (and optionally images) using the Azure Chat OpenAI model.

#         Args:
#             input_text (str): The text prompt.
#             input_image_url (str, optional): URL for an image. Defaults to None.
#             input_image_data (optional): Base64 image data. Defaults to None.
#             response_format (optional): If set, triggers JSON response mode.

#         Returns:
#             str: The generated response content.
#         """
#         try:
#             if input_text is None:
#                 raise ValueError("Input text cannot be None; please provide a valid string input.")

#             # Error if both image URL and image data are provided.
#             if input_image_url is not None and input_image_data is not None:
#                 print("You can either specify input_image_data or input_image_url, but not both.", flush=True)
#                 return None

#             # Text-only branch.
#             if input_image_url is None and input_image_data is None:
#                 response = self._invoke(input_text, response_format)

#             # Image URL branch.
#             elif input_image_url is not None:
#                 image_response = httpx.get(input_image_url)
#                 encoded_image = base64.b64encode(image_response.content).decode("utf-8")
#                 message = HumanMessage(content=[
#                     {"type": "text", "text": input_text},
#                     {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{encoded_image}"}},
#                 ])
#                 response = self._invoke([message], response_format)

#             # Image Data branch (assuming data is already in base64).
#             elif input_image_data is not None:
#                 message = HumanMessage(content=[
#                     {"type": "text", "text": input_text},
#                     {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{input_image_data}"}},
#                 ])
#                 response = self._invoke([message], response_format)

#             # Log the token usage.
#             self._log_tokens(response)
#             return response.content

#         except BadRequestError:
#             return None

#     def test_connection(self: DzAzureChatOpenAI) -> bool:
#         """Test the connection to the Azure Chat OpenAI model."""
#         return bool(self.invoke("What is aws?"))







































# """A class for interacting with the Azure Chat OpenAI model."""
# from __future__ import annotations

# from langchain_community.chat_models.azure_openai import AzureChatOpenAI
# from backend.core.generator import AbstractGenrator
# from backend.core.mixin_text_connection import MixinTestConnection
# from tenacity import retry, stop_after_attempt, wait_random_exponential
# import base64
# import httpx
# from sqlmodel import Session
# from langchain_core.messages import HumanMessage
# from pydantic.v1 import PrivateAttr
# from openai import BadRequestError
# from flask import copy_current_request_context



# # from backend.license_manager.billing_spike_guard import BillingSpikeGuard
# from backend.license_manager.billing_spike_guard import BillingSpikeGuard, BillingSpikeException
# # Instantiate the decorator with your desired limit
# billing_guard = BillingSpikeGuard()
# # print(f"[INIT] Billing guard created with limit = {billing_guard}", flush=True)
# from flask import Flask, Response, jsonify, request, send_file, session


# class DzAzureChatOpenAI(AbstractGenrator, MixinTestConnection, AzureChatOpenAI):
#     """A class for interacting with the Azure Chat OpenAI model.

#     This class handles generating responses for text as well as for image-based inputs,
#     with support for JSON mode responses when required.
#     """
#     _text_db: any = PrivateAttr(default=None)
#     _session:any = PrivateAttr(default=None)

#     def __init__(self: DzAzureChatOpenAI, config: dict, text_db=None, session=None) -> None:
#         # print("SSSSSSSSSSSSSSSSSSS-----------------> ", flask_session.get("email"), flush=True)


#         platform_name:str  = str(config["PLATFORM"])
#         azure_endpoint:str = str(config["GENERATOR"]["AZURE_ENDPOINT"])
#         azure_key:str = str(config[platform_name]["AZURE_GENERATOR_KEY"])
#         azure_deployment:str = str(config["GENERATOR"]["AZURE_DEPLOYMENT"])
#         openai_api_version:str = str(config["GENERATOR"]["OPENAI_API_VERSION"])
#         temperature:float = float(config["GENERATOR"]["TEMPERATURE"])
#         max_tokens:int = int(config["GENERATOR"]["MAX_TOKENS"])

#         super().__init__(
#             azure_endpoint=azure_endpoint,
#             api_key=azure_key,
#             azure_deployment=azure_deployment,
#             openai_api_version=openai_api_version,
#             temperature=temperature,
#             max_tokens=max_tokens,
#         )
#         self._text_db = text_db
#         self._session=session
        

#     def _invoke(self, data, response_format):
#         """Helper method to decide which invocation mode to use."""
#         if response_format is not None:
#             json_llm = self.bind(response_format={"type": "json_object"})
#             return json_llm.invoke(data)
#         else:
#             return self.invoke(data)

#     # @copy_current_request_context
#     def _log_tokens(self, response):
#         """Helper method to log token usage if database is available."""
#         try:
#             if self._text_db is not None:
#                 print("======================",self._session.get("email"),flush=True)
#                 token_usage = response.response_metadata.get('token_usage', {})
#                 doc_row = dict(
#                     input=token_usage.get('prompt_tokens', 0),
#                     output=token_usage.get('completion_tokens', 0),
#                     user_name = self._session.get("email")
#                 )
#                 doctoken = self._text_db.DocToken(**doc_row)
#                 with Session(self._text_db.engine) as session:
#                     session.add(doctoken)
#                     session.commit()
#             else:
#                 print("No database connection found", flush=True)
#         except Exception as e:
#             print(f"Error logging token usage: {e}", flush=True)
                
#     @billing_guard.limit_check_decorator()        
#     @retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(1))
#     def generate_response(
#         self: DzAzureChatOpenAI,
#         input_text: str,
#         input_image_url: str = None,
#         input_image_data=None,
#         response_format=None,
#     ) -> str:
#         """Generate a response for the input text (and optionally images) using the Azure Chat OpenAI model.

#         Args:
#             input_text (str): The text prompt.
#             input_image_url (str, optional): URL for an image. Defaults to None.
#             input_image_data (optional): Base64 image data. Defaults to None.
#             response_format (optional): If set, triggers JSON response mode.

#         Returns:
#             str: The generated response content.
#         """
#         try:
#             if self._session:
#                 print("se*************", self._session,flush=True)
#             if input_text is None:
#                 raise ValueError("Input text cannot be None; please provide a valid string input.")

#             # Error if both image URL and image data are provided.
#             if input_image_url is not None and input_image_data is not None:
#                 print("You can either specify input_image_data or input_image_url, but not both.", flush=True)
#                 return None

#             # Text-only branch.
#             if input_image_url is None and input_image_data is None:
#                 response = self._invoke(input_text, response_format)

#             # Image URL branch.
#             elif input_image_url is not None:
#                 image_response = httpx.get(input_image_url)
#                 encoded_image = base64.b64encode(image_response.content).decode("utf-8")
#                 message = HumanMessage(content=[
#                     {"type": "text", "text": input_text},
#                     {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{encoded_image}"}},
#                 ])
#                 response = self._invoke([message], response_format)

#             # Image Data branch (assuming data is already in base64).
#             elif input_image_data is not None:
#                 message = HumanMessage(content=[
#                     {"type": "text", "text": input_text},
#                     {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{input_image_data}"}},
#                 ])
#                 response = self._invoke([message], response_format)

#             # Log the token usage.
#             self._log_tokens(response)
#             return response.content

#         except BadRequestError as e:
#             print("generator error.........",e,flush=True)
#             return None

#     def test_connection(self: DzAzureChatOpenAI) -> bool:
#         """Test the connection to the Azure Chat OpenAI model."""
#         return bool(self.invoke("What is aws?"))

















"""A class for interacting with the Azure Chat OpenAI model."""
from __future__ import annotations

from langchain_community.chat_models.azure_openai import AzureChatOpenAI

from backend.core.generator import AbstractGenrator
from backend.core.mixin_text_connection import MixinTestConnection
from tenacity import (
    retry,
    stop_after_attempt,
    wait_random_exponential,
)
import base64
import httpx
from sqlmodel import Session

from langchain_core.messages import HumanMessage

from pydantic.v1 import PrivateAttr
from openai import BadRequestError
import inspect

# from backend.license_manager.billing_spike_guard import BillingSpikeGuard
from backend.license_manager.billing_spike_guard import BillingSpikeGuard, BillingSpikeException
# Instantiate the decorator with your desired limit
billing_guard = BillingSpikeGuard()
# print(f"[INIT] Billing guard created with limit = {billing_guard}", flush=True)
from flask import Flask, Response, jsonify, request, send_file, session
from backend.utils.userinfo import get_current_user

class DzAzureChatOpenAI(AbstractGenrator,MixinTestConnection,AzureChatOpenAI):
    """A class for interacting with the Azure Chat OpenAI model.

    This class inherits from AbstractGenrator for general generator functionality,
    MixinTestConnection for testing connection to the model, and AzureChatOpenAI for
    interfacing with the Azure Chat OpenAI model.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'GENERATOR', 'AZURE_ENDPOINT', 'AZURE_KEY', 'AZURE_DEPLOYMENT',
            'OPENAI_API_VERSION', 'TEMPERATURE', and 'MAX_TOKENS' necessary
            for initializing the AzureChatOpenAI instance.

    Attributes:
    ----------
        None

    Methods:
    -------
        __init__: Initializes the DzAzureChatOpenAI \
            instance with the provided configuration.
        generate_response: Generates a response for the \
            input text using the Azure Chat OpenAI model.
        test_connection: Tests the connection to the Azure Chat OpenAI model.

    """

    _text_db: any = PrivateAttr(default=None)
    _username:any = PrivateAttr(default=None)

    def __init__(self:DzAzureChatOpenAI,config: dict, text_db=None, username=None) -> None:

        platform_name:str  = str(config["PLATFORM"])

        azure_endpoint:str = str(config["GENERATOR"]["AZURE_ENDPOINT"])
        azure_key:str = str(config[platform_name]["AZURE_GENERATOR_KEY"])

        azure_deployment:str = str(config["GENERATOR"]["AZURE_DEPLOYMENT"])
        openai_api_version:str = str(config["GENERATOR"]["OPENAI_API_VERSION"])
        temperature:float = float(config["GENERATOR"]["TEMPERATURE"])
        max_tokens:int = int(config["GENERATOR"]["MAX_TOKENS"])


        super().__init__(azure_endpoint = azure_endpoint,
                         api_key=azure_key,
                         azure_deployment = azure_deployment,
                         openai_api_version=openai_api_version,
                         temperature=temperature,
                         max_tokens=max_tokens)
        
        self._text_db=text_db
        self._username=username
    
    def set_username(self, user_name):
        self._username = user_name
        
    def get_caller_class_and_function(self):
        skip_modules = {"tenacity", "retrying", "flask", "sqlalchemy"}
        stack = inspect.stack()

        for frame_info in stack[1:]:
            module = frame_info.frame.f_globals.get("__name__", "")
            function_name = frame_info.function
            cls_instance = frame_info.frame.f_locals.get("self")

            # Skip if no instance or calling from this same class
            if not cls_instance or cls_instance.__class__.__name__ == self.__class__.__name__:
                continue

            # Skip common utility/decorator modules
            if any(skip in module for skip in skip_modules):
                continue

            # Found valid caller
            class_name = cls_instance.__class__.__name__
            return f"{class_name}.{function_name}"

        return "UnknownCaller"

    @billing_guard.limit_check_decorator()
    @retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(10))
    def generate_response(self:DzAzureChatOpenAI, input_text:str, 
                          input_image_url:str=None, input_image_data=None) -> str:
        """Generate a response for the input text using the Azure Chat OpenAI model.

        Args:
        ----        self._text_db=text_db

            input_text (str): The input text for which response needs to be generated.
            input_image_url (str): The input image url for which response needs to be generated.
            input_image_data (str): The input image data for which response needs to be generated

        Returns:
        -------
            str: The generated response from the Azure Chat OpenAI model.

        
        """
        print("***************.......before  try......*******************", flush=True)
        print("**************input_text: ", input_text, flush=True)
        print("se*************", self._username,flush=True)
        caller_name = self.get_caller_class_and_function()
        print("caller _function: ", caller_name, type(caller_name) ,flush=True)
        user_name = self._username
        if not user_name:
            user_name = "data-ingestion"
        print("user_name:",self._username,flush=True)
        try:
            if input_text is None:
                raise ValueError("Input text can not be None, Provide a valid s string input")
            elif input_image_url is None and input_image_data is None: 
                response = self.invoke(input_text)
                
                if self._text_db is not None:
                    doc_row = dict(
                        input=response.response_metadata.get('token_usage', {}).get('prompt_tokens', 0),
                        output=response.response_metadata.get('token_usage', {}).get('completion_tokens', 0),
                        user_name=user_name,
                        func_name=caller_name  # ✅ Ensure this sis a string
                    )
                    
                    doctoken = self._text_db.DocToken(**doc_row)
                    with Session(self._text_db.engine) as session:
                        session.add(doctoken)
                        session.commit()
                else:
                    print("No database connection found", flush=True)

                
                return response.content
            elif input_image_url is not None and input_image_data is None:
                image_data = base64.b64encode(httpx.get(input_image_url).content).decode("utf-8")
                message = HumanMessage(
                    content=[
                        {"type": "text", "text":input_text },
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{image_data}"},
                        },
                    ]
                )

                response = self.invoke([message])
                
                if self._text_db is not None:
                    # user_name = self._session.get("email")
                    doc_row = dict(
                        input=response.response_metadata.get('token_usage', {}).get('prompt_tokens', 0),
                        output=response.response_metadata.get('token_usage', {}).get('completion_tokens', 0),
                        user_name=user_name,
                        func_name=caller_name
                    )

                    # user_name=user_name
                    doctoken = self._text_db.DocToken(**doc_row)
                    with Session(self._text_db.engine) as session:
                        session.add(doctoken)
                        session.commit()
                else:
                    print("No database connection found", flush=True)
                return response.content
            elif input_image_url is None and input_image_data is not None:
                message = HumanMessage(
                    content=[
                        {"type": "text", "text":input_text},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{input_image_data}"},
                        },
                    ]
                )

                response = self.invoke([message])
                
                if self._text_db is not None:
                    # user_name = self._session.get("email")
                    doc_row = dict(input= response.response_metadata.get('token_usage',{}).get('prompt_tokens',0),
                        output= response.response_metadata.get('token_usage',{}).get('completion_tokens',0),
                        user_name=user_name,
                        func_name=caller_name
                        )
                    # user_name=user_name
                    
                    doctoken = self._text_db.DocToken(**doc_row)
                    with Session(self._text_db.engine) as session:
                        session.add(doctoken)
                        session.commit()
                else:
                    print("No database connection found", flush=True)

                return response.content
            elif input_image_url is None and input_image_data is not None:
                print("you can either specify input_image_data or input_image_url, but not both.", flush=True)
                return None
            else:
                print("Invalid condition reached", flush=True)
                return None
        
        except Exception as e:
            print("EEEEEEEEEEEEEEEEEEEE: ", e, flush=True)
            # raise
        
        except BillingSpikeException as e:
            print(f"[BillingGuard Exception] {e}", flush=True)
            raise  # Propagate it up to Flask or calling context


        except BadRequestError:
            return None

    def test_connection(self:DzAzureChatOpenAI) -> bool:
        """Test the connection to the Azure Chat OpenAI model.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        return bool(self.invoke("What is aws?"))