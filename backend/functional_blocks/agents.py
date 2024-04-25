import re
from datetime import date
from typing import Any, Dict, Optional, Type

from flask import request
from langchain.callbacks.manager import CallbackManagerForToolRun
from langchain.tools.base import BaseTool
from pydantic import BaseModel, Field

from backend.core.command import DZCommand


class GetCircularnumber(BaseModel):
    circular_number: str = Field(description="Should be a circular number")


class Getqueryschema(BaseModel):
    user_query: str = Field(description="The entire user query, do not change anything")


class SystemDateTool(BaseTool):
    """Tool used to return system's current date in dd-mm-yyyy format."""

    name = "SystemDateTool"
    description = "Tool used to return system's current date in dd-mm-yyyy format."

    def _run(self, query: Optional[str] = None):
        today = date.today()
        return today.strftime("%d-%m-%Y")


class ChangesInsightTool(BaseTool):
    """Tool that returns a JSON-formatted string containing information about changes in circulars."""

    name = "changes_insight"
    description = "Provides information about changes in circulars"
    args_schema: Type[GetCircularnumber] = GetCircularnumber
    # app: Any = Field(None)
    generator: Any = Field(None)
    commands: Dict[str, DZCommand] = []
    graph_db: Any = Field(None)
    tsession: Any = Field(None)
    text_db: Any = Field(None)
    cfg: Any = Field(None)

    def __init__(
        self, commands, graph_db, tsession, generator, text_db, cfg, **kwargs
    ) -> None:
        super().__init__(
            commands=commands,
            graph_db=graph_db,
            tsession=tsession,
            generator=generator,
            text_db=text_db,
            cfg=cfg,
            **kwargs,
        )

    def _run(
        self,
        circular_number: Optional[str] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ):
        object_name = circular_number or "No circular number"
        # changes_instance = changes.Changes()
        changes_instance = self.commands["changes"]
        return changes_instance.run(
            context_document=object_name,
            session=self.tsession,
            graph_db=self.graph_db,
            generator=self.generator,
            text_db=self.text_db,
            cfg=self.cfg,
        )

class CircularInsightTool(BaseTool):
    """Tool that returns a JSON-formatted string containing the full overview of a specific circular"""

    name = "cirular_insight"
    description = "This tool is used when the user asks for a full overview of a specific circular."
    args_schema: Type[GetCircularnumber] = GetCircularnumber
    # app: Any = Field(None)
    commands: Dict[str, DZCommand] = []
    metadata_df: Any = Field(None)
    embedding_model: Any = Field(None)
    text_db: Any = Field(None)
    tsession: Any = Field(None)

    def __init__(self, commands, metadata_df, embedding_model, text_db, tsession, **kwargs) -> None:
        super().__init__(
            commands=commands,
            metadata_df=metadata_df,
            embedding_model = embedding_model,
            text_db=text_db,
            tsession=tsession,
            action = commands['action'],
            changes = commands['changes'],
            references = commands['references'] ,
            **kwargs,
        )

    def _run(
        self,
        circular_number: Optional[str] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ):
        object_name = circular_number or "No circular number"
        # changes_instance = changes.Changes()
        circular_instance = self.commands["circular"]
        return circular_instance.run(
            context_document=object_name,
            session=self.tsession,
            metadata_df=self.metadata_df,
            embedding_model = self.embedding_model,
            text_db=self.text_db,
        )
    

class ActionsTool(BaseTool):
    """Tool that returns a JSON-formatted string containing the action prescribed by the circulars."""

    name = "action_insight"
    description = "Provides information about the actions in circulars"
    args_schema: Type[GetCircularnumber] = GetCircularnumber
    # app: Any = Field(None)
    commands: Dict[str, DZCommand] = []
    metadata_df: Any = Field(None)
    text_db: Any = Field(None)
    tsession: Any = Field(None)

    def __init__(self, commands, metadata_df, text_db, tsession, **kwargs) -> None:
        super().__init__(
            commands=commands,
            metadata_df=metadata_df,
            text_db=text_db,
            tsession=tsession,
            **kwargs,
        )

    def _run(
        self,
        circular_number: Optional[str] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ):
        object_name = circular_number or "No circular number"
        # changes_instance = changes.Changes()
        action_instance = self.commands["action"]
        return action_instance.run(
            context_document=object_name,
            session=self.tsession,
            metadata_df=self.metadata_df,
            text_db=self.text_db,
        )


class ReferenceInsightTool(BaseTool):
    """Tool that returns a JSON-formatted string containing information about circular references."""

    name = "reference_insight"
    description = "Provides information about the references made by a circular"

    args_schema: Type[GetCircularnumber] = GetCircularnumber
    # app: Any = Field(None)
    commands: Dict[str, DZCommand] = []
    graph_db: Any = Field(None)
    tsession: Any = Field(None)
    text_db: Any = Field(None)
    cfg: Any = Field(None)

    def __init__(self, commands, graph_db, tsession, text_db, cfg, **kwargs) -> None:
        super().__init__(
            commands=commands,
            graph_db=graph_db,
            tsession=tsession,
            text_db=text_db,
            cfg=cfg,
            **kwargs,
        )

    def _run(
        self,
        circular_number: Optional[str] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ):
        object_name = circular_number or "No circular number"
        # reference_instance = references.References()
        reference_instance = self.commands["references"]
        return reference_instance.run(
            context_document=object_name,
            session=self.tsession,
            graph_db=self.graph_db,
            text_db=self.text_db,
            cfg=self.cfg,
        )


class SearchInsightTool(BaseTool):
    """Tool that returns a JSON-formatted string containing information about a generic user query."""

    name = "search_insight"
    description = "Use this tool when the user asks a question regarding compliance/banking or a generic query that cant be answered by other tools."
    args_schema: Type[Getqueryschema] = Getqueryschema
    # app: Any = Field(None)
    commands: Dict[str, DZCommand] = []
    tsession: Any = Field(None)
    rag: Any = Field(None)
    cfg: Any = Field(None)
    meter: Any = Field(None)
    generator: Any = Field(None)
    vector_db: Any = Field(None)
    embedding_model: Any = Field(None)
    text_db: Any = Field(None)

    def __init__(
        self,
        commands,
        generator,
        tsession,
        vector_db,
        rag,
        cfg,
        embedding_model,
        meter,
        text_db,
        **kwargs,
    ) -> None:
        super().__init__(
            commands=commands,
            generator=generator,
            tsession=tsession,
            vector_db=vector_db,
            rag=rag,
            cfg=cfg,
            embedding_model=embedding_model,
            meter=meter,
            text_db=text_db,
            **kwargs,
        )

    # def _run(
    #         self,
    #         user_query: Optional[str] = None,
    #         run_manager: Optional[CallbackManagerForToolRun] = None,
    #     ):
    #         user_input = user_query or "No circular number"
    #         # search_instance = search.Search()
    #         search_instance = self.commands["search"]
    #         print("search_instance:",search_instance,flush=True)
    #         return search_instance.run(
    #             user_input=user_input,
    #             generator=self.generator,
    #             session=self.tsession,
    #             vector_db=self.vector_db,
    #             rag=self.rag,
    #             cfg=self.cfg,
    #             embedding_model=self.embedding_model,
    #             meter=self.meter,
    #             text_db=self.text_db,
    # )

    def _run(
        self,
        user_query: Optional[str] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ):
        # user_input = user_query or "No circular number"
        user_input = request.json["user_input"]
        print("user query:", user_query, flush=True)
        print("session mode...", self.tsession.get("mode"), flush=True)
        # search_instance = search.Search()
        # mode = self.tsession.get("mode")
        # if mode == "question":
        action_instance = self.commands["question"]
        # print("action instance: ",action_instance,flush=True)
        # else:
        # action_instance = self.commands["chat"]
        print("action instance: ", action_instance, flush=True)
        return action_instance.run(
            user_input=user_input,
            session=self.tsession,
            rag=self.rag,
            cfg=self.cfg,
            meter=self.meter,
            generator=self.generator,
            vector_db=self.vector_db,
            embedding_model=self.embedding_model,
            text_db=self.text_db,
        )


class ListCircularsTool(BaseTool):
    """Tool that is used when the user wants a list of circulars. If the user enters a date range, pass it as a list to the tool. Remember to return the dates in the format:%d-%m-%Y
    If a relative date is mentioned, use the system_date_tool to get the system's current date and then calculate the start and end dates.
    For example, if the user mentions 'last week' or 'last month' use the system_date_tool first to understand current date and then return the start date and end date repectively in a list.
    Do no mention any variable name to the list. Do no mention the box brackets '[]'.Just return the dates in the following format: <date1>,<date2>.
    """

    name = "list_circulars"
    description = """
  Tool that is used when the user wants a list of circulars according to date. If the user enters a date range, pass it as a list to the tool. Remember to return the dates in the format:%d-%m-%Y
  If a relative date is mentioned, use the system_date_tool to get the system's current date. Now using the current date infer the start and end date required for the list_circulars tool.
  For example, if the user mentions 'last week' or 'last month' use the system_date_tool first to understand current date and then identify what the start date and end date is.
  Do no mention any variable name to the list. Do no mention the box brackets '[]'.Just return the dates in the following format: <date1>,<date2>.
  """

    metadata_df: Any = Field(None)
    text_db: Any = Field(None)
    commands: Dict[str, DZCommand] = []

    def __init__(self, metadata_df, text_db, commands, **kwargs) -> None:
        super().__init__(
            metadata_df=metadata_df,
            text_db=text_db,
            commands=commands,
            **kwargs,
        )

    def _run(
        self,
        dates: Optional[str] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ):
        dates = dates or None
        if dates is not None:
            start_date, end_date = self._parse_dates(dates)
        else:
            start_date, end_date = None, None
        compliance_instance = self.commands["compliance"]
        return compliance_instance.run(
            metadata_df=self.metadata_df,
            text_db=self.text_db,
            start_date=start_date,
            end_date=end_date,
        )

    def _parse_dates(self, dates):
        """A function to parse dates from a string.

        Parameters
        ----------
            dates (str): A string containing one or two dates separated by commas

        Returns
        -------
            tuple: A tuple containing two elements, the start date and end date (if available)

        """
        # Remove square brackets and split on comma
        dates = re.sub(r"[\[\]]", "", dates).split(",")

        # Remove leading/trailing whitespace
        dates = [date.strip() for date in dates]

        # Check if there are two dates
        if len(dates) == 2:
            start_date, end_date = dates
        # If there's only one date, set end_date to None
        else:
            start_date = dates[0]
            end_date = None

        return start_date, end_date
