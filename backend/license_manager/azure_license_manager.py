# import datetime
# import logging
# import functools
# from sqlalchemy import Column, Integer, String, DateTime, Boolean
# from sqlalchemy.orm import declarative_base
# from flask import session as flask_session
# from flask import jsonify
# from sqlmodel import Session, text  # ✅ Add this at the top

# Base = declarative_base()
# logger = logging.getLogger(__name__)

# class UsageEvent(Base):
#     __tablename__ = 'usage_events'
#     id = Column(Integer, primary_key=True, autoincrement=True)
#     user_name = Column(String, nullable=True)
#     resource_id = Column(String, nullable=False)
#     dimension = Column(String, nullable=False)
#     plan_id = Column(String, nullable=False)
#     timestamp = Column(DateTime, default=datetime.datetime.utcnow)
#     is_usage_event_sent = Column(Boolean, default=False)

# class AzureLicenseManager:
#     def __init__(self, cfg, session, auth_handler, billing_guard, text_db):
#         self.cfg = cfg
#         self.session = session
#         self.auth_handler = auth_handler
#         self.billing_guard = billing_guard
#         self.text_db = text_db  # ✅ Already initialized DZStateDBManager


#     def record_usage(self, resource_id, dimension, plan_id, user_name=None):
#         try:
#             now = datetime.datetime.utcnow()
#             insert_query = """
#                 INSERT INTO usage_events (user_name, resource_id, dimension, plan_id, timestamp, is_usage_event_sent)
#                 VALUES (:user_name, :resource_id, :dimension, :plan_id, :timestamp, :is_usage_event_sent);
#             """
#             with Session(self.text_db.engine) as session:  # ✅ FIXED: use Session from sqlmodel
#                 session.execute(
#                     text(insert_query),
#                     {
#                         "user_name": user_name,
#                         "resource_id": resource_id,
#                         "dimension": dimension,
#                         "plan_id": plan_id,
#                         "timestamp": now,
#                         "is_usage_event_sent": False
#                     }
#                 )
#                 session.commit()

#             print(f"✅✅✅✅ UsageEvent recorded for {resource_id} by {user_name}")
#             logger.info(
#                 f"✅ UsageEvent recorded - ResourceID: {resource_id}, Dimension: {dimension}, "
#                 f"PlanID: {plan_id}, User: {user_name}"
#             )
#         except Exception as e:
#             logger.error(f"❌ Error recording usage directly using Session(engine): {e}")




#     def license_validator(self, func):
#         @functools.wraps(func)
#         def wrapper(*args, **kwargs):
#             try:
#                 token = self.session["id_token"]
#                 token_expired = self.auth_handler.is_token_expired(token)
#                 if token_expired:
#                     return jsonify({"error": "Token expired. Please re-authenticate."}), 401

#                 user_name = flask_session.get("email", "unknown")
#                 print(f"✅ Email from session: {user_name}", flush=True)
#                 print(f"✅ API executed successfully for {func.__name__}, proceeding to record usage", flush=True)
#                 resource_id = self.cfg.get("RESOURCE_URI")
#                 dimension = self.cfg.get("PLAN_DIMENSION")
#                 plan_id = self.cfg.get("PLAN_ID")
#                 print(f"✅ Using RESOURCE_URI={resource_id}, PLAN_DIMENSION={dimension}, PLAN_ID={plan_id}", flush=True)
#                 self.record_usage(resource_id, dimension, plan_id, user_name=user_name)
#             except Exception as e:
#                 logger.warning(f"⚠️ Skipping usage logging due to: {e}")
#             return func(*args, **kwargs)
#         return wrapper


















import datetime
import logging
import functools
from sqlalchemy import Column, Integer, String, DateTime, Boolean
from sqlalchemy.orm import declarative_base
from flask import session as flask_session
from flask import jsonify
from sqlmodel import Session

Base = declarative_base()
logger = logging.getLogger(__name__)


class UsageEvent(Base):
    __tablename__ = 'usage_events'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_name = Column(String, nullable=True)
    resource_id = Column(String, nullable=False)
    dimension = Column(String, nullable=False)
    plan_id = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    is_usage_event_sent = Column(Boolean, default=False)


class AzureLicenseManager:
    def __init__(self, cfg, session, auth_handler, billing_guard, text_db, username=None):
        self.cfg = cfg
        self.session = session
        self.auth_handler = auth_handler
        self.billing_guard = billing_guard
        self._text_db = text_db  # ✅ Using injected engine
        self._username = username  # ✅ Default fallback for user tracking

    def record_usage(self, resource_id, dimension, plan_id, user_name=None):
        """
        Records a usage event in the database without a 'quantity' field.
        """
        try:
            now = datetime.datetime.utcnow()

            usage_event = UsageEvent(
                user_name=user_name,
                resource_id=resource_id,
                dimension=dimension,
                plan_id=plan_id,
                timestamp=now,
                is_usage_event_sent=False
            )

            with Session(self._text_db.engine) as session:
                session.add(usage_event)
                session.commit()

            print(f"✅✅✅ UsageEvent recorded for {resource_id} by {user_name}")
            logger.info(
                f"✅ UsageEvent recorded - ResourceID: {resource_id}, Dimension: {dimension}, "
                f"PlanID: {plan_id}, User: {user_name}"
            )
        except Exception as e:
            logger.error(f"❌ Error recording usage event: {e}")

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
                print(f"✅ Email from session: {user_name}", flush=True)
                print(f"✅ API executed successfully for {func.__name__}, proceeding to record usage", flush=True)

                resource_id = self.cfg.get("RESOURCE_URI")
                dimension = self.cfg.get("PLAN_DIMENSION")
                plan_id = self.cfg.get("PLAN_ID")

                print(f"✅ Using RESOURCE_URI={resource_id}, PLAN_DIMENSION={dimension}, PLAN_ID={plan_id}", flush=True)

                self.record_usage(resource_id, dimension, plan_id, user_name=user_name)

            except Exception as e:
                logger.warning(f"⚠️ Skipping usage logging due to: {e}")

            return func(*args, **kwargs)

        return wrapper
