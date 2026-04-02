"""Chat interface component."""
import streamlit as st
import json
import plotly.graph_objects as go
from langchain_core.messages import HumanMessage, AIMessage
from agent.graph import graph
from agent.state import AgentState
from agent.nodes import _extract_text


SUGGESTION_CSS = """
<style>
.suggestion-label {
    font-size: 0.8rem;
    font-weight: 600;
    color: var(--rappi-orange, #ff5931);
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 0.4rem;
}
.welcome-box {
    background: var(--bg-user-msg, #f5e5ce);
    border-radius: 14px;
    padding: 1.5rem 2rem;
    border-left: 5px solid var(--rappi-orange, #ff5931);
    margin-bottom: 1.5rem;
}
.welcome-box h3 {
    color: var(--rappi-orange, #ff5931) !important;
    margin-top: 0 !important;
}
.welcome-box p {
    color: var(--text-secondary, #444444);
}
.welcome-box ul {
    color: var(--text-secondary, #444444);
    margin-bottom: 0;
}
.welcome-box li {
    margin-bottom: 0.3rem;
}
</style>
"""


def init_chat_state():
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "suggestions" not in st.session_state:
        st.session_state.suggestions = []
    if "history" not in st.session_state:
        st.session_state.history = []


def render_chat():
    st.markdown(SUGGESTION_CSS, unsafe_allow_html=True)
    init_chat_state()

    st.subheader("Consulta los datos de operaciones")

    # Welcome card shown only when no messages yet
    if not st.session_state.messages:
        st.markdown(
            """
            <div class="welcome-box">
                <h3>¡Hola! Soy tu asistente de operaciones Rappi 🛵</h3>
                <p>Puedo ayudarte a analizar métricas, tendencias y oportunidades en tus zonas. Prueba preguntas como:</p>
                <ul>
                    <li>¿Cuáles son las 5 zonas con mayor Lead Penetration esta semana?</li>
                    <li>Compara Perfect Order entre zonas Wealthy y Non Wealthy en Colombia</li>
                    <li>¿Qué zonas han crecido más en órdenes en las últimas 5 semanas?</li>
                    <li>Muestra la evolución de Gross Profit UE en las últimas 8 semanas para México</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Display conversation history
    for msg in st.session_state.messages:
        role = msg["role"]
        with st.chat_message(role):
            st.markdown(msg["content"])
            if msg.get("sql"):
                with st.expander("🔍 Ver SQL generado", expanded=False):
                    st.code(msg["sql"], language="sql")
            if msg.get("chart"):
                try:
                    fig = go.Figure(json.loads(msg["chart"]))
                    fig.update_layout(
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                    )
                    st.plotly_chart(fig, use_container_width=True)
                except Exception:
                    pass

    # Suggestion chips
    if st.session_state.suggestions:
        st.markdown('<p class="suggestion-label">💡 Sugerencias</p>', unsafe_allow_html=True)
        cols = st.columns(len(st.session_state.suggestions))
        for i, suggestion in enumerate(st.session_state.suggestions):
            if cols[i].button(suggestion, key=f"sug_{i}"):
                _handle_query(suggestion)
                st.rerun()

    # Chat input
    if prompt := st.chat_input("Escribe tu pregunta sobre las operaciones..."):
        _handle_query(prompt)
        st.rerun()


def _handle_query(query: str):
    st.session_state.messages.append({"role": "user", "content": query})
    st.session_state.history.append(HumanMessage(content=query))

    with st.spinner("Analizando datos..."):
        state: AgentState = {
            "messages": st.session_state.history,
            "current_query": query,
            "generated_sql": None,
            "query_results": None,
            "chart_json": None,
            "suggestions": [],
            "error_count": 0,
            "intent": None,
        }
        result = graph.invoke(state)

    ai_messages = [m for m in result["messages"] if isinstance(m, AIMessage)]
    response_text = (
        _extract_text(ai_messages[-1].content)
        if ai_messages
        else "Lo siento, no pude procesar tu consulta."
    )

    st.session_state.history.append(AIMessage(content=response_text))
    st.session_state.messages.append({
        "role": "assistant",
        "content": response_text,
        "sql": result.get("generated_sql"),
        "chart": result.get("chart_json"),
    })
    st.session_state.suggestions = result.get("suggestions", [])
