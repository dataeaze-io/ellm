from abc import ABC, abstractmethod
from typing import Any, Optional, Dict
from sqlmodel import Session
from enum import Enum

class ApplicationType(Enum):
    """Enum for different application types."""
    SAAS = "saas"
    # Add more application types as needed

class SubscriptionHandler(ABC):
    """Abstract base class for handling subscription-based token logging."""
    
    def __init__(self, application_type: ApplicationType, text_db: Any = None, **kwargs):
        """Initialize subscription handler with flexible parameters.
        
        Args:
            application_type (ApplicationType): Type of application
            text_db (Any): Database connection for token logging
            **kwargs: Additional parameters specific to each application type
        """
        self.application_type = application_type
        self.text_db = text_db
        self.config = kwargs
    
    @abstractmethod
    def log_tokens(self, response: Any) -> None:
        """Log tokens for the specific application type."""
        pass
    
    @abstractmethod
    def signal_workflow(self, output_tokens: int) -> None:
        """Signal workflow for token increment."""
        pass

class SaasSubscriptionHandler(SubscriptionHandler):
    """Handler for SaaS application token logging."""
    
    def __init__(self, application_type: ApplicationType, text_db: Any, subscription_id: str, subscription_plan_id: str, **kwargs):
        super().__init__(application_type, text_db, **kwargs)
        self.subscription_id = subscription_id
        self.subscription_plan_id = subscription_plan_id
    
    def log_tokens(self, response: Any) -> None:
        """Log tokens for SaaS application."""
        try:
            if self.text_db is not None:
                token_usage = response.response_metadata.get('token_usage', {})
                
                doc_row = {
                    'plan_id': self.subscription_plan_id,
                    'subscription_id': self.subscription_id,
                    'application_type': self.application_type.value,
                    'input': token_usage.get('prompt_tokens', 0),
                    'output': token_usage.get('completion_tokens', 0),
                }
                print(f"SaaS doc_row: {doc_row}", flush=True)
                
                # Create and save the token record
                doctoken = self.text_db.DocToken(**doc_row)
                
                with Session(self.text_db.engine) as session:
                    session.add(doctoken)
                    session.commit()
                    print("SaaS tokens logged successfully", flush=True)
                
                # Signal workflow
                output_tokens = token_usage.get('completion_tokens', 0)
                self.signal_workflow(output_tokens)
                
        except Exception as e:
            print(f"Error logging SaaS tokens: {str(e)}", flush=True)
    
    def signal_workflow(self, output_tokens: int) -> None:
        """Signal SaaS workflow to increment token count."""
        try:
            from src.backend.temporal_workflows.temporal_utils import TemporalUtils
            temporal_utils = TemporalUtils()
            temporal_utils.signal_workflow(
                self.subscription_id,
                "increment_saas_token_count",
                output_tokens
            )
            print(f"Signaled SaaS workflow for subscription {self.subscription_id} to increment tokens by {output_tokens}", flush=True)
        except Exception as e:
            print(f"Error signaling SaaS workflow: {str(e)}", flush=True)

class SubscriptionHandlerFactory:
    """Factory class to create appropriate subscription handlers."""
    
    @staticmethod
    def create_handler(application_type: ApplicationType, text_db: Any = None, **kwargs) -> SubscriptionHandler:
        """Create appropriate subscription handler based on application type.
        
        Args:
            application_type (ApplicationType): Type of application
            text_db (Any): Database connection for token logging
            **kwargs: Application-specific parameters
            
        Returns:
            SubscriptionHandler: Configured subscription handler
            
        Raises:
            ValueError: If required parameters are missing or application type is unsupported
        """
        
        if application_type == ApplicationType.SAAS:
            required_params = ['subscription_id', 'subscription_plan_id']
            missing_params = [param for param in required_params if param not in kwargs]
            if missing_params:
                raise ValueError(f"SaaS handler requires: {missing_params}")
            return SaasSubscriptionHandler(application_type, text_db, **kwargs)
        else:
            raise ValueError(f"Unsupported application type: {application_type}")
