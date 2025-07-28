import functools
from sqlalchemy.orm import DeclarativeBase
from flask import session as flask_session
from flask import jsonify
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

class Base(DeclarativeBase):
    """Modern SQLAlchemy 2.0+ declarative base"""
    pass

class AzureLicenseManager:
    def __init__(self, cfg, session, auth_handler, text_db, username=None):
        self.cfg = cfg
        self.session = session
        self.auth_handler = auth_handler
        self._text_db = text_db  # ✅ Using injected engine
        self._username = username  # ✅ Default fallback for user tracking
            
    def record_usage(self, resource_id, dimension, plan_id, user_name=None):
        """
        Records a usage event in the database without a 'quantity' field.
        """
        try:
            self._text_db.create_usage_entry(
                resource_id=resource_id,
                dimension=dimension,
                plan_id=plan_id,
                user_name=user_name
            )
            logger.bind(phase="application").info(
                f"✅✅✅ UsageEvent recorded for {resource_id} by {user_name}"
            )
            logger.bind(phase="application").info(
                f"✅ UsageEvent recorded - ResourceID: {resource_id}, Dimension: {dimension}, "
                f"PlanID: {plan_id}, User: {user_name}"
            )
        except Exception as e:
            logger.bind(phase="application").error(f"❌ Error recording usage event: {e}")

    def license_validator(self, func):
        """
        Decorator to validate the license and record a usage event per API call.
        """
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                token = self.session["id_token"]
                token_expired = self.auth_handler.is_token_expired(token)
                if token_expired:
                    return jsonify({"error": "Token expired. Please re-authenticate."}), 401

                user_name = flask_session.get("email", self._username or "unknown")
                logger.bind(phase="application").info(f"✅ Email from session: {user_name}")
                logger.bind(phase="application").info(
                    f"✅ API executed successfully for {func.__name__}, proceeding to record usage"
                )

                resource_id = self.cfg.get("RESOURCE_URI")
                dimension = self.cfg.get("PLAN_DIMENSION")
                plan_id = self.cfg.get("PLAN_ID")
                
                logger.bind(phase="application").info(
                    f"✅ Using RESOURCE_URI={resource_id}, PLAN_DIMENSION={dimension}, PLAN_ID={plan_id}"
                )
                
                self.record_usage(resource_id, dimension, plan_id, user_name=user_name)

            except Exception as e:
                logger.bind(phase="application").warning(f"⚠️ Skipping usage logging due to: {e}") 

            return func(*args, **kwargs)

        return wrapper
