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
