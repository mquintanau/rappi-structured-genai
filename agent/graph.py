"""LangGraph workflow definition."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from langgraph.graph import StateGraph, END
from agent.state import AgentState
from agent.nodes import (
    router_node,
    sql_generator_node,
    sql_executor_node,
    error_handler_node,
    visualizer_node,
    responder_node,
    suggester_node,
    should_retry,
)


def build_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("router", router_node)
    workflow.add_node("sql_generator", sql_generator_node)
    workflow.add_node("sql_executor", sql_executor_node)
    workflow.add_node("error_handler", error_handler_node)
    workflow.add_node("visualizer", visualizer_node)
    workflow.add_node("responder", responder_node)
    workflow.add_node("suggester", suggester_node)

    workflow.set_entry_point("router")
    workflow.add_edge("router", "sql_generator")
    workflow.add_edge("sql_generator", "sql_executor")
    workflow.add_conditional_edges(
        "sql_executor",
        should_retry,
        {
            "retry": "error_handler",
            "proceed": "visualizer",
        },
    )
    workflow.add_edge("error_handler", "sql_generator")
    workflow.add_edge("visualizer", "responder")
    workflow.add_edge("responder", "suggester")
    workflow.add_edge("suggester", END)

    return workflow.compile()


# Singleton graph
graph = build_graph()
