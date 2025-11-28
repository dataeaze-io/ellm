from typing import List

from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field


class QueryRoute(BaseModel):
    tool_selected: str = Field(
        description="This is the tool to be selected for query execution",
    )


class DateRangeCategory(BaseModel):
    date_range_category: str = Field(
        description="This is the category of the date range",
    )


class CircularNumber(BaseModel):
    circular_number: str = Field(description="The circular number")


class DateRange(BaseModel):
    date_range: List[str] = Field(
        description="The start and end date of the date range",
    )

class QuestionType(BaseModel):
    question_type: str = Field(description="The type of the question")


query_router_parser = PydanticOutputParser(pydantic_object=QueryRoute)
date_router_parser = PydanticOutputParser(pydantic_object=DateRangeCategory)
circular_number_parser = PydanticOutputParser(pydantic_object=CircularNumber)
date_range_parser = PydanticOutputParser(pydantic_object=DateRange)
question_type_parser = PydanticOutputParser(pydantic_object=QuestionType)
