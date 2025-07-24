# src/backend/license_manager/billing_decorator.py
from functools import wraps
from flask import jsonify
from functools import wraps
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
    def wrapper(self_func, *args, **kwargs):
        # Attempt to get class name from the first arg (typically 'self')
        class_name = self_func.__class__.__name__ if hasattr(self_func, '__class__') else "Global"
        
        logger.bind(phase="saas_manager").info(f"[BillingSpikeGuard] Checking billing for {class_name}.{func.__name__}")
        
        try:
            # Get subscription details from the function's class instance
            subscription_id = self_func.session["subscription_id"] 
            subscription_plan_id = self_func.session["subscription_plan_id"]
            

            # **FIX: Proper extraction of subscription_id from tuple/list**
            if isinstance(subscription_id, (list, tuple)) and len(subscription_id) > 0:
                actual_subscription_id = subscription_id[0]
            else:
                actual_subscription_id = subscription_id
                
            # Handle plan_id (usually already a string)
            if isinstance(subscription_plan_id, (list, tuple)) and len(subscription_plan_id) > 0:
                actual_plan_id = subscription_plan_id
            else:
                actual_plan_id = subscription_plan_id
            
            # **FIX: Ensure we have strings, not other types**
            actual_subscription_id = str(actual_subscription_id) if actual_subscription_id is not None else None
            actual_plan_id = str(actual_plan_id) if actual_plan_id is not None else None
            

            # Get database connection
            text_db = self_func.text_db 

            if not text_db:
                return func(self_func, *args, **kwargs)

            if not actual_subscription_id or not actual_plan_id:
                return func(self_func, *args, **kwargs)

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
                return func(self_func, *args, **kwargs)

            # Check if it's a trial plan
            is_trial_plan = actual_plan_id and ('trial' in actual_plan_id.lower())
            trial_plan_ids = [self_func.cfg["SAAS_DEPLOYMENT"]["TRIAL_PLAN"]]
            is_trial_explicit = actual_plan_id in trial_plan_ids

            # **FOR TESTING - Uncomment to force trigger**
            # total_output_tokens = 6000  # Force exceed limit for testing

            # Check trial plan limit (5000 tokens) OR any plan limit
            if is_trial_explicit or total_output_tokens >= self_func.cfg["SAAS_DEPLOYMENT"]["TRIAL_PLAN_LIMIT"]:
                msg = (f"You've reached your usage limit of 5,000 tokens "
                       f"(used: {total_output_tokens:,}). Upgrade to a paid plan to continue using the service.")
                logger.bind(phase="saas_manager").info(f"Usage limit exceeded for {actual_subscription_id}: {msg}")
                
                return jsonify({
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": str(msg),
                    }
                }), 429

            else:
                logger.bind(phase="saas_manager").info(f"[BillingSpikeGuard] ✅ Billing check passed for {class_name}.{func.__name__} (used: {total_output_tokens}/5000)", flush=True)
                return func(self_func, *args, **kwargs)

        except KeyError as e:
            logger.bind(phase="saas_manager").error(f"BillingSpikeGuard session error: {str(e)}")
            return func(self_func, *args, **kwargs)
            
        except Exception as e:
            logger.bind(phase="saas_manager").error(f"BillingSpikeGuard error: {str(e)}")
            return func(self_func, *args, **kwargs)

    return wrapper



def marketplace_billing_spike_guard(func):
    """
    A decorator that restricts access to a method if the total number of 
    output tokens in the `doctoken` table exceeds the configured max token value.
    Assumes the instance has a `_text_db` attribute with a SQLModel engine.
    """
    @wraps(func)
    def wrapper(self_func,*args, **kwargs):
        class_name = self_func.__class__.__name__ if hasattr(self_func, '__class__') else "Global"
        logger.bind(phase="marketplace").info(f"[BillingSpikeGuard] Checking billing for {class_name}.{func.__name__}")

        instance = args[0] if args else None
        db = getattr(instance, "_text_db", None)

        if db is None:
            logger.warning("[BillingSpikeGuard] No database connection found. Skipping billing check.")
            return func(*args, **kwargs)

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
            return func(*args, **kwargs)

    return wrapper


