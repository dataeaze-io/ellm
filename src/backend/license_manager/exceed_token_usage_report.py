import pandas as pd
import io
from sqlalchemy import text
from sqlmodel import Session

# ------------------------ Token Usage Reporter ------------------------
class TokenUsageReporter:
    def __init__(self, text_db):
        self.text_db = text_db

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
        with Session(self.text_db.engine) as session:
            return session.execute(text(query)).fetchall()

    def fetch_token_limit(self):
        query = "SELECT max_token_value FROM token_limit_config WHERE id = 1;"
        with Session(self.text_db.engine) as session:
            result = session.execute(text(query)).fetchone()
        return result[0] if result else None

    def generate_excel_report(self):
        usage = self.fetch_token_usage()
        df = pd.DataFrame({
            "User Name": [row[0] for row in usage],
            "Input Tokens": [row[1] for row in usage],
            "Output Tokens": [row[2] for row in usage]
        })
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
            df.to_excel(writer, index=False, sheet_name="Exceed Token Usage")
        output.seek(0)
        return output, df

