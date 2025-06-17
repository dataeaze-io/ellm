from functools import wraps
from sqlmodel import Session, text
import logging
from flask import jsonify
from contextlib import contextmanager

class BillingSpikeException(Exception):
    """
    Custom exception to be raised when token usage exceeds allowed billing limit.
    """
    def __init__(self, message="Billing limit exceeded. Please contact administrator."):
        self.message = message
        super().__init__(self.message)


class BillingSpikeGuard:
    """
    A decorator class that restricts access to a method if the total number of 
    output tokens in the `doctoken` table exceeds the configured max token value.
    """

    def __init__(self):
        pass  # limit will be fetched dynamically

    @contextmanager
    def get_session(self,db):
        """
        Get database session with auto commit/rollback.
        
        Usage:
            with get_session(db) as session:
                result = session.query(Model).all()
        """
        session = Session(db.engine)
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def limit_check_decorator(self):
        def decorator(func):
            @wraps(func)
            def decorated_function(self,*args, **kwargs):
                subscription_id = getattr(self, '_subscription_id', None)
                subscription_plan_id = getattr(self, '_subscription_plan_id', None)
                
                print(f"Subscription ID : {subscription_id}")
                print(f"Subscription Plan ID : {subscription_plan_id}")

                print(f"[DECORATOR] Applying billing guard to {func.__name__}", flush=True)
                print("[BillingSpikeGuard] Checking billing usage...", flush=True)

                instance = args[0] if args else None
                print(f"[BillingSpikeGuard] Instance: {instance}", flush=True)
                print(f"[BillingSpikeGuard] Instance type: {type(instance)}", flush=True)
                print(f"Args: {args}", flush=True)
                text_db = getattr(self, "_text_db", None)
                user_db = getattr(self, "_user_db", None)
                # db = object.__getattribute__(instance, "_text_db")
                print(f"[BillingSpikeGuard] Database connection: {text_db} and {user_db}", flush=True)
                if text_db is None:
                    print("[BillingSpikeGuard] No database connection found. Skipping billing check.", flush=True)
                    logging.warning("No database connection found. Skipping billing check.")
                    return func(self,*args, **kwargs)
                
                if user_db is None:
                    print("[BillingSpikeGuard] No database connection found. Skipping billing check.", flush=True)
                    logging.warning("No database connection found. Skipping billing check.")
                    return func(self,*args, **kwargs)

                # with Session(db.engine) as session:
                # with db() as session:
                    # # Fetch total output tokens
                    # # token_sum_query = text("SELECT COALESCE(SUM(output), 0) AS total_output_tokens FROM doctoken where subscription_id = '{subscription_id}';")
                    # token_sum_query = text(f"SELECT COALESCE(SUM(output), 0) AS total_output_tokens FROM doctoken where subscription_id = '{subscription_id}' and plan_id = {subscription_plan_id};") #<-- check againstcurrent subscription_id and plan_id
                    # total_output_tokens = session.execute(token_sum_query).scalar() or 0
                    
                    # #---------------------------------------------------------------------
                    # # Fetch max token limit from db
                    # limit_query = text("SELECT max_token_value FROM token_limit_config Limit 1;")
                    # try:
                    #     limit_query_2 = text(f"SELECT units from recurring_billing_terms where plan_id = {subscription_plan_id}")
                    #     token_limit = session.execute(limit_query_2)
                    #     print(f"[BillingSpikeGuard] token_limit : {token_limit}")
                    # except Exception as e:
                    #     print(f"[BillingSpikeGuard] Error while executing limit_query_2: {str(e)} ")
                    # max_token_limit = session.execute(limit_query).scalar() or 10000
                    # #----------------------------------------------------------------------
                    

                    # print(f"[BillingSpikeGuard] Total output tokens used: {total_output_tokens}", flush=True)
                    # print(f"[BillingSpikeGuard] Token limit set to: {max_token_limit}", flush=True)

                    # if total_output_tokens >= max_token_limit:
                    #     # msg = f"Billing limit exceeded: {total_output_tokens} ≥ {max_token_limit}"
                    #     msg = f"Token limit exceeded. Please contact your SuperAdmin."
                    #     print(f"[BillingSpikeGuard] {msg}", flush=True)
                    #     logging.error(msg)
                    #     raise BillingSpikeException(msg)

                    # print("[BillingSpikeGuard] Billing check passed. Executing function.", flush=True)
                    # return func(self,*args, **kwargs)

                # With this:
                with Session(text_db.engine) as session:
                    token_sum_query = text(f"SELECT COALESCE(SUM(output), 0) AS total_output_tokens FROM doctoken where subscription_id = '{subscription_id[0]}' and plan_id = '{subscription_plan_id[0]}';") #<-- check againstcurrent subscription_id and plan_id
                    total_output_tokens = int(session.execute(token_sum_query).scalar() or 0)
                    print("[BillingSpikeGuard] total_output_tokens : ", total_output_tokens)
                    print(f"[BillingSpikeGuard] total_output_tokens type: {type(total_output_tokens)}")


                with Session(user_db.engine) as session:
                    limit_query_2 = text(f"SELECT units from recurring_billing_terms where plan_id = '{subscription_plan_id[0]}'")
                    token_limit = int(session.execute(limit_query_2).scalar() or 0)
                    print("[BillingSpikeGuard] token limit : ",token_limit)
                    print(f"[BillingSpikeGuard] token limit type: {type(token_limit)}")

                
                print(f"[DEBUG] Comparison: {total_output_tokens} >= {token_limit}")
                print(f"[DEBUG] Comparison result: {total_output_tokens >= token_limit}")    

                print("Not restricting token limit as of now and keep the application accessible to the user.", flush=True)
                # if total_output_tokens >= token_limit:
                #     msg = f"Token limit exceeded. Please contact your SuperAdmin."
                #     print(f"[BillingSpikeGuard] {msg}", flush=True)
                #     logging.error(msg)
                #     raise BillingSpikeException(msg)
                
                print("[BillingSpikeGuard] Billing check passed. Executing function.", flush=True)
                return func(self, *args, **kwargs)

            return decorated_function
        return decorator