"""Preparation pipeline for the COLREG assistant.

A question goes through five steps in a fixed order, so this is a plain
function and not a graph:

    validate -> (invalid) -> fallback answer
             -> (valid)   -> load history -> pick rules (LLM) -> pick rules (search) -> compile context

The answer itself is streamed by the /chat endpoint, not here.
"""

from src.graph.state import GraphState
from src.graph.nodes import (
    preprocess_node,
    fallback_node,
    load_history_node,
    extract_rules_node,
    rag_retrieval_node,
    compile_context_node,
)


def prepare_context(query: str, session_id: str) -> GraphState:
    """Run the preparation steps and return the accumulated state.

    Blocking (network calls to the LLM and the database): call it from a
    worker thread, not from the event loop.
    """
    state: GraphState = {"query": query, "session_id": session_id}
    state.update(preprocess_node(state))

    if not state.get("is_valid_query", True):
        state.update(fallback_node(state))
        return state

    for step in (load_history_node, extract_rules_node, rag_retrieval_node, compile_context_node):
        state.update(step(state))
    return state
