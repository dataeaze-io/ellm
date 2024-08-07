import smtplib
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional
from backend.non_functional_block.data_pipeline.notifications.notification_creator import NewNotifcationAnalysis, DeadlineNotificationAnalysis

class NotificationManager:
    def __init__(self, sender_email, password, text_db, graph_db):
        self.sender_email = sender_email
        self.password = password
        self.text_db = text_db
        self.graph_db = graph_db
    def get_latest_circ(self, metadatas):
        latest_circs = []
        for row in metadatas:
            doc_id = row['id']
            metadatas = self.text_db.execute_query(f"""SELECT d.meta FROM docmeta d WHERE d.meta->>'id' = '{doc_id}';""")
            for i in metadatas:
                latest_circs.append(i)

        # print(latest_circs)
        # dates = [i['meta']['date'] for i in metadatas]
        # circular_dates = [datetime.strptime(i, "%d.%m.%Y").date() for i in dates]
        # current_date = datetime.now().date()
        # diff_dates = [(current_date - i).days for i in circular_dates]
        # ids = [i['id'] for i in metadatas]
        # circular_nums = [i['meta']['circular_number'] for i in metadatas]
        # summaries = [i['meta']['summary'] for i in metadatas]
        # diff_dates_ids_circular_nums = list(zip(ids, diff_dates, circular_nums, dates, summaries))

        # for id, diff, circular_num, date, summary in diff_dates_ids_circular_nums:
        #     if diff <= 7:
        #         dic = {
        #             "id" : id,
        #             "diff": diff,
        #             "Circular number" : circular_num,
        #             "date" : date,
        #             "summary": summary
        #         }
        #         latest_circs.append(dic)
        return latest_circs

    def send_email(self, receiver_email, subject, html_content, attachment_path=None):
        # Create the email message
        msg = MIMEMultipart()
        msg["From"] = self.sender_email
        msg["Subject"] = subject

        # Attach the message body
        msg.attach(MIMEText(html_content, "html"))

        # Attach the PDF file if provided
        if attachment_path:
            with open(attachment_path, "rb") as attachment:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(attachment.read())

            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f"attachment; filename= {attachment_path}",
            )

            msg.attach(part)

        # Create a secure SSL context
        # context = ssl.create_default_context()

        # Connect to the SMTP server and send the email
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(self.sender_email, self.password)
            msg["To"] = receiver_email
            print("Sending email to:", receiver_email)
            server.sendmail(self.sender_email, receiver_email, msg.as_string())

    def create_notification(self,metadatas, status_list: Optional[list] = None):
        if len(metadatas) >=1:
            latest_circs = self.get_latest_circ(metadatas)
            if status_list is None:
                notification_manager = NewNotifcationAnalysis(latest_circs, self.graph_db, self.text_db)
                html_content = notification_manager.analyze_circulars()
                # Send the email with the HTML content
            else:
                print(latest_circs)
                notification_manager = DeadlineNotificationAnalysis(latest_circs, self.graph_db, self.text_db, status_list)
                html_content = notification_manager.analyze_circulars()
            receiver_emails = ["tony.tom@dataeaze.io"] #ronykroy@amazon.com
            subject = "RBI Circular Analysis"
            for receiver_email in receiver_emails:
                self.send_email(receiver_email, subject, html_content)
        else:
            print("No new circulars")

