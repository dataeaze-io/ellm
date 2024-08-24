import re
import asyncio
from pprint import pprint
import sqlparse
from typing import List, Sequence
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langgraph.graph import MessageGraph, END
# Add the project root directory to sys.path

from .llm_config import create_llm

class SQLQueryGenerator_langgraph:
    def __init__(self, schema, description):
        self.schema = schema
        self.description = description
        self.llm = create_llm()  # Use the create_llm function to initialize
        self.graph = self._create_graph()

    def _create_graph(self):
        # Define the prompt templates as before
        writing_assistant_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a pgsql SQL query writer.
            Generate the best pgsql SQL query possible for the user's request.
            If the user provides critique, respond with a revised version of your previous attempts.
            If critique has no suggestions or has "good bye" in message then stop conversation and give final SQL query.
            Always use ```sql delimiter to start sql query
            """),
            MessagesPlaceholder(variable_name="messages"),
        ])

        reflection_prompt = ChatPromptTemplate.from_messages([
            ("system", f"""Check if the SQL query has valid pgsql syntax using the provided schema: {self.schema}.
            Validate: 
            1. Check if a single query is generated without comments.
            2. Check if column names and table names are from the given schema only. 
            3. Check if column names and table names are relevant to the question. 
            4. Accuracy of joins. 
            5. Use to_char():: YYYY-MM-DD to convert date.
            6. Ensure all used functions are available in PGSQL. 
            7. Fulfillment of preconditions.
            8. Ensure the query is without comments. Remove comments if any.
            Please keep the reflector message short and concise. 
            Provide feedback listing any errors or approve the query. If no errors are detected, end the conversation with the words GOOD BYE."""),
            MessagesPlaceholder(variable_name="messages"),
        ])

        generate = writing_assistant_prompt | self.llm
        reflect = reflection_prompt | self.llm

        async def generation_node(state: Sequence[BaseMessage]):
            response = await generate.ainvoke({"messages": state})
            return state + [AIMessage(content=response.content), HumanMessage(content="Please provide detailed recommendations for improvement.")]

        async def reflection_node(messages: Sequence[BaseMessage]) -> List[BaseMessage]:
            response = await reflect.ainvoke({"messages": messages})
            return messages + [AIMessage(content=response.content), HumanMessage(content="I've received your recommendations. Please proceed with the next step.")]

        graph = MessageGraph()
        graph.add_node("generate", generation_node)
        graph.add_node("reflect", reflection_node)
        graph.set_entry_point("generate")

        def should_continue(state: List[BaseMessage]):
            if len(state) > 6:
                return END
            return "reflect"

        graph.add_conditional_edges("generate", should_continue)
        graph.add_edge("reflect", "generate")

        return graph.compile()

    async def generate_sql_query_langgraph(self, prompt):
        final_sql_query = None
        async for event in self.graph.astream([
            HumanMessage(content=f"Given an input question, first create a syntactically correct SQLite query. "
                                 f"Use only necessary columns and ensure the column names are from schema. "
                                 f"Refer to the description for understanding columns. Remember the query should be executable in sqlite3. "
                                 f"Always keep the SQL query in the format ```sql SQL query ```"
                                 f"QUESTION: {prompt} "
                                 f"Use columns from SCHEMA: {self.schema} "
                                 f"Description: {self.description} "
                                 f"SQL Query: ")
        ]):
            if isinstance(event, AIMessage):
                if "GOOD BYE" in event.content:
                    match = re.search(r"```sql(.*?)```", event.content, re.DOTALL)
                    if match:
                        final_sql_query = match.group(1).strip()
                    break
            elif isinstance(event, dict):
                full_loop = []

                for message_type in ['generate', 'reflect']:
                    if message_type in event:
                        full_loop.extend(event[message_type])

                print("==================================================================================")
                print("Final Complete Loop:")
                for message in full_loop:
                    pprint(message)
                    print("--------------------------------------")
                    match = re.search(r"```sql(.*?)```", str(message), re.DOTALL)
                    if match:
                        final_sql_query = match.group(1).strip()

        if final_sql_query:
            query_with_newlines = final_sql_query.replace('\\n', ' ')
            formatted_query = sqlparse.format(query_with_newlines, reindent=True, keyword_case='upper')
            return formatted_query
        return None
