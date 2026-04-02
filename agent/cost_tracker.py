"""Cost and token usage tracker for Gemini API calls."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Pricing table (USD per 1 000 tokens)
# Source: Google AI pricing page — update as needed
# ---------------------------------------------------------------------------
_PRICING: dict[str, dict[str, float]] = {
    # --- Gemini 3 Series (Previews) ---
    "gemini-3.1-pro-preview":        {"input": 0.002000, "output": 0.012000},
    "gemini-3.1-flash-lite-preview": {"input": 0.000250, "output": 0.001500},
    "gemini-3-pro-preview":          {"input": 0.002000, "output": 0.012000},
    "gemini-3-flash-preview":        {"input": 0.000500, "output": 0.003000},

    # --- Gemini 2.5 Series ---
    "gemini-2.5-pro":                {"input": 0.001250, "output": 0.010000},
    "gemini-2.5-flash":              {"input": 0.000300, "output": 0.002500},
    "gemini-2.5-flash-lite":         {"input": 0.000100, "output": 0.000400},

    # --- Gemini 2.0 Series ---
    "gemini-2.0-flash":              {"input": 0.000100, "output": 0.000400},
    "gemini-2.0-flash-lite":         {"input": 0.000075, "output": 0.000300},
    "gemini-2.0-flash-thinking-exp": {"input": 0.000100, "output": 0.000400},

    # --- Gemini 1.5 Series ---
    "gemini-1.5-pro":                {"input": 0.001250, "output": 0.005000},
    "gemini-1.5-flash":              {"input": 0.000075, "output": 0.000300},
    "gemini-1.5-flash-8b":           {"input": 0.0000375,"output": 0.000150},

    # --- Gemini 1.0 Series ---
    "gemini-1.0-pro":                {"input": 0.000500, "output": 0.001500},

    # Catch-all
    "default":                       {"input": 0.001250, "output": 0.005000},
}


def _get_price(model: str) -> dict[str, float]:
    model_lower = model.lower()
    # Longest-key-first to avoid "gemini-2.0-flash" matching "gemini-2.0-flash-lite"
    for key in sorted(_PRICING, key=len, reverse=True):
        if key != "default" and key in model_lower:
            return _PRICING[key]
    return _PRICING["default"]


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class CallRecord:
    node: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    input_cost_usd: float
    output_cost_usd: float
    total_cost_usd: float
    latency_ms: float
    timestamp: float = field(default_factory=time.time)


@dataclass
class SessionStats:
    calls: list[CallRecord] = field(default_factory=list)

    @property
    def total_input_tokens(self) -> int:
        return sum(c.input_tokens for c in self.calls)

    @property
    def total_output_tokens(self) -> int:
        return sum(c.output_tokens for c in self.calls)

    @property
    def total_tokens(self) -> int:
        return self.total_input_tokens + self.total_output_tokens

    @property
    def total_cost_usd(self) -> float:
        return sum(c.total_cost_usd for c in self.calls)

    @property
    def num_calls(self) -> int:
        return len(self.calls)

    @property
    def avg_latency_ms(self) -> float:
        if not self.calls:
            return 0.0
        return sum(c.latency_ms for c in self.calls) / len(self.calls)

    def by_node(self) -> dict[str, dict]:
        result: dict[str, dict] = {}
        for c in self.calls:
            if c.node not in result:
                result[c.node] = {"calls": 0, "tokens": 0, "cost_usd": 0.0}
            result[c.node]["calls"]    += 1
            result[c.node]["tokens"]   += c.total_tokens
            result[c.node]["cost_usd"] += c.total_cost_usd
        return result


# ---------------------------------------------------------------------------
# Session management — stored in st.session_state to survive Streamlit reruns
# ---------------------------------------------------------------------------

def _st_session_state():
    """Lazy import of streamlit to avoid circular imports."""
    import streamlit as st
    return st.session_state


def init_tracker() -> SessionStats:
    """Create (or reset) the session tracker bound to the Streamlit session."""
    ss = _st_session_state()
    ss["_cost_session"] = SessionStats()
    return ss["_cost_session"]


def get_session() -> SessionStats:
    """Return the current SessionStats, creating one if it doesn't exist yet."""
    ss = _st_session_state()
    if "_cost_session" not in ss:
        ss["_cost_session"] = SessionStats()
    return ss["_cost_session"]


# ---------------------------------------------------------------------------
# Token extraction helpers
# ---------------------------------------------------------------------------

def _extract_tokens(response) -> tuple[int, int]:
    """
    Return (input_tokens, output_tokens) from a LangChain AIMessage.

    LangChain ≥0.2 surfaces token counts in AIMessage.usage_metadata with keys:
        {"input_tokens": int, "output_tokens": int, "total_tokens": int}

    Older builds or direct Gemini responses may use:
        response_metadata["usage_metadata"] with keys:
        {"prompt_token_count": int, "candidates_token_count": int, "total_token_count": int}

    We try both, in order.
    """
    # — Format 1: LangChain standard (most common) —
    usage = getattr(response, "usage_metadata", None) or {}
    if usage.get("input_tokens") or usage.get("output_tokens"):
        return int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))

    # — Format 2: raw Gemini keys inside response_metadata —
    meta = getattr(response, "response_metadata", {}) or {}
    usage2 = meta.get("usage_metadata", {}) or {}
    if usage2.get("prompt_token_count") or usage2.get("candidates_token_count"):
        return (
            int(usage2.get("prompt_token_count", 0)),
            int(usage2.get("candidates_token_count", 0)),
        )

    # — Format 3: raw Gemini keys directly on response_metadata —
    if meta.get("prompt_token_count") or meta.get("candidates_token_count"):
        return (
            int(meta.get("prompt_token_count", 0)),
            int(meta.get("candidates_token_count", 0)),
        )

    return 0, 0


# ---------------------------------------------------------------------------
# Main recording function
# ---------------------------------------------------------------------------

def record_call(
    node: str,
    model: str,
    response,       # LangChain AIMessage
    latency_ms: float,
) -> CallRecord:
    input_tokens, output_tokens = _extract_tokens(response)
    total_tokens = input_tokens + output_tokens

    prices = _get_price(model)
    input_cost  = (input_tokens  / 1000) * prices["input"]
    output_cost = (output_tokens / 1000) * prices["output"]

    record = CallRecord(
        node=node,
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
        input_cost_usd=input_cost,
        output_cost_usd=output_cost,
        total_cost_usd=input_cost + output_cost,
        latency_ms=latency_ms,
    )
    get_session().calls.append(record)
    return record
