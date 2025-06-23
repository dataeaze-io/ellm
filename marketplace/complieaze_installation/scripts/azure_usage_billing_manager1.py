
# import requests
# import uuid
# from datetime import datetime, timedelta, timezone
# from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, func, and_
# from sqlalchemy.ext.declarative import declarative_base
# from sqlalchemy.orm import sessionmaker

# Base = declarative_base()

# # Database Table for Usage Events
# class UsageEvent(Base):
#     __tablename__ = 'usage_events'
#     id = Column(Integer, primary_key=True, autoincrement=True)
#     resource_id = Column(String, nullable=False)
#     dimension = Column(String, nullable=False)
#     plan_id = Column(String, nullable=False)
#     timestamp = Column(DateTime, default=datetime.utcnow)
#     is_usage_event_sent = Column(Boolean, default=False)

# class AzureUsageBillingManager:
#     def __init__(self, cfg):
#         self.cfg = cfg
#         self.TOKEN_URL = self.cfg.get("TOKEN_URL")
#         self.API_URL = self.cfg.get("API_URL")
#         self.db_url = self.cfg.get("DB_URL")
#         self.engine = create_engine(self.db_url)
#         self.Session = sessionmaker(bind=self.engine)
#         Base.metadata.create_all(self.engine)

#         print("TOKEN_URL->", self.TOKEN_URL, flush=True)
#         print("API_URL->", self.API_URL, flush=True)

#     def get_access_token(self):
#         """Fetch access token from Managed Identity."""
#         headers = {"Metadata": "true"}
#         try:
#             response = requests.get(self.TOKEN_URL, headers=headers)
#             response.raise_for_status()
#             token_data = response.json()
#             access_token = token_data.get("access_token")
#             if not access_token:
#                 print("🚨 Access token not found!", flush=True)
#                 return None
#             print("✅ Access token fetched!", flush=True)
#             return access_token
#         except requests.exceptions.RequestException as e:
#             print(f"🚨 Token fetch error: {e}", flush=True)
#             return None

#     def fetch_last_hour_usage(self):
#         """Fetch unsent usage events from the last hour, grouped by resource_id, dimension, plan_id."""
#         session = self.Session()
#         try:
#             now = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
#             last_hour = now - timedelta(hours=1)

#             # Group by resource_id, dimension, plan_id and count
#             usage_records = session.query(
#                 UsageEvent.resource_id,
#                 UsageEvent.dimension,
#                 UsageEvent.plan_id,
#                 func.count(UsageEvent.id).label('quantity')
#             ).filter(
#                 UsageEvent.is_usage_event_sent == False,
#                 UsageEvent.timestamp >= last_hour,
#                 UsageEvent.timestamp < now
#             ).group_by(
#                 UsageEvent.resource_id,
#                 UsageEvent.dimension,
#                 UsageEvent.plan_id
#             ).all()

#             return usage_records, session, last_hour, now
#         except Exception as e:
#             print(f"🚨 Error fetching usage: {e}")
#             session.close()
#             return [], None, None, None

#     def emit_usage_event(self):
#         """Send metered usage events to Azure Marketplace."""
#         access_token = self.get_access_token()
#         if not access_token:
#             print("🚨 No access token. Exiting...")
#             return

#         usage_records, session, last_hour, now = self.fetch_last_hour_usage()
#         if not usage_records:
#             print("✅ No usage events to report in the last hour.")
#             return

#         headers = {
#             "Authorization": f"Bearer {access_token}",
#             "Content-Type": "application/json",
#             "x-ms-requestid": str(uuid.uuid4()),
#             "x-ms-correlationid": str(uuid.uuid4())
#         }

#         for record in usage_records:
#             resource_id, dimension, plan_id, quantity = record
#             data = {
#                 "resourceId": resource_id,
#                 "quantity": quantity,
#                 "dimension": dimension,
#                 "effectiveStartTime": last_hour.strftime("%Y-%m-%dT%H:%M:%SZ"),
#                 "planId": plan_id
#             }

#             print(f"📡 Sending Usage: {data}", flush=True)

#             try:
#                 response = requests.post(self.API_URL, json=data, headers=headers)
#                 response.raise_for_status()
#                 print("✅ Usage event sent successfully:", response.json(), flush=True)

#                 # Mark the events as sent
#                 session.query(UsageEvent).filter(
#                     and_(
#                         UsageEvent.resource_id == resource_id,
#                         UsageEvent.dimension == dimension,
#                         UsageEvent.plan_id == plan_id,
#                         UsageEvent.is_usage_event_sent == False,
#                         UsageEvent.timestamp >= last_hour,
#                         UsageEvent.timestamp < now
#                     )
#                 ).update({"is_usage_event_sent": True}, synchronize_session=False)

#             except requests.exceptions.RequestException as e:
#                 print(f"🚨 Error sending usage event: {e}", flush=True)

#         session.commit()
#         session.close()
#         print("✅ All usage events sent and marked as sent in DB.", flush=True)




# if __name__ == "__main__":
#     # Load config if needed, or pass directly
#     cfg = {
#         "TOKEN_URL": "http://169.254.169.254/metadata/identity/oauth2/token?api-version=2018-02-01&resource=https://management.azure.com/",
#         "API_URL": "https://marketplaceapi.microsoft.com/api/usageEvent?api-version=2018-08-31",
#         "DB_URL": "postgresql://username:password@localhost:5432/your_db_name"
#     }

#     billing_manager = AzureUsageBillingManager(cfg)
#     billing_manager.emit_usage_event()




















# import os
# import toml
# import requests
# import uuid
# from datetime import datetime, timedelta
# from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, func, and_
# from sqlalchemy.ext.declarative import declarative_base
# from sqlalchemy.orm import sessionmaker

# Base = declarative_base()

# class UsageEvent(Base):
#     __tablename__ = 'usage_events'
#     id = Column(Integer, primary_key=True, autoincrement=True)
#     resource_id = Column(String, nullable=False)
#     dimension = Column(String, nullable=False)
#     plan_id = Column(String, nullable=False)
#     timestamp = Column(DateTime, default=datetime.utcnow)
#     is_usage_event_sent = Column(Boolean, default=False)

# class AzureUsageBillingManager:
#     def __init__(self, azure_config_path, secrets_config_path):
#         # Load Azure and Secret Configurations
#         azure_cfg = toml.load(azure_config_path)
#         secrets_cfg = toml.load(secrets_config_path)

#         self.TOKEN_URL = azure_cfg.get("TOKEN_URL")
#         self.API_URL = azure_cfg.get("API_URL")
#         self.POSTGRES_HOST = azure_cfg.get("POSTGRES_HOST")

#         # 🔐 Fetch DB Password from .secrets.toml
#         db_password = secrets_cfg.get("RDBMS_PASSWORD", {}).get("TEXTDB_PASSWORD")

#         if not self.POSTGRES_HOST or not db_password:
#             raise Exception("❌ Missing POSTGRES_HOST or TEXTDB_PASSWORD in config files")

#         # # ✅ Construct DB URL dynamically
#         # self.db_url = f"postgresql://postgres:{db_password}@{self.POSTGRES_HOST}:5432/combinedb"

#         # Extract DB connection parameters from RDBMS block (if available)
#         rdbms_cfg = azure_cfg.get("RDBMS", {}).get("TEXTDB", {})

#         db_username = rdbms_cfg.get("USERNAME", "postgres")
#         db_host = rdbms_cfg.get("HOST", self.POSTGRES_HOST)  # Fallback to POSTGRES_HOST if HOST is missing
#         db_port = rdbms_cfg.get("PORT", "5432")
#         db_name = rdbms_cfg.get("DATABASE_NAME", "combinedb")

#         # ✅ Dynamically construct the DB URL
#         self.db_url = f"postgresql://{db_username}:{db_password}@{db_host}:{db_port}/{db_name}"

#         self.engine = create_engine(self.db_url)
#         self.Session = sessionmaker(bind=self.engine)
#         Base.metadata.create_all(self.engine)

#         print("✅ Configuration Loaded:")
#         print(f"TOKEN_URL -> {self.TOKEN_URL}")
#         print(f"API_URL   -> {self.API_URL}")
#         print(f"DB_URL    -> {self.db_url}")

#     def get_access_token(self):
#         """Fetch access token from Managed Identity."""
#         headers = {"Metadata": "true"}
#         try:
#             response = requests.get(self.TOKEN_URL, headers=headers)
#             response.raise_for_status()
#             token_data = response.json()
#             access_token = token_data.get("access_token")
#             if not access_token:
#                 print("🚨 Access token not found!", flush=True)
#                 return None
#             print("✅ Access token fetched!", flush=True)
#             return access_token
#         except requests.exceptions.RequestException as e:
#             print(f"🚨 Token fetch error: {e}", flush=True)
#             return None

#     def fetch_last_hour_usage(self):
#         """Fetch unsent usage events from the last hour, grouped by resource_id, dimension, plan_id."""
#         session = self.Session()
#         try:
#             now = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
#             last_hour = now - timedelta(hours=1)

#             usage_records = session.query(
#                 UsageEvent.resource_id,
#                 UsageEvent.dimension,
#                 UsageEvent.plan_id,
#                 func.count(UsageEvent.id).label('quantity')
#             ).filter(
#                 UsageEvent.is_usage_event_sent == False,
#                 UsageEvent.timestamp >= last_hour,
#                 UsageEvent.timestamp < now
#             ).group_by(
#                 UsageEvent.resource_id,
#                 UsageEvent.dimension,
#                 UsageEvent.plan_id
#             ).all()

#             return usage_records, session, last_hour, now
#         except Exception as e:
#             print(f"🚨 Error fetching usage: {e}")
#             session.close()
#             return [], None, None, None

#     def emit_usage_event(self):
#         """Send metered usage events to Azure Marketplace."""
#         access_token = self.get_access_token()
#         if not access_token:
#             print("🚨 No access token. Exiting...")
#             return

#         usage_records, session, last_hour, now = self.fetch_last_hour_usage()
#         if not usage_records:
#             print("✅ No usage events to report in the last hour.")
#             return

#         headers = {
#             "Authorization": f"Bearer {access_token}",
#             "Content-Type": "application/json",
#             "x-ms-requestid": str(uuid.uuid4()),
#             "x-ms-correlationid": str(uuid.uuid4())
#         }

#         for record in usage_records:
#             resource_id, dimension, plan_id, quantity = record
#             data = {
#                 "resourceId": resource_id,
#                 "quantity": quantity,
#                 "dimension": dimension,
#                 "effectiveStartTime": last_hour.strftime("%Y-%m-%dT%H:%M:%SZ"),
#                 "planId": plan_id
#             }

#             print(f"📡 Sending Usage: {data}", flush=True)

#             try:
#                 response = requests.post(self.API_URL, json=data, headers=headers)
#                 response.raise_for_status()
#                 print("✅ Usage event sent successfully:", response.json(), flush=True)

#                 # Mark the events as sent
#                 session.query(UsageEvent).filter(
#                     and_(
#                         UsageEvent.resource_id == resource_id,
#                         UsageEvent.dimension == dimension,
#                         UsageEvent.plan_id == plan_id,
#                         UsageEvent.is_usage_event_sent == False,
#                         UsageEvent.timestamp >= last_hour,
#                         UsageEvent.timestamp < now
#                     )
#                 ).update({"is_usage_event_sent": True}, synchronize_session=False)

#             except requests.exceptions.RequestException as e:
#                 print(f"🚨 Error sending usage event: {e}", flush=True)

#         session.commit()
#         session.close()
#         print("✅ All usage events sent and marked as sent in DB.", flush=True)

# # ✅ Entry point
# if __name__ == "__main__":
#     azure_config_path = "/home/azureuser/config/azure_config.toml"
#     secrets_config_path = "/home/azureuser/config/.secrets.toml"

#     billing_manager = AzureUsageBillingManager(azure_config_path, secrets_config_path)
#     billing_manager.emit_usage_event()















# import os
# import toml
# import requests
# import uuid
# from datetime import datetime, timedelta
# from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, func, and_
# from sqlalchemy.orm import sessionmaker

# # Create an engine with the DB configuration
# class AzureUsageBillingManager:
#     def __init__(self, azure_config_path, secrets_config_path):
#         # Load Azure and Secret Configurations
#         azure_cfg = toml.load(azure_config_path)
#         secrets_cfg = toml.load(secrets_config_path)

#         self.TOKEN_URL = azure_cfg.get("TOKEN_URL")
#         self.API_URL = azure_cfg.get("API_URL")
#         self.POSTGRES_HOST = azure_cfg.get("POSTGRES_HOST")

#         # 🔐 Fetch DB Password from .secrets.toml
#         db_password = secrets_cfg.get("RDBMS_PASSWORD", {}).get("TEXTDB_PASSWORD")

#         if not self.POSTGRES_HOST or not db_password:
#             raise Exception("❌ Missing POSTGRES_HOST or TEXTDB_PASSWORD in config files")

#         # Extract DB connection parameters from RDBMS block (if available)
#         rdbms_cfg = azure_cfg.get("RDBMS", {}).get("TEXTDB", {})

#         db_username = rdbms_cfg.get("USERNAME", "postgres")
#         db_host = rdbms_cfg.get("HOST", self.POSTGRES_HOST)  # Fallback to POSTGRES_HOST if HOST is missing
#         db_port = rdbms_cfg.get("PORT", "5432")
#         db_name = rdbms_cfg.get("DATABASE_NAME", "combinedb")

#         # Dynamically construct the DB URL
#         self.db_url = f"postgresql://{db_username}:{db_password}@{db_host}:{db_port}/{db_name}"

#         # Create SQLAlchemy engine
#         self.engine = create_engine(self.db_url)
#         self.Session = sessionmaker(bind=self.engine)

#         print("✅ Configuration Loaded:")
#         print(f"TOKEN_URL -> {self.TOKEN_URL}")
#         print(f"API_URL   -> {self.API_URL}")
#         print(f"DB_URL    -> {self.db_url}")

#     def get_access_token(self):
#         """Fetch access token from Managed Identity."""
#         headers = {"Metadata": "true"}
#         try:
#             response = requests.get(self.TOKEN_URL, headers=headers)
#             response.raise_for_status()
#             token_data = response.json()
#             access_token = token_data.get("access_token")
#             if not access_token:
#                 print("🚨 Access token not found!", flush=True)
#                 return None
#             print("✅ Access token fetched!", flush=True)
#             return access_token
#         except requests.exceptions.RequestException as e:
#             print(f"🚨 Token fetch error: {e}", flush=True)
#             return None

#     def fetch_last_hour_usage(self):
#         """Fetch all unsent usage events grouped by resource_id, dimension, plan_id."""
#         session = self.Session()
#         try:
#             usage_records = session.query(
#                 "resource_id",
#                 "dimension",
#                 "plan_id",
#                 func.count("id").label('quantity')
#             ).filter(
#                 "is_usage_event_sent" == False
#             ).group_by(
#                 "resource_id",
#                 "dimension",
#                 "plan_id"
#             ).all()

#             return usage_records, session
#         except Exception as e:
#             print(f"🚨 Error fetching usage: {e}")
#             session.close()
#             return [], None

#     def emit_usage_event(self):
#         """Send metered usage events to Azure Marketplace."""
#         access_token = self.get_access_token()
#         if not access_token:
#             print("🚨 No access token. Exiting...")
#             return

#         usage_records, session = self.fetch_last_hour_usage()
#         if not usage_records:
#             print("✅ No usage events to report.")
#             return

#         headers = {
#             "Authorization": f"Bearer {access_token}",
#             "Content-Type": "application/json",
#             "x-ms-requestid": str(uuid.uuid4()),
#             "x-ms-correlationid": str(uuid.uuid4())
#         }

#         for record in usage_records:
#             resource_id, dimension, plan_id, quantity = record
#             data = {
#                 "resourceUri": resource_id,  # ✅ Marketplace expects 'resourceUri'
#                 "quantity": float(quantity),  # ✅ Ensure float as per your working curl
#                 "dimension": dimension,
#                 "effectiveStartTime": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),  # ✅ UTC time
#                 "planId": plan_id
#             }

#             print(f"📡 Sending Usage to Azure Marketplace:\n{data}\n", flush=True)

#             try:
#                 response = requests.post(self.API_URL, json=data, headers=headers)
#                 print(f"🔎 Azure Response: {response.status_code} - {response.content}", flush=True)
#                 response.raise_for_status()  # Raise if not 2XX

#                 print("✅ Usage event sent successfully:", response.json(), flush=True)

#                 # Mark the events as sent
#                 session.query("UsageEvent").filter(
#                     and_(
#                         "resource_id" == resource_id,
#                         "dimension" == dimension,
#                         "plan_id" == plan_id,
#                         "is_usage_event_sent" == False
#                     )
#                 ).update({"is_usage_event_sent": True}, synchronize_session=False)

#             except requests.exceptions.RequestException as e:
#                 print(f"🚨 Error sending usage event: {e}", flush=True)

#         session.commit()
#         session.close()
#         print("✅ All usage events sent and marked as sent in DB.", flush=True)

# # ✅ Entry point
# if __name__ == "__main__":
#     azure_config_path = "/home/azureuser/config/azure_config.toml"
#     secrets_config_path = "/home/azureuser/config/.secrets.toml"

#     billing_manager = AzureUsageBillingManager(azure_config_path, secrets_config_path)
#     billing_manager.emit_usage_event()


















import os
import toml
import requests
import uuid
from datetime import datetime, timedelta
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, func, and_
# from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()



#  Table 1: Tracks ALL API usage (for reference, not used in billing directly)
class APIUsageTracker(Base):
    __tablename__ = 'api_usage_tracker'
    id = Column(Integer, primary_key=True, autoincrement=True)
    resource_id = Column(String, nullable=False)
    dimension = Column(String, nullable=False)
    plan_id = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)


#  Table 2: Tracks ONLY billable usage (used in this script)
class UsageEvent(Base):
    __tablename__ = 'usage_events'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_name = Column(String, nullable=True)  # ✅ New column added
    resource_id = Column(String, nullable=False)
    dimension = Column(String, nullable=False)
    plan_id = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)  # Corrected line
    is_usage_event_sent = Column(Boolean, default=False)


class AzureUsageBillingManager:
    def __init__(self, azure_config_path, secrets_config_path):
        # Load Azure and Secret Configurations
        azure_cfg = toml.load(azure_config_path)
        secrets_cfg = toml.load(secrets_config_path)

        self.TOKEN_URL = azure_cfg.get("TOKEN_URL")
        self.API_URL = azure_cfg.get("API_URL")
        self.POSTGRES_HOST = azure_cfg.get("POSTGRES_HOST")

        # 🔐 Fetch DB Password from .secrets.toml
        db_password = secrets_cfg.get("RDBMS_PASSWORD", {}).get("TEXTDB_PASSWORD")

        if not self.POSTGRES_HOST or not db_password:
            raise Exception("❌ Missing POSTGRES_HOST or TEXTDB_PASSWORD in config files")

        # # ✅ Construct DB URL dynamically
        # self.db_url = f"postgresql://postgres:{db_password}@{self.POSTGRES_HOST}:5432/combinedb"

        # Extract DB connection parameters from RDBMS block (if available)
        rdbms_cfg = azure_cfg.get("RDBMS", {}).get("TEXTDB", {})

        db_username = rdbms_cfg.get("USERNAME", "postgres")
        db_host = rdbms_cfg.get("HOST", self.POSTGRES_HOST)  # Fallback to POSTGRES_HOST if HOST is missing
        db_port = rdbms_cfg.get("PORT", "5432")
        db_name = rdbms_cfg.get("DATABASE_NAME", "combinedb")

        # ✅ Dynamically construct the DB URL
        self.db_url = f"postgresql://{db_username}:{db_password}@{db_host}:{db_port}/{db_name}"

        self.engine = create_engine(self.db_url)
        self.Session = sessionmaker(bind=self.engine)
        Base.metadata.create_all(self.engine)

        print("✅ Configuration Loaded:")
        print(f"TOKEN_URL -> {self.TOKEN_URL}")
        print(f"API_URL   -> {self.API_URL}")
        print(f"DB_URL    -> {self.db_url}")

    def get_access_token(self):
        """Fetch access token from Managed Identity."""
        headers = {"Metadata": "true"}
        try:
            response = requests.get(self.TOKEN_URL, headers=headers)
            response.raise_for_status()
            token_data = response.json()
            access_token = token_data.get("access_token")
            if not access_token:
                print("🚨 Access token not found!", flush=True)
                return None
            print("✅ Access token fetched!", flush=True)
            return access_token
        except requests.exceptions.RequestException as e:
            print(f"🚨 Token fetch error: {e}", flush=True)
            return None

    def fetch_last_hour_usage(self):
        """Fetch all unsent usage events grouped by resource_id, dimension, plan_id."""
        session = self.Session()
        try:
            usage_records = session.query(
                UsageEvent.resource_id,
                UsageEvent.dimension,
                UsageEvent.plan_id,
                func.count(UsageEvent.id).label('quantity')
            ).filter(
                UsageEvent.is_usage_event_sent == False
            ).group_by(
                UsageEvent.resource_id,
                UsageEvent.dimension,
                UsageEvent.plan_id
            ).all()

            return usage_records, session
        except Exception as e:
            print(f"🚨 Error fetching usage: {e}")
            session.close()
            return [], None
        
            
    def emit_usage_event(self):
        """Send metered usage events to Azure Marketplace."""
        access_token = self.get_access_token()
        if not access_token:
            print("🚨 No access token. Exiting...")
            return

        usage_records, session = self.fetch_last_hour_usage()
        if not usage_records:
            print("✅ No usage events to report.")
            return

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "x-ms-requestid": str(uuid.uuid4()),
            "x-ms-correlationid": str(uuid.uuid4())
        }

        for record in usage_records:
            resource_id, dimension, plan_id, quantity = record
            data = {
                "resourceUri": resource_id,  # ✅ Marketplace expects 'resourceUri'
                "quantity": float(quantity),  # ✅ Ensure float as per your working curl
                "dimension": dimension,
                "effectiveStartTime": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),  # ✅ UTC time
                "planId": plan_id
            }

            print(f"📡 Sending Usage to Azure Marketplace:\n{data}\n", flush=True)

            try:
                response = requests.post(self.API_URL, json=data, headers=headers)
                print(f"🔎 Azure Response: {response.status_code} - {response.content}", flush=True)
                response.raise_for_status()  # Raise if not 2XX

                print("✅ Usage event sent successfully:", response.json(), flush=True)

                # Mark the events as sent
                session.query(UsageEvent).filter(
                    and_(
                        UsageEvent.resource_id == resource_id,
                        UsageEvent.dimension == dimension,
                        UsageEvent.plan_id == plan_id,
                        UsageEvent.is_usage_event_sent == False
                    )
                ).update({"is_usage_event_sent": True}, synchronize_session=False)

            except requests.exceptions.RequestException as e:
                print(f"🚨 Error sending usage event: {e}", flush=True)

        session.commit()
        session.close()
        print("✅ All usage events sent and marked as sent in DB.", flush=True)

# ✅ Entry point
if __name__ == "__main__":
    azure_config_path = "/home/azureuser/config/azure_config.toml"
    secrets_config_path = "/home/azureuser/config/.secrets.toml"

    billing_manager = AzureUsageBillingManager(azure_config_path, secrets_config_path)
    billing_manager.emit_usage_event()



