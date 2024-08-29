"""Module for Chat Bot functionality."""

import importlib

import pandas as pd
import io
# from openpyxl import Workbook
# from openpyxl.styles import Font, Alignment
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side
from openpyxl.styles import PatternFill
from datetime import datetime, timedelta
from typing import Mapping

import numpy as np
from dynaconf import Dynaconf

from flask import Flask, Response, jsonify, request, session, send_file
from pytz import timezone

from backend.core.chatbot import DzChatBot
from backend.core.handler import (
    command_handler,
    embedding_handler,
    generator_handler,
    graphdb_handler,
    relationaldb_handler,
    vectordb_handler,
    workflow_handler,
)
from backend.functional_blocks.rag_handler import DZRAGHandler
from backend.non_functional_block.chat_history.llm_chat_history import DZChatHistory


class DZCompliEazeChatBot(DzChatBot):
    """Class representing the chatbot functionality."""

    def __init__(
        self: "DZCompliEazeChatBot",
        config: Dynaconf,
        session: session,
        app: Flask,
        meter: object,
        auth_handler: object,
    ) -> None:
        """Initialize the DZChatBot.

        Args:
        ----
            config (Dynaconf): Configuration object.
            session (session): Session object.
            app (Flask): Flask application instance.
            meter (object): Metering object.
            auth_handler (object): Authentication object.

        Returns:
        -------
            None

        """
        self.app = app
        self.session = session
        self.cfg = config
        self.meter = meter
        self.auth_handler = auth_handler
        self.chat_history = DZChatHistory(cfg=self.cfg, app=app, session=self.session)
        self.generator = generator_handler(config=self.cfg)
        self.embedding_model = embedding_handler(config=self.cfg)
        self.vector_db = vectordb_handler(
            config=self.cfg, embedding=self.embedding_model
        )
        self.graph_db = graphdb_handler(config=self.cfg)


        self.text_db = relationaldb_handler(config=self.cfg)
        # self.text_db_isg = relationaldb_handler(
        #     text_database_name=str(config["RDBMS"]["TEXTDB"]["CLASS_NAME"]),
        #     rdbms_name=str(config["RDBMS"]["TEXTDB"]["RDBMS_NAME"]),
        #     username=str(config["RDBMS"]["TEXTDB"]["USERNAME"]),
        #     password=str(config["RDBMS_PASSWORD"]["TEXTDB_PASSWORD"]),
        #     host=str(config["RDBMS"]["TEXTDB"]["HOST"]),
        #     port=int(config["RDBMS"]["TEXTDB"]["PORT"]),
        #     database_name=str(config["RDBMS"]["TEXTDB"]["ISG_DATABASE_NAME"]),
        # )
        self.rag = DZRAGHandler(
            cfg=self.cfg, vector_db=self.vector_db, generator=self.generator, text_db=self.text_db, graph_db=self.graph_db
        )

        # self.rag_isg = DZRAGHandler(
        #     cfg=self.cfg, vector_db=self.vector_db, generator=self.generator, text_db=self.text_db_isg, graph_db=self.graph_db
        # )

        self.register_routes()

        self.register_commands(
            auth_handler=self.auth_handler,
            generator=self.generator,
            graph_db=self.graph_db,
            vector_db=self.vector_db,
            session=self.session,
            meter=self.meter,
            rag=self.rag,
            cfg=self.cfg,
            app=self.app,
            text_db=self.text_db,
        )
        self.register_command_routes()

        # Register all the tools to be used by the agent
        # Initialize an agent
        self.agent_worflow = workflow_handler(
            config=self.cfg,
            commands=self.commands,
            generator=self.generator,
            vector_db=self.vector_db,
            graph_db=self.graph_db,
            text_db=self.text_db,
            session=self.session,
            rag=self.rag,
            cfg=self.cfg,
            embedding_model=self.embedding_model,
            meter=self.meter,
        )

    def register_commands(self: "DZCompliEazeChatBot", **kwargs: Mapping) -> None:
        """Register commands in the chatbot application.

        Args:
        ----
            self (DZCompliEazeChatBot): Instance of the chatbot.
            **kwargs (Mapping): Any other parameters.

        Returns:
        -------
            None

        """
        self.commands = {
            "action": command_handler(
                "action", rule="/action", methods=["GET", "POST"], **kwargs
            ),
            "changes": command_handler(
                "changes", rule="/changes", methods=["GET", "POST"], **kwargs
            ),
            "chat": command_handler("chat"),
            "checklist": command_handler("checklist"),
            "compliance": command_handler("compliance"),
            "help": command_handler("help"),
            "info": command_handler("info"),
            "new": command_handler("new"),
            "references": command_handler(
                "references", rule="/references", methods=["GET", "POST"], **kwargs
            ),
            "question": command_handler(
                "question", rule="/question", methods=["GET", "POST"], **kwargs
            ),
            "search": command_handler("search"),
            "circularqa": command_handler("circularqa"),
        }
        self.commands["circular"] = command_handler(
            "circular",
            rule="/circular",
            methods=["GET", "POST"],
            action=self.commands["action"],
            changes=self.commands["changes"],
            references=self.commands["references"],
            **kwargs,
        )

    def register_command_routes(self: "DZCompliEazeChatBot") -> None:
        """Register routes for commands in the chatbot application.

        Parameters
        ----------
            self (DZCompliEazeChatBot): Instance of the chatbot.

        Returns
        -------
            None

        """
        self.command_routes = {
            "action": [],
            "changes": ["explanation"],
            "chat": [],
            "checklist": [],
            "compliance": [],
            "help": [],
            "info": [],
            "new": [],
            "references": [],
            "question": [],
            "search": [],
            "circularqa": [],
        }

        for command, routes in self.command_routes.items():
            if len(routes) > 0:
                for route_name in routes:
                    full_import_path = f"backend.command.{command}"
                    command_class = getattr(
                        importlib.import_module(full_import_path), command.capitalize(),
                    )
                    route = getattr(
                        command_class(
                            graph_db=self.graph_db,
                            cfg=self.cfg,
                            generator=self.generator,
                            text_db=self.text_db,
                        ),
                        route_name,
                    )

                    self.app.add_url_rule(
                        f"/{route_name}",
                        f"{route_name}",
                        route,
                        methods=["GET", "POST"],
                    )

    def register_routes(self: "DZCompliEazeChatBot") -> None:
        """Register routes for the Flask application.

        Args:
        ----
            None

        Returns:
        -------
            None

        """
        self.app.route("/get_response", methods=["GET", "POST"])(
            self.auth_handler.login_required(self.get_response)
            # self.get_response
        )
        self.app.route("/pdf/<id>", methods=["GET"])(
            self.auth_handler.login_required(self.get_pdf)
            # self.get_pdf
        )
        self.app.route("/get_topic", methods=["POST"])(self.topic_list)
        self.app.route("/get_regulator")(self.get_regulator)


        self.app.route("/download_excel", methods=["POST"])(self.download_excel)
    
    # def download_excel(self: "DZCompliEazeChatBot"):

    #     data = request.json["json_output"]
    #     all_data = []
    #     try:
    #         for result in data:
    #             chapter_name = result['chapter_name']
    #             for item in result['checklist']:
    #                 if 'steps_required' in item:
    #                     item['steps_required'] = '\n'.join([f"{i+1}. {step}" for i, step in enumerate(item['steps_required'])])
    #                 item['chapter_name'] = chapter_name  # Add the chapter name to each item
    #                 all_data.append(item)  # Append the item to the all_data list

    #         # Convert the combined data to a DataFrame
    #         df = pd.DataFrame(all_data)
    #         # Ensure the columns are in the desired order if present
    #         desired_order = ['chapter_name', 'short_title', 'action_item', 'steps_required']  # Add other columns as needed
    #         present_columns = [col for col in desired_order if col in df.columns]
    #         df = df[present_columns]

    #         output = io.BytesIO()

    #         # Write the DataFrame to the BytesIO object as an Excel file
    #         with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
    #             df.to_excel(writer, index=False, sheet_name='Sheet1')
    #         # Return the output as a downloadable file
    #         output.seek(0)
    #         return send_file(output, download_name='checklist.xlsx', as_attachment=True)
    #     except Exception as e:
    #         print(e, flush=True)
    #         return jsonify(
    #                 {
    #                     "content_type": "DzTextUiComponent",
    #                     "content":{"asstresponse": "Something went wrong. Cant download the Excel."},
    #                     },
    #                     )

    def download_excel(self: "DZCompliEazeChatBot"):

        data = request.json["json_output"]
        subject=request.json["title"]
        # all_data = []
        # try:
        #     all_data = []
        #     # Process the data
        #     for result in data:
        #         chapter_name = result['chapter_name']
        #         if len(result['checklist']) < 1:
        #             # Append "Not Applicable" row if checklist is empty
        #             all_data.append({
        #                 'Section/Title': chapter_name,
        #                 'Clause/Sub Clause of regulation': 'Not Applicable',
        #                 'Recommended CHECKLIST POINT': 'Not Applicable',
        #                 'Recommended AUDIT STEPS': 'Not Applicable'
        #             })
        #         else:
        #             for item in result['checklist']:
        #                 if 'steps' in item:
        #                     item['Recommended AUDIT STEPS'] = '\n'.join([f"{i+1}. {step}" for i, step in enumerate(item['steps'])])
        #                 else:
        #                     item['Recommended AUDIT STEPS'] = 'Not Applicable'
        #                 item['Section/Title'] = chapter_name
        #                 item['Recommended CHECKLIST POINT'] = f"{item['short_title']}: {item['action_item']}"
        #                 if 'text_span' not in item:
        #                     item['text_span'] = 'Not Applicable'
        #                 else:
        #                     item['Clause/Sub Clause of regulation'] = item['text_span']
        #                 all_data.append(item)

        #     # Create a new workbook and select the active sheet
        #     wb = Workbook()
        #     ws = wb.active

        #     # Add File Name and Date rows
        #     file_name = title
        #     # date_str = datetime.now().strftime('%Y-%m-%d')
        #     date_str = (datetime.now() - timedelta(days=2)).strftime('%Y-%m-%d')

        #     ws.append(['File Name', file_name, '', ''])
        #     ws.append(['Date of checklist generation', date_str, '', ''])
        #     ws.append(['', '', '', ''])
        #     # Add header row
        #     headers = ['Section/Title', 'Clause/Sub Clause of regulation', 'Recommended CHECKLIST POINT', 'Recommended AUDIT STEPS']
        #     ws.append(headers)

        #     # Add data rows
        #     for row in all_data:
        #         ws.append([row.get(header, '') for header in headers])

        #     # Apply styling
        #     for row in ws.iter_rows(min_row=1, max_row=3, min_col=1, max_col=4):
        #         for cell in row:
        #             cell.font = Font(bold=True)
        #             cell.alignment = Alignment(wrap_text=True)

        #     for row in ws.iter_rows(min_row=4, max_row=4, min_col=1, max_col=4):
        #         for cell in row:
        #             cell.font = Font(bold=True)
        #             cell.alignment = Alignment(wrap_text=True)

        #     # Adjust column widths
        #     for col in ws.columns:
        #         max_length = 0
        #         column = col[0].column_letter
        #         for cell in col:
        #             try:
        #                 if len(str(cell.value)) > max_length:
        #                     max_length = len(cell.value)
        #             except Exception:
        #                 pass
        #         adjusted_width = (max_length + 2)
        #         ws.column_dimensions[column].width = adjusted_width
        all_data = []
        try:
            # Process the data
            for result in data:
                chapter_name = result['chapter_name']
                if len(result['checklist']) < 1:
                    # Append "Not Applicable" row if checklist is empty
                    all_data.append({
                        'Section/Title': chapter_name,
                        'Clause/Sub Clause of regulation': 'Not Applicable',
                        'Recommended CHECKLIST POINT': 'Not Applicable',
                        'Recommended AUDIT STEPS': 'Not Applicable'
                    })
                else:
                    for item in result['checklist']:
                        if 'steps' in item:
                            item['Recommended AUDIT STEPS'] = '\n'.join([f"{i+1}. {step}" for i, step in enumerate(item['steps'])])
                        else:
                            item['Recommended AUDIT STEPS'] = 'Not Applicable'
                        item['Section/Title'] = chapter_name
                        item['Recommended CHECKLIST POINT'] = f"{item['short_title']}: {item['action_item']}"
                        if 'text_span' not in item:
                            item['text_span'] = 'Not Applicable'
                        else:
                            item['Clause/Sub Clause of regulation'] = item['text_span']
                        all_data.append(item)

            wb = Workbook()
            ws = wb.active

            # Define styles
            large_bold_font = Font(bold=True, size=14)  # Larger font for file details and headers
            medium_bold_font = Font(bold=True, size=12)
            medium_font = Font(size=12)
            wrap_alignment = Alignment(wrap_text=True, vertical='center')
            center_top_alignment = Alignment(horizontal='center', vertical='top', wrap_text=True)

            # Define border styles
            thin_border = Border(left=Side(style='thin'), 
                                right=Side(style='thin'), 
                                top=Side(style='thin'), 
                                bottom=Side(style='thin'))

            thick_border = Border(left=Side(style='medium', color='000000'),
                                right=Side(style='medium', color='000000'),
                                top=Side(style='medium', color='000000'),
                                bottom=Side(style='medium', color='000000'))

            # Define fill color for header
            header_fill = PatternFill(start_color="E6E6E6", end_color="E6E6E6", fill_type="solid")

            file_name = subject
            date = (datetime.now() - timedelta(days=2)).strftime('%Y-%m-%d')

            # Add File Name and Date rows
            file_details = [
                ['Subject', file_name],
                ['Date of checklist generation', date],
                ['', '']
            ]

            for row_index, row_data in enumerate(file_details, start=1):
                for col_index, value in enumerate(row_data, start=1):
                    cell = ws.cell(row=row_index, column=col_index, value=value)
                    cell.font = large_bold_font
                    if col_index == 1:  # Only apply border to the first column
                        cell.border = Border(left=Side(style='thin'), right=Side(style='thin'), 
                                            top=Side(style='thin') if row_index == 1 else None, 
                                            bottom=Side(style='thin') if row_index == len(file_details) else None)

            # Add header row
            headers = ['Section/Title', 'Clause/Sub Clause of regulation', 'Recommended CHECKLIST POINT', 'Recommended AUDIT STEPS']
            ws.append(headers)
            for cell in ws[4]:
                cell.font = large_bold_font
                cell.border = thick_border
                cell.fill = header_fill
                cell.alignment = center_top_alignment

            # Add data rows and apply formatting
            for row in all_data:
                ws.append([row.get(header, '') for header in headers])

            # Set column widths
            ws.column_dimensions['A'].width = 40
            for col in ['B', 'C', 'D']:
                ws.column_dimensions[col].width = 60

            # Apply formatting to all cells
            for row in ws.iter_rows(min_row=5, max_row=ws.max_row, min_col=1, max_col=4):
                for cell in row:
                    cell.border = thin_border
                    if cell.column == 1:  # If it's the first column
                        cell.alignment = center_top_alignment  # Apply center alignment
                        cell.font = medium_bold_font # Make the entire first column bold
                    else:
                        cell.alignment = wrap_alignment
                        cell.font = medium_font

            # Merge cells in "Section/Title" column
            current_value = None
            merge_start = 5
            for row in range(5, ws.max_row + 1):
                cell_value = ws.cell(row=row, column=1).value
                if cell_value != current_value:
                    if current_value is not None:
                        ws.merge_cells(start_row=merge_start, start_column=1, end_row=row-1, end_column=1)
                        merged_cell = ws.cell(row=merge_start, column=1)
                        merged_cell.alignment = center_top_alignment
                    current_value = cell_value
                    merge_start = row

            # Merge the last section if needed
            if merge_start < ws.max_row:
                ws.merge_cells(start_row=merge_start, start_column=1, end_row=ws.max_row, end_column=1)
                merged_cell = ws.cell(row=merge_start, column=1)
                merged_cell.alignment = center_top_alignment
            output = io.BytesIO()
            wb.save(output)
            output.seek(0)

            # Return the output as a downloadable file
            return send_file(output, download_name=f'{subject}.xlsx', as_attachment=True)

        except Exception as e:
            print(e, flush=True)
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "Something went wrong. Cant download the Excel."},
                        },
                        )

    def get_response(self: "DZCompliEazeChatBot") -> jsonify:
        """Handle user input and returns appropriate responses.

        Returns
        -------
            Response: JSON response containing the chatbot's response.

        """
        if "history" not in self.session:
            self.session["history"] = []
        if "mode" not in self.session:
            self.session["mode"] = "question"
        if "topic" not in self.session:
            self.session["topic"] = "global"
        if "topics" not in self.session:
            self.session["topics"] = None

        response = None

        try:
            if self.session is None:
                regulator_list = ["rbi"]
            else:
                if "topics" not in self.session:
                    self.session["topics"] = None
                    regulator_list = ["rbi"]
                else:
                    regulator_list = self.session["topics"]
                    if regulator_list is None or len(regulator_list) == 0 :
                        regulator_list = ["rbi"]
                    else:
                        regulator_list = [ i.lower() for i in regulator_list]
                        
            self.vector_db = vectordb_handler(self.cfg, self.embedding_model,regulator_list=regulator_list)

            self.rag = DZRAGHandler(
            cfg=self.cfg, vector_db=self.vector_db, generator=self.generator, text_db=self.text_db, graph_db=self.graph_db,
        )

            self.agent_worflow = workflow_handler(
                config=self.cfg,
                commands=self.commands,
                generator=self.generator,
                vector_db=self.vector_db,
                graph_db=self.graph_db,
                text_db=self.text_db,
                session=self.session,
                rag=self.rag,
                cfg=self.cfg,
                embedding_model=self.embedding_model,
                meter=self.meter,
            )
        except Exception as e:
            return f"error getting in new session: {e!s}"
        try:
            user_input = request.json["user_input"]
        except Exception as e:
            return f"error getting user input: {e!s}"

        if user_input[0] == "/":
            # user_input = user_input[1:].lower().split(" ")
            user_input = user_input[1:].strip().split(" ")
            if user_input[0].lower() == "circular" and len(user_input) == 1:
                return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content": {
                            "asstresponse": f"The {user_input[0]} command is invalid.Please also provide the circular name after the command, such as: /circular DoR.REG/LIC.No.72/16.05.000/2023-24.",
                        },
                    },
                )
            valid_commands = {
                "action",
                "changes",
                "chat",
                "checklist",
                "compliance",
                "help",
                "info",
                "new",
                "references",
                "question",
                "search",
                "circular",
            }
            if user_input[0].lower() not in valid_commands:
                return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content": {
                            "asstresponse": f"The {user_input[0]} command is invalid. Please enter a valid command from the provided list: [ /compliance,  /help,  /info,  /new,  /question,  /search ].",
                        },
                    },
                )

            command = self.commands.get(user_input[0].lower())
            response = command.run(
                user_input=user_input,
                generator=self.generator,
                session=self.session,
                vector_db=self.vector_db,
                cfg=self.cfg,
                rag=self.rag,
                graph_db=self.graph_db,
                meter=self.meter,
                text_db=self.text_db,
                # rag_isg=self.rag_isg,
                embedding_model=self.embedding_model,
            )
        elif user_input[0] == "@":
            text = self.get_topic_response(user_input=user_input)
            response = jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": f"{text}",
                    },
                },
            )

        elif self.session["mode"] == "circularqa":
            command = command_handler(self.session["mode"].capitalize())
            response = command.run(
                user_input=user_input,
                generator=self.generator,
                session=self.session,
                vector_db=self.vector_db,
                cfg=self.cfg,
                rag=self.rag,
                embedding_model=self.embedding_model,
                meter=self.meter,
                text_db=self.text_db,
                graph_db=self.graph_db,
            )

        elif self.cfg["AGENT"]["ENABLED"].lower() == "true":
            response = self.agent_worflow.execute(user_query=user_input)

        elif self.session["mode"] == "search":
            command = command_handler(self.session["mode"].capitalize())
            response = command.run(
                user_input=user_input,
                generator=self.generator,
                session=self.session,
                vector_db=self.vector_db,
                cfg=self.cfg,
                rag=self.rag,
                embedding_model=self.embedding_model,
                meter=self.meter,
                text_db=self.text_db,
            )

        else:
            command = command_handler(self.session["mode"].capitalize())
            response = command.run(
                user_input=user_input,
                generator=self.generator,
                session=self.session,
                vector_db=self.vector_db,
                cfg=self.cfg,
                rag=self.rag,
                embedding_model=self.embedding_model,
                meter=self.meter,
                text_db=self.text_db,
            )

        return response

    def get_regulator(self:"DZCompliEazeChatBot") -> dict:
        """Get database statistics and the used regulator."""
        try:
            if self.session is None:
                regulator = "RBI"
                regulator_list = ["rbi"]
                regulators = "', '".join(regulator_list)
            else:
                if "topics" not in self.session:
                    self.session["topics"] = None
                    regulator = "RBI"
                    regulator_list = ["rbi"]
                    regulators = "', '".join(regulator_list)
                else:
                    regulator_list = self.session["topics"]
                    # regulator_list = helper.generate_regulator_list(session_dict=session_dict)
                    if regulator_list is None or len(regulator_list) == 0 :
                        regulator = "RBI"
                        regulator_list = ["rbi"]
                        regulators = "', '".join(regulator_list)
                    else:
                        regulator_list.sort()
                        regulator_list = [ i.lower() for i in regulator_list]
                        regulator = ",".join(regulator_list)
                        regulators = "', '".join(regulator_list)

            results = self.text_db.execute_query(f"""SELECT DISTINCT d.meta->>'regulator_document_type' AS regulator_document_type
            FROM docmeta d
            WHERE d.meta->>'doc_type' = 'document' and regulator IN ('{regulators}');""")
            result_dict = {}
            list_of_doc_type=[]
            for i in results:
                list_of_doc_type.append(i["regulator_document_type"])

            for entry in list_of_doc_type:
                entry_query = f"""SELECT count(*) from docmeta d
            WHERE d.meta->>'regulator_document_type' = '{entry}' and regulator IN ('{regulators}');"""
                temp_results = self.text_db.execute_query(entry_query)
                count = temp_results[0]
                result_dict[entry] = count
            latest_circular_query = f"""
                SELECT d.meta
                FROM docmeta d
                WHERE d.meta->>'table_circular_number' IS NOT NULL and regulator IN ('{regulators}');
            """
            latest_circular = self.text_db.execute_query(latest_circular_query)
            formatted_date = datetime.now(timezone("Asia/Kolkata")).date()
            dates_list = [d["meta"]["date"] for d in latest_circular]
            count_dates_list = ([datetime.strptime(i, "%d-%m-%Y").replace
                (tzinfo=timezone("Asia/Kolkata")).date() for i in dates_list])
            diff_dates = [int((formatted_date - i).days) for i in count_dates_list]
            index_date = np.argmin(diff_dates)
            result_dict["Latest Circular"] = latest_circular[index_date]["meta"]["table_circular_number"]
            result_dict["Latest Circular Date"] = latest_circular[index_date]["meta"]["date"]
            result_upper_dict = {k.title(): v for k, v in result_dict.items()}

            return jsonify({"regulator": regulator.upper(), "metadata": result_upper_dict})
        except KeyError as e:
            return jsonify({"error": str(e)})


    def get_topic_response(self: "DZCompliEazeChatBot", user_input: str) -> str:
        """Return responses based on the specified topic.

        Args:
        ----
            user_input: User input specifying the topic.

        Returns:
        -------
            str: Response text based on the specified topic.

        """
        try:
            if user_input == "@Accounting Standards":
                self.session["topic"] = "Accounting Standards"
                tex = "Now you can ask your query about Accounting Standard \
                    guidelines prescribed by RBI"
            elif user_input == "@Asset Liability Management":
                self.session["topic"] = "Asset Liability Management"
                tex = "Now you can ask your query about Asset Liability \
                    Management guidelines prescribed by RBI"
            elif user_input == "@Financial statements":
                self.session["topic"] = "Financial statements"
                tex = "Now you can ask your query about Capital regulation \
                    guidelines prescribed by RBI"
            elif user_input == "@Credit card":
                self.session["topic"] = "Credit card"
                tex = "Now you can ask your query about Credit card \
                    guidelines prescribed by RBI"
            elif user_input == "@global":
                self.session["topic"] = "global"
                tex = "Now you can ask questions about any RBI guidelines"
            else:
                self.session["topic"] = "global"
                tex = "Sorry still working on that topic!"

        except KeyError as e:
            return f"An error occurred: {e}"
        return tex

    def get_pdf(self, id):
        try:
            pdf_query = f"SELECT id,content FROM docdata where id = '{id}';"
            res = self.text_db.execute_query(pdf_query)
            pdf_content = res[0]["content"]
        except Exception:
            return (
                jsonify({"Sorry we do not have the requested pdf in our database"}),
                500,
            )
        pdf_bytes = bytes(pdf_content)
        return Response(pdf_bytes, mimetype="application/pdf")

    def topic_list(self) -> None:
        """Session regulator list from user input."""
        data = request.json
        self.session["topics"] = data["regulators"]
        regulator_list = self.session["topics"]
        self.session["mode"] = "question"

        if regulator_list is None or len(regulator_list) == 0:
            regulator_list = ["rbi"]
            self.session["topics"] = ["RBI"]
        else:
            regulator_list = [ i.lower() for i in regulator_list]
 
        self.vector_db = vectordb_handler(self.cfg, self.embedding_model,regulator_list=regulator_list)

        self.rag = DZRAGHandler(
            cfg=self.cfg, vector_db=self.vector_db, generator=self.generator, text_db=self.text_db, graph_db=self.graph_db,
        )

        self.agent_worflow = workflow_handler(
            config=self.cfg,
            commands=self.commands,
            generator=self.generator,
            vector_db=self.vector_db,
            graph_db=self.graph_db,
            text_db=self.text_db,
            session=self.session,
            rag=self.rag,
            cfg=self.cfg,
            embedding_model=self.embedding_model,
            meter=self.meter,
        )

        return jsonify(message="session variable set")

