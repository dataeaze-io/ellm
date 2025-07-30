import json
from datetime import date

from src.backend.functional_blocks.workflows.multiagent.langgraph.model import (
    get_llama3_groq,
)
from src.backend.functional_blocks.workflows.multiagent.langgraph.parsers import (
    circular_number_parser,
    date_range_parser,
    date_router_parser,
    query_router_parser,
    question_type_parser,
)
from src.backend.functional_blocks.workflows.multiagent.langgraph.prompts import (
    llama3_circular_extractor_template,
    llama3_date_router_prompt,
    llama3_explicit_date_extraction_prompt,
    llama3_implicit_date_extraction_prompt,
    llama3_query_router_prompt,
    llama3_question_type_prompt,
)
from langchain.prompts import PromptTemplate

# llm = get_llama3_bedrock()
llm = get_llama3_groq()
# Circular extractor node
circular_number_extractor_prompt = PromptTemplate(
    template=llama3_circular_extractor_template, input_variables=["user_query"],
)

user_query_router_prompt = PromptTemplate(
    template=llama3_query_router_prompt, input_variables=["user_query"],
)

user_date_router_prompt = PromptTemplate(
    template=llama3_date_router_prompt, input_variables=["user_query"],
)
explicit_date_extractor_prompt = PromptTemplate(
    template=llama3_explicit_date_extraction_prompt, input_variables=["user_query"],
)

implicit_date_extractor_prompt = PromptTemplate(
    template=llama3_implicit_date_extraction_prompt,
    input_variables=["user_query", "current_date"],
)

question_type_prompt = PromptTemplate(
    template=llama3_question_type_prompt,
    input_variables=["user_query"],
)

user_query_router = user_query_router_prompt | llm | query_router_parser
circular_number_extractor = (
    circular_number_extractor_prompt | llm | circular_number_parser
)
user_date_router = user_date_router_prompt | llm | date_router_parser
explicit_date_extractor = explicit_date_extractor_prompt | llm | date_range_parser
implicit_date_extractor = implicit_date_extractor_prompt | llm | date_range_parser
question_type = question_type_prompt | llm | question_type_parser
# Action node
# Note: json_data will not be serialized by requests
# exactly as it was in the original request.
# data = '{\n  "context_document": "DoR.RET.REC.59/12.01.001/2023-24"\n}'
# response = requests.post('https://complieaze.ai/action', headers=headers, data=data)
if __name__ == "__main__":
    while True:
        user_input = input("User query: ")
        if user_input.lower() == r"\q":
            break
        else:
            today = date.today()
            current_date = today.strftime("%d-%m-%Y")
            # print(current_date)
            out = implicit_date_extractor.invoke(
                {"user_query": user_input, "current_date": current_date},
            ).content
            out = out.replace("\n", "").lstrip().rstrip()
            out = json.loads(out)
            print(out)
