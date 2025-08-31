from abc import ABC, abstractmethod
from typing import Any, Optional, Dict
from sqlmodel import Session
from enum import Enum
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

class ApplicationType(Enum):
    """Enum for different application types."""
    SAAS = "saas"
    MANAGED = "managed"

class SubscriptionHandler(ABC):
    """Abstract base class for handling subscription-based token logging."""
    
    def __init__(self, application_type: ApplicationType, session: Dict[str, Any], config: dict, text_db: Any = None,rate_limiter=None):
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
        self._session = session       
    
    def rate_limit(self):
        """Check if rate limiting is enabled and apply it."""
        if self.rate_limiter:
            self.rate_limiter.acquire()
        else:
            logger.bind(phase="application").error("Warning: rate limiter is not set ")

    def log_tokens(self, response: Any,feature = None) -> None:
        """Log tokens for SaaS application."""

        username = self.session.get('user_name') or self.session.get('username')
        subscription_id = self.session['subscription_id']
        subscription_plan_id = self.session['subscription_plan_id']
        logger.bind(phase="application").info(f"Sub details in the saas handler is : username {username}, sub_id {subscription_id} ,sub_plan_id {subscription_plan_id}")
        
        try:
            if self.text_db is not None:
                # Handle different response formats
                if hasattr(response, 'response_metadata'):
                    # Original format (OpenAI-like)
                    token_usage = response.response_metadata.get('token_usage', {})
                    input_tokens = token_usage.get('prompt_tokens', 0)
                    output_tokens = token_usage.get('completion_tokens', 0)
                    func_name = 'upload_doc'  # default
                elif isinstance(response, dict) and 'usage' in response:
                    # Perplexity format
                    token_usage = response.get('usage', {})
                    input_tokens = token_usage.get('prompt_tokens', 0)
                    output_tokens = token_usage.get('completion_tokens', 0)
                    func_name = feature or 'sonarq'  # use feature parameter
                else:
                    logger.bind(phase="application").warning("Unknown response format for token logging")
                    return
                
                doc_row = {
                    'plan_id': subscription_plan_id,
                    'user_name': username,
                    'func_name': func_name,
                    'subscription_id': subscription_id,
                    'application_type': self.application_type.value,
                    'input': input_tokens,
                    'output': output_tokens,
                }
                
                # Create and save the token record
                doctoken = self.text_db.DocToken(**doc_row)
                
                with Session(self.text_db.engine) as session:
                    session.add(doctoken)
                    session.commit()
                    logger.bind(phase="application").info("SaaS tokens logged successfully",)
                
                # Signal workflow
                self.signal_workflow(output_tokens, subscription_id)
                
        except Exception as e:
            logger.bind(phase="application").error(f"Error logging SaaS tokens: {str(e)}")
    
    def signal_workflow(self, output_tokens: int, subscription_id: str) -> None:
        """Signal SaaS workflow to increment token count."""
        try:
            from src.backend.temporal_workflows.temporal_utils import TemporalUtils
            temporal_utils = TemporalUtils()
            temporal_utils.signal_workflow(
                subscription_id,
                "increment_token_count",
                output_tokens
            )
            logger.bind(phase="application").info(f"Signaled SaaS workflow for subscription {subscription_id} to increment tokens by {output_tokens}", flush=True)
        except Exception as e:
            logger.bind(phase="application").error(f"Error signaling SaaS workflow: {str(e)}", flush=True)

class ManagedSubscriptionHandler(SubscriptionHandler):  # Fixed typo: was "MaanagedSubscriptionHandler"
    """Handler for Managed application token logging."""
    
    def __init__(self, application_type: ApplicationType, session: Dict[str, Any], config: dict, text_db: Any, rate_limiter: Optional[Any] = None):
        super().__init__(application_type, session, config, text_db, rate_limiter)
        
    def _has_request_context(self) -> bool:
        """Check if we're in a Flask request context."""
        try:
            from flask import has_request_context
            return has_request_context()
        except Exception:
            return False
    
    def _get_username_from_session(self) -> Optional[str]:
        """Extract username from session, trying multiple possible keys."""
        # Handle empty session gracefully
        if not self.session:
            logger.bind(phase="application").warning("⚠️ Session is empty")
            return None
                    
        # Try multiple possible keys for username
        possible_keys = ['email', 'username', 'user_email', 'user_name']
        
        for key in possible_keys:
            if key in self.session and self.session[key]:
                username = self.session[key]
                logger.bind(phase="application").info(f"✅ Found username '{username}' using key '{key}'")
                return username
        
        logger.bind(phase="application").info(f"❌ No username found in session keys: {list(self.session.keys())}")
        return None
    
    def _get_current_username(self) -> str:
        """Get username with fallback strategies."""
        # First try to get from the stored session
        username = self._get_username_from_session()
        
        if username:
            return username
            
        # Try to get from Flask request context if available
        if self._has_request_context():
            try:
                from flask import request, session as flask_session
                
                # Try Flask session (current request session)
                possible_session_keys = ['email', 'username', 'user_email', 'user_name']
                for key in possible_session_keys:
                    if key in flask_session and flask_session[key]:
                        username = flask_session[key]
                        logger.bind(phase="application").info(f"✅ Got username '{username}' from Flask session key '{key}'")
                        # Update our stored session for future use
                        if not self.session:
                            self.session = {}
                        self.session[key] = username
                        return username
                
                # Try request form data
                if hasattr(request, 'form'):
                    for key in ['username', 'email', 'user_email']:
                        if key in request.form and request.form[key]:
                            username = request.form[key]
                            logger.bind(phase="application").info(f"✅ Got username '{username}' from request form key '{key}'")
                            return username
                    
                # Try request headers
                header_keys = ['X-User-Email', 'X-Username', 'X-User', 'Authorization']
                for header_key in header_keys:
                    username = request.headers.get(header_key)
                    if username:
                        logger.bind(phase="application").info(f"✅ Got username '{username}' from request header '{header_key}'")
                        return username
                
                # Debug: Print all available session and form data
                logger.bind(phase="application").info(f"🔍 Flask session keys: {list(flask_session.keys())}")
                if hasattr(request, 'form'):
                    print(f"🔍 Request form keys: {list(request.form.keys())}", flush=True)
                print(f"🔍 Request headers: {dict(request.headers)}", flush=True)
                    
            except Exception as e:
                logger.bind(phase="application").error(f"⚠️ Error getting username from request context: {e}")
        
        # Try to get from application context if available
        try:
            from flask import g
            if hasattr(g, 'user') and g.user:
                username = getattr(g.user, 'email', getattr(g.user, 'username', str(g.user)))
                logger.bind(phase="application").info(f"✅ Got username '{username}' from Flask g.user")
                return username
        except Exception as e:
            logger.bind(phase="application").warning(f"⚠️ Error getting username from Flask g: {e}", flush=True)
        
        # Final fallback
        logger.bind(phase="application").warning("⚠️ Using fallback username - no user context found")
        return "unknown_user"
        
    def rate_limit(self):
        """Check if rate limiting is enabled and apply it."""
        if self.rate_limiter:
            self.rate_limiter.acquire()
        else:
            logger.bind(phase="application").info("Rate limiter is not set for ManagedSubscriptionHandler")

    
    def log_tokens(self, response: Any, feature=None) -> None:
        try:
            username = self._get_current_username()
                
            if self.text_db is not None:
                token_usage = response.response_metadata.get('token_usage', {})
                
                doc_row = {
                    'input': token_usage.get('prompt_tokens', 0),
                    'output': token_usage.get('completion_tokens', 0),
                    'user_name': username,
                    'func_name': feature
                }
                logger.bind(phase="application").info(f"🔄 Logging tokens: {doc_row}")
                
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
    def create_handler(config: dict, text_db: Any = None, session: Dict[str, Any] = None, rate_limiter = None) -> SubscriptionHandler:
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
            return SaasSubscriptionHandler(application_type, session, config, text_db)
            
        elif application_type == ApplicationType.MANAGED:
            return ManagedSubscriptionHandler(application_type, session, config, text_db, rate_limiter=rate_limiter)
        else:
            raise ValueError(f"Unsupported application type: {application_type}")
