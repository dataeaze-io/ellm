from pydantic import BaseModel, Field
from typing import List

class CheckListItemMeta(BaseModel):
    regulation_identifier: str = Field(
        ...,
        title="Regulation Identifier",
        description="Corresponding regulation identifier extracted from the document for the regulation from which the checklist item is derived, e.g., 'A', 'B', etc."
    )

    # applicable_to_audit_function: bool = Field(
    #     ...,
    #     title="Applicable to Audit Function",
    #     description="Indicates whether the checklist item is applicable to the audit function - the third line of defense in the 3DoF \"Three Lines of Defense\" model of \"Institute of Internal Auditors\". True if it is applicable, False otherwise."
    # )

    # reasoning_for_applicability_to_audit_function: str = Field(
    #     ...,
    #     title="Reasoning for Applicability to Audit Function",
    #     description="A brief explanation of why the checklist item is applicable or unapplicable to the audit function. This should be a concise statement that justifies the relevance. The audit function is the third line of defense in the 3DoF \"Three Lines of Defense\" model of \"Institute of Internal Auditors\"."
    # )


class ChecklistActionItem(BaseModel):
    short_title: str = Field(
        ...,
        title="Short Title",
        description="This will be a short title for the action item"
    )
    action_item: str = Field(
        ...,
        title="Action Item",
        description=(
            "A detailed description of the action item, what the auditor is supposed to do. "
            "Include all the relevant information."
        )
    )
    meta: CheckListItemMeta = Field(
        ...,
        title="Meta",
        description="Metadata associated with the checklist item, including regulation identifier"
    )

class ActionChecklist(BaseModel):
    checklist: List[ChecklistActionItem] = Field(
        ...,
        title="Checklist",
        description="List of action items that need to be checked during the audit"
    )

class ChecklistActionTextSpanItem(BaseModel):
    short_title: str = Field(
        ...,
        title="Short Title",
        description="Title of the checklist action item"
    )
    text_span: str = Field(
        ...,
        title="Text Span",
        description="The span of text corresponding to the checklist item"
    )

class ActionChecklistTextSpan(BaseModel):
    checklist: List[ChecklistActionTextSpanItem] = Field(
        ...,
        title="Checklist",
        description="List of checklist items with their corresponding text spans"
    )
    
class ChecklistAuditStepItem(BaseModel):
    short_title: str = Field(
        ...,
        title="Short Title",
        description="Title of the action item"
    )
    steps_required: List[str] = Field(
        ...,
        title="Steps Required",
        description="List of individual steps required to complete the action item"
    )

class StepChecklist(BaseModel):
    checklist: List[ChecklistAuditStepItem] = Field(
        ...,
        title="Checklist",
        description="List of action items and their corresponding required steps"
    )
    
class RelevanceResponse(BaseModel):
    relevant: str = Field(
        ...,
        title="Relevance",
        description="Answer should be 'yes' or 'no' depending on your conclusion"
    )
    
class HeaderTextPair(BaseModel):
    header: str = Field(
        ...,
        title="Header",
        description="Actual header of the section (include the complete header)"
    )
    text: str = Field(
        ...,
        title="Text",
        description="Short chunk of text to match the header by"
    )

class HeaderSection(BaseModel):
    headers: List[HeaderTextPair] = Field(
        ...,
        title="Headers",
        description="List of header-text pairs representing sections and their matching content"
    )
    
class SummaryResponse(BaseModel):
    summary: str = Field(
        ...,
        title="Summary",
        description="A concise summary of the text, in one paragraph."
    )
    

class KnowledgeGraph(BaseModel):
    document_type: str = Field(
        ...,
        title="Document Type",
        description="Whether the document is an Act, Regulation, Master_Direction, Circular or Master_Circular"
    )
    document_identifier: str = Field(
        ...,
        title="Document Identifier",
        description="Reference number or the name of the Circular, Act or Regulation being referred"
    )
    date: str = Field(
        ...,
        title="Date",
        description="Date associated with the document: in DD-MM-YYYY format for circulars/directions or year for Acts/Regulations"
    )
    explanation: str = Field(
        ...,
        title="Explanation",
        description="Details the specific section or clause of the referenced document and provides concise context or rationale for its reference. "
                    "If not available, use 'Not available'."
    )

class DocumentKnowledgeGraphSchema(BaseModel):
    referredDocuments: List[KnowledgeGraph] = Field(
        ...,
        title="Referred Documents",
        description="List of documents that are referred to in the current circular, including context and rationale"
    )
    changedDocuments: List[KnowledgeGraph] = Field(
        ...,
        title="Changed Documents",
        description="List of documents that are being changed or modified in the current circular"
    )
    
class RephrasedChecklistPoint(BaseModel):
    action_item: str = Field(
        ...,
        title="Action Item",
        description="Checklist action item phrased from the perspective of an Auditor. "
                    "Avoids terms like 'ensure' and uses 'review', 'verify', or 'check' instead.",
        examples=[
            {
                "action_item": "Review loan records to verify that finance was extended only to borrowers who intended to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation."
            },
            {
                "action_item": "Verify that a copy of the sanctioned plan from a competent authority is on file before the home loan for construction on a plot owned by the applicant is sanctioned."
            }
        ]
    )
    
class RephrasedActionSteps(BaseModel):
    action_steps: List[str] = Field(
        ...,
        title="Action Steps",
        description="List of action steps rephrased from the perspective of an Auditor. "
                    "Avoid using 'ensure' and use terms like 'review', 'verify', or 'check' instead.",
        examples=[
            {
                "action_steps": [
                    "Review loan applications to confirm that the intended use of the property is clearly stated.",
                    "Verify that the stated intended use of the property aligns with residential purposes.",
                    "Confirm that no loans have been approved for applicants intending to use the residential property for commercial purposes."
                ]
            },
            {
                "action_steps": [
                    "Review loan records and verify that finance is only extended to borrowers who propose to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation."
                ]
            }
        ]
    )