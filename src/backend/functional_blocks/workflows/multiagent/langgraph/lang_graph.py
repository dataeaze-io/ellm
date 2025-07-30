from datetime import date

from src.backend.functional_blocks.workflows.multiagent.langgraph.helper import (
    circular_number_extractor,
    explicit_date_extractor,
    implicit_date_extractor,
    user_date_router,
    user_query_router,
)
from langgraph.graph import END, Graph


def get_chain_out(chain, inps):
    not_valid_json = True
    retries = 0
    max_retries = 4
    while not_valid_json:
        try:
            out = chain.invoke(inps)
            return out
        except Exception:
            retries += 1
            print(retries)
            if retries >= max_retries:
                raise Exception


def route_user_query(state):
    """Take user query and route it to the appropritate tool"""
    user_query = state["user_query"]
    out = get_chain_out(chain=user_query_router, inps={"user_query": user_query})
    tool_selected = out.tool_selected
    state["tool_selected"] = tool_selected
    print(f"Tool selected: {tool_selected}, flush = True")
    return tool_selected


def entry_point(state):
    return state


def route_date(state):
    return state


def extract_circular_number(state):
    """Take the user query and extract circular number"""
    user_query = state["user_query"]
    out = get_chain_out(
        chain=circular_number_extractor, inps={"user_query": user_query},
    )
    circular_number = out.circular_number
    print(f"Circular number extracted {circular_number}", flush=True)
    state["circular_number"] = circular_number
    return state


def extract_answer(state):
    """Take the circular number and extract actions"""
    user_query = state["user_query"]
    out = f"get_answer({user_query})"
    state["answer"] = out
    return state


def extract_changes(state):
    """Take the circular number and extract actions"""
    circular_number = state["circular_number"]
    out = f"get_changes({circular_number})"
    state["changes"] = out
    return state


def extract_references(state):
    """Take the circular number and extract actions"""
    circular_number = state["circular_number"]
    out = f"get_references({circular_number})"
    state["references"] = out
    return state


def extract_actions(state):
    """Take the circular number and extract actions"""
    circular_number = state["circular_number"]
    out = f"get_actions({circular_number})"
    state["actions"] = out
    return state


def date_router(state):
    user_query = state["user_query"]
    out = get_chain_out(chain=user_date_router, inps={"user_query": user_query})
    date_range_category = out.date_range_category
    print(f"Date range category selected: {date_range_category}", flush=True)
    state["date_range_category"] = date_range_category
    return date_range_category


def extract_implicit_date(state):
    user_query = state["user_query"]
    current_date = date.today().strftime("%d-%m-%Y")
    out = get_chain_out(
        chain=implicit_date_extractor,
        inps={"user_query": user_query, "current_date": current_date},
    )
    date_range = out.date_range
    print(f"Date range: {date_range}", flush=True)
    state["date_range"] = date_range
    return state


def extract_explicit_date(state):
    user_query = state["user_query"]
    out = get_chain_out(chain=explicit_date_extractor, inps={"user_query": user_query})
    date_range = out.date_range
    print(f"Date range: {date_range}", flush=True)
    state["date_range"] = date_range
    return state


def extract_circulars(state):
    """Take the circular number and extract actions"""
    date_range = state["date_range"]
    out = f"extract_circulars({date_range})"
    state["circulars_list"] = out
    return state


workflow = Graph()
workflow.add_node("route_query", entry_point)
workflow.add_node("extract_circular_number", extract_circular_number)
workflow.add_node("extract_answer", extract_answer)
workflow.add_node("extract_actions", extract_actions)
workflow.add_node("extract_references", extract_references)
workflow.add_node("extract_changes", extract_changes)
workflow.add_node("extract_circulars", extract_circulars)
workflow.add_node("date_router", route_date)
workflow.add_node("extract_explicit_date", extract_explicit_date)
workflow.add_node("extract_implicit_date", extract_implicit_date)
# workflow.set_entry_point("extract_circular_number")
# workflow.add_edge("extract_circular_number", "extract_actions")
workflow.set_entry_point("route_query")
# workflow.add_edge("entry_point", "route_query")

workflow.add_conditional_edges(
    "route_query",
    route_user_query,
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
    route_user_query,
    {
        "get_actions": "extract_actions",
        "get_changes": "extract_changes",
        "get_references": "extract_references",
    },
)

workflow.add_conditional_edges(
    "date_router",
    date_router,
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
