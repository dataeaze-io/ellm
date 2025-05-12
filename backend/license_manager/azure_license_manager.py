# import datetime
# import logging
# import functools
# from sqlalchemy import Column, Integer, String, DateTime, Boolean
# from sqlalchemy.orm import declarative_base
# from backend.functional_blocks.state_db_manager import DZStateDBManager
# from flask import session as flask_session  # ✅ Access inside request only
# from flask import jsonify
# Base = declarative_base()
# logger = logging.getLogger(__name__)

# class UsageEvent(Base):
#     __tablename__ = 'usage_events'
#     id = Column(Integer, primary_key=True, autoincrement=True)
#     user_name = Column(String, nullable=True)  # ✅ New column added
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
#         self.text_db = text_db
#         rdbms_cfg = cfg.get("RDBMS.TEXTDB")
#         rdbms_pwd = cfg.get("RDBMS_PASSWORD.TEXTDB_PASSWORD")
#         user = rdbms_cfg['USERNAME']
#         password = rdbms_pwd
#         host = rdbms_cfg['HOST']
#         port = rdbms_cfg['PORT']
#         db_name = rdbms_cfg['DATABASE_NAME']
#         rdbms_type = rdbms_cfg['RDBMS_NAME']

#         self.db_url = f"{rdbms_type}://{user}:{password}@{host}:{port}/{db_name}"
#         self.db_name = db_name
#         self.state_db_manager = DZStateDBManager(database_link=self.db_url)

#         self.state_db_manager.create_connection()
#         Base.metadata.create_all(self.state_db_manager.engine)

#     def record_usage(self, resource_id, dimension, plan_id, user_name=None):
#         session = self.state_db_manager.Session()
#         try:
#             now = datetime.datetime.utcnow()
#             session.add(UsageEvent(
#                 user_name=user_name,  # ✅ Save email to DB
#                 resource_id=resource_id,
#                 dimension=dimension,
#                 plan_id=plan_id,
#                 timestamp=now,
#                 is_usage_event_sent=False
#             ))
#             session.commit()
#             print(f"✅ UsageEvent recorded for {resource_id} by {user_name}")
#             logger.info(f"✅ UsageEvent recorded - ResourceID: {resource_id}, Dimension: {dimension}, PlanID: {plan_id}, User: {user_name}")
#         except Exception as e:
#             session.rollback()
#             logger.error(f"❌ Error recording usage: {e}")
#         finally:
#             session.close()

#     def license_validator(self, func):
#         @functools.wraps(func)
#         def wrapper(*args, **kwargs):
#             try:
#                 token = self.session["id_token"]
#                 token_expired = self.auth_handler.is_token_expired(token)
#                 if token_expired:
#                     return jsonify({"error": "Token expired. Please re-authenticate."}), 401
                
#                 user_name = flask_session.get("email", "unknown")  # ✅ Accessing session safely
#                 print(f"✅ Email from session: {user_name}", flush=True)
#                 print(f"✅✅✅✅✅✅ Emailllll frommmmmm sessionnnnnnn: {user_name}", flush=True)
#                 print(f"✅ API executed successfully for {func.__name__}, proceeding to record usage", flush=True)
#                 resource_id = self.cfg.get("RESOURCE_URI")
#                 dimension = self.cfg.get("PLAN_DIMENSION", "api_count")
#                 plan_id = self.cfg.get("PLAN_ID", "default_plan")
#                 print(f"✅ Using RESOURCE_URI={resource_id}, PLAN_DIMENSION={dimension}, PLAN_ID={plan_id}", flush=True)
#                 self.record_usage(resource_id, dimension, plan_id, user_name=user_name)  # ✅ Pass to recorder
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
from sqlmodel import Session, text  # ✅ Add this at the top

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
    def __init__(self, cfg, session, auth_handler, billing_guard, text_db):
        self.cfg = cfg
        self.session = session
        self.auth_handler = auth_handler
        self.billing_guard = billing_guard
        self.text_db = text_db  # ✅ Already initialized DZStateDBManager

    # def record_usage(self, resource_id, dimension, plan_id, user_name=None):
    #     try:
    #         now = datetime.datetime.utcnow()
    #         insert_query = """
    #             INSERT INTO usage_events (user_name, resource_id, dimension, plan_id, timestamp, is_usage_event_sent)
    #             VALUES (:user_name, :resource_id, :dimension, :plan_id, :timestamp, :is_usage_event_sent);
    #         """
    #         # self.text_db.execute_query(
    #         #     insert_query,
    #         #     (
    #         #         {
    #         #             "user_name": user_name,
    #         #             "resource_id": resource_id,
    #         #             "dimension": dimension,
    #         #             "plan_id": plan_id,
    #         #             "timestamp": now,
    #         #             "is_usage_event_sent": False
    #         #         },
    #         #     ),
    #         # )
    #         self.text_db.execute_query(
    #             insert_query,
    #             {
    #                 "user_name": user_name,
    #                 "resource_id": resource_id,
    #                 "dimension": dimension,
    #                 "plan_id": plan_id,
    #                 "timestamp": now,
    #                 "is_usage_event_sent": False
    #             }
    #         )

    #         print(f"✅ UsageEvent recorded for {resource_id} by {user_name}")
    #         logger.info(
    #             f"✅ UsageEvent recorded - ResourceID: {resource_id}, Dimension: {dimension}, "
    #             f"PlanID: {plan_id}, User: {user_name}"
    #         )
    #     except Exception as e:
    #         logger.error(f"❌ Error recording usage with execute_query: {e}")
    
    
    # def record_usage(self, resource_id, dimension, plan_id, user_name=None):
    #     try:
    #         now = datetime.datetime.utcnow()
    #         insert_query = """
    #             INSERT INTO usage_events (user_name, resource_id, dimension, plan_id, timestamp, is_usage_event_sent)
    #             VALUES (:user_name, :resource_id, :dimension, :plan_id, :timestamp, :is_usage_event_sent);
    #         """
    #         with self.text_db.Session() as session:
    #             session.execute(
    #                 text(insert_query),
    #                 {
    #                     "user_name": user_name,
    #                     "resource_id": resource_id,
    #                     "dimension": dimension,
    #                     "plan_id": plan_id,
    #                     "timestamp": now,
    #                     "is_usage_event_sent": False
    #                 }
    #             )
    #             session.commit()

    #         print(f"✅ UsageEvent recorded for {resource_id} by {user_name}")
    #         logger.info(
    #             f"✅ UsageEvent recorded - ResourceID: {resource_id}, Dimension: {dimension}, "
    #             f"PlanID: {plan_id}, User: {user_name}"
    #         )
    #     except Exception as e:
    #         logger.error(f"❌ Error recording usage directly using session: {e}")



    # from sqlmodel import Session, text  # ✅ Add this at the top

    def record_usage(self, resource_id, dimension, plan_id, user_name=None):
        try:
            now = datetime.datetime.utcnow()
            insert_query = """
                INSERT INTO usage_events (user_name, resource_id, dimension, plan_id, timestamp, is_usage_event_sent)
                VALUES (:user_name, :resource_id, :dimension, :plan_id, :timestamp, :is_usage_event_sent);
            """
            with Session(self.text_db.engine) as session:  # ✅ FIXED: use Session from sqlmodel
                session.execute(
                    text(insert_query),
                    {
                        "user_name": user_name,
                        "resource_id": resource_id,
                        "dimension": dimension,
                        "plan_id": plan_id,
                        "timestamp": now,
                        "is_usage_event_sent": False
                    }
                )
                session.commit()

            print(f"✅✅✅✅ UsageEvent recorded for {resource_id} by {user_name}")
            logger.info(
                f"✅ UsageEvent recorded - ResourceID: {resource_id}, Dimension: {dimension}, "
                f"PlanID: {plan_id}, User: {user_name}"
            )
        except Exception as e:
            logger.error(f"❌ Error recording usage directly using Session(engine): {e}")




    def license_validator(self, func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                token = self.session["id_token"]
                token_expired = self.auth_handler.is_token_expired(token)
                if token_expired:
                    return jsonify({"error": "Token expired. Please re-authenticate."}), 401

                user_name = flask_session.get("email", "unknown")
                print(f"✅ Email from session: {user_name}", flush=True)
                print(f"✅ API executed successfully for {func.__name__}, proceeding to record usage", flush=True)
                resource_id = self.cfg.get("RESOURCE_URI")
                dimension = self.cfg.get("PLAN_DIMENSION", "api_count")
                plan_id = self.cfg.get("PLAN_ID", "default_plan")
                print(f"✅ Using RESOURCE_URI={resource_id}, PLAN_DIMENSION={dimension}, PLAN_ID={plan_id}", flush=True)
                self.record_usage(resource_id, dimension, plan_id, user_name=user_name)
            except Exception as e:
                logger.warning(f"⚠️ Skipping usage logging due to: {e}")
            return func(*args, **kwargs)
        return wrapper
