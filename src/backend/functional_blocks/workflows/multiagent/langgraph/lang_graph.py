from datetime import date
from typing import TypedDict, Optional

from src.backend.core.generator import Generator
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
from langchain_core.prompts import PromptTemplate
from langgraph.graph import END, StateGraph


# Define the state schema for the graph
class GraphState(TypedDict):
    user_query: str
    tool_selected: Optional[str]
    circular_number: Optional[str]
    answer: Optional[str]
    actions: Optional[str]
    references: Optional[str]
    changes: Optional[str]
    circulars_list: Optional[str]
    date_range_category: Optional[str]
    date_range: Optional[str]


class DzGraph:

    def __init__(self, generator):

        self.generator = generator
        circular_number_extractor_prompt = PromptTemplate(template=llama3_circular_extractor_template, input_variables=["user_query"],)
        user_query_router_prompt = PromptTemplate(template=llama3_query_router_prompt, input_variables=["user_query"],)
        user_date_router_prompt = PromptTemplate(template=llama3_date_router_prompt, input_variables=["user_query"],)
        explicit_date_extractor_prompt = PromptTemplate(template=llama3_explicit_date_extraction_prompt, input_variables=["user_query"],)
        implicit_date_extractor_prompt = PromptTemplate(template=llama3_implicit_date_extraction_prompt, input_variables=["user_query", "current_date"],)
        question_type_prompt = PromptTemplate(template=llama3_question_type_prompt, input_variables=["user_query"],)
        self.user_query_router = self.get_router(prompt=user_query_router_prompt, generator=generator, parser = query_router_parser)
        self.circular_number_extractor = self.get_router(prompt=circular_number_extractor_prompt, generator=generator, parser = circular_number_parser)
        self.user_date_router = self.get_router(prompt=user_date_router_prompt, generator=generator, parser = date_router_parser)
        self.explicit_date_extractor = self.get_router(prompt=explicit_date_extractor_prompt, generator=generator, parser = date_range_parser)
        self.implicit_date_extractor = self.get_router(prompt=implicit_date_extractor_prompt, generator=generator, parser = date_range_parser)
        self.question_type = self.get_router(prompt=question_type_prompt, generator=generator, parser = question_type_parser)
    

    def get_router(self, prompt:PromptTemplate, generator:Generator, parser = None):
        if parser is not None:
            router = prompt | generator | parser
        else:
            router = prompt | generator
        return router

    def get_chain_out(self, chain, inps):
        not_valid_json = True
        retries = 0
        max_retries = 4
        while not_valid_json:
            try:
                out = chain.invoke(inps)
                return out
            except Exception as _:
                retries += 1
                print(retries)
                if retries >= max_retries:
                    raise Exception("one of the langgraph nodes failed")


    def route_user_query(self, state: GraphState) -> str:
        """Take user query and route it to the appropriate tool"""
        user_query = state["user_query"]
        out = self.get_chain_out(chain=self.user_query_router, inps={"user_query": user_query})
        tool_selected = out.tool_selected
        state["tool_selected"] = tool_selected
        print(f"Tool selected: {tool_selected}", flush=True)
        return tool_selected


    def entry_point(self, state: GraphState) -> GraphState:
        return state


    def route_date(self, state: GraphState) -> GraphState:
        return state


    def extract_circular_number(self, state: GraphState) -> GraphState:
        """Take the user query and extract circular number"""
        user_query = state["user_query"]
        out = self.get_chain_out(
            chain=self.circular_number_extractor, inps={"user_query": user_query},
        )
        circular_number = out.circular_number
        print(f"Circular number extracted {circular_number}", flush=True)
        state["circular_number"] = circular_number
        return state


    def extract_answer(self, state: GraphState) -> GraphState:
        """Take the circular number and extract actions"""
        user_query = state["user_query"]
        out = f"get_answer({user_query})"
        state["answer"] = out
        return state


    def extract_changes(self, state: GraphState) -> GraphState:
        """Take the circular number and extract actions"""
        circular_number = state["circular_number"]
        out = f"get_changes({circular_number})"
        state["changes"] = out
        return state


    def extract_references(self, state: GraphState) -> GraphState:
        """Take the circular number and extract actions"""
        circular_number = state["circular_number"]
        out = f"get_references({circular_number})"
        state["references"] = out
        return state


    def extract_actions(self, state: GraphState) -> GraphState:
        """Take the circular number and extract actions"""
        circular_number = state["circular_number"]
        out = f"get_actions({circular_number})"
        state["actions"] = out
        return state


    def date_router(self, state: GraphState) -> str:
        user_query = state["user_query"]
        out = self.get_chain_out(chain=self.user_date_router, inps={"user_query": user_query})
        date_range_category = out.date_range_category
        print(f"Date range category selected: {date_range_category}", flush=True)
        state["date_range_category"] = date_range_category
        return date_range_category


    def extract_implicit_date(self, state: GraphState) -> GraphState:
        user_query = state["user_query"]
        current_date = date.today().strftime("%d-%m-%Y")
        out = self.get_chain_out(
            chain=self.implicit_date_extractor,
            inps={"user_query": user_query, "current_date": current_date},
        )
        date_range = out.date_range
        print(f"Date range: {date_range}", flush=True)
        state["date_range"] = date_range
        return state


    def extract_explicit_date(self, state: GraphState) -> GraphState:
        user_query = state["user_query"]
        out = self.get_chain_out(chain=self.explicit_date_extractor, inps={"user_query": user_query})
        date_range = out.date_range
        print(f"Date range: {date_range}", flush=True)
        state["date_range"] = date_range
        return state


    def extract_circulars(self, state: GraphState) -> GraphState:
        """Take the circular number and extract actions"""
        date_range = state["date_range"]
        out = f"extract_circulars({date_range})"
        state["circulars_list"] = out
        return state

    def get_graph(self):
        # Pass the GraphState schema to StateGraph
        workflow = StateGraph(GraphState)
        
        workflow.add_node("route_query", self.entry_point)
        workflow.add_node("extract_circular_number", self.extract_circular_number)
        workflow.add_node("extract_answer", self.extract_answer)
        workflow.add_node("extract_actions", self.extract_actions)
        workflow.add_node("extract_references", self.extract_references)
        workflow.add_node("extract_changes", self.extract_changes)
        workflow.add_node("extract_circulars", self.extract_circulars)
        workflow.add_node("date_router", self.route_date)
        workflow.add_node("extract_explicit_date", self.extract_explicit_date)
        workflow.add_node("extract_implicit_date", self.extract_implicit_date)
        # workflow.set_entry_point("extract_circular_number")
        # workflow.add_edge("extract_circular_number", "extract_actions")
        workflow.set_entry_point("route_query")
        # workflow.add_edge("entry_point", "route_query")

        workflow.add_conditional_edges(
            "route_query",
            self.route_user_query,
            {
                "get_actions": "extract_circular_number",
                "get_changes": "extract_circular_number",
                "get_references": "extract_circular_number",
                "get_answer": "extract_answer",
                "get_list": "date_router",
            },
        )
        workflow.add_conditional_edges(
            "extract_circular_number",
            self.route_user_query,
            {
                "get_actions": "extract_actions",
                "get_changes": "extract_changes",
                "get_references": "extract_references",
            },
        )

        workflow.add_conditional_edges(
            "date_router",
            self.date_router,
            {"implicit": "extract_implicit_date", "explicit": "extract_explicit_date"},
        )

        workflow.add_edge("extract_implicit_date", "extract_circulars")
        workflow.add_edge("extract_explicit_date", "extract_circulars")
        workflow.add_edge("extract_circular_number", END)
        workflow.add_edge("extract_answer", END)
        workflow.add_edge("extract_circulars", END)
        workflow.add_edge("extract_changes", END)
        workflow.add_edge("extract_actions", END)
        workflow.add_edge("extract_references", END)
        app = workflow.compile()
        return app
