from langgraph.graph import StateGraph, END
from state import AgentState
from nodes import (
    preprocess_node,
    classify_node,
    retrieve_node,
    decision_node,
    generate_node,
    finalize_node
)

def build_graph(retriever):

    def retrieve_wrapper(state):
        return retrieve_node(state, retriever)

    graph = StateGraph(AgentState)

    graph.add_node("preprocess", preprocess_node)
    graph.add_node("classify", classify_node)
    graph.add_node("retrieve", retrieve_wrapper)
    graph.add_node("decision", decision_node)
    graph.add_node("generate", generate_node)
    graph.add_node("finalize", finalize_node)

    graph.set_entry_point("preprocess")

    graph.add_edge("preprocess", "classify")
    graph.add_edge("classify", "retrieve")
    graph.add_edge("retrieve", "decision")

    # Conditional routing
    def route(state):
        return "generate"

    graph.add_conditional_edges(
        "decision",
        route,
        {
            "generate": "generate"
        }
    )

    graph.add_edge("generate", "finalize")
    graph.add_edge("finalize", END)

    return graph.compile()