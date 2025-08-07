from pydantic import BaseModel, Field, validator, ValidationError
from typing import Any, Dict, Union, Optional, List, Literal


# Pydantic Schemas
class DzTextUiContent(BaseModel):
    """Content schema for DzTextUiComponent."""
    asstresponse: str = Field(..., description="Assistant response text")

class DzChangesUiContent(BaseModel):
    """Content schema for DzChangesUiComponent."""
    asstresponse: Union[str, Dict[str, Any]] = Field(..., description="Changes response data")

class DzReferencesUiContent(BaseModel):
    """Content schema for DzReferencesUiComponent."""
    asstresponse: Union[str, Dict[str, Any]] = Field(..., description="References response data")

class DzSearchUiContent(BaseModel):
    """Content schema for DzSearchUiComponent."""
    asstresponse: str = Field(..., description="Search response text")
    distance: Optional[List[str]] = Field(None, description="Distance information")
    doc_id: Optional[List[str]] = Field(None, description="Document IDs")
    page_num: Optional[List[str]] = Field(None, description="Page numbers")
    pdf_link: Optional[List[str]] = Field(None, description="PDF links")
    pdf_name: Optional[List[str]] = Field(None, description="PDF names")
    qa_context: Optional[str] = Field(None, description="QA context")

class CircularMetadata(BaseModel):
    """Schema for circular metadata."""
    name: str = Field(..., description="Circular name/number")
    date: str = Field(..., description="Circular date")
    subject: str = Field(..., description="Circular subject")
    summary: Optional[str] = Field(None, description="Circular summary")
    path: str = Field(..., description="PDF path")
    regulator: str = Field(..., description="Regulator name")

class DzCircularUiContent(BaseModel):
    """Content schema for DzCircularUiComponent."""
    circular_metadata: CircularMetadata
    action: Dict[str, Any] = Field(..., description="Action response")
    changes: Dict[str, Any] = Field(..., description="Changes response")
    references: Dict[str, Any] = Field(..., description="References response")

class DzCompareUiContent(BaseModel):
    """Content schema for DzCompareUiComponent."""
    doc_1_id: str = Field(..., description="First document ID")
    doc_2_id: str = Field(..., description="Second document ID")
    doc_1_name: str = Field(..., description="First document name")
    doc_2_name: str = Field(..., description="Second document name")
    total_status_counts: Dict[str, int] = Field(..., description="Status count summary")
    comparison_result_sections: List[Dict[str, Any]] = Field(..., description="Comparison sections")
    pages_base64: List[str] = Field(..., description="Base64 encoded pages")
    excel_file: str = Field(..., description="Base64 encoded Excel file")

class DzTableUiContent(BaseModel):
    """Content schema for DzTableUiComponent."""
    circular_list: List[str] = Field(..., description="List of circulars")
    date_list: List[str] = Field(..., description="List of dates")
    title_list: List[str] = Field(..., description="List of titles")
    deadline_list: List[str] = Field(..., description="List of deadlines")
    status_list: List[str] = Field(..., description="List of statuses")
    recipient_list: List[str] = Field(..., description="List of recipients")
    sender_list: List[str] = Field(..., description="List of senders")
    pdf_url: List[str] = Field(..., description="List of PDF URLs")

class DzAuditorUiContent(BaseModel):
    """Content schema for DzAuditorUiComponent."""
    asstresponse: str = Field(..., description="Assistant response")
    title: str = Field(..., description="Document title")
    pdf_path: str = Field(..., description="PDF path")
    json_output: Optional[Dict[str, Any]] = Field(None, description="JSON output data")
    document_id: str = Field(..., description="Document ID")
    upload_type: Optional[str] = Field(None, description="Upload type (excel, etc.)")

# Main UI Component Schemas
class DzTextUiComponent(BaseModel):
    """Schema for DzTextUiComponent."""
    content_type: Literal["DzTextUiComponent"] = Field(..., description="UI component type")
    content: DzTextUiContent
    Regulator: Optional[str] = Field("", description="Regulator name")
    user_question: Optional[str] = Field(None, description="User question")

class DzChangesUiComponent(BaseModel):
    """Schema for DzChangesUiComponent."""
    content_type: Literal["DzChangesUiComponent"] = Field(..., description="UI component type")
    content: DzChangesUiContent
    Regulator: Optional[str] = Field("", description="Regulator name")
    user_question: Optional[str] = Field(None, description="User question")

class DzReferencesUiComponent(BaseModel):
    """Schema for DzReferencesUiComponent."""
    content_type: Literal["DzReferencesUiComponent"] = Field(..., description="UI component type")
    content: DzReferencesUiContent
    Regulator: Optional[str] = Field("", description="Regulator name")
    user_question: Optional[str] = Field(None, description="User question")

class DzSearchUiComponent(BaseModel):
    """Schema for DzSearchUiComponent."""
    content_type: Literal["DzSearchUiComponent"] = Field(..., description="UI component type")
    content: DzSearchUiContent
    Regulator: Optional[str] = Field("", description="Regulator name")
    user_question: Optional[str] = Field(None, description="User question")

class DzCircularUiComponent(BaseModel):
    """Schema for DzCircularUiComponent."""
    content_type: Literal["DzCircularUiComponent"] = Field(..., description="UI component type")
    content: DzCircularUiContent
    Regulator: Optional[str] = Field("", description="Regulator name")
    user_question: Optional[str] = Field(None, description="User question")

class DzCompareUiComponent(BaseModel):
    """Schema for DzCompareUiComponent."""
    content_type: Literal["DzCompareUiComponent"] = Field(..., description="UI component type")
    content: DzCompareUiContent
    status: Optional[Literal["SUCCESS", "ERROR"]] = Field("SUCCESS", description="Response status")
    message: Optional[str] = Field(None, description="Status message")
    Regulator: Optional[str] = Field("", description="Regulator name")
    user_question: Optional[str] = Field(None, description="User question")

class DzTableUiComponent(BaseModel):
    """Schema for DzTableUiComponent."""
    content_type: Literal["DzTableUiComponent"] = Field(..., description="UI component type")
    content: DzTableUiContent
    Regulator: Optional[str] = Field("", description="Regulator name")
    user_question: Optional[str] = Field(None, description="User question")

class DzAuditorUiComponent(BaseModel):
    """Schema for DzAuditorUiComponent."""
    content_type: Literal["DzAuditorUiComponent"] = Field(..., description="UI component type")
    content: DzAuditorUiContent
    Regulator: Optional[str] = Field("", description="Regulator name")
    user_question: Optional[str] = Field(None, description="User question")

# Combined UI Component Union
ChatAPIResponse = Union[
    DzTextUiComponent,
    DzChangesUiComponent,
    DzReferencesUiComponent,
    DzSearchUiComponent,
    DzCircularUiComponent,
    DzCompareUiComponent,
    DzTableUiComponent,
    DzAuditorUiComponent,
    str,
    Dict[str, Any]
]

class MultipleUIComponentResponse(BaseModel):
    """Schema for responses with multiple UI components."""
    components: List[ChatAPIResponse] = Field(..., description="List of UI components")
    primary_component: Optional[str] = Field(None, description="Primary component type")

# Request Schemas
class SaveChatRequest(BaseModel):
    """Schema for save chat request."""
    chatId: Optional[Union[str, int]] = Field(None, description="Chat ID for updating existing chat")
    chatApiResponse: Union[ChatAPIResponse, MultipleUIComponentResponse, List[Dict[str, Any]]] = Field(..., description="Chat API response")
    chatName: str = Field(..., min_length=1, max_length=255, description="Chat name")

    @validator('chatName')
    def validate_chat_name(cls, v):
        if not v or v.strip() == "":
            raise ValueError("Chat name cannot be empty")
        return v.strip()
    
    @validator('chatId')
    def convert_chat_id_to_string(cls, v):
        """Convert chatId to string if it's an integer."""
        if v is not None:
            return str(v)
        return v

class DeleteChatRequest(BaseModel):
    """Schema for delete chat request."""
    chatname: str = Field(..., min_length=1, description="Chat name to delete")
    chatid: str = Field(..., description="Chat ID to delete")

class SetChatNamesRequest(BaseModel):
    """Schema for set chat names request."""
    chatName: str = Field(..., min_length=1, max_length=255, description="Chat name")
    chatId: str = Field(..., description="Chat ID")

class LikeFeedbackRequest(BaseModel):
    """Schema for like feedback request."""
    question: str = Field(..., min_length=1, description="Question text")
    answer: Optional[str] = Field(None, description="Answer text (required for non-checklist)")
    feedback: str = Field(..., min_length=1, description="Feedback text")
    feedback_details: str = Field(..., min_length=1, description="Feedback details")
    
    # Checklist-specific fields
    section: Optional[str] = Field(None, description="Section for checklist feedback")
    doc_id: Optional[str] = Field(None, description="Document ID for checklist")
    recommended_checklist_point: Optional[str] = Field(None, description="Recommended checklist point")
    recommended_audit_steps: Optional[str] = Field(None, description="Recommended audit steps")
    checklist_id: Optional[str] = Field(None, description="Checklist ID")
    audit_steps_id: Optional[str] = Field(None, description="Audit steps ID")

    @validator('checklist_id')
    def validate_checklist_id(cls, v, values):
        if values.get('recommended_checklist_point') and not v:
            raise ValueError("Checklist ID is required when recommended checklist point is provided")
        return v

    @validator('audit_steps_id')
    def validate_audit_steps_id(cls, v, values):
        if values.get('recommended_audit_steps') and not v:
            raise ValueError("Audit Steps ID is required when recommended audit steps are provided")
        return v

class DislikeFeedbackRequest(BaseModel):
    """Schema for dislike feedback request."""
    question: str = Field(..., min_length=1, description="Question text")
    answer: Optional[str] = Field(None, description="Answer text (required for non-checklist)")
    feedback: str = Field(..., min_length=1, description="Feedback text")
    feedback_category: str = Field(..., min_length=1, description="Feedback category")
    feedback_details: str = Field(..., min_length=1, description="Feedback details")
    rating: int = Field(..., ge=1, le=5, description="Rating between 1-5")
    correct_response: Optional[str] = Field(None, description="Correct response")
    
    # Checklist-specific fields
    section: Optional[str] = Field(None, description="Section for checklist feedback")
    doc_id: Optional[str] = Field(None, description="Document ID for checklist")
    recommended_checklist_point: Optional[str] = Field(None, description="Recommended checklist point")
    recommended_audit_steps: Optional[str] = Field(None, description="Recommended audit steps")
    checklist_id: Optional[str] = Field(None, description="Checklist ID")
    audit_steps_id: Optional[str] = Field(None, description="Audit steps ID")

    @validator('checklist_id')
    def validate_checklist_id(cls, v, values):
        if values.get('recommended_checklist_point') and not v:
            raise ValueError("Checklist ID is required when recommended checklist point is provided")
        return v

    @validator('audit_steps_id')
    def validate_audit_steps_id(cls, v, values):
        if values.get('recommended_audit_steps') and not v:
            raise ValueError("Audit Steps ID is required when recommended audit steps are provided")
        return v

class ShowChecklistFeedbackRequest(BaseModel):
    """Schema for show checklist feedback request."""
    doc_id: str = Field(..., min_length=1, description="Document ID")

class ShowInstantChecklistFeedbackRequest(BaseModel):
    """Schema for show instant checklist feedback request."""
    doc_id: str = Field(..., min_length=1, description="Document ID")
    checklist_id: Optional[str] = Field(None, description="Checklist ID")
    audit_steps_id: Optional[str] = Field(None, description="Audit steps ID")

    @validator('audit_steps_id')
    def validate_at_least_one_id(cls, v, values):
        if not v and not values.get('checklist_id'):
            raise ValueError("Either checklist_id or audit_steps_id must be provided")
        return v


# Pydantic models for data validation
class ChatMessageData(BaseModel):
    """Model for validating chat message data structure."""
    content_type: str = Field(..., description="Type of UI component")
    content: Dict[str, Any] = Field(..., description="Content data")
    
    class Config:
        extra = "allow"  # Allow additional fields

class FeedbackData(BaseModel):
    """Model for validating feedback data."""
    username: str = Field(..., min_length=1, description="Username")
    question: str = Field(..., min_length=1, description="Question text")
    feedback: str = Field(..., min_length=1, description="Feedback text")
    feedback_details: str = Field(..., min_length=1, description="Feedback details")

class ChecklistFeedbackData(FeedbackData):
    """Model for validating checklist feedback data."""
    doc_id: str = Field(..., min_length=1, description="Document ID")
    section: str = Field(..., min_length=1, description="Section")
    recommended_checklist_point: Union[str, None] = Field(None, description="Recommended checklist point")
    recommended_audit_steps: Union[str, None] = Field(None, description="Recommended audit steps")
    checklist_id: Union[str, None] = Field(None, description="Checklist ID")
    audit_steps_id: Union[str, None] = Field(None, description="Audit steps ID")