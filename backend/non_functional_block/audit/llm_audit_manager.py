"""Module for the DZLLMAuditManager class."""

from datetime import datetime

from backend.non_functional_block.audit.llm_audit_manager_handler import (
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

    def __init__(self: "DZLLMAuditManager", user_db: str,cfg: Dynaconf,session:dict,app) -> None:
        """Initialize an instance of LLMAuditManagerWrapper.

        Parameters
        ----------
        cfg : Dynaconf
            Configuration settings for the audit manager.

        """
        self.user_db= user_db
        self.session=session
        self.audit = DZLLMAuditManagerHandler(user_db=self.user_db,cfg=cfg,session=self.session)
        self.app=app
        self.cfg = cfg
        self.domain = cfg.get("domain")
        self.register_routes()
        
    def register_routes(self: "DZLLMAuditManager"):
        self.app.route("/get_users_audit", methods=["GET","POST"])(self.get_users_audit)
        self.app.route("/get_audit_log", methods=["GET","POST"])(self.get_audit_log)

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
            added parameters 'action_error','action_details','creation_ts','update_ts'.

        """
        action_error=kwargs.get("action_error",str)
        action_details=kwargs.get("action_details",str)
        creation_ts=kwargs.get("creation_ts",str)
        update_ts=kwargs.get("update_ts",str)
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
            The type of login
        login_username : str
            The username used for login.

        """
        login_ts = datetime.now(timezone("Asia/Kolkata"))
        return self.audit.record_user_login(login_type,
                                            login_username, login_ts)

    def handle_login(self: "DZLLMAuditManager", username: str, action_error:
                     str) -> None:
        """Handle the login action.

        Args:
        ----
            username : str
                The username of the user
                attempting to log in.
            action_error : str
                Details of any error that
                occurred during the login action.
            usr_info : json
                Additional information about the user,
                if available.

        Returns:
        -------
            None

        """
        current_date = datetime.now(timezone('Asia/Kolkata'))
        action_status = "Success" if username else "Fail"
        action_details = ("User logged in successfully" if username
                          else "User login failed")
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

    def handle_logout(self: "DZLLMAuditManager", username: str, action_error: str,
                      access_token: str)->None:
        """Handle the logout action.

        Args:
        ----
            username : str
                The username of the user attempting to log out.
            action_error : str
                Details of any error that occurred
                                  during the logout action.
            access_token : str
                The access token associated with
                                  the user's session.

        Returns:
        -------
            None

        """
        current_date = datetime.now(timezone("Asia/Kolkata"))
        action_status = "Success" if access_token else "Fail"
        action_details = ("User logged out successfully" if access_token
                          else "User logout failed")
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
        """
        Wrapper for the actual audit access method to dynamically pass the `use_function_name_as_class_name` flag.

        Args:
            parameter (dict): Parameters for audit logging.
            use_function_name_as_class_name (bool): If True, log the function name as the command. Otherwise, log the class name.

        Returns:
            bool: True if audit logging is successful, False otherwise.
        """
        try:
            # Call the actual audit_access method with the flag
            return self.audit.audit_access(parameter, use_function_name_as_class_name)
        except Exception as e:
            print(f"Exception in audit_access: {e}", flush=True)
            raise


    def get_users_audit(self: "DZLLMAuditManager"):
        """
        Fetch user audit logs with pagination and filtering options.

        Returns:
            Response: JSON response containing audit logs and total count.
        """
        try:
            data = request.get_json()

            start_date = data.get("start_date", None)
            end_date = data.get("end_date", None)
            username_filter = data.get("username", None)
            command_filter = data.get("command", None)
            regulator_filter = data.get("regulator", None)
            lob_filter = data.get("lob",None)
            page = data.get("page", 1)
            per_page = data.get("per_page", 10)

            # Construct WHERE clause
            filters = []
            if start_date and end_date:
                start_date = f"{start_date} 00:00:00"
                end_date = f"{end_date} 23:59:59"
                filters.append(f"timestamp BETWEEN '{start_date}' AND '{end_date}'")
            if username_filter:
                usernames = ", ".join(f"LOWER('{username}')" for username in username_filter)
                filters.append(f"LOWER(username) IN ({usernames})")
            if command_filter:
                commands = ", ".join(f"LOWER('{cmd}')" for cmd in command_filter)
                filters.append(f"LOWER(command) IN ({commands})")
            if regulator_filter:
                regulators = ", ".join(f"LOWER('{reg}')" for reg in regulator_filter)
                filters.append(f"LOWER(regulator) IN ({regulators})")
            if lob_filter:
                lobs = ", ".join(f"LOWER('{lob}')" for lob in lob_filter)
                filters.append(f"LOWER(lob) IN ({lobs})")

            where_clause = "WHERE " + " AND ".join(filters) if filters else ""

            offset = (page - 1) * per_page

            user_audit, total_count = self.audit.get_users_audit(where_clause, per_page, offset)
            # Format document URL
            for log in user_audit:
                if isinstance(log.get("parameter"), dict):
                    doc_info = log["parameter"]
                    # Extract the first key that is not 'document_id'
                    subject_key = next((key for key in doc_info if key != "document_id"), "Unknown")
                    log["parameter"] = {
                        subject_key.capitalize(): doc_info.get(subject_key, "Unknown")
                    }
                    # Add document URL only if 'document_id' exists
                    if "document_id" in doc_info:
                        if isinstance(doc_info["document_id"], str):
                            log["parameter"]["Document URL"] = f"{self.domain}/pdf/{doc_info['document_id']}"
                        else:
                            log["parameter"]["Document URL"] = [f"{self.domain}/pdf/{doc_id}" for doc_id in doc_info.get("document_id", [])]

            excel_base64 = self.generate_excel_base64(user_audit,report_type="audit_logs")
            # Prepare response
            response = {
                "data": user_audit if user_audit else [],
                "total_count": total_count if user_audit else 0,
                "excel_base64": excel_base64
            }
            return jsonify(response)

        except Exception:
            print("Error occurred in get_users_audit", flush=True)
            return jsonify({"error in get_users_audit"}), 500


    def get_audit_log(self: "DZLLMAuditManager"):
        """
        Retrieve audit log details, including top users, audit counts, command usage, and regulator usage.

        Returns:
            Response: JSON response containing audit log details.
        """
        try:
            data = request.get_json()
            # Extract filters from the request
            start_date = data.get("start_date")
            end_date = data.get("end_date")
            username_filter = data.get("username", [])
            command_filter = data.get("command", [])
            regulator_filter = data.get("regulator", [])
            lob_filter = data.get("lob",None)

            # Construct WHERE clause
            filters = []
            if start_date and end_date:
                start_date = f"{start_date} 00:00:00"
                end_date = f"{end_date} 23:59:59"
                filters.append(f"timestamp BETWEEN '{start_date}' AND '{end_date}'")
            if username_filter:
                usernames = ", ".join(f"LOWER('{username}')" for username in username_filter)
                filters.append(f"LOWER(username) IN ({usernames})")
            if command_filter:
                commands = ", ".join(f"LOWER('{cmd}')" for cmd in command_filter)
                filters.append(f"LOWER(command) IN ({commands})")
            if regulator_filter:
                regulators = ", ".join(f"LOWER('{reg}')" for reg in regulator_filter)
                filters.append(f"LOWER(regulator) IN ({regulators})")
            if lob_filter:
                lobs = ", ".join(f"LOWER('{lob}')" for lob in lob_filter)
                filters.append(f"LOWER(lob) IN ({lobs})")

            where_clause = "WHERE " + " AND ".join(filters) if filters else ""

            # Fetch data
            top_users = self.audit.get_top_users(where_clause) or []
            audit_counts = self.audit.get_audit_counts(where_clause) or [{"command_count": 0, "regulator_count": 0, "user_count": 0}]
            command_usage = self.audit.get_command_usage(where_clause) or []
            regulator_usage = self.audit.get_regulator_usage(where_clause) or []
            user_count = audit_counts[0]['user_count']
            excel_base64 = self.generate_excel_base64(command_usage, report_type="command_usage", user_count=user_count)
            # Build response
            response = {
                "top_users": top_users,
                "audit_counts": audit_counts,
                "command_usage": command_usage,
                "regulator_usage": regulator_usage,
                "excel_base64" : excel_base64
            }

            return jsonify(response)

        except Exception:
            print("Error occurred while fetching audit log", flush=True)
            return jsonify({"Error occurred while fetching audit log"}), 500

    def generate_excel_base64(self, data, report_type,user_count=None):
        """
        Generate an Excel file from data and return it as a base64 string with proper formatting.

        Args:
            data (list): List of dictionaries containing audit log data.
            summary_data (list): Summary data to be added in a separate section (Optional).
            report_type (str): Type of report to adjust column formatting.
                            - "audit_logs" -> Audit logs with Details formatted dynamically.
                            - "command_usage" -> Command usage report with summary.

        Returns:
            str: Base64 encoded Excel file.
        """
        print("Generating Excel for:", report_type, flush=True)

        if not data:
            return None  # Return None if data is empty

        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
            workbook = writer.book

            # Define header format with color - improved contrast for better visibility
            header_format = workbook.add_format({
                "bold": True,
                "font_color": "white",
                "bg_color": "#2F5597",  # Darker blue for better contrast
                "border": 1,
                "align": "center",
                "valign": "vcenter",
                "font_size": 12  # Slightly larger font for better readability
            })

            # Title format
            title_format = workbook.add_format({
                "bold": True,
                "font_color": "white",
                "bg_color": "#1F3864",  # Even darker blue for title
                "border": 1,
                "align": "center",
                "valign": "vcenter",
                "font_size": 16  # Larger font for title
            })

            # Define standard cell format for most columns
            cell_format = workbook.add_format({
                "text_wrap": True,
                "valign": "top",  # Consistent top alignment for all cells
                "border": 1,
                "border_color": "#D0D7E5"
            })
            
            # Special format for Details column
            details_format = workbook.add_format({
                "text_wrap": True,
                "valign": "top",
                "border": 1,
                "border_color": "#D0D7E5",
                "indent": 1  # Add some indent for better readability
            })
            
            # Special format for timestamp column - center aligned with date formatting
            timestamp_format = workbook.add_format({
                "valign": "top",  # Keep all timestamps aligned to top
                "align": "center",  # Center the text horizontally
                "border": 1,
                "border_color": "#D0D7E5",
                "num_format": "yyyy-mm-dd hh:mm:ss"  # Standard date-time format
            })
            
            numeric_format = workbook.add_format({
                "valign": "top",
                "align": "right",
                "border": 1,
                "border_color": "#D0D7E5",
                "num_format": "#,##0"  # Standard numeric format
            })

            if report_type == "audit_logs":
                df = pd.DataFrame(data)

                # Function to format "Details" column dynamically with excluded keys
                def format_details(parameter):
                    if isinstance(parameter, dict):
                        # Filter out document URLs and mask sensitive values
                        filtered_params = {}
                        for key, value in parameter.items():
                            # Skip document URLs
                            if 'document_url' in key.lower() or 'url' in key.lower():
                                continue
                            
                            # Don't show asterisks for keys
                            filtered_params[key] = value
                        
                        return "\n".join([f"{key}: {value}" for key, value in filtered_params.items()])
                    return ""

                # Pre-process the data
                df["Details"] = df["parameter"].apply(format_details)
                
                # Drop unnecessary columns
                df.drop(columns=["id", "total_count", "parameter"], inplace=True)
                
                # Rename 'timestamp' column to a more descriptive name
                df.rename(columns={"timestamp": "Date & Time"}, inplace=True)
                
                # Convert timestamp strings to datetime objects for proper formatting
                if "Date & Time" in df.columns:
                    # Try to standardize timestamp format if it's a string
                    try:
                        # For timestamps that are already datetime objects
                        if not pd.api.types.is_datetime64_any_dtype(df["Date & Time"]):
                            # First clean the timestamp data - remove any milliseconds or timezone info
                            df["Date & Time"] = df["Date & Time"].astype(str).str.replace(r'\.\d+|\+\d{2}:\d{2}', '', regex=True)
                            df["Date & Time"] = pd.to_datetime(df["Date & Time"], errors='coerce')
                    except Exception as e:
                        print(f"Error converting timestamps: {e}")

                # Add a space between title and headers by starting data at row 3 (index 2)
                df.to_excel(writer, index=False, sheet_name="Audit Logs", startrow=2)

                worksheet = writer.sheets["Audit Logs"]

                # Add Title - with proper merging based on column count
                column_count = len(df.columns)
                last_col_letter = chr(65 + column_count - 1)
                worksheet.merge_range(f"A1:{last_col_letter}1", "Audit Logs Report", title_format)
                
                # Set row height for title and headers for better visibility
                worksheet.set_row(0, 30)  # Title row height increased
                worksheet.set_row(1, 10)  # Empty row for separation
                worksheet.set_row(2, 20)  # Header row height
                
                # Apply formatting to header - using row 2 (index)
                for col_num, value in enumerate(df.columns):
                    worksheet.write(2, col_num, value, header_format)

                # Find column indices for special formatting
                details_col_index = df.columns.get_loc("Details") if "Details" in df.columns else -1
                timestamp_col_index = df.columns.get_loc("Date & Time") if "Date & Time" in df.columns else -1
                
                # Auto adjust column width with custom sizing for each column type
                for col_num, column in enumerate(df.columns):
                    if column == "Details":
                        # Make Details column much wider
                        worksheet.set_column(col_num, col_num, 70, details_format)
                    elif column == "Date & Time":
                        # Timestamp column with custom format and width
                        worksheet.set_column(col_num, col_num, 25, timestamp_format)
                    elif column == "username":
                        worksheet.set_column(col_num, col_num, 30, cell_format)
                    else:
                        # For other columns, calculate width based on content
                        column_values = df[column].astype(str)
                        column_lengths = [len(str(value)) for value in column_values]
                        column_lengths.append(len(column))
                        column_width = max(max(column_lengths) + 2, 12)  # Minimum width of 12
                        worksheet.set_column(col_num, col_num, column_width, cell_format)
                
                # Set row height for data rows to accommodate wrapped text
                for row_num in range(len(df)):
                    # Set a taller row height for data rows (about 3 lines of text)
                    worksheet.set_row(row_num + 3, 60)  # +3 accounts for title, gap, and header rows
                    
                    # Manually write each cell with appropriate formatting
                    for col_num, column in enumerate(df.columns):
                        cell_value = df.iloc[row_num, col_num]
                        
                        # Apply specific formatting based on column type
                        if col_num == details_col_index:
                            # Details column with wrap formatting
                            worksheet.write(row_num + 3, col_num, cell_value, details_format)
                        elif col_num == timestamp_col_index:
                            # Date & Time column with timestamp formatting
                            # Check if it's a datetime object
                            if isinstance(cell_value, pd.Timestamp):
                                worksheet.write_datetime(row_num + 3, col_num, cell_value.to_pydatetime(), timestamp_format)
                            else:
                                # If not a datetime, write as string but still with timestamp formatting
                                worksheet.write(row_num + 3, col_num, str(cell_value), timestamp_format)
                        else:
                            # Standard cell format for other columns
                            worksheet.write(row_num + 3, col_num, cell_value, cell_format)
                
                # Add alternating row colors for better readability
                for row_num in range(len(df)):
                    if row_num % 2 == 1:  # Odd rows
                        # Get the row
                        for col_num in range(len(df.columns)):
                            # Get the current cell value
                            cell_value = df.iloc[row_num, col_num]
                            
                            # Create formats with background color
                            if col_num == details_col_index:
                                alt_format = workbook.add_format({
                                    "text_wrap": True,
                                    "valign": "top",
                                    "border": 1,
                                    "border_color": "#D0D7E5",
                                    "bg_color": "#F2F2F2",
                                    "indent": 1
                                })
                                worksheet.write(row_num + 3, col_num, cell_value, alt_format)
                            elif col_num == timestamp_col_index:
                                alt_timestamp_format = workbook.add_format({
                                    "valign": "top",
                                    "align": "center",
                                    "border": 1,
                                    "border_color": "#D0D7E5",
                                    "bg_color": "#F2F2F2",
                                    "num_format": "yyyy-mm-dd hh:mm:ss"
                                })
                                
                                if isinstance(cell_value, pd.Timestamp):
                                    worksheet.write_datetime(row_num + 3, col_num, cell_value.to_pydatetime(), alt_timestamp_format)
                                else:
                                    worksheet.write(row_num + 3, col_num, str(cell_value), alt_timestamp_format)
                            else:
                                alt_format = workbook.add_format({
                                    "text_wrap": True,
                                    "valign": "top",
                                    "border": 1,
                                    "border_color": "#D0D7E5",
                                    "bg_color": "#F2F2F2"
                                })
                                worksheet.write(row_num + 3, col_num, cell_value, alt_format)
                
                # Add freeze panes to keep headers visible when scrolling
                worksheet.freeze_panes(3, 0)  # Freeze first three rows (title, gap, headers)

            elif report_type == "command_usage":
                # Process command usage data
                # Create a new dataframe with the required columns
                command_data = []
                for item in data:
                    command_data.append({
                        "Command": item.get("command", ""),
                        "Usage Count": item.get("usage_count", 0)
                    })
                
                commands_df = pd.DataFrame(command_data)
                
                # Create a sheet for command usage count
                commands_df.to_excel(writer, index=False, sheet_name="Command Usage", startrow=2)
                
                worksheet = writer.sheets["Command Usage"]
                
                # Add Title with proper merging
                column_count = len(commands_df.columns)
                last_col_letter = chr(65 + column_count - 1)
                worksheet.merge_range(f"A1:{last_col_letter}1", "Command Usage Report", title_format)
                
                # Set row height for title and headers
                worksheet.set_row(0, 30)  # Title row height increased
                worksheet.set_row(1, 10)  # Empty row for separation
                worksheet.set_row(2, 20)  # Header row height
                
                # Apply formatting to header
                for col_num, value in enumerate(commands_df.columns):
                    worksheet.write(2, col_num, value, header_format)
                
                # Format the command usage data
                usage_count_col_index = 1  # Index for "Usage Count" column
                
                # Set column widths
                worksheet.set_column(0, 0, 40, cell_format)  # Command column
                worksheet.set_column(1, 1, 15, numeric_format)  # Usage Count column
                
                # Write data with proper formatting
                for row_num in range(len(commands_df)):
                    worksheet.set_row(row_num + 3, 20)  # Standard row height
                    
                    # Command column
                    worksheet.write(row_num + 3, 0, commands_df.iloc[row_num, 0], cell_format)
                    
                    # Usage Count column
                    worksheet.write(row_num + 3, 1, commands_df.iloc[row_num, 1], numeric_format)
                
                # Add alternating row colors for better readability
                for row_num in range(len(commands_df)):
                    if row_num % 2 == 1:  # Odd rows
                        # Command column with alternate background
                        alt_format = workbook.add_format({
                            "text_wrap": True,
                            "valign": "top",
                            "border": 1,
                            "border_color": "#D0D7E5",
                            "bg_color": "#F2F2F2"
                        })
                        worksheet.write(row_num + 3, 0, commands_df.iloc[row_num, 0], alt_format)
                        
                        # Usage Count column with alternate background
                        alt_numeric_format = workbook.add_format({
                            "valign": "top",
                            "align": "right",
                            "border": 1,
                            "border_color": "#D0D7E5",
                            "bg_color": "#F2F2F2"
                        })

                        worksheet.write(row_num + 3, 1, commands_df.iloc[row_num, 1], alt_numeric_format)
                
                # Freeze panes
                worksheet.freeze_panes(3, 0)
                
                # Define a function to get usage count for a specific command
                def get_command_usage(command_name):
                    command_data = next((item for item in data if item.get('command') == command_name), None)
                    return command_data.get('usage_count', 0) if command_data else 0
                
                # Create summary data based on your screenshot
                summary_data = [
                    {"Description": "Total Users accessed the application", "Value": user_count},
                    {"Description": "Total Checklists generated", "Value": get_command_usage("action")},
                    {"Description": "Total Documents browsed", "Value": get_command_usage("browse_document")},
                    {"Description": "Total Changes in documents referred to", "Value": get_command_usage("changes")},
                    {"Description": "Total References in documents referred to", "Value": get_command_usage("references")},
                    {"Description": "Total Documents uploaded", "Value": get_command_usage("upload_docs") if get_command_usage("upload_docs") > 0 else 0}
                ]
                
                # Create a summary DataFrame
                summary_df = pd.DataFrame(summary_data)
                
                # Create a new sheet for the summary
                summary_df.to_excel(writer, index=False, sheet_name="Short Summary", startrow=2)
                
                summary_worksheet = writer.sheets["Short Summary"]
                
                # Add Title with proper merging
                summary_col_count = len(summary_df.columns)
                summary_last_col = chr(65 + summary_col_count - 1)
                summary_worksheet.merge_range(f"A1:{summary_last_col}1", "Command Usage Summary", title_format)
                
                # Set row heights
                summary_worksheet.set_row(0, 30)  # Title row
                summary_worksheet.set_row(1, 10)  # Gap row
                summary_worksheet.set_row(2, 20)  # Header row
                
                # Format headers
                for col_num, value in enumerate(summary_df.columns):
                    summary_worksheet.write(2, col_num, value, header_format)
                
                # Set column widths
                summary_worksheet.set_column(0, 0, 50, cell_format)  # Description column
                summary_worksheet.set_column(1, 1, 15, numeric_format)  # Value column
                
                # Write data with formatting
                for row_num in range(len(summary_df)):
                    summary_worksheet.set_row(row_num + 3, 20)  # Standard row height
                    
                    # Description column
                    summary_worksheet.write(row_num + 3, 0, summary_df.iloc[row_num, 0], cell_format)
                    
                    # Value column
                    summary_worksheet.write(row_num + 3, 1, summary_df.iloc[row_num, 1], numeric_format)
                
                # Add alternating row colors
                for row_num in range(len(summary_df)):
                    if row_num % 2 == 1:  # Odd rows
                        # Description column with alternate background
                        alt_format = workbook.add_format({
                            "text_wrap": True,
                            "valign": "top",
                            "border": 1,
                            "border_color": "#D0D7E5",
                            "bg_color": "#F2F2F2"
                        })
                        summary_worksheet.write(row_num + 3, 0, summary_df.iloc[row_num, 0], alt_format)
                        
                        # Value column with alternate background
                        alt_numeric_format = workbook.add_format({
                            "valign": "top",
                            "align": "right",
                            "border": 1,
                            "border_color": "#D0D7E5",
                            "bg_color": "#F2F2F2"
                        })
                        summary_worksheet.write(row_num + 3, 1, summary_df.iloc[row_num, 1], alt_numeric_format)
                
                # Freeze panes for summary too
                summary_worksheet.freeze_panes(3, 0)

        output.seek(0)
        return base64.b64encode(output.getvalue()).decode("utf-8")