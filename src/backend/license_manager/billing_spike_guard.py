from functools import wraps
from sqlmodel import Session, text
import logging


def billing_spike_guard(func):
    """
    A decorator that restricts access to a method if the total number of 
    output tokens in the `doctoken` table exceeds the configured max token value.
    Assumes the instance has a `_text_db` attribute with a SQLModel engine.
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        logging.info(f"[BillingSpikeGuard] Applying billing guard to {func.__name__}")
        logging.info("[BillingSpikeGuard] Checking billing usage...")

        instance = args[0] if args else None
        db = getattr(instance, "_text_db", None)

        if db is None:
            logging.warning("[BillingSpikeGuard] No database connection found. Skipping billing check.")
            return func(*args, **kwargs)

        with Session(db.engine) as session:
            # Fetch total output tokens
            token_sum_query = text("SELECT COALESCE(SUM(output), 0) AS total_output_tokens FROM doctoken;")
            total_output_tokens = session.execute(token_sum_query).scalar() or 0

            # Fetch max token limit
            limit_query = text("SELECT max_token_value FROM token_limit_config LIMIT 1;")
            max_token_limit = session.execute(limit_query).scalar()
            
            logging.info(f"[BillingSpikeGuard] Total output tokens used: {total_output_tokens}")
            logging.info(f"[BillingSpikeGuard] Token limit set to: {max_token_limit}")
            logging.info("[BillingSpikeGuard] Entering token usage validation...")

            if total_output_tokens >= max_token_limit:
                msg = "Token limit exceeded. Please contact your SuperAdmin."
                logging.error(f"[BillingSpikeGuard] {msg}")
                raise PermissionError(msg)

            logging.info("[BillingSpikeGuard] Billing check passed. Executing function.")
            return func(*args, **kwargs)

    return wrapper
