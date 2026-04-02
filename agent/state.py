from typing import TypedDict, Optional, Annotated
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    current_query: str
    generated_sql: Optional[str]
    query_results: Optional[str]
    chart_json: Optional[str]   # JSON-serialized Plotly figure
    suggestions: list[str]
    error_count: int
    intent: Optional[str]
