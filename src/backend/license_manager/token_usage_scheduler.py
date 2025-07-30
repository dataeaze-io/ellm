import os
import threading
import time
from datetime import datetime
from filelock import FileLock, Timeout
from src.backend.license_manager.exceed_token_usage_report import TokenUsageReporter
from src.backend.license_manager.email_notifier import EmailNotifier
# ------------------------ Scheduler ------------------------
class ExceedTokenUsageScheduler(threading.Thread):
    def __init__(self, cfg, text_db):
        super().__init__(daemon=True)
        self.cfg = cfg
        self.lock_path = "/tmp/exceed_token_scheduler.lock"
        self.running = True

        self.reporter = TokenUsageReporter(text_db)
        self.notifier = EmailNotifier(
            sender_email=cfg["USAGE_REPORT_EMAIL"]["SENDER_EMAIL"],
            sender_password=cfg["USAGE_REPORT_EMAIL"]["SENDER_PASSWORD"],
            receivers=cfg["USAGE_REPORT_EMAIL"]["RECEIVER_EMAIL"]
        )

    def build_email_html(self, df, max_token_value):
        rows_html = ''.join([
            f"<tr><td>{row[0]}</td><td>{row[1]}</td><td>{row[2]}</td></tr>"
            for row in df.head(5).values
        ])
        return f"""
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
            <p>We would like to inform you that your current token usage has exceeded the allotted limit of <b>{max_token_value} tokens</b>.</p>
            <p>To restore full access, please increase your token limit:</p>
            <ol>
                <li>Log in to Complieaze</li>
                <li>Go to the Admin panel</li>
                <li>Select <b>Change Token Limit</b></li>
                <li>Update your token limit as needed</li>
            </ol>
            <p><b>Top 5 users by token usage:</b></p>
            <table class="styled-table">
                <thead>
                    <tr><th>User Name</th><th>Input Tokens</th><th>Output Tokens</th></tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>
            <p>Best Regards,<br><b>Complieaze Team</b></p>
        </body>
        </html>
        """

    def send_exceed_token_report(self):
        print(f"📤 [{datetime.now()}] Checking token usage...", flush=True)
        try:
            report_stream, df = self.reporter.generate_excel_report()
            max_limit = self.reporter.fetch_token_limit()
            total_output = df["Output Tokens"].sum()

            print("max_token_value:", max_limit, flush=True)
            print("total_output_tokens:", total_output, flush=True)

            if total_output > max_limit:
                html = self.build_email_html(df, max_limit)
                subject = f"Complieaze | Exceed Token Usage Report - Max Limit: {max_limit}"
                self.notifier.send(subject, html, report_stream, "exceed_token_usage_report.xlsx")
                print("✅ Email sent successfully.", flush=True)
            else:
                print("✅ Token usage within limits, no email sent.", flush=True)

        except Exception as e:
            print(f"❌ Email send failed: {e}", flush=True)

    def run(self):
        print(f"📅 Scheduler started (PID: {os.getpid()})", flush=True)
        time.sleep(2 * 60)  # Initial wait
        lock = FileLock(self.lock_path)

        while self.running:
            try:
                with lock.acquire(timeout=1):
                    print("🔓 Lock acquired, sending report...", flush=True)
                    self.send_exceed_token_report()
                    print("🛌 Sleeping 2 mins...", flush=True)
                    time.sleep(2 * 60)
            except Timeout:
                print("🔒 Lock not acquired, retrying in 5 sec...", flush=True)
                time.sleep(5)

    def stop(self):
        self.running = False
