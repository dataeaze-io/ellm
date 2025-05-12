import os
import threading
import time
import smtplib
import pandas as pd
import io
from email.message import EmailMessage
from datetime import datetime
from sqlalchemy import text
from sqlmodel import Session
from filelock import FileLock, Timeout

class ExceedTokenUsageReportScheduler(threading.Thread):
    def __init__(self, cfg, text_db):
        super().__init__(daemon=True)
        self.cfg = cfg
        self.text_db = text_db

        self.SENDER_EMAIL = self.cfg["USAGE_REPORT_EMAIL"]["SENDER_EMAIL"]
        self.SENDER_PASSWORD = self.cfg["USAGE_REPORT_EMAIL"]["SENDER_PASSWORD"]
        self.RECEIVER_EMAILS = self.cfg["USAGE_REPORT_EMAIL"]["RECEIVER_EMAIL"]

        self.running = True
        self.lock_path = "/tmp/exceed_token_scheduler.lock"  # 💥 Unique lock file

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
            result = session.execute(text(query)).fetchall()
        return result

    def fetch_token_limit(self):
        query = "SELECT max_token_value FROM token_limit_config WHERE id = 1;"
        with Session(self.text_db.engine) as session:
            result = session.execute(text(query)).fetchone()
        return result[0] if result else None

    def generate_exceed_report_excel(self) -> io.BytesIO:
        token_usage = self.fetch_token_usage()
        data = {
            "User Name": [row[0] for row in token_usage],
            "Input Tokens": [row[1] for row in token_usage],
            "Output Tokens": [row[2] for row in token_usage]
        }
        df = pd.DataFrame(data)
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
            df.to_excel(writer, index=False, sheet_name="Exceed Token Usage")
        output.seek(0)
        return output, df

    def send_email_with_attachment(self, subject, body, attachment, filename, table_html):
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = self.SENDER_EMAIL
        msg["To"] = ", ".join(self.RECEIVER_EMAILS)
        msg.set_content(body, subtype='html')
        msg.add_alternative(table_html, subtype='html')

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(self.SENDER_EMAIL, self.SENDER_PASSWORD)
            smtp.send_message(msg)

    def send_exceed_token_report(self):
        print(f"📤 [{datetime.now()}] Sending exceed token usage report...", flush=True)
        try:
            report, df = self.generate_exceed_report_excel()
            max_token_value = self.fetch_token_limit()
            total_output_tokens = sum(row[2] for row in df.values)

            print("max_token_value: ", max_token_value, flush=True)
            print("total_output_tokens: ", total_output_tokens, flush=True)

            if max_token_value < total_output_tokens:
                subject = f"Complieaze | Exceed Token Usage Report - Max Limit: {max_token_value}"
                
                table_html = f"""
                <html>
                <head>
                <style>
                    .styled-table {{
                        border-collapse: collapse;
                        width: 100%;
                        font-size: 14px;
                        text-align: left;
                    }}
                    .styled-table th, .styled-table td {{
                        border: 1px solid #ddd;
                        padding: 8px;
                    }}
                    .styled-table th {{
                        background-color: #f2f2f2;
                    }}
                    .styled-table tr:nth-child(even) {{
                        background-color: #f9f9f9;
                    }}
                    .styled-table tr:hover {{
                        background-color: #ddd;
                    }}
                </style>
                </head>
                <body>
                    <p><strong>Dear User,</strong></p>
                    <p>Please find below the exceed token usage report.</p>
                    
                    <!-- Additional message from image -->
                    <p>We would like to inform you that your current token usage has exceeded the allotted limit of <b>{max_token_value} tokens</b>. As a result, some functionalities within the Complieaze application have been temporarily disabled.</p>
                    
                    <p>To restore full access, please increase your token limit by following these steps:</p>
                    <ol>
                        <li>Log in to the Complieaze application.</li>
                        <li>Navigate to the Admin panel.</li>
                        <li>Select <b>Change Token Limit</b>.</li>
                        <li>Update your token limit as needed.</li>
                    </ol>
                    
                    <p>The table below shows the top 5 users based on token usage:</p>
                    
                    <table class="styled-table">
                        <thead>
                            <tr>
                                <th>User Name</th>
                                <th>Input Tokens</th>
                                <th>Output Tokens</th>
                            </tr>
                        </thead>
                        <tbody>
                            {''.join([
                                f"<tr><td>{row[0]}</td><td>{row[1]}</td><td>{row[2]}</td></tr>"
                                for row in df.head(5).values
                            ])}
                        </tbody>
                    </table>
                    <br>
                    <p>Your prompt attention to this matter will ensure uninterrupted use of the application.</p>
                    <p>If you have any questions or need assistance, feel free to reach out to our support team.</p>
                    <br>
                    <p>Best Regards,<br><b>Complieaze Team</b></p>
                </body>
                </html>
                """
                self.send_email_with_attachment(subject, table_html, report, "exceed_token_usage_report.xlsx", table_html)
                print("✅ Email sent successfully.")
            else:
                print("✅ Token usage within limits, no email sent.", flush=True)

        except Exception as e:
            print(f"❌ Email send failed: {e}", flush=True)
    
    def run(self):
        print(f"📅 ExceedTokenUsageReportScheduler thread started (PID: {os.getpid()})", flush=True)
        lock = FileLock(self.lock_path)

        # 💤 Initial sleep of 2 minutes before first email
        print(f"🛌 PID {os.getpid()} initial sleep for 2 minutes before first exceed report...", flush=True)
        time.sleep(2 * 60)

        while self.running:
            try:
                with lock.acquire(timeout=1):
                    print(f"🔓 Lock acquired by PID {os.getpid()}, sending exceed report...", flush=True)
                    self.send_exceed_token_report()

                    print(f"🛌 PID {os.getpid()} sleeping 2 minutes after sending exceed report...", flush=True)
                    time.sleep(2 * 60)  # Sleep after sending
            except Timeout:
                # Lock not acquired, retry after 5 seconds
                time.sleep(5)
    
    # def run(self):
    #     print(f"📅 ExceedTokenUsageReportScheduler thread started (PID: {os.getpid()})", flush=True)
    #     lock = FileLock(self.lock_path)

    #     # 💤 Initial sleep of 1 hour before first email
    #     print(f"🛌 PID {os.getpid()} initial sleep for 1 hour before first exceed report...", flush=True)
    #     time.sleep(60 * 60)  # 1 hour

    #     while self.running:
    #         try:
    #             with lock.acquire(timeout=1):
    #                 print(f"🔓 Lock acquired by PID {os.getpid()}, sending exceed report...", flush=True)
    #                 self.send_exceed_token_report()

    #                 print(f"🛌 PID {os.getpid()} sleeping 1 hour after sending exceed report...", flush=True)
    #                 time.sleep(60 * 60)  # Sleep 1 hour after sending
    #         except Timeout:
    #             # Lock not acquired, retry after 5 seconds
    #             print(f"⏳ PID {os.getpid()} could not acquire lock, retrying after 5 seconds...", flush=True)
    #             time.sleep(5)



    def stop(self):
        self.running = False


