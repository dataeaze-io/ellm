import pandas as pd
import io
from src.backend.core.handler import relationaldb_handler
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

# ------------------------ Token Usage Reporter ------------------------
class TokenUsageReporter:
    def __init__(self, cfg):
        self.cfg = cfg
        self.text_db = relationaldb_handler(config=self.cfg)

    def fetch_token_usage(self):
        query = """
        SELECT user_name, 
               SUM(input) AS input_tokens, 
               SUM(output) AS output_tokens
        FROM doctoken
        GROUP BY user_name
        ORDER BY output_tokens DESC
        LIMIT 5;
        """
        try:
            result = self.text_db.execute_query(query)
            return result if result else []
        except Exception as e:
            logger.bind(phase="application").error(f"Error fetching token usage: {e}")
            return []

    def fetch_token_limit(self):
        query = "SELECT max_token_value FROM token_limit_config WHERE id = 1;"
        try:
            result = self.text_db.execute_query(query)
            return result[0]["max_token_value"] if result else None
        except Exception as e:
            logger.bind(phase="application").error(f"Error fetching token limit: {e}")
            return None

    def generate_excel_report(self):
        usage = self.fetch_token_usage()
        if not usage:
            logger.bind(phase="application").info("No token usage data found.")
            return None, pd.DataFrame()

        df = pd.DataFrame({
            "User Name": [row["user_name"] for row in usage],
            "Input Tokens": [row["input_tokens"] for row in usage],
            "Output Tokens": [row["output_tokens"] for row in usage]
        })
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
            df.to_excel(writer, index=False, sheet_name="Exceed Token Usage")
        output.seek(0)
        return output, df
