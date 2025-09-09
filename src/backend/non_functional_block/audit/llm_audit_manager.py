"""Module for the DZLLMAuditManager class."""

from datetime import datetime
import numpy as np
from src.backend.non_functional_block.audit.llm_audit_manager_handler import (
    DZLLMAuditManagerHandler,
)
from dynaconf import Dynaconf
from pytz import timezone
from flask import jsonify, request
import pandas as pd
import io
import base64

class DZLLMAuditManager:
    """Class for managing audit events."""

    def __init__(self: "DZLLMAuditManager", user_db: str, cfg: Dynaconf, session: dict, app) -> None:
        """Initialize an instance of LLMAuditManagerWrapper.

        Parameters
        ----------
        cfg : Dynaconf
            Configuration settings for the audit manager.
        """
        self.user_db = user_db
        self.session = session
        self.audit = DZLLMAuditManagerHandler(user_db=self.user_db, cfg=cfg, session=self.session)
        self.app = app
        self.cfg = cfg
        self.domain = cfg.get("domain")
        self.register_routes()
        
    def register_routes(self: "DZLLMAuditManager"):
        self.app.route("/get_users_audit", methods=["GET", "POST"])(self.get_users_audit)
        self.app.route("/get_audit_log", methods=["GET", "POST"])(self.get_audit_log)

    def record_audit_event(self: "DZLLMAuditManager",
                           user_id: str, action: str,
                           action_ts: str,
                           action_status: str,
                           **kwargs: dict,
                           ) -> None:
        """Record an audit event using the underlying LLMAuditManagerHandler.

        Parameters
        ----------
        user_id : str
            The unique identifier of the user.
        action : str
            The type of action performed by the user.
        action_ts : str
            The timestamp when the action occurred.
        action_status : str
            The status of the action.
        kwargs : dict
            Additional parameters: 'action_error', 'action_details', 'creation_ts', 'update_ts'.
        """
        action_error = kwargs.get("action_error", str)
        action_details = kwargs.get("action_details", str)
        creation_ts = kwargs.get("creation_ts", str)
        update_ts = kwargs.get("update_ts", str)
        return self.audit.record_audit_event(user_id, action, action_ts,
                                             action_status, action_error=action_error,
                                             action_details=action_details,
                                             creation_ts=creation_ts,
                                             update_ts=update_ts)

    def record_user_login(self: "DZLLMAuditManager",
                          login_type: str,
                          login_username: str) -> None:
        """Record a user login event using the underlying LLMAuditManagerHandler.

        Parameters
        ----------
        login_type : str
            The type of login.
        login_username : str
            The username used for login.
        """
        login_ts = datetime.now(timezone("Asia/Kolkata"))
        return self.audit.record_user_login(login_type, login_username, login_ts)

    def handle_login(self: "DZLLMAuditManager", username: str, action_error: str) -> None:
        """Handle the login action."""
        current_date = datetime.now(timezone("Asia/Kolkata"))
        action_status = "Success" if username else "Fail"
        action_details = "User logged in successfully" if username else "User login failed"
        self.record_audit_event(
            user_id=username,
            action="Login",
            action_ts=current_date,
            action_status=action_status,
            action_error=action_error,
            action_details=action_details,
            creation_ts=current_date,
            update_ts=current_date,
        )

    def handle_logout(self: "DZLLMAuditManager", username: str, action_error: str, access_token: str) -> None:
        """Handle the logout action."""
        current_date = datetime.now(timezone("Asia/Kolkata"))
        action_status = "Success" if access_token else "Fail"
        action_details = "User logged out successfully" if access_token else "User logout failed"
        self.record_audit_event(
            user_id=username,
            action="Logout",
            action_ts=current_date,
            action_status=action_status,
            action_error=action_error,
            action_details=action_details,
            creation_ts=current_date,
            update_ts=current_date,
        )
    
    def audit_access(self: "DZLLMAuditManager", parameter: dict, use_function_name_as_class_name: bool = False) -> bool:
        """Wrapper for audit_access to dynamically pass the flag."""
        try:
            return self.audit.audit_access(parameter, use_function_name_as_class_name)
        except Exception as e:
            print(f"Exception in audit_access: {e}", flush=True)
            raise
    
    def _normalise_regulator(self: "DZLLMAuditManager",name: str) -> str:
        """
        Convert a UI label like 'ABHFL Internal Guidelines' to the DB slug
        'abhfl_internal_guidelines'.
        """
        return name.strip().lower().replace(" ", "_")

    def get_users_audit(self: "DZLLMAuditManager"):
        data = request.get_json()
        start_date = data.get("start_date", None)
        end_date = data.get("end_date", None)
        username_filter = data.get("username", None)
        command_filter = data.get("command", None)
        regulator_filter = data.get("regulator", None)
        lob_filter = data.get("lob", None)
        page = data.get("page", 1)
        per_page = data.get("per_page", 10)

        # Construct WHERE clause
        filters = []
        if start_date and end_date:
            start_date = f"{start_date} 00:00:00"
            end_date = f"{end_date} 00:00:00"
            filters.append(f"timestamp BETWEEN '{start_date}' AND '{end_date}'")
        if username_filter:
            usernames = ", ".join(f"LOWER('{username}')" for username in username_filter)
            filters.append(f"LOWER(username) IN ({usernames})")
        if command_filter:
            commands = ", ".join(f"LOWER('{cmd}')" for cmd in command_filter)
            filters.append(f"LOWER(command) IN ({commands})")
        if regulator_filter:
            regulators = ", ".join(
                f"LOWER('{self._normalise_regulator(reg)}')" for reg in regulator_filter
            )
            filters.append(f"LOWER(regulator) IN ({regulators})")
        if lob_filter:
            lobs = ", ".join(f"'{lob.lower()}'" for lob in lob_filter)
            filters.append(f"LOWER(lob) IN ({lobs})")
        

        where_clause = "WHERE " + " AND ".join(filters) if filters else ""
        offset = (page - 1) * per_page

        user_audit, total_count = self.audit.get_users_audit(where_clause, per_page, offset)
        # Format document URL
        for log in user_audit:
            if isinstance(log.get("parameter"), dict):
                doc_info = log["parameter"]
                subject_key = next((key for key in doc_info if key != "document_id"), "Unknown")
                log["parameter"] = {subject_key.capitalize(): doc_info.get(subject_key, "Unknown")}
                if "document_id" in doc_info:
                    if isinstance(doc_info["document_id"], str):
                        log["parameter"]["Document URL"] = f"{self.domain}/pdf/{doc_info['document_id']}"
                    else:
                        log["parameter"]["Document URL"] = [f"{self.domain}/pdf/{doc_id}" for doc_id in doc_info.get("document_id", [])]

        excel_base64 = self.generate_excel_base64(user_audit, report_type="audit_logs")
        response = {
            "data": user_audit if user_audit else [],
            "total_count": total_count if user_audit else 0,
            "excel_base64": excel_base64
        }
        return jsonify(response)

    def get_audit_log(self: "DZLLMAuditManager"):
        try:
            data = request.get_json()
            start_date = data.get("start_date")
            end_date = data.get("end_date")
            username_filter = data.get("username", [])
            command_filter = data.get("command", [])
            regulator_filter = data.get("regulator", [])
            lob_filter = data.get("lob", None)

            filters = []
            if start_date and end_date:
                start_date = f"{start_date} 00:00:00"
                end_date = f"{end_date} 00:00:00"
                filters.append(f"timestamp BETWEEN '{start_date}' AND '{end_date}'")
            if username_filter:
                usernames = ", ".join(f"LOWER('{username}')" for username in username_filter)
                filters.append(f"LOWER(username) IN ({usernames})")
            if command_filter:
                commands = ", ".join(f"LOWER('{cmd}')" for cmd in command_filter)
                filters.append(f"LOWER(command) IN ({commands})")
            if regulator_filter:
                regulators = ", ".join(
                    f"LOWER('{self._normalise_regulator(reg)}')" for reg in regulator_filter
                )
                filters.append(f"LOWER(regulator) IN ({regulators})")
            if lob_filter:
                lobs = ", ".join(f"'{lob.lower()}'" for lob in lob_filter)
                filters.append(f"LOWER(lob) IN ({lobs})")
            

            where_clause = "WHERE " + " AND ".join(filters) if filters else ""
            top_users = self.audit.get_top_users(where_clause) or []
            audit_counts = self.audit.get_audit_counts(where_clause) or [{"command_count": 0, "regulator_count": 0, "user_count": 0}]
            command_usage = self.audit.get_command_usage(where_clause) or []
            regulator_usage = self.audit.get_regulator_usage(where_clause) or []
            user_count = audit_counts[0]['user_count']
            excel_base64 = self.generate_excel_base64(command_usage, report_type="command_usage", user_count=user_count)
            response = {
                "top_users": top_users,
                "audit_counts": audit_counts,
                "command_usage": command_usage,
                "regulator_usage": regulator_usage,
                "excel_base64": excel_base64
            }
            return jsonify(response)
        except Exception:
            print("Error occurred while fetching audit log", flush=True)
            return jsonify({"error": "Error occurred while fetching audit log"}), 500

    def generate_excel_base64(self, data, report_type, user_count=None):
        """
        Generate an Excel file from data and return it as a base64 string.
        Args:
            data (list): List of dictionaries containing audit log data.
            report_type (str): Type of report ("audit_logs" or "command_usage").
            user_count (int, optional): Total number of users (used in command_usage report).
        Returns:
            str: Base64 encoded Excel file.
        """
        print("Generating Excel for:", report_type, flush=True)

        if not data:
            return None  # Return None if data is empty

        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
            workbook = writer.book

            # Define header format
            header_format = workbook.add_format({
                "bold": True,
                "font_color": "white",
                "bg_color": "#2F5597",
                "border": 1,
                "align": "center",
                "valign": "vcenter",
                "font_size": 12
            })

            # Title format
            title_format = workbook.add_format({
                "bold": True,
                "font_color": "white",
                "bg_color": "#1F3864",
                "border": 1,
                "align": "center",
                "valign": "vcenter",
                "font_size": 16
            })

            # Standard cell format
            cell_format = workbook.add_format({
                "text_wrap": True,
                "valign": "top",
                "border": 1,
                "border_color": "#D0D7E5"
            })
            
            # Details column format
            details_format = workbook.add_format({
                "text_wrap": True,
                "valign": "top",
                "border": 1,
                "border_color": "#D0D7E5",
                "indent": 1
            })
            
            # Timestamp column format
            timestamp_format = workbook.add_format({
                "valign": "top",
                "align": "center",
                "border": 1,
                "border_color": "#D0D7E5",
                "num_format": "yyyy-mm-dd hh:mm:ss"
            })
            
            # Numeric format
            numeric_format = workbook.add_format({
                "valign": "top",
                "align": "right",
                "border": 1,
                "border_color": "#D0D7E5",
                "num_format": "#,##0"
            })

            if report_type == "audit_logs":
                df = pd.DataFrame({
                    "username": pd.Series([item.get("username") for item in data], dtype=str),
                    "command": pd.Series([item.get("command") for item in data], dtype=str),
                    "regulator": pd.Series([item.get("regulator") for item in data], dtype=str),
                    "lob": pd.Series([item.get("lob") for item in data], dtype=str),
                    "timestamp": pd.to_datetime([item.get("timestamp") for item in data]),
                    "parameter": pd.Series([item.get("parameter") for item in data],dtype = str)
                })
                rename_map = {"action": "checklist", "compliance": "browse"}
                df["command"] = df["command"].apply(
                    lambda x: rename_map.get(str(x).lower(), x)
                )

                # Handle the timestamp column: ensure it's timezone-naive and then convert it to a formatted string.
                if "timestamp" in df.columns:
                    df["timestamp"] = pd.to_datetime(df["timestamp"], errors='coerce')
                    df["timestamp"] = df["timestamp"].apply(
                        lambda x: x.replace(tzinfo=None) if pd.notnull(x) and isinstance(x, pd.Timestamp) and x.tzinfo is not None else x
                    )
                    # Convert the datetime to the desired string format:
                    df["timestamp"] = df["timestamp"].apply(
                        lambda x: x.strftime("%a, %d %b %Y %H:%M:%S GMT") if pd.notnull(x) else ""
                    )

                def format_details(parameter):
                    """
                    Return a human‑readable string for the Details column.

                    • Looks for a key named 'subject' (any capitalisation).  
                    • Falls back to the first key that is **not** 'document_id' if no subject is present.
                    """
                    # Try to evaluate the string as a dictionary if it's not already a dict
                    if isinstance(parameter, str):
                        try:
                            # Try to safely evaluate the string as a Python literal
                            import ast
                            parameter = ast.literal_eval(parameter)
                        except (ValueError, SyntaxError):
                            # If evaluation fails, return the string as is
                            return parameter
                    
                    if not isinstance(parameter, dict):
                        return str(parameter)

                    # 1️⃣  Find an explicit subject (case‑insensitive)
                    for k, v in parameter.items():
                        if k.lower() == "subject":
                            return f"Subject: {v}"

                    # 2️⃣  Otherwise use the first available field (except document_id)
                    for k, v in parameter.items():
                        if k.lower() != "document_id":
                            pretty_key = k.replace("_", " ").title()
                            return f"{pretty_key}: {v}"

                    # 3️⃣ If there's a document_id but no other fields
                    if "document_id" in parameter:
                        return f"Document ID: {parameter['document_id']}"

                    return ""

                df["Details"] = df["parameter"].apply(format_details)
                for col in ["id", "total_count", "parameter"]:
                    if col in df.columns:
                        df.drop(columns=[col], inplace=True)
                df.rename(columns={"timestamp": "Date & Time"}, inplace=True)

                # At this point, "Date & Time" is already timezone-naive
                df.to_excel(writer, index=False, sheet_name="Audit Logs", startrow=2)
                worksheet = writer.sheets["Audit Logs"]

                column_count = len(df.columns)
                last_col_letter = chr(65 + column_count - 1)
                worksheet.merge_range(f"A1:{last_col_letter}1", "Audit Logs Report", title_format)
                worksheet.set_row(0, 30)
                worksheet.set_row(1, 10)
                worksheet.set_row(2, 20)

                for col_num, value in enumerate(df.columns):
                    worksheet.write(2, col_num, value, header_format)

                details_col_index = df.columns.get_loc("Details") if "Details" in df.columns else -1
                timestamp_col_index = df.columns.get_loc("Date & Time") if "Date & Time" in df.columns else -1

                for col_num, column in enumerate(df.columns):
                    if column == "Details":
                        worksheet.set_column(col_num, col_num, 70, details_format)
                    elif column == "Date & Time":
                        worksheet.set_column(col_num, col_num, 30, timestamp_format)
                    elif column == "username":
                        worksheet.set_column(col_num, col_num, 30, cell_format)
                    else:
                        column_values = df[column].astype(str)
                        column_width = max(max(column_values.map(len).max() + 2, len(column) + 2), 12)
                        worksheet.set_column(col_num, col_num, column_width, cell_format)

                for row_num in range(len(df)):
                    worksheet.set_row(row_num + 3, 60)
                    for col_num, column in enumerate(df.columns):
                        cell_value = df.iloc[row_num, col_num]
                        if col_num == details_col_index:
                            worksheet.write(row_num + 3, col_num, cell_value, details_format)
                        elif col_num == timestamp_col_index:
                            if isinstance(cell_value, pd.Timestamp):
                                worksheet.write_datetime(row_num + 3, col_num, cell_value.to_pydatetime(), timestamp_format)
                            else:
                                worksheet.write(row_num + 3, col_num, str(cell_value), timestamp_format)
                        else:
                            worksheet.write(row_num + 3, col_num, cell_value, cell_format)

                worksheet.freeze_panes(3, 0)
                
            elif report_type == "command_usage":
                command_data = []
                mapping = {"action": "checklist", "compliance": "browse"}

                for item in data:
                    raw_cmd = item.get("command", "")        # e.g. "action"
                    display_cmd = mapping.get(raw_cmd.lower(), raw_cmd)

                    command_data.append({
                        "Command": display_cmd,
                        "Usage Count": item.get("usage_count")
                    })
                    
                commands_df = pd.DataFrame({
                    "Command": pd.Series([item["Command"] for item in command_data], dtype=str),
                    "Usage Count": pd.Series([item["Usage Count"] for item in command_data], dtype=np.int64)
                })
                
                commands_df.to_excel(writer, index=False, sheet_name="Command Usage", startrow=2)
                worksheet = writer.sheets["Command Usage"]
                
                column_count = len(commands_df.columns)
                last_col_letter = chr(65 + column_count - 1)
                worksheet.merge_range(f"A1:{last_col_letter}1", "Command Usage Report", title_format)
                worksheet.set_row(0, 30)
                worksheet.set_row(1, 10)
                worksheet.set_row(2, 20)

                for col_num, value in enumerate(commands_df.columns):
                    worksheet.write(2, col_num, value, header_format)

                worksheet.set_column(0, 0, 40, cell_format)
                worksheet.set_column(1, 1, 15, numeric_format)

                for row_num in range(len(commands_df)):
                    worksheet.set_row(row_num + 3, 20)
                    worksheet.write(row_num + 3, 0, commands_df.iloc[row_num, 0], cell_format)
                    worksheet.write(row_num + 3, 1, commands_df.iloc[row_num, 1], numeric_format)

                for row_num in range(len(commands_df)):
                    if row_num % 2 == 1:
                        alt_format = workbook.add_format({
                            "text_wrap": True,
                            "valign": "top",
                            "border": 1,
                            "border_color": "#D0D7E5",
                            "bg_color": "#F2F2F2"
                        })
                        worksheet.write(row_num + 3, 0, commands_df.iloc[row_num, 0], alt_format)
                        alt_numeric_format = workbook.add_format({
                            "valign": "top",
                            "align": "right",
                            "border": 1,
                            "border_color": "#D0D7E5",
                            "bg_color": "#F2F2F2"
                        })
                        worksheet.write(row_num + 3, 1, commands_df.iloc[row_num, 1], alt_numeric_format)
                
                worksheet.freeze_panes(3, 0)
                
                def get_command_usage(command_name):
                    command_data_item = next((item for item in data if item.get("command") == command_name), None)
                    return command_data_item.get("usage_count", 0) if command_data_item else 0
                
                summary_data = [
                    {"Description": "Total Users accessed the application", "Value": user_count},
                    {"Description": "Total Checklists generated", "Value": get_command_usage("action")},
                    {"Description": "Total Documents browsed through browse window", "Value": get_command_usage("browse_document")},
                    {"Description": "Total Documents browsed through prompt window", "Value": get_command_usage("compliance")},
                    {"Description": "Total Changes in documents referred to", "Value": get_command_usage("changes")},
                    {"Description": "Total References in documents referred to", "Value": get_command_usage("references")},
                    {"Description": "Total Documents pairs compared", "Value": get_command_usage("comparedoc")},
                    {"Description": "Total Documents uploaded", "Value": get_command_usage("upload_docs") if get_command_usage("upload_docs") > 0 else 0}
                ]
                
                summary_df = pd.DataFrame(summary_data)
                summary_df = summary_df.astype({
                    "Description": str,
                    "Value": np.int64,
                })
                
                summary_df.to_excel(writer, index=False, sheet_name="Short Summary", startrow=2)
                summary_worksheet = writer.sheets["Short Summary"]
                
                summary_col_count = len(summary_df.columns)
                summary_last_col = chr(65 + summary_col_count - 1)
                summary_worksheet.merge_range(f"A1:{summary_last_col}1", "Command Usage Summary", title_format)
                summary_worksheet.set_row(0, 30)
                summary_worksheet.set_row(1, 10)
                summary_worksheet.set_row(2, 20)
                
                for col_num, value in enumerate(summary_df.columns):
                    summary_worksheet.write(2, col_num, value, header_format)
                
                summary_worksheet.set_column(0, 0, 50, cell_format)
                summary_worksheet.set_column(1, 1, 15, numeric_format)
                
                for row_num in range(len(summary_df)):
                    summary_worksheet.set_row(row_num + 3, 20)
                    summary_worksheet.write(row_num + 3, 0, summary_df.iloc[row_num, 0], cell_format)
                    summary_worksheet.write(row_num + 3, 1, summary_df.iloc[row_num, 1], numeric_format)
                
                for row_num in range(len(summary_df)):
                    if row_num % 2 == 1:
                        alt_format = workbook.add_format({
                            "text_wrap": True,
                            "valign": "top",
                            "border": 1,
                            "border_color": "#D0D7E5",
                            "bg_color": "#F2F2F2"
                        })
                        summary_worksheet.write(row_num + 3, 0, summary_df.iloc[row_num, 0], alt_format)
                        alt_numeric_format = workbook.add_format({
                            "valign": "top",
                            "align": "right",
                            "border": 1,
                            "border_color": "#D0D7E5",
                            "bg_color": "#F2F2F2"
                        })
                        summary_worksheet.write(row_num + 3, 1, summary_df.iloc[row_num, 1], alt_numeric_format)
                
                summary_worksheet.freeze_panes(3, 0)

        output.seek(0)
        return base64.b64encode(output.getvalue()).decode("utf-8")
