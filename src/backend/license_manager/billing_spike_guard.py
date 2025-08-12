# src/backend/license_manager/billing_decorator.py
from functools import wraps
from flask import jsonify
from sqlmodel import Session, text
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

def saas_billing_spike_guard(func):
    """
    Billing spike guard decorator - works like @trace
    
    Usage:
        from src.backend.license_manager.billing_decorator import billing_spike_guard
        
        @billing_spike_guard
        def upload_docs(self):
            # Your function logic
            pass
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        if hasattr(func, '__self__'):
            instance = func.__self__
            call_args = args
        else:
            instance = args[0] if args else None
            call_args = args
        
        class_name = instance.__class__.__name__ if hasattr(instance, '__class__') else "Global"
        
        logger.bind(phase="saas_manager").info(f"[BillingSpikeGuard] Checking billing for {class_name}.{func.__name__}")
        
        try:
            # Get subscription details from the function's class instance
            subscription_id = instance.session["subscription_id"] 
            subscription_plan_id = instance.session["subscription_plan_id"]
            

            # **FIX: Proper extraction of subscription_id from tuple/list**
            if isinstance(subscription_id, (list, tuple)) and len(subscription_id) > 0:
                actual_subscription_id = subscription_id[0]
            else:
                actual_subscription_id = subscription_id
                
            # Handle plan_id (usually already a string)
            if isinstance(subscription_plan_id, (list, tuple)) and len(subscription_plan_id) > 0:
                actual_plan_id = subscription_plan_id[0]
            else:
                actual_plan_id = subscription_plan_id
            
            # **FIX: Ensure we have strings, not other types**
            actual_subscription_id = str(actual_subscription_id) if actual_subscription_id is not None else None
            actual_plan_id = str(actual_plan_id) if actual_plan_id is not None else None
            

            # Get database connection
            text_db = instance.text_db 

            if not text_db:
                return func(*call_args, **kwargs)

            if not actual_subscription_id or not actual_plan_id:
                return func(*call_args, **kwargs)

            # Get total output tokens
            token_query = """
                SELECT COALESCE(SUM(output), 0) AS total_output_tokens 
                FROM doctoken 
                WHERE subscription_id = :sub_id AND plan_id = :plan_id
            """
            
            query_params = {
                "sub_id": actual_subscription_id,
                "plan_id": actual_plan_id
            }
                        
            try:
                token_result = text_db.execute_query(token_query, query_params)
                
                # **FIX: Handle different result formats**
                total_output_tokens = 0
                
                if token_result and len(token_result) > 0:
                    first_row = token_result[0]
                    
                    if isinstance(first_row, dict):
                        # Result is a dictionary
                        total_output_tokens = int(first_row.get('total_output_tokens', 0))
                    elif isinstance(first_row, (list, tuple)):
                        # Result is a tuple/list
                        total_output_tokens = int(first_row[0])
                    elif hasattr(first_row, 'total_output_tokens'):
                        # Result is an object with attributes
                        total_output_tokens = int(first_row.total_output_tokens)
                    else:
                        # Single value
                        total_output_tokens = int(first_row)
                else:
                    total_output_tokens = 0
                    
                logger.bind(phase="saas_manager").info(f"[BillingSpikeGuard] Total output tokens: {total_output_tokens}")
                
            except Exception as e:
                logger.bind(phase="saas_manager").error(f"Token query error: {str(e)}")
                # On query error, allow access but log the issue
                return func(*call_args, **kwargs)

            # Check if it's a trial plan
            trial_plan_ids = [instance.cfg["SAAS_DEPLOYMENT"]["TRIAL_PLAN"]]
            is_trial_explicit = actual_plan_id in trial_plan_ids
            trial_plan_limit = instance.cfg["SAAS_DEPLOYMENT"]["TRIAL_PLAN_LIMIT"]

            #print("total output token : ",total_output_tokens, flush=True)
            # **FOR TESTING - Uncomment to force trigger**
            # total_output_tokens = 6000  # Force exceed limit for testing

            # Check trial plan limit (5000 tokens) OR any plan limit
            if is_trial_explicit or total_output_tokens >= instance.cfg["SAAS_DEPLOYMENT"]["TRIAL_PLAN_LIMIT"]:
                msg = (f"You've reached your usage limit of {trial_plan_limit} tokens "
                       f"(used: {total_output_tokens:,}). Upgrade to a paid plan to continue using the service.")
                logger.bind(phase="saas_manager").info(f"Usage limit exceeded for {actual_subscription_id}: {msg}")
                
                return jsonify({
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": str(msg),
                    }
                }), 200

            else:
                logger.bind(phase="saas_manager").info(f"[BillingSpikeGuard] ✅ Billing check passed for {class_name}.{func.__name__} (used: {total_output_tokens}/{trial_plan_limit})")
                return func(*call_args, **kwargs)

        except KeyError as e:
            logger.bind(phase="saas_manager").error(f"BillingSpikeGuard session error: {str(e)}")
            return func(*call_args, **kwargs)
            
        except Exception as e:
            logger.bind(phase="saas_manager").error(f"BillingSpikeGuard error: {str(e)}")
            return func(*call_args, **kwargs)

    return wrapper



def marketplace_billing_spike_guard(func):
    """
    A decorator that restricts access to a method if the total number of 
    output tokens in the `doctoken` table exceeds the configured max token value.
    Assumes the instance has a `_text_db` attribute with a SQLModel engine.
    
    This decorator handles both:
    1. Direct decoration of instance methods
    2. Dynamic application to already-bound methods
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        # Determine if this is a bound method or unbound method
        if hasattr(func, '__self__'):
            # This is a bound method (dynamically applied case)
            instance = func.__self__
            # args doesn't contain self in this case
            call_args = args
        else:
            # This is an unbound method (direct decoration case)
            # First argument is self
            instance = args[0] if args else None
            call_args = args
        
        class_name = instance.__class__.__name__ if hasattr(instance, '__class__') else "Global"
        logger.bind(phase="marketplace").info(f"[BillingSpikeGuard] Checking billing for {class_name}.{func.__name__}")

        # Try different possible database attribute names
        db = None
        for db_attr in ['_text_db', 'text_db', 'db']:
            db = getattr(instance, db_attr, None)
            if db is not None:
                break

        if db is None:
            logger.warning("[BillingSpikeGuard] No database connection found. Skipping billing check.")
            return func(*call_args, **kwargs)

        with Session(db.engine) as session:
            # Fetch total output tokens
            token_sum_query = text("SELECT COALESCE(SUM(output), 0) AS total_output_tokens FROM doctoken;")
            total_output_tokens = session.execute(token_sum_query).scalar() or 0

            # Fetch max token limit
            limit_query = text("SELECT max_token_value FROM token_limit_config LIMIT 1;")
            max_token_limit = session.execute(limit_query).scalar()
            
            logger.info(f"[BillingSpikeGuard] Total output tokens used: {total_output_tokens}")
            logger.info(f"[BillingSpikeGuard] Token limit set to: {max_token_limit}")
            logger.info("[BillingSpikeGuard] Entering token usage validation...")

            if total_output_tokens >= max_token_limit:
                msg = "Token limit exceeded. Please contact your SuperAdmin."
                logger.error(f"[BillingSpikeGuard] {msg}")
                raise PermissionError(msg)

            logger.info("[BillingSpikeGuard] Billing check passed. Executing function.")
            return func(*call_args, **kwargs)

    return wrapper


