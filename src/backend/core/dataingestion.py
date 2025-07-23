import subprocess
from datetime import datetime
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger


class DataIngestion:
    def __init__(self, text_db):
        """
        Initialize the DataIngestion class with a database connection.

        Args:
            text_db: Database handler with an execute_query method.
        """
        self.text_db = text_db
        print("DataIngestion instance initialized.", flush=True)

    def check_ingestion_status(self):
        """
        Checks if data is already ingested.

        Returns:
            dict: Ingestion status and message.
        """
        try:
            print("Step 1: Checking ingestion status.", flush=True)
            result = self.text_db.execute_query("SELECT is_ingested FROM data_ingestion_status LIMIT 1")
            print(f"Step 1: Ingestion status check result - {result}", flush=True)

            if result and result[0]["is_ingested"]:
                print("Step 1: Data is already ingested.", flush=True)
                return {"status": "already_ingested", "message": "Data already ingested."}
            
            print("Step 1: Data not ingested.", flush=True)
            return {"status": "not_ingested"}
        except Exception as e:
            logger.bind(phase="application").error(f"Ingestion status check failed: {str(e)}")
            print(f"Step 1: Error checking ingestion status - {str(e)}", flush=True)
            return {"status": "failed", "message": str(e)}
        
        
    @staticmethod
    def execute_script(script_path):
        """
        Executes the specified shell script.

        Args:
            script_path (str): Full path to the shell script.

        Returns:
            dict: Execution status and message.
        """
        try:
            print(f"Step 3: Executing script at {script_path}.", flush=True)
            logger.bind(phase="application").info(f"Executing script: {script_path}")
            result = subprocess.run(["bash", script_path], capture_output=True, text=True, check=True)
            print(f"Step 3: Script execution result: {result.stdout}", flush=True)
            logger.bind(phase="application").info(f"Script output: {result.stdout}")
            return {"status": "success", "message": "Script started successfully."}
        except subprocess.CalledProcessError as e:
            logger.bind(phase="application").error(f"Script execution failed: {e.stderr}")
            print(f"Step 3: Script execution failed: {e.stderr}", flush=True)
            return {"status": "failed", "message": e.stderr}
