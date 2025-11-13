"""Module for Compliance command functionality."""

from __future__ import annotations

from datetime import datetime
from typing import Mapping, Sequence

import pandas as pd
from flask import jsonify
import logging
from src.backend.core.command import DZCommand
from src.backend.non_functional_block.rbac.access_required import access_required
from src.backend.utils.tracer import trace
from src.backend.utils.get_regulators import get_regulators
from src.backend.utils.db_ingestion_status import handle_textdb_failure
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

logger = logger.bind(phase="application")

class Compliance(DZCommand):
    """Represents a compliance command class.

    This class inherits from DZCommand and provides functionality
    to retrieve and format compliance data.

    Attributes
    ----------
        None

    Methods
    -------
        run: Executes the compliance command.
        response_jsonify: Formats the response data into a JSON format.

    """

    def get_regulator(self,session):
        regulator = session.get("topics") or [self.cfg["PUBLIC_REGULATORS"][0].lower()]  # Default to first regulator in PUBLIC REGULATORS list
        if isinstance(regulator, list):
            regulator = regulator[0].lower() if regulator else self.cfg["PUBLIC_REGULATORS"][0].lower()
        else:
            regulator = regulator.lower()
        limit_allowed,jsonfied_response = self.audit.audit_access({"regulator":regulator},use_function_name_as_class_name=False)
        if not limit_allowed:
                    return jsonfied_response

        if session is None:
            regulator_list = [self.cfg["PUBLIC_REGULATORS"][0].lower()]
            regulators = "', '".join(regulator_list)
        else:
            if "topics" not in session:
                session["topics"] = None
                regulator_list = [self.cfg["PUBLIC_REGULATORS"][0].lower()]
                regulators = "', '".join(regulator_list)
            else:
                regulator_list = session["topics"]
                if regulator_list is None or len(regulator_list) == 0 :
                    regulator_list = [self.cfg["PUBLIC_REGULATORS"][0].lower()]
                    regulators = "', '".join(regulator_list)
                else:
                    if len(regulator_list) > 1:
                        regulator_list.sort()
                        regulator_list = [ i.replace(" ","_").lower() for i in regulator_list]
                        regulators = "', '".join(regulator_list)
                    else:
                        regulator_list = [ i.replace(" ","_").lower() for i in regulator_list]
                        regulators = "', '".join(regulator_list)
        
        return regulators
    
    @access_required()
    @trace
    def run(self: Compliance, start_date: str | None = None,
            end_date: str | None = None, **kwargs: Mapping) -> jsonify:
        """Execute the compliance command.

        Retrieves metadata dataframe from the keyword arguments, processes
        it to extract relevant information,
        and formats the data into lists. Then calls the response_jsonify
        method to format the response.

        Args:
        ----
            start_date (Optional[str], optional): The start date (format: DD-MM-YYYY)
            to filter compliance circulars. Defaults to None (no filtering).
            end_date (Optional[str], optional): The end date (format: DD-MM-YYYY)
            to filter compliance circulars. Defaults to None (no filtering).
            If both `start_date` and `end_date` are provided, only circulars
            with dates between these two dates (inclusive) are included.
            If only `start_date` is provided, circulars with dates after
            the start date (inclusive) are included.
            **kwargs (dict): Keyword arguments containing metadata dataframe.

        Returns:
        -------
            JSON response: A JSON formatted response containing compliance data.

        """
        try:
            self.text_db = kwargs["text_db"]
            # self.audit = kwargs["audit"]
            cfg = kwargs["cfg"]
            session = kwargs["session"]
            regulators = get_regulators(session,cfg)
            query="""
            SELECT d.meta FROM docmeta d WHERE d.meta->>'table_circular_number' IS NOT NULL and regulator IN ('{regulators}') AND (meta->>'date') ~ '^\d{{2}}-\d{{2}}-\d{{4}}$' ORDER BY TO_DATE(meta->>'date', 'DD-MM-YYYY') DESC;
            """
            metadatas =  self.text_db.execute_query(query.format(regulators=regulators))
            dates = [i["meta"]["date"] for i in metadatas]
            circular_nums = [i["meta"]["table_circular_number"] for i in metadatas]
            circular_titles = [i["meta"]["subject"] for i in metadatas]
            status = [i["meta"].get("status"," ") for i in metadatas]
            deadline = [i["meta"].get("NewDeadline"," ") for i in metadatas]
            recipient = [i["meta"].get("meant_for"," ") for i in metadatas]
            ids = [i["meta"]["id"] for i in metadatas]
            senders = []
            for meta in metadatas:
                if meta["meta"].get("sender", None):
                    sender = meta["meta"].get("sender")
                else:
                    sender = meta["meta"].get("Sender")
                senders.append(sender)
            circular_list = []
            date_list = []
            title_list = []
            status_list = []
            deadline_list = []
            recipient_list = []
            sender_list = []
            pdf_url_list = []
            dic = {
                "Circular number":circular_nums,
                "Subject":circular_titles,
                "Date" : dates,
                "NewDeadline": deadline,
                "Status":status,
                "recipients":recipient,
                "sender":senders,
                "ids" : ids,
            }
            metadata_df = pd.DataFrame(dic)
            metadata_df["Date"] = (pd.to_datetime(metadata_df["Date"],
                                                  format="%d-%m-%Y",
                                                  errors="coerce"))
            metadata_df = (metadata_df.sort_values("Date",ascending=False)
                            .reset_index(drop=True))
            if start_date is not None:
                start_date = datetime.strptime(start_date, "%d-%m-%Y")
                if end_date is not None:
                    end_date = datetime.strptime(end_date, "%d-%m-%Y")
                    latest_rows = metadata_df[metadata_df["Date"].between(start_date, end_date)]
                else:
                    latest_rows = metadata_df[metadata_df["Date"] > start_date]
            else:
                metadata_df = (metadata_df.sort_values
                                ("Date",ascending=False).reset_index(drop=True))
                latest_rows = metadata_df
            latest_rows = latest_rows.reset_index()
            latest_rows["Date"] = (latest_rows["Date"].apply
                                    (lambda x: x.strftime("%d-%m-%Y")))
            for i in range(len(latest_rows)):
                circular_list.append(latest_rows["Circular number"][i])
                title_list.append(latest_rows["Subject"][i])
                date_list.append(latest_rows["Date"][i])
                deadline_list.append(latest_rows["NewDeadline"][i])
                status_list.append(latest_rows["Status"][i])
                recipient_list.append(latest_rows["recipients"][i])
                sender_list.append(latest_rows["sender"][i])
                domain = cfg.get('DOMAIN')
                pdf_url_list.append(f"{domain}/pdf/{latest_rows['ids'][i]}")
            return self.response_jsonify((circular_list, date_list, title_list,
                                            deadline_list, status_list,
                                            recipient_list, sender_list, pdf_url_list))
        
        except Exception as e:
            logger.error(f"Error in Compliance: {e}", exc_info=True)
            try:
                cfg = kwargs["cfg"]
                session = kwargs["session"]
                regulators = get_regulators(session,cfg)
                public_regulators = cfg.get("PUBLIC_REGULATORS")
                if any(r.lower() in public_regulators for r in regulators):
                    return handle_textdb_failure(kwargs)
            except KeyError as k:
                logger.error(f"KeyError: {k}")
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": "No compliance circulars found",
                        }})
        finally:
            # ---- Memory cleanup for large dataframes, lists, query results ----
            for var in [
                "metadatas", "metadata_df", "latest_rows", "dic",
                "circular_list", "date_list", "title_list",
                "deadline_list", "status_list", "recipient_list",
                "sender_list", "pdf_url_list"
            ]:
                if var in locals():
                    del locals()[var]
                    
    def response_jsonify(self: Compliance, assistant_response: tuple) -> jsonify:
        """Format the response data into a JSON format.

        Args:
        ----
            assistant_response (tuple): A tuple containing lists of compliance data.

        Returns:
        -------
            JSON response: A JSON formatted response containing compliance data.

        """
        try:
            return jsonify({
                "content_type": "DzTableUiComponent",
                "content":{
                    "circular_list" : assistant_response[0],
                    "date_list" : assistant_response[1],
                    "title_list" : assistant_response[2],
                    "deadline_list" : assistant_response[3],
                    "status_list" : assistant_response[4],
                    "recipient_list": assistant_response[5],
                    "sender_list" : assistant_response[6],
                    "pdf_url": assistant_response[7],
                    },
                    })

        except KeyError as e:
            logging.error(f"KeyError: {e}", flush=True)
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": "No compliance circulars found",
                        }})

    def __init__(self: Compliance, *args: Sequence, **kwargs: Mapping) -> None:
        """Initialize a new instance of the Changes class.

        Args:
        ----
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments.

        Returns:
        -------
            None

        """
        self.audit = kwargs["audit"]
        super().__init__(*args, **kwargs)
