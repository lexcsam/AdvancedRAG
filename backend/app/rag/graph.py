"""
LangGraph workflow definition for Corrective RAG.
Implements an agentic RAG pattern with self-correction capabilities.
"""

from langgraph.graph import StateGraph, END

from app.rag.state import GraphState, create_initial_state
from app.rag.nodes import (
    transform_query,
    retrieve_documents,
    grade_documents,
    rewrite_query,
    generate_answer,
    should_retry_retrieval,
)


def create_rag_graph() -> StateGraph:
    """
    Create the Corrective RAG workflow graph.
    
    The graph implements the following flow:
    1. Transform Query -> Improve query for better retrieval
    2. Retrieve Documents -> Get relevant chunks from FAISS
    3. Grade Documents -> Evaluate relevance of each chunk
    4. Conditional:
       - If relevant docs found -> Generate Answer
       - If no relevant docs -> Rewrite Query and retry
    5. Generate Answer -> Create response with citations
    
    Returns:
        Compiled LangGraph workflow
    """
    # Create the graph
    workflow = StateGraph(GraphState)
    
    # Add nodes
    workflow.add_node("transform_query", transform_query)
    workflow.add_node("retrieve", retrieve_documents)
    workflow.add_node("grade_documents", grade_documents)
    workflow.add_node("rewrite_query", rewrite_query)
    workflow.add_node("generate", generate_answer)
    
    # Set entry point
    workflow.set_entry_point("transform_query")
    
    # Add edges
    workflow.add_edge("transform_query", "retrieve")
    workflow.add_edge("retrieve", "grade_documents")
    
    # Conditional edge after grading
    workflow.add_conditional_edges(
        "grade_documents",
        should_retry_retrieval,
        {
            "rewrite": "rewrite_query",
            "generate": "generate",
        }
    )
    
    # After rewriting, go back to retrieval
    workflow.add_edge("rewrite_query", "retrieve")
    
    # Generate leads to end
    workflow.add_edge("generate", END)
    
    return workflow.compile()


# Global compiled graph instance
_rag_graph = None


def get_rag_graph():
    """Get or create the compiled RAG graph."""
    global _rag_graph
    if _rag_graph is None:
        _rag_graph = create_rag_graph()
    return _rag_graph


async def run_rag_query(query: str) -> dict:
    """
    Run a query through the RAG pipeline.
    
    Args:
        query: User's question
        
    Returns:
        Dictionary with answer, citations, and metadata
    """
    graph = get_rag_graph()
    initial_state = create_initial_state(query)
    
    # Run the graph
    final_state = await graph.ainvoke(initial_state)
    
    # Format response
    return {
        "answer": final_state.get("generation", ""),
        "citations": final_state.get("citations", []),
        "query_rewritten": final_state.get("retry_count", 0) > 0,
        "sources_used": len(final_state.get("relevant_docs", [])),
        "error": final_state.get("error"),
    }


async def run_rag_query_streaming(query: str):
    """
    Run a query through the RAG pipeline with streaming.
    
    Args:
        query: User's question
        
    Yields:
        Stream of response chunks
    """
    graph = get_rag_graph()
    initial_state = create_initial_state(query)
    
    # For streaming, we'll yield status updates as we go through nodes
    async for event in graph.astream(initial_state):
        # Event contains the node name and state update
        for node_name, state_update in event.items():
            if node_name == "generate":
                # Yield the generation result
                yield {
                    "type": "answer",
                    "content": state_update.get("generation", ""),
                    "citations": state_update.get("citations", []),
                }
            elif node_name == "rewrite_query":
                yield {
                    "type": "status",
                    "content": f"Rewriting query: {state_update.get('current_query', '')}",
                }
            elif node_name == "retrieve":
                doc_count = len(state_update.get("retrieved_docs", []))
                yield {
                    "type": "status", 
                    "content": f"Retrieved {doc_count} documents",
                }
