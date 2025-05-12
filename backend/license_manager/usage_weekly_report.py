# import psycopg2
# from datetime import datetime, timedelta
# import smtplib
# from email.mime.multipart import MIMEMultipart
# from email.mime.text import MIMEText
# from email.mime.application import MIMEApplication
# import pandas as pd
# import os
# from dynaconf import Dynaconf

# # ------------------------- Load config -------------------------
# config = Dynaconf(settings_files=["email_config.toml"])

# DB_URL_COMPLY = config.get("DB_URL_COMPLY")
# DB_URL_USER_TEXTDB = config.get("DB_URL_USER_TEXTDB")
# SENDER_EMAIL = config.get("SENDER_EMAIL")
# SENDER_PASSWORD = config.get("SENDER_PASSWORD")
# RECEIVER_EMAIL = config.get("RECEIVER_EMAIL")
# EXCEL_FILENAME = config.get("EXCEL_FILENAME")
# print("DB_URL_COMPLY: ", DB_URL_COMPLY)

# # ------------------------- Date Setup -------------------------
# def get_previous_week_range():
#     today = datetime.today()
#     last_monday = today - timedelta(days=today.weekday() + 7)
#     last_sunday = last_monday + timedelta(days=6)
#     return last_monday.date(), last_sunday.date()

# START_DATE, END_DATE = get_previous_week_range()
# print(f"📅 Generating reports for: {START_DATE} to {END_DATE}")

# # ------------------------- CSV Queries -------------------------
# CSV_REPORTS = {
#     "weekly_upload_audit.csv": (DB_URL_COMPLY, f"""
#         SELECT regulator, meta->>'document_uploader' as document_uploader, COUNT(*) 
#         FROM docmeta 
#         WHERE regulator NOT IN ('rbi','sebi') AND meta->>'doc_type' = 'document' 
#               AND TO_TIMESTAMP(meta->>'checklist_timestamp','DD-MM-YYYY HH24:MI:SS')::DATE 
#               BETWEEN '{START_DATE}' AND '{END_DATE}'
#         GROUP BY regulator, meta->>'document_uploader'
#         ORDER BY count DESC;
#     """),

#     "cumulative_upload_audit.csv": (DB_URL_COMPLY, """
#         SELECT regulator, meta->>'document_uploader' as document_uploader, COUNT(*) 
#         FROM docmeta 
#         WHERE regulator NOT IN ('rbi','sebi') AND meta->>'doc_type' = 'document'
#         GROUP BY regulator, meta->>'document_uploader'
#         ORDER BY count DESC;
#     """),

#     "weekly_user_checklist_audit.csv": (DB_URL_USER_TEXTDB, f"""
#         SELECT username, 
#                CASE WHEN command='action' THEN 'checklist' END AS command_name,
#                CASE WHEN command='action' THEN regulator ELSE '' END AS regulator_name, 
#                COUNT(*) 
#         FROM user_audit 
#         WHERE username NOT LIKE 'PawanPatil%' 
#           AND username NOT LIKE 'AtharvaInamdar%' 
#           AND command='action' 
#           AND timestamp BETWEEN TO_TIMESTAMP('{START_DATE}','YYYY-MM-DD') 
#                             AND TO_TIMESTAMP('{END_DATE}','YYYY-MM-DD') 
#         GROUP BY username, command, regulator 
#         ORDER BY username, count DESC;
#     """),

#     "weekly_user_audit.csv": (DB_URL_USER_TEXTDB, f"""
#         SELECT username, command, COUNT(*) 
#         FROM user_audit 
#         WHERE username NOT LIKE 'PawanPatil%' 
#           AND username NOT LIKE 'AtharvaInamdar%' 
#           AND timestamp BETWEEN TO_TIMESTAMP('{START_DATE}','YYYY-MM-DD') 
#                             AND TO_TIMESTAMP('{END_DATE}','YYYY-MM-DD') 
#         GROUP BY username, command 
#         ORDER BY username, count DESC;
#     """),

#     "weekly_user_invitation_audit.csv": (DB_URL_USER_TEXTDB, f"""
#         SELECT user_name, invitation_status 
#         FROM cfg_users 
#         WHERE creation_ts BETWEEN TO_TIMESTAMP('{START_DATE}','YYYY-MM-DD') 
#                              AND TO_TIMESTAMP('{END_DATE}','YYYY-MM-DD');
#     """),

#     "cumulative_user_invitation_audit.csv": (DB_URL_USER_TEXTDB, """
#         SELECT user_name, invitation_status 
#         FROM cfg_users;
#     """),

#     "cumulative_user_audit.csv": (DB_URL_USER_TEXTDB, """
#         SELECT username, command, COUNT(*) 
#         FROM user_audit 
#         WHERE username NOT LIKE 'PawanPatil%' 
#           AND username NOT LIKE 'AtharvaInamdar%' 
#         GROUP BY username, command 
#         ORDER BY username, count DESC;
#     """),

#     "cumulative_user_checklist_audit.csv": (DB_URL_USER_TEXTDB, """
#         SELECT username, 
#                CASE WHEN command='action' THEN 'checklist' END AS command_name,
#                CASE WHEN command='action' THEN regulator ELSE '' END AS regulator_name, 
#                COUNT(*) 
#         FROM user_audit 
#         WHERE username NOT LIKE 'PawanPatil%' 
#           AND username NOT LIKE 'AtharvaInamdar%' 
#           AND command='action' 
#         GROUP BY username, command, regulator 
#         ORDER BY username, count DESC;
#     """)
# }

# # ------------------ API Usage Report ------------------

# def fetch_weekly_usage():
#     print("📊 Fetching weekly API usage data from usage_events...")
#     try:
#         conn = psycopg2.connect(DB_URL_COMPLY)
#         cursor = conn.cursor()

#         query = """
#             SELECT resource_id, COUNT(*) as request_count
#             FROM usage_events
#             WHERE timestamp >= %s
#             GROUP BY resource_id
#             ORDER BY request_count DESC;
#         """
#         cursor.execute(query, (START_DATE,))
#         rows = cursor.fetchall()
#         cursor.close()
#         conn.close()
        
#         print(f"✅ Fetched {len(rows)} usage records.")
#         return rows
#     except Exception as e:
#         print(f"❌ Error fetching usage data: {e}")
#         return []

# def generate_report_data(raw_data):
#     print("🧾 Generating billing data from usage counts...")
#     data = []
#     for resource_id, count in raw_data:
#         cost = (count // 20) + (1 if count % 20 else 0)
#         data.append({
#             "Resource ID": resource_id,
#             "API Requests": count,
#             "Billing Amount ($)": cost
#         })
#     print(f"✅ Generated report for {len(data)} clients.")
#     return data

# def save_to_excel(report_data, filename):
#     print(f"📁 Saving Excel report to {filename}...")
#     df = pd.DataFrame(report_data)
#     df.to_excel(filename, index=False)
#     print("✅ Excel report saved.")

# def generate_html_table(report_data):
#     print("🧱 Generating HTML table for email body...")
#     df = pd.DataFrame(report_data)
#     return df.to_html(index=False, border=0, justify="center", classes='styled-table')

# # ------------------ CSV Report Generator ------------------

# def export_csvs_to_memory():
#     print("🗃 Generating additional CSV audit reports...")
#     csv_files = []
#     for filename, (db_url, query) in CSV_REPORTS.items():
#         try:
#             conn = psycopg2.connect(db_url)
#             df = pd.read_sql_query(query, conn)
#             tmp_path = f"/tmp/{filename}"
#             df.to_csv(tmp_path, index=False)
#             csv_files.append(tmp_path)
#             print(f"✅ Generated CSV: {tmp_path}")
#             conn.close()
#         except Exception as e:
#             print(f"❌ Error generating {filename}: {e}")
#     print(f"✅ Total CSVs generated: {len(csv_files)}")
#     return csv_files

# # ------------------ Email Sender ------------------

# def send_email(subject, html_content, excel_path, csv_paths):
#     try:
#         msg = MIMEMultipart()
#         msg["From"] = SENDER_EMAIL
#         msg["To"] = ", ".join(RECEIVER_EMAIL)
#         msg["Subject"] = subject

#         html_body = f"""
#         <html><head>
#         <style>
#         .styled-table {{
#             border-collapse: collapse; font-size: 14px; width: 100%;
#         }}
#         .styled-table th, .styled-table td {{
#             border: 1px solid #ddd; padding: 8px; text-align: left;
#         }}
#         .styled-table th {{ background-color: #f2f2f2; }}
#         </style></head><body>
#         <p>Dear User,</p>
#         <p>
#             Please find below the <b>weekly usage report</b> for API requests made by each client:<br>
#             - Billing is calculated at <b>$1 for every 20 API requests</b>.<br>
#             - This report includes only usage that was <i>sent to Azure Marketplace</i>.
#         </p>
#         {html_content}
#         <p>All audit CSV reports are attached.</p>
#         <p>Best Regards,<br>Billing Bot</p>
#         </body></html>
#         """
#         msg.attach(MIMEText(html_body, "html"))

#         # Attach Excel
#         print(f"📎 Attaching Excel: {excel_path}")
#         with open(excel_path, "rb") as f:
#             part = MIMEApplication(f.read(), Name=os.path.basename(excel_path))
#             part["Content-Disposition"] = f'attachment; filename="{os.path.basename(excel_path)}"'
#             msg.attach(part)

#         # Attach CSVs
#         for csv_path in csv_paths:
#             print(f"📎 Attaching CSV: {csv_path}")
#             with open(csv_path, "rb") as f:
#                 part = MIMEApplication(f.read(), Name=os.path.basename(csv_path))
#                 part["Content-Disposition"] = f'attachment; filename="{os.path.basename(csv_path)}"'
#                 msg.attach(part)

#         with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
#             server.login(SENDER_EMAIL, SENDER_PASSWORD)
#             server.sendmail(SENDER_EMAIL, RECEIVER_EMAIL, msg.as_string())

#         print("✅ Email sent with all attachments.")
#     except Exception as e:
#         print(f"❌ Failed to send email: {e}")

# # ------------------ MAIN ------------------

# def main():
#     raw_data = fetch_weekly_usage()
#     report_data = generate_report_data(raw_data)

#     if not report_data:
#         print("⚠️ No usage data to report. Exiting.")
#         return

#     save_to_excel(report_data, EXCEL_FILENAME)
#     html_table = generate_html_table(report_data)
#     csv_paths = export_csvs_to_memory()
#     send_email("Weekly API Usage Report", html_table, EXCEL_FILENAME, csv_paths)

#     print("🧹 Cleaning up temporary CSV files...")
#     for path in csv_paths:
#         try:
#             os.remove(path)
#             print(f"🗑 Removed: {path}")
#         except Exception as e:
#             print(f"⚠️ Failed to delete {path}: {e}")

#     print("✅ Script execution complete.")

# if __name__ == "__main__":
#     main()






















# Above script is for the Azure Managed Applciation
# following script is the ABCL




















import psycopg2
from datetime import datetime, timedelta
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
import pandas as pd
import os
from dynaconf import Dynaconf

# ------------------------- Load config -------------------------
config = Dynaconf(settings_files=["email_config.toml"])

DB_URL_COMPLY = config.get("DB_URL_COMPLY")
DB_URL_USER_TEXTDB = config.get("DB_URL_USER_TEXTDB")
SENDER_EMAIL = config.get("SENDER_EMAIL")
SENDER_PASSWORD = config.get("SENDER_PASSWORD")
RECEIVER_EMAIL = config.get("RECEIVER_EMAIL")
EXCEL_FILENAME = config.get("EXCEL_FILENAME")
print("DB_URL_COMPLY: ", DB_URL_COMPLY)

# ------------------------- Date Setup -------------------------
def get_previous_week_range():
    today = datetime.today()
    last_monday = today - timedelta(days=today.weekday() + 7)
    last_sunday = last_monday + timedelta(days=6)
    return last_monday.date(), last_sunday.date()

START_DATE, END_DATE = get_previous_week_range()
print(f"📅 Generating reports for: {START_DATE} to {END_DATE}")

# ------------------------- CSV Queries -------------------------
CSV_REPORTS = {
    "weekly_upload_audit.csv": (DB_URL_COMPLY, f"""
        SELECT regulator, meta->>'document_uploader' as document_uploader, COUNT(*) 
        FROM docmeta 
        WHERE regulator NOT IN ('rbi','sebi') AND meta->>'doc_type' = 'document' 
              AND TO_TIMESTAMP(meta->>'checklist_timestamp','DD-MM-YYYY HH24:MI:SS')::DATE 
              BETWEEN '{START_DATE}' AND '{END_DATE}'
        GROUP BY regulator, meta->>'document_uploader'
        ORDER BY count DESC;
    """),

    "cumulative_upload_audit.csv": (DB_URL_COMPLY, """
        SELECT regulator, meta->>'document_uploader' as document_uploader, COUNT(*) 
        FROM docmeta 
        WHERE regulator NOT IN ('rbi','sebi') AND meta->>'doc_type' = 'document'
        GROUP BY regulator, meta->>'document_uploader'
        ORDER BY count DESC;
    """),

    "weekly_user_checklist_audit.csv": (DB_URL_USER_TEXTDB, f"""
        SELECT username, 
               CASE WHEN command='action' THEN 'checklist' END AS command_name,
               CASE WHEN command='action' THEN regulator ELSE '' END AS regulator_name, 
               COUNT(*) 
        FROM user_audit 
        WHERE username NOT LIKE 'PawanPatil%' 
          AND username NOT LIKE 'AtharvaInamdar%' 
          AND command='action' 
          AND timestamp BETWEEN TO_TIMESTAMP('{START_DATE}','YYYY-MM-DD') 
                            AND TO_TIMESTAMP('{END_DATE}','YYYY-MM-DD') 
        GROUP BY username, command, regulator 
        ORDER BY username, count DESC;
    """),

    "weekly_user_audit.csv": (DB_URL_USER_TEXTDB, f"""
        SELECT username, command, COUNT(*) 
        FROM user_audit 
        WHERE username NOT LIKE 'PawanPatil%' 
          AND username NOT LIKE 'AtharvaInamdar%' 
          AND timestamp BETWEEN TO_TIMESTAMP('{START_DATE}','YYYY-MM-DD') 
                            AND TO_TIMESTAMP('{END_DATE}','YYYY-MM-DD') 
        GROUP BY username, command 
        ORDER BY username, count DESC;
    """),

    "weekly_user_invitation_audit.csv": (DB_URL_USER_TEXTDB, f"""
        SELECT user_name, invitation_status 
        FROM cfg_users 
        WHERE creation_ts BETWEEN TO_TIMESTAMP('{START_DATE}','YYYY-MM-DD') 
                             AND TO_TIMESTAMP('{END_DATE}','YYYY-MM-DD');
    """),

    "cumulative_user_invitation_audit.csv": (DB_URL_USER_TEXTDB, """
        SELECT user_name, invitation_status 
        FROM cfg_users;
    """),

    "cumulative_user_audit.csv": (DB_URL_USER_TEXTDB, """
        SELECT username, command, COUNT(*) 
        FROM user_audit 
        WHERE username NOT LIKE 'PawanPatil%' 
          AND username NOT LIKE 'AtharvaInamdar%' 
        GROUP BY username, command 
        ORDER BY username, count DESC;
    """),

    "cumulative_user_checklist_audit.csv": (DB_URL_USER_TEXTDB, """
        SELECT username, 
               CASE WHEN command='action' THEN 'checklist' END AS command_name,
               CASE WHEN command='action' THEN regulator ELSE '' END AS regulator_name, 
               COUNT(*) 
        FROM user_audit 
        WHERE username NOT LIKE 'PawanPatil%' 
          AND username NOT LIKE 'AtharvaInamdar%' 
          AND command='action' 
        GROUP BY username, command, regulator 
        ORDER BY username, count DESC;
    """)
}

# ------------------ API Usage Report ------------------
def fetch_weekly_token_usage():
    print("📊 Fetching weekly token usage data from doctoken...")
    try:
        conn = psycopg2.connect(DB_URL_COMPLY)
        cursor = conn.cursor()

        query = """
            SELECT SUM(input) as total_input, SUM(output) as total_output
            FROM doctoken
            WHERE created_at >= %s AND created_at <= %s;
        """
        cursor.execute(query, (START_DATE, END_DATE))
        row = cursor.fetchone()
        cursor.close()
        conn.close()

        input_tokens = row[0] or 0
        output_tokens = row[1] or 0
        print(f"✅ Total Input Tokens: {input_tokens}, Output Tokens: {output_tokens}")
        return input_tokens, output_tokens

    except Exception as e:
        print(f"❌ Error fetching token usage: {e}")
        return 0, 0


def generate_report_data(input_tokens, output_tokens):
    print("🧾 Generating billing data from token usage...")
    input_cost = (input_tokens / 10000)
    output_cost = (output_tokens / 10000)
    total_cost = input_cost + output_cost

    report = [{
        "Account Name": "ABCL",
        "Input Tokens": input_tokens,
        "Output Tokens": output_tokens,
        # "Input Billing ($)": round(input_cost, 2),
        # "Output Billing ($)": round(output_cost, 2),
        # "Total Billing ($)": round(total_cost, 2)
    }]

    print(f"✅ Report data generated for tokens.")
    return report

def save_to_excel(report_data, filename):
    print(f"📁 Saving Excel report to {filename}...")
    df = pd.DataFrame(report_data)
    df.to_excel(filename, index=False)
    print("✅ Excel report saved.")

def generate_html_table(report_data):
    print("🧱 Generating HTML table for email body...")
    df = pd.DataFrame(report_data)
    return df.to_html(index=False, border=0, justify="center", classes='styled-table')

# ------------------ CSV Report Generator ------------------

def export_csvs_to_memory():
    print("🗃 Generating additional CSV audit reports...")
    csv_files = []
    for filename, (db_url, query) in CSV_REPORTS.items():
        try:
            conn = psycopg2.connect(db_url)
            df = pd.read_sql_query(query, conn)
            tmp_path = f"/tmp/{filename}"
            df.to_csv(tmp_path, index=False)
            csv_files.append(tmp_path)
            print(f"✅ Generated CSV: {tmp_path}")
            conn.close()
        except Exception as e:
            print(f"❌ Error generating {filename}: {e}")
    print(f"✅ Total CSVs generated: {len(csv_files)}")
    return csv_files

# ------------------ Email Sender ------------------

def send_email(subject, html_content, excel_path, csv_paths):
    try:
        msg = MIMEMultipart()
        msg["From"] = SENDER_EMAIL
        msg["To"] = ", ".join(RECEIVER_EMAIL)
        msg["Subject"] = subject

        html_body = f"""
        <html><head>
        <style>
        .styled-table {{
            border-collapse: collapse; font-size: 14px; width: 100%;
        }}
        .styled-table th, .styled-table td {{
            border: 1px solid #ddd; padding: 8px; text-align: left;
        }}
        .styled-table th {{ background-color: #f2f2f2; }}
        </style></head><body>
        <p>Dear User,</p>

        <p>
            Please find below the <b>weekly token usage report</b> for the period 
            <b>{START_DATE.strftime('%d %b %Y')}</b> to <b>{END_DATE.strftime('%d %b %Y')}</b>:
        </p>

        <p>
            This report summarizes the total number of input and output tokens consumed during the past week. 
            Tokens are counted based on actual usage by the application and include only those events that 
            were successfully sent to Azure Marketplace for billing. Please refer to the table below for usage summary.
        </p>

        {html_content}

        <p>All audit CSV reports are attached.</p>

        <p>Best Regards,<br>Billing Bot</p>
        </body></html>
        """
        msg.attach(MIMEText(html_body, "html"))

        # Attach Excel
        print(f"📎 Attaching Excel: {excel_path}")
        with open(excel_path, "rb") as f:
            part = MIMEApplication(f.read(), Name=os.path.basename(excel_path))
            part["Content-Disposition"] = f'attachment; filename="{os.path.basename(excel_path)}"'
            msg.attach(part)

        # Attach CSVs
        for csv_path in csv_paths:
            print(f"📎 Attaching CSV: {csv_path}")
            with open(csv_path, "rb") as f:
                part = MIMEApplication(f.read(), Name=os.path.basename(csv_path))
                part["Content-Disposition"] = f'attachment; filename="{os.path.basename(csv_path)}"'
                msg.attach(part)

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.sendmail(SENDER_EMAIL, RECEIVER_EMAIL, msg.as_string())

        print("✅ Email sent with all attachments.")
    except Exception as e:
        print(f"❌ Failed to send email: {e}")

# ------------------ MAIN ------------------
def main():
    input_tokens, output_tokens = fetch_weekly_token_usage()
    if input_tokens == 0 and output_tokens == 0:
        print("⚠️ No token data to report. Exiting.")
        return

    report_data = generate_report_data(input_tokens, output_tokens)
    save_to_excel(report_data, EXCEL_FILENAME)
    html_table = generate_html_table(report_data)
    csv_paths = export_csvs_to_memory()
    
    # send_email("Weekly Token Usage Report", html_table, EXCEL_FILENAME, csv_paths)
    subject = f"Weekly Usage Report ({START_DATE.strftime('%d %b %Y')} - {END_DATE.strftime('%d %b %Y')})"
    send_email(subject, html_table, EXCEL_FILENAME, csv_paths)


    print("🧹 Cleaning up temporary CSV files...")
    for path in csv_paths:
        try:
            os.remove(path)
            print(f"🗑 Removed: {path}")
        except Exception as e:
            print(f"⚠️ Failed to delete {path}: {e}")

    print("✅ Script execution complete.")

if __name__ == "__main__":
    main()
