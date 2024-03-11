from backend.command import changes, references, search, chat, checklist, compliance, help, info, new, action
from typing import Optional, Type, Any
from langchain.tools.base import BaseTool
from pydantic import BaseModel, Field
from langchain.callbacks.manager import (
    CallbackManagerForToolRun,
)
from typing import List, Dict
from backend.core.command import DZCommand
class GetCircularnumber(BaseModel):
  circular_number :str = Field(description="Should be a circular number")

class Getqueryschema(BaseModel):
  user_query :str = Field(description="The entire user query, do not change anything")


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
  
  
  def __init__(self, commands, graph_db, tsession, generator, **kwargs):
    super(ChangesInsightTool, self).__init__(commands=commands, graph_db=graph_db, tsession=tsession, generator = generator, **kwargs)
    print(f"Type of generator inside changes tool: {generator}")

  def _run(self, circular_number: Optional[str] = None, run_manager: Optional[CallbackManagerForToolRun] = None):
    object_name = circular_number or "No circular number"
    # changes_instance = changes.Changes()
    changes_instance = self.commands["changes"]
    data = changes_instance.run(context_document=object_name, session=self.tsession, graph_db=self.graph_db, generator = self.generator)
    return data


class ReferenceInsightTool(BaseTool):
  """Tool that returns a JSON-formatted string containing information about circular references."""

  name = "reference_insight"
  description = "Provides information about the references made by a circular"

  args_schema: Type[GetCircularnumber] = GetCircularnumber
  # app: Any = Field(None)
  commands: Dict[str, DZCommand] = [] 
  graph_db: Any = Field(None)
  tsession: Any = Field(None)

  
  def __init__(self, commands, graph_db, tsession, **kwargs):
    super(ReferenceInsightTool, self).__init__(commands=commands, graph_db=graph_db, tsession=tsession, **kwargs)

  def _run(self, circular_number: Optional[str] = None, run_manager: Optional[CallbackManagerForToolRun] = None):
    object_name = circular_number or "No circular number"
    # reference_instance = references.References()
    reference_instance = self.commands["references"]
    data = reference_instance.run(context_document=object_name, session=self.tsession, graph_db=self.graph_db)
    return data

class SearchInsightTool(BaseTool):
  """Tool that returns a JSON-formatted string containing information about a generic user query."""

  name = "search_insight"
  description = "USe this tool when the user asks a general query"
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

  def __init__(self, commands, generator, tsession, vector_db, rag, cfg, embedding_model, meter, text_db, **kwargs):
    super(SearchInsightTool, self).__init__(commands=commands, generator=generator, tsession=tsession, vector_db=vector_db, rag=rag, cfg=cfg, embedding_model=embedding_model, meter=meter, text_db = text_db, **kwargs)


  def _run(self, user_query: Optional[str] = None, run_manager: Optional[CallbackManagerForToolRun] = None):
    user_input = user_query or "No circular number"
    # search_instance = search.Search()
    search_instance = self.commands['search']
    data = search_instance.run(user_input=user_input, generator=self.generator, session=self.tsession, vector_db=self.vector_db, rag = self.rag, cfg=self.cfg, embedding_model = self.embedding_model, meter=self.meter, text_db = self.text_db)
    return data

# class ListCircularsTool(BaseTool):
#   """Tool that returns a JSON-formatted string containing information about circular references."""

#   name = "list_circulars"
#   description = "This tool is ised when user asks to list SEBI circluars"

#   app: Any = Field(None)
#   graph_db: Any = Field(None)
#   tsession: Any = Field(None)

  
#   def __init__(self, app, graph_db, tsession, **kwargs):
#     super(ListCircularsTool, self).__init__(app=app, graph_db=graph_db, tsession=tsession, **kwargs)

#   def _run(self , run_manager: Optional[CallbackManagerForToolRun] = None):
#     # reference_instance = references.References()
#     reference_instance = self.app.chat_bot.commands["compliance"]
#     data = reference_instance.run(session=self.tsession)
#     return data