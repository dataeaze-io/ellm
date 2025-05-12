import logging
import subprocess

# Configure Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


class DataIngestion:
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
            logging.info(f"Executing script: {script_path}")
            result = subprocess.run(["bash", script_path], capture_output=True, text=True, check=True)
            logging.info(f"Script output: {result.stdout}")
            return {"status": "success", "message": "Script executed successfully."}
        except subprocess.CalledProcessError as e:
            logging.error(f"Script execution failed: {e.stderr}")
            return {"status": "failed", "message": e.stderr}










# import threading
# import logging
# import subprocess
# from flask import Flask, jsonify, request

# # Configure Logging
# logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


# class DataIngestion:
#     # Static variable to track ingestion status
#     ingestion_status = {"status": "pending", "message": "Ingestion has not started yet."}

#     @staticmethod
#     def execute_script(script_path):
#         """
#         Executes the specified shell script in a separate thread.

#         Args:
#             script_path (str): Full path to the shell script.

#         Returns:
#             dict: Execution status and message.
#         """
#         def run_script():
#             try:
#                 logging.info(f"Executing script: {script_path}")
#                 DataIngestion.ingestion_status = {"status": "in_progress", "message": "Ingestion in progress."}
#                 result = subprocess.run(["bash", script_path], capture_output=True, text=True, check=True)
#                 logging.info(f"Script output: {result.stdout}")
#                 DataIngestion.ingestion_status = {"status": "success", "message": "Script executed successfully."}
#             except subprocess.CalledProcessError as e:
#                 logging.error(f"Script execution failed: {e.stderr}")
#                 DataIngestion.ingestion_status = {"status": "failed", "message": e.stderr}

#         # Run the script in a separate thread
#         threading.Thread(target=run_script).start()

#         return {"status": "started", "message": "Script execution started."}

#     @staticmethod
#     def get_status():
#         """
#         Returns the current status of data ingestion.

#         Returns:
#             dict: Current status and message.
#         """
#         return DataIngestion.ingestion_status

