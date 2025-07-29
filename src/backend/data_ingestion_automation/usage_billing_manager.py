import os
import requests
import uuid
import argparse
from pathlib import Path
from datetime import datetime
from dynaconf import Dynaconf
from src.backend.core.handler import relationaldb_handler

try:
    from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
    # Bind the phase once for this module
    logger = logger.bind(phase="azure_search_migration")
    print("✅ Using custom logger from project")
except ImportError as e:
    print(f"⚠️  Custom logger not found ({e}), using standard logging")
    
class ManagedAppUsageBillingManager:
    def __init__(self, cfg):
        self.cfg = cfg
        self.text_db = relationaldb_handler(config=self.cfg)
        self.TOKEN_URL = self.cfg.get("TOKEN_URL")
        self.API_URL = self.cfg.get("API_URL")

        logger.bind(phase="marketplace").info("✅ Configuration Loaded:")
        logger.bind(phase="marketplace").info(f"TOKEN_URL -> {self.TOKEN_URL}")
        logger.bind(phase="marketplace").info(f"API_URL   -> {self.API_URL}")

    def get_access_token(self):
        headers = {"Metadata": "true"}
        try:
            response = requests.get(self.TOKEN_URL, headers=headers)
            response.raise_for_status()
            token_data = response.json()
            access_token = token_data.get("access_token")
            if not access_token:
                logger.bind(phase="marketplace").info("🚨 Access token not found!")
                return None
            logger.bind(phase="marketplace").info("✅ Access token fetched!")
            return access_token
        except requests.exceptions.RequestException as e:
            logger.bind(phase="marketplace").error(f"🚨 Token fetch error: {e}")
            return None

    def fetch_unsent_output_tokens(self):
        query = """
        SELECT
            SUM(output) AS output_tokens
        FROM doctoken
        WHERE reported_to_azure = false
        """
        try:
            result = self.text_db.execute_query(query)
            if result and result[0]["output_tokens"]:
                return float(result[0]["output_tokens"])
            return 0.0
        except Exception as e:
            logger.bind(phase="marketplace").error(f"🚨 Error executing token sum query: {e}")
            return 0.0

    def emit_usage_event(self):
        access_token = self.get_access_token()
        if not access_token:
            logger.bind(phase="marketplace").info("🚨 No access token. Exiting...")
            return

        output_tokens = self.fetch_unsent_output_tokens()
        if output_tokens == 0.0:
            logger.bind(phase="marketplace").info(f"✅ No output tokens to report. Count is = {output_tokens}")
            return

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "x-ms-requestid": str(uuid.uuid4()),
            "x-ms-correlationid": str(uuid.uuid4())
        }

        data = {
            "resourceUri": self.cfg.get("RESOURCE_URI"),
            "quantity": output_tokens,
            "dimension": self.cfg.get("PLAN_DIMENSION"),
            "effectiveStartTime": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "planId": self.cfg.get("PLAN_ID")
        }

        logger.bind(phase="marketplace").info(f"📡 Sending Usage to Azure Marketplace:\n{data}\n")

        try:
            response = requests.post(self.API_URL, json=data, headers=headers)
            logger.bind(phase="marketplace").info(f"🔎 Azure Response: {response.status_code} - {response.content}")
            response.raise_for_status()
            logger.bind(phase="marketplace").info(f"✅ Usage event sent successfully: {response.json()}")

            update_query = """
            UPDATE doctoken
            SET reported_to_azure = true
            WHERE reported_to_azure = false
            """
            self.text_db.execute_query(update_query)
            logger.bind(phase="marketplace").info("✅ Marked all unreported tokens as reported.")

        except requests.exceptions.RequestException as e:
            logger.bind(phase="marketplace").error(f"🚨 Error sending usage event: {e}")

        logger.bind(phase="marketplace").info("✅ All relevant doctoken rows marked as reported.")

    
def main():
    parser = argparse.ArgumentParser(description="Azure Marketplace Billing Reporter")
    parser.add_argument(
        "-c", "--azure_config", 
        required=True, 
        help="Path to azure_config.toml"
    )
    parser.add_argument(
        "-s", "--secrets_config", 
        required=True, 
        help="Path to .secrets.toml"
    )
    args = parser.parse_args()

    cfg = Dynaconf(settings_files=[args.azure_config, args.secrets_config])
    billing_manager = ManagedAppUsageBillingManager(cfg)
    billing_manager.emit_usage_event()
    
if __name__ == "__main__":
    main()