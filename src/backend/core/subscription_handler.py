from abc import ABC, abstractmethod
from typing import Any, Optional, Dict
from sqlmodel import Session
from enum import Enum
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

class ApplicationType(Enum):
    """Enum for different application types."""
    SAAS = "saas"
    MANAGED = "managed"
    # Add more application types as needed

class SubscriptionHandler(ABC):
    """Abstract base class for handling subscription-based token logging."""
    
    def __init__(self, application_type: ApplicationType, session: Dict[str, Any], config: dict, text_db: Any = None,username: Optional[str] = None, rate_limiter=None):
        """Initialize subscription handler with flexible parameters.
        
        Args:
            application_type (ApplicationType): Type of application
            session (Dict[str, Any]): Session dictionary containing user/subscription data
            text_db (Any): Database connection for token logging
            **kwargs: Additional parameters specific to each application type
        """
        self.application_type = application_type
        self.session = session
        self.text_db = text_db
        self.rate_limiter = rate_limiter
        self.config = config
        self.username = username  # Optional username for Managed applications
    
    @abstractmethod
    def log_tokens(self, response: Any,feature=None) -> None:
        """Log tokens for the specific application type."""
        pass
    
    @abstractmethod
    def signal_workflow(self, output_tokens: int) -> None:
        """Signal workflow for token increment."""
        pass

class SaasSubscriptionHandler(SubscriptionHandler):
    """Handler for SaaS application token logging."""
    
    def __init__(self, application_type: ApplicationType, session: Dict[str, Any], config: dict, text_db: Any):
        super().__init__(application_type, session, config, text_db)
        
        # Get IDs from session
        self.subscription_id = self.session.get("subscription_id")
        self.subscription_plan_id = self.session.get("subscription_plan_id")
        
        # Validate required session data
        if not self.subscription_id:
            raise ValueError("subscription_id not found in session")
        if not self.subscription_plan_id:
            raise ValueError("subscription_plan_id not found in session")
        
    def rate_limit(self):
        """Check if rate limiting is enabled and apply it."""
        if self.rate_limiter:
            self.rate_limiter.acquire()
        else:
            raise ValueError("Rate limiter is not set for ManagedSubscriptionHandler")
    
    def log_tokens(self, response: Any,feature = None) -> None:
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

class ManagedSubscriptionHandler(SubscriptionHandler):  # Fixed typo: was "MaanagedSubscriptionHandler"
    """Handler for Managed application token logging."""
    
    def __init__(self, application_type: ApplicationType, session: Dict[str, Any], config: dict, text_db: Any,username: Optional[str], rate_limiter: Optional[Any] = None):
        super().__init__(application_type, session, config, text_db,username, rate_limiter)
        
        # Get required data from session
        self.username = username # Check both email and username
        print(f"Managed handler initialized with username: {self.username}", flush=True)
        
        # Validate required session data
        if not self.username:
            raise ValueError("username/email not found in session")
        
    def rate_limit(self):
        """Check if rate limiting is enabled and apply it."""
        if self.rate_limiter:
            self.rate_limiter.acquire()
        else:
            raise ValueError("Rate limiter is not set for ManagedSubscriptionHandler")

    
    def log_tokens(self, response: Any, feature=None) -> None:
        try:
            if self.username is None:
                print("Token logging skipped: No username provided.", flush=True)
                return
                
            if self.text_db is not None:
                token_usage = response.response_metadata.get('token_usage', {})
                
                doc_row = {
                    'input': token_usage.get('prompt_tokens', 0),
                    'output': token_usage.get('completion_tokens', 0),
                    'user_name': self.username,
                    'func_name': feature
                }
                
                # Improved session handling with proper exception management
                with Session(self.text_db.engine) as session:
                    try:
                        doctoken = self.text_db.DocToken(**doc_row)
                        session.add(doctoken)
                        session.commit()
                        session.refresh(doctoken)  # Ensure the object is refreshed
                        logger.bind(phase="application").info(f"Successfully logged token with ID: {doctoken.id}")
                    except Exception as db_error:
                        logger.bind(phase="application").error(f"Database error: {str(db_error)}")
                        session.rollback()  # Now properly within session context
                        raise  # Re-raise the exception to be handled by outer try-catch
            else:
                logger.bind(phase="application").error(f"Successfully logged token with ID: {doctoken.id}")
                raise ValueError("Database connection (text_db) is not available")
                        
        except Exception as e:
            logger.bind(phase="application").error(f"Error logging tokens: {str(e)}")
            raise

            
    def signal_workflow(self, output_tokens: int) -> None:
        """Signal Managed workflow to increment token count."""
        try:
            # Add your managed workflow signaling logic here
            print(f"Managed workflow signaling not implemented yet for {output_tokens} tokens", flush=True)
        except Exception as e:
            print(f"Error signaling Managed workflow: {str(e)}", flush=True)

    

class SubscriptionHandlerFactory:
    """Factory class to create appropriate subscription handlers."""
    
    @staticmethod
    def create_handler(config: dict, text_db: Any = None, username: Any = None, session: Dict[str, Any] = None, rate_limiter = None) -> SubscriptionHandler:
        """Create appropriate subscription handler based on application type.
        
        Args:
            application_type (ApplicationType): Type of application
            session (Dict[str, Any]): Session dictionary containing user/subscription data
            text_db (Any): Database connection for token logging
            **kwargs: Additional parameters specific to each application type
            
        Returns:
            SubscriptionHandler: Configured subscription handler
            
        Raises:
            ValueError: If required session data is missing or application type is unsupported
        """
        # Get application type from config
        app_type_value = config.get("APPLICATION_TYPE")
        
        if app_type_value is None:
            raise ValueError("APPLICATION_TYPE not found in config")
        
        # Convert string to enum if necessary
        if isinstance(app_type_value, str):
            try:
                application_type = ApplicationType(app_type_value.lower())
            except ValueError:
                raise ValueError(f"Invalid application type: {app_type_value}")
        elif isinstance(app_type_value, ApplicationType):
            application_type = app_type_value
        else:
            raise ValueError(f"APPLICATION_TYPE must be string or ApplicationType enum, got {type(app_type_value)}")
        
        # Ensure session is provided
        if session is None:
            session = {}
        
        # Create appropriate handler based on application type
        if application_type == ApplicationType.SAAS:
            # Check for required session keys
            required_session_keys = ['subscription_id', 'subscription_plan_id']
            missing_keys = [key for key in required_session_keys if key not in session]
            if missing_keys:
                raise ValueError(f"SaaS handler requires session keys: {missing_keys}")
            return SaasSubscriptionHandler(application_type, session, config, text_db)
            
        elif application_type == ApplicationType.MANAGED:
            return ManagedSubscriptionHandler(application_type, session, config, text_db, username=username, rate_limiter=rate_limiter)

        else:
            raise ValueError(f"Unsupported application type: {application_type}")
