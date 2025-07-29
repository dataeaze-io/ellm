import os
import toml
import requests
import uuid
import argparse
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, func, and_
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()

# Table 1: Tracks ALL API usage (for reference, not used in billing directly)
class APIUsageTracker(Base):
    __tablename__ = 'api_usage_tracker'
    id = Column(Integer, primary_key=True, autoincrement=True)
    resource_id = Column(String, nullable=False)
    dimension = Column(String, nullable=False)
    plan_id = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

# Table 2: Tracks ONLY billable usage (used in this script)
class UsageEvent(Base):
    __tablename__ = 'usage_events'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_name = Column(String, nullable=True)
    resource_id = Column(String, nullable=False)
    dimension = Column(String, nullable=False)
    plan_id = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    is_usage_event_sent = Column(Boolean, default=False)

class AzureUsageBillingManager:
    def __init__(self, azure_config_path, secrets_config_path):
        azure_cfg = toml.load(azure_config_path)
        secrets_cfg = toml.load(secrets_config_path)

        self.TOKEN_URL = azure_cfg.get("TOKEN_URL")
        self.API_URL = azure_cfg.get("API_URL")
        self.POSTGRES_HOST = azure_cfg.get("POSTGRES_HOST")

        db_password = secrets_cfg.get("RDBMS_PASSWORD", {}).get("TEXTDB_PASSWORD")

        if not self.POSTGRES_HOST or not db_password:
            raise Exception("❌ Missing POSTGRES_HOST or TEXTDB_PASSWORD in config files")

        rdbms_cfg = azure_cfg.get("RDBMS", {}).get("TEXTDB", {})
        db_username = rdbms_cfg.get("USERNAME", "postgres")
        db_host = rdbms_cfg.get("HOST", self.POSTGRES_HOST)
        db_port = rdbms_cfg.get("PORT", "5432")
        db_name = rdbms_cfg.get("DATABASE_NAME", "comply_db")

        self.db_url = f"postgresql://{db_username}:{db_password}@{db_host}:{db_port}/{db_name}"
        self.engine = create_engine(self.db_url)
        self.Session = sessionmaker(bind=self.engine)
        Base.metadata.create_all(self.engine)

    def get_access_token(self):
        headers = {"Metadata": "true"}
        try:
            response = requests.get(self.TOKEN_URL, headers=headers)
            response.raise_for_status()
            return response.json().get("access_token")
        except requests.exceptions.RequestException:
            return None

    def fetch_last_hour_usage(self):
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
        except Exception:
            session.close()
            return [], None

    def emit_usage_event(self):
        access_token = self.get_access_token()
        if not access_token:
            return

        usage_records, session = self.fetch_last_hour_usage()
        if not usage_records:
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
                "resourceUri": resource_id,
                "quantity": float(quantity),
                "dimension": dimension,
                "effectiveStartTime": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
                "planId": plan_id
            }

            try:
                response = requests.post(self.API_URL, json=data, headers=headers)
                response.raise_for_status()

                session.query(UsageEvent).filter(
                    and_(
                        UsageEvent.resource_id == resource_id,
                        UsageEvent.dimension == dimension,
                        UsageEvent.plan_id == plan_id,
                        UsageEvent.is_usage_event_sent == False
                    )
                ).update({"is_usage_event_sent": True}, synchronize_session=False)

            except requests.exceptions.RequestException as e:

        session.commit()
        session.close()

# ✅ CLI Entry Point (Replaces hardcoded __main__ block)
def main():
    parser = argparse.ArgumentParser(description="Azure Usage Billing CLI")
    parser.add_argument("--emit-usage", action="store_true", help="Emit usage events to Azure Marketplace")
    parser.add_argument("--azure-config", default="/home/azureuser/config/azure_config.toml", help="Path to Azure config")
    parser.add_argument("--secrets-config", default="/home/azureuser/config/.secrets.toml", help="Path to secrets config")

    args = parser.parse_args()

    billing_manager = AzureUsageBillingManager(args.azure_config, args.secrets_config)

    if args.emit_usage:
        billing_manager.emit_usage_event()
    
# Commented previous entry-point block
# if __name__ == "__main__":
#     azure_config_path = "/home/azureuser/config/azure_config.toml"
#     secrets_config_path = "/home/azureuser/config/.secrets.toml"
#     billing_manager = AzureUsageBillingManager(azure_config_path, secrets_config_path)
#     billing_manager.emit_usage_event()

if __name__ == "__main__":
    main()
