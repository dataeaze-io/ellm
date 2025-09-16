from pydantic import BaseModel, Field, validator
from typing import List
import json

class HighlightedContent(BaseModel):
    """Schema for highlighted content showing differences."""
    content: str = Field(
        default="",
        description="Content with differences highlighted using **text** format"
    )

class TableComparisonResponse(BaseModel):
    """Schema for table comparison response."""
    status: str = Field(
        ...,
        description="Comparison status: SAME, DIFFERENT, or MISSING"
    )
    summary: List[str] = Field(
        default_factory=list,
        description="Concise bullet points of key differences (1-3 bullets max)",
        max_items=3
    )
    details: str = Field(
        default="",
        description="2-3 sentences explaining why differences matter and their impact"
    )
    highlighted: HighlightedContent = Field(
        default_factory=HighlightedContent,
        description="Highlighted content showing specific differences"
    )

    @validator('status')
    def validate_status(cls, v):
        allowed = {"SAME", "DIFFERENT", "MISSING"}
        if v not in allowed:
            raise ValueError(f"status must be one of {allowed}")
        return v
