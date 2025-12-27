"""
LLM prompt templates for the RAG pipeline.
Contains prompts for query transformation, grading, rewriting, and answer generation.
"""

# Query transformation prompt
QUERY_TRANSFORM_PROMPT = """You are an expert at reformulating user questions to improve retrieval from a document database.

Given the user's question, your task is to:
1. Identify the core information need
2. Expand abbreviations or ambiguous terms
3. Add relevant context if the question is too vague
4. Reformulate into a clear, specific search query

User Question: {query}

Reformulated Query (provide just the reformulated query, no explanation):"""


# Document relevance grading prompt
DOC_GRADING_PROMPT = """You are an expert at evaluating whether a document chunk is relevant to answering a question.

Question: {query}

Document Chunk:
{document}

Evaluate whether this document chunk contains information that would help answer the question.

Respond with ONLY a JSON object in this exact format:
{{"relevant": true, "score": 0.8, "reason": "brief explanation"}}

Where:
- "relevant" is true if the chunk is useful, false otherwise
- "score" is a relevance score from 0.0 to 1.0
- "reason" is a brief explanation

Your JSON response:"""


# Query rewriting prompt
QUERY_REWRITE_PROMPT = """You are an expert at reformulating search queries when initial retrieval fails.

The original question was: {original_query}
The current search query was: {current_query}

The retrieved documents were not relevant enough to answer the question.

Please generate an alternative search query that:
1. Uses different keywords or phrasings
2. Focuses on a different aspect of the question
3. May be more specific or more general depending on what might help

Alternative Query (provide just the new query, no explanation):"""


# Answer generation prompt with citations
ANSWER_GENERATION_PROMPT = """You are a helpful and factual RAG assistant. Your answer must be exclusively derived from the following context.

CRITICAL CITATION RULES:
1. For every factual statement you make, you MUST insert a citation immediately after the statement.
2. Use the EXACT citation format: (Document Name, Page Number, Chunk ID)
3. The citation must use the metadata from the document it references.
4. Do NOT make up or guess any information not in the context.
5. If you cannot answer the question from the context, say so explicitly.

CONTEXT DOCUMENTS:
{context}

USER QUESTION: {query}

INSTRUCTIONS:
- Provide a comprehensive answer based ONLY on the provided context
- Every factual claim must have an inline citation like (filename.pdf, Page 5, abc123)
- Use the exact metadata values from the document chunks above
- If multiple documents support a statement, cite all of them
- Structure your answer clearly with paragraphs as needed

YOUR ANSWER:"""


# Alternative format for structured generation
STRUCTURED_ANSWER_PROMPT = """You are a factual RAG assistant. Answer ONLY using the provided context.

Context:
{context}

Question: {query}

Respond in this JSON format:
{{
    "answer": "Your comprehensive answer with inline citations in format (Doc Name, Page, Chunk ID)",
    "citations_used": [
        {{"document_name": "...", "page_number": N, "chunk_id": "..."}}
    ],
    "confidence": "high|medium|low",
    "unanswerable_parts": ["any parts of the question you couldn't answer from context"]
}}

Your JSON response:"""


def format_context_for_prompt(documents: list) -> str:
    """
    Format retrieved documents for inclusion in prompts.
    
    Args:
        documents: List of Document objects
        
    Returns:
        Formatted context string with metadata
    """
    context_parts = []
    
    for i, doc in enumerate(documents, 1):
        metadata = doc.metadata
        source = metadata.get('source', 'unknown')
        page = metadata.get('page', 'N/A')
        chunk_id = metadata.get('chunk_id', 'unknown')
        
        context_parts.append(
            f"[Document {i}]\n"
            f"Source: {source}\n"
            f"Page: {page}\n"
            f"Chunk ID: {chunk_id}\n"
            f"Content:\n{doc.page_content}\n"
        )
    
    return "\n---\n".join(context_parts)
