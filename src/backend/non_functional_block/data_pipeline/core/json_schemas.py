from pydantic import BaseModel
from typing import List


class ChecklistActionItem(BaseModel):
    short_title: str
    action_item: str

class ActionChecklist(BaseModel):
    checklist: List[ChecklistActionItem]
    
class ChecklistAuditStepItem(BaseModel):
    short_title: str
    steps_required: List[str]

class StepChecklist(BaseModel):
    checklist: List[ChecklistAuditStepItem]
    
class HeaderTextPair(BaseModel):
    header: str
    text: str
    
class HeaderSection(BaseModel):
    headers: List[HeaderTextPair]
      
class RelevanceResponse(BaseModel):
    relevant: str
    
class SummaryResponse(BaseModel):
    summary: str
    
class KnowledgeGraph(BaseModel):
    document_type: str
    document_identifier: str
    date: str
    explanation: str

class DocumentKnowledgeGraphSchema(BaseModel):
    referredDocuments: List[KnowledgeGraph]
    changedDocuments: List[KnowledgeGraph]
    
class RephrasedChecklistPoint(BaseModel):
    action_item: str
    
class RephrasedActionSteps(BaseModel):
    action_steps: List[str]
    
class ChecklistActionTextSpanItem(BaseModel):
    short_title: str
    text_span: str

class ActionChecklistTextSpan(BaseModel):
    checklist: List[ChecklistActionTextSpanItem]