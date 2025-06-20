from functools import wraps
from sqlmodel import Session, text
import logging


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

    def limit_check_decorator(self):
        def decorator(func):
            @wraps(func)
            def decorated_function(*args, **kwargs):
                print(f"[DECORATOR] Applying billing guard to {func.__name__}", flush=True)
                print("[BillingSpikeGuard] Checking billing usage...", flush=True)

                instance = args[0] if args else None
                db = getattr(instance, "_text_db", None)

                if db is None:
                    print("[BillingSpikeGuard] No database connection found. Skipping billing check.", flush=True)
                    logging.warning("No database connection found. Skipping billing check.")
                    return func(*args, **kwargs)

                with Session(db.engine) as session:
                    # Fetch total output tokens
                    token_sum_query = text("SELECT COALESCE(SUM(output), 0) AS total_output_tokens FROM doctoken;")
                    total_output_tokens = session.execute(token_sum_query).scalar() or 0

                    # Fetch max token limit
                    limit_query = text("SELECT max_token_value FROM token_limit_config LIMIT 1;")
                    max_token_limit = session.execute(limit_query).scalar() or 10000

                    print(f"[BillingSpikeGuard] Total output tokens used: {total_output_tokens}", flush=True)
                    print(f"[BillingSpikeGuard] Token limit set to: {max_token_limit}", flush=True)
                    print("*******************In Try Condition*********************", flush=True)

                    if total_output_tokens >= max_token_limit:
                        # msg = f"Billing limit exceeded: {total_output_tokens} ≥ {max_token_limit}"
                        msg = "Token limit exceeded. Please contact your SuperAdmin."
                        print(f"[BillingSpikeGuard] {msg}", flush=True)
                        logging.error(msg)
                        raise BillingSpikeException(msg)

                    print("[BillingSpikeGuard] Billing check passed. Executing function.", flush=True)
                    return func(*args, **kwargs)

            return decorated_function
        return decorator
