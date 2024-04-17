from backend.core.database import CompliDataBase
from backend.non_functional_block.data_pipeline.notifications.notification_manager import NotificationManager
from backend.core.handler import graphdb_handler
from dynaconf import Dynaconf
from datetime import datetime, date

class DeadlineChecker:
    def __init__(self, config_file, secret_config_file, database_link):
        self.config_file = config_file
        self.secret_config_file = secret_config_file
        self.database_link = database_link
        self.cfg = Dynaconf(settings_files=[self.config_file, self.secret_config_file])
        self.graph_db = graphdb_handler(config=self.cfg)
        self.text_db = CompliDataBase(database_link=self.database_link)

    def check_deadlines(self):
        metadatas = self.text_db.execute_query("""SELECT d.meta FROM docmeta d WHERE d.meta->>'table_circular_number' IS NOT NULL;""")
        today = date.today()
        formatted_date = today.strftime("%d-%m-%Y")
        metadata_ids = []
        status = []

        for i in metadatas:
            docid = i['meta']['id']
            deadline_str = i['meta']['NewDeadline']
            try:
                deadline = datetime.strptime(deadline_str, "%d-%m-%Y").date()

                # Check if formatted_date is within five days of the deadline
                days_diff = (deadline - today).days
                print(days_diff)
                if days_diff < 0:
                    print(f"Deadline {deadline_str} has passed {formatted_date}")
                elif days_diff == 0:
                    status.append("<span style='display: inline-block; padding: 1px 2px; background-color: red; border: 1px solid black; border-radius: 5px;'>Deadline today!</span>")
                    metadata_ids.append({"id": docid})
                elif days_diff <= 10:
                    status.append("<span style='display: inline-block; padding: 1px 2px; background-color: yellow; border: 1px solid black; border-radius: 5px;'>Deadline upcoming</span>")
                    metadata_ids.append({"id": docid})
                    print(f"{days_diff} days to deadline on {deadline_str}")
                else:
                    print(f"Deadline {deadline_str} is not within 10 days of {formatted_date}")
            except Exception:
                print("No deadline")

        print(len(metadata_ids))
        if metadata_ids:
            print(metadata_ids[0])

        sender_email = "nayan.gpt@dataeaze.io"
        password = "Pass@123"
        notif_instance = NotificationManager(
            sender_email=sender_email,
            password=password,
            text_db=self.text_db,
            graph_db=self.graph_db
        )
        notif_instance.create_notification(metadatas=metadata_ids, status_list=status)

# Usage example
config_file = "backend/config/aws_config.toml"
secret_config_file = "backend/config/.secrets.toml"
database_link = "postgresql://postgres:pass@localhost:5432/rbi_text_db"

deadline_checker = DeadlineChecker(config_file, secret_config_file, database_link)
deadline_checker.check_deadlines()
