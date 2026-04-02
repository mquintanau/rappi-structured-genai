"""LangGraph nodes for the Rappi ops agent."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from config import GEMINI_API_KEY, GEMINI_MODEL, MAX_SQL_RETRIES
from agent.state import AgentState
from agent.tools import execute_sql, execute_sql_raw
from agent.prompts import SYSTEM_PROMPT, ROUTER_PROMPT, SUGGESTIONS_PROMPT
from agent.cost_tracker import record_call


def get_llm(tools=None):
    llm = ChatGoogleGenerativeAI(model=GEMINI_MODEL, google_api_key=GEMINI_API_KEY, temperature=0)
    if tools:
        return llm.bind_tools(tools)
    return llm


def _invoke_tracked(llm, messages: list, node: str):
    """Invoke LLM and record cost/latency metadata."""
    t0 = time.monotonic()
    response = llm.invoke(messages)
    latency_ms = (time.monotonic() - t0) * 1000
    record_call(node=node, model=GEMINI_MODEL, response=response, latency_ms=latency_ms)
    return response


def _extract_text(content) -> str:
    """Safely extract plain text from Gemini response content (str, list, or list of dicts)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list) and content:
        first = content[0]
        if isinstance(first, str):
            return first
        if isinstance(first, dict):
            return first.get("text", "")
    return ""


def router_node(state: AgentState) -> AgentState:
    """Classify user intent."""
    llm = get_llm()
    last_human = next(
        (m.content for m in reversed(state["messages"]) if isinstance(m, HumanMessage)),
        state.get("current_query", "")
    )
    response = _invoke_tracked(llm, [
        SystemMessage(content=ROUTER_PROMPT),
        HumanMessage(content=last_human),
    ], node="router")
    content = _extract_text(response.content)
    intent = content.strip().lower().split()[0] if content.strip() else "filter"
    return {**state, "intent": intent, "error_count": 0}


def sql_generator_node(state: AgentState) -> AgentState:
    """Generate SQL query using the LLM with tool binding."""
    llm = get_llm(tools=[execute_sql])

    messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]

    # If retrying, add error context
    if state.get("error_count", 0) > 0 and state.get("query_results", "").startswith("ERROR"):
        messages.append(HumanMessage(
            content=f"El SQL anterior falló con: {state['query_results']}\nPor favor corrige el SQL e inténtalo de nuevo."
        ))

    response = _invoke_tracked(llm, messages, node="sql_generator")
    return {**state, "messages": [response]}


def sql_executor_node(state: AgentState) -> AgentState:
    """Execute SQL from LLM tool call."""
    last_ai = next(
        (m for m in reversed(state["messages"]) if isinstance(m, AIMessage)),
        None
    )

    if last_ai is None or not getattr(last_ai, "tool_calls", None):
        # LLM answered directly without SQL
        return {**state, "generated_sql": None, "query_results": None}

    tool_call = last_ai.tool_calls[0]
    sql_query = tool_call["args"].get("query", "")
    result = execute_sql_raw(sql_query)

    tool_msg = ToolMessage(
        content=result,
        tool_call_id=tool_call["id"],
    )

    return {
        **state,
        "messages": [tool_msg],
        "generated_sql": sql_query,
        "query_results": result,
    }


def should_retry(state: AgentState) -> str:
    """Routing: retry on SQL error, else proceed to visualizer."""
    results = state.get("query_results", "")
    error_count = state.get("error_count", 0)

    if results and results.startswith("ERROR") and error_count < MAX_SQL_RETRIES:
        return "retry"
    return "proceed"


def error_handler_node(state: AgentState) -> AgentState:
    """Increment retry counter."""
    return {**state, "error_count": state.get("error_count", 0) + 1}


def visualizer_node(state: AgentState) -> AgentState:
    """Decide if a chart is needed and generate it."""
    import plotly.express as px
    import pandas as pd
    import sqlite3
    from config import DB_PATH

    intent = state.get("intent", "filter")
    sql = state.get("generated_sql", "")
    results = state.get("query_results", "")
    chart_json = None

    if intent in ("trend", "compare") and sql and not results.startswith("ERROR"):
        try:
            conn = sqlite3.connect(str(DB_PATH))
            df = pd.read_sql_query(sql, conn)
            conn.close()

            if intent == "trend" and len(df) > 0:
                # Try to plot week columns as a line chart
                week_cols = [c for c in df.columns if c.startswith("l") and c.endswith("w")]
                if week_cols and "zone" in df.columns:
                    week_labels = [f"L{c[1:-1]}W" for c in week_cols]
                    melted = df.melt(
                        id_vars=["zone"], value_vars=week_cols,
                        var_name="week", value_name="value"
                    )
                    melted["week"] = melted["week"].map(dict(zip(week_cols, week_labels)))
                    fig = px.line(melted, x="week", y="value", color="zone",
                                  title="Evolución semanal", markers=True)
                    chart_json = fig.to_json()

            elif intent == "compare" and len(df) > 0:
                # Bar chart for comparisons
                numeric_cols = df.select_dtypes(include="number").columns.tolist()
                cat_cols = df.select_dtypes(include="object").columns.tolist()
                if numeric_cols and cat_cols:
                    fig = px.bar(df, x=cat_cols[0], y=numeric_cols[0],
                                 title="Comparación", text_auto=True)
                    chart_json = fig.to_json()
        except Exception:
            pass  # Chart is optional; don't fail the agent

    return {**state, "chart_json": chart_json}


def responder_node(state: AgentState) -> AgentState:
    """Synthesize results into a natural language response."""
    llm = get_llm()

    results = state.get("query_results", "")
    has_no_sql = state.get("generated_sql") is None

    if has_no_sql:
        # LLM already answered directly
        return state

    synthesis_prompt = f"""Los resultados de la consulta SQL son:

{results}

Por favor proporciona una respuesta clara y concisa en español que:
1. Responda directamente la pregunta del usuario
2. Cite los números más relevantes encontrados
3. Añada contexto de negocio si es útil
4. Si los resultados están vacíos, explica qué significa y sugiere alternativas
"""

    messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"] + [
        HumanMessage(content=synthesis_prompt)
    ]
    response = _invoke_tracked(llm, messages, node="responder")
    return {**state, "messages": [response]}


def suggester_node(state: AgentState) -> AgentState:
    """Generate proactive follow-up suggestions."""
    llm = get_llm()

    last_ai_msg = next(
        (m for m in reversed(state["messages"]) if isinstance(m, AIMessage)),
        None
    )
    last_ai = ""
    if last_ai_msg:
        last_ai = _extract_text(last_ai_msg.content)

    if not last_ai:
        return {**state, "suggestions": []}

    response = _invoke_tracked(llm, [
        SystemMessage(content=SUGGESTIONS_PROMPT),
        HumanMessage(content=f"La respuesta anterior fue:\n{last_ai}"),
    ], node="suggester")

    resp_content = _extract_text(response.content)
    lines = [
        line.strip().lstrip("123456789. )")
        for line in resp_content.strip().split("\n")
        if line.strip() and not line.strip().startswith("#")
    ]
    suggestions = [l for l in lines if len(l) > 10][:3]
    return {**state, "suggestions": suggestions}
