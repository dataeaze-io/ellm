import os
import psutil
import atexit
import threading
import time
import smtplib
import pandas as pd
import io
from email.message import EmailMessage
from datetime import datetime, timedelta
from sqlalchemy import text
from sqlmodel import Session
from filelock import FileLock, Timeout  # <-- ADD THIS


class EmailScheduler(threading.Thread):
    def __init__(self, cfg, text_db):
        super().__init__(daemon=True)
        self.cfg = cfg
        self.text_db = text_db

        self.SENDER_EMAIL = self.cfg["USAGE_REPORT_EMAIL"]["SENDER_EMAIL"]
        self.SENDER_PASSWORD = self.cfg["USAGE_REPORT_EMAIL"]["SENDER_PASSWORD"]
        self.RECEIVER_EMAILS = self.cfg["USAGE_REPORT_EMAIL"]["RECEIVER_EMAIL"]

        self.running = True
        self.lock_path = "/tmp/email_scheduler.lock"  # 💥 Use a central lock file
        
    def fetch_token_usage_for_week(self):
        query = """
        SELECT user_name, 
               SUM(input) AS input_tokens, 
               SUM(output) AS output_tokens
        FROM doctoken
        WHERE created_at >= date_trunc('week', current_date)
          AND created_at < date_trunc('week', current_date) + interval '7 days'
        GROUP BY user_name
        ORDER BY output_tokens DESC;
        """
        with Session(self.text_db.engine) as session:
            result = session.execute(text(query)).fetchall()
        return result


    def generate_token_report_excel(self) -> io.BytesIO:
        token_usage = self.fetch_token_usage_for_week()
        data = {
            "User Name": [row[0] for row in token_usage],
            "Input Tokens": [row[1] for row in token_usage],
            "Output Tokens": [row[2] for row in token_usage]
        }
        df = pd.DataFrame(data)
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
            df.to_excel(writer, index=False, sheet_name="Token Usage")
        output.seek(0)
        return output, df

    def send_email_with_attachment(self, subject, body, attachment, filename, table_html):
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = self.SENDER_EMAIL
        msg["To"] = ", ".join(self.RECEIVER_EMAILS)
        msg.set_content(body, subtype='html')
        msg.add_alternative(table_html, subtype='html')
        msg.add_attachment(
            attachment.read(),
            maintype="application",
            subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=filename
        )
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(self.SENDER_EMAIL, self.SENDER_PASSWORD)
            smtp.send_message(msg)

    def send_weekly_token_report(self):
        print(f"📤 [{datetime.now()}] Sending token usage email...")
        try:
            report, df = self.generate_token_report_excel()

            today = datetime.today()
            last_monday = today - timedelta(days=today.weekday())
            last_sunday = last_monday + timedelta(days=6)

            from_date = last_monday.strftime('%Y-%m-%d')
            to_date = last_sunday.strftime('%Y-%m-%d')

            subject = f"Complieaze | Weekly Token Report from {from_date} to {to_date}"

            table_html = f"""
            <html><head><style>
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
            </style></head><body>
            <p><strong>Dear User,</strong></p>
            <p>Please find below the weekly token usage report.</p>
            <table class="styled-table">
                <thead><tr><th>User Name</th><th>Input Tokens</th><th>Output Tokens</th></tr></thead>
                <tbody>
                    {''.join([
                        f"<tr><td>{row[0]}</td><td>{row[1]}</td><td>{row[2]}</td></tr>"
                        for row in df.head(5).values
                    ])}
                </tbody>
            </table>
            <p>All audit CSV reports are attached.</p>
            <p>Best Regards,<br><b>Complieaze Team</b></p>
            </body></html>
            """

            self.send_email_with_attachment(subject, table_html, report, "token_usage_report.xlsx", table_html)
            print("✅ Email sent successfully.")
        except Exception as e:
            print(f"❌ Failed to send email: {e}")
            
            
            
    def run(self):
        print(f"📅 EmailScheduler thread started (PID: {os.getpid()})", flush=True)
        lock = FileLock(self.lock_path)

        # 💤 Sleep first BEFORE sending first email
        print(f"🛌 PID {os.getpid()} initial sleep for 2 minutes before first email...", flush=True)
        time.sleep(2 * 60)

        while self.running:
            try:
                with lock.acquire(timeout=1):
                    print(f"🔓 Lock acquired by PID {os.getpid()}, sending email...", flush=True)
                    self.send_weekly_token_report()

                    print(f"🛌 PID {os.getpid()} sleeping 2 minutes after sending email...", flush=True)
                    time.sleep(2 * 60)
            except Timeout:
                time.sleep(5)
    
    

    # def sleep_until_next_monday_10am(self):
    #     now = datetime.now()

    #     # Find next Monday
    #     days_ahead = 0 if now.weekday() == 0 and now.hour < 10 else (7 - now.weekday())
    #     next_monday = now + timedelta(days=days_ahead)
    #     next_monday_10am = next_monday.replace(hour=10, minute=0, second=0, microsecond=0)

    #     sleep_seconds = (next_monday_10am - now).total_seconds()
    #     if sleep_seconds <= 0:
    #         # If somehow we calculate negative, add 7 more days
    #         sleep_seconds += 7 * 24 * 3600

    #     print(f"⏳ PID {os.getpid()} sleeping for {sleep_seconds/3600:.2f} hours until next Monday 10:00 AM", flush=True)
    #     time.sleep(sleep_seconds)

    # def run(self):
    #     print(f"📅 EmailScheduler thread started (PID: {os.getpid()})", flush=True)
    #     lock = FileLock(self.lock_path)

    #     # 💤 Initial sleep until next Monday 10:00 AM
    #     print(f"🛌 PID {os.getpid()} initial sleep until next Monday 10:00 AM...", flush=True)
    #     self.sleep_until_next_monday_10am()

    #     while self.running:
    #         try:
    #             with lock.acquire(timeout=1):
    #                 print(f"🔓 Lock acquired by PID {os.getpid()}, sending email...", flush=True)
    #                 self.send_weekly_token_report()

    #                 print(f"🛌 PID {os.getpid()} sleeping until next Monday 10:00 AM after sending email...", flush=True)
    #                 self.sleep_until_next_monday_10am()
    #         except Timeout:
    #             print(f"⏳ PID {os.getpid()} could not acquire lock, retrying after 5 seconds...", flush=True)
    #             time.sleep(5)




    def stop(self):
        self.running = False

