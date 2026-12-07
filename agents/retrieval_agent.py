"""
agents/retrieval_agent.py
RAG-based agent: takes the user's plain-language description and
retrieves the most relevant scheme document chunks from ChromaDB.
"""
from __future__ import annotations

import re

from langchain_core.documents import Document
from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from agents.llm_factory import get_llm
from agents.vector_store import get_retriever


QUERY_EXPANSION_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are a search query specialist for Indian government welfare schemes. "
        "Given a citizen's description of their situation, generate a concise search query "
        "(under 30 words) that captures the key eligibility keywords: occupation, income level, "
        "category (SC/ST/OBC/General), age, gender, location (rural/urban), and specific needs. "
        "Return ONLY the search query, nothing else.",
    ),
    ("human", "{user_description}"),
])


_STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "have", "has", "are",
    "was", "were", "will", "would", "can", "could", "should", "about", "into",
    "your", "their", "there", "here", "they", "them", "our", "ours", "you",
    "his", "her", "its", "not", "but", "any", "all", "some", "more", "most",
    "who", "what", "when", "where", "how", "why", "i", "am", "is", "a", "an",
    "my", "me", "we", "us", "do", "does", "did", "of", "to", "in", "on",
    "at", "by", "as", "or", "if", "be", "been", "being", "very", "also",
    "need", "want", "looking", "help", "please", "government", "scheme",
    "schemes", "india", "indian",
}


def _content_tokens(value: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", (value or "").lower())
    return {w for w in words if len(w) >= 3 and w not in _STOPWORDS}


def filter_relevant_docs(docs: list[Document], query: str) -> list[Document]:
    """Drop clearly unrelated schemes using a conservative keyword overlap.

    Semantic retrieval can occasionally return unrelated chunks. This guard
    removes documents with zero overlap with the citizen's own words. If it
    would remove everything, the original results are returned so the safest
    path remains "needs more information" rather than a silent empty result.
    """
    query_tokens = _content_tokens(query)
    if not query_tokens:
        return docs

    kept: list[Document] = []
    for doc in docs:
        meta = doc.metadata or {}
        tags = meta.get("tags", "")
        if isinstance(tags, (list, tuple)):
            tags = " ".join(str(t) for t in tags)
        haystack = " ".join(
            [
                str(meta.get("title", "")),
                str(tags),
                doc.page_content or "",
            ]
        )
        if query_tokens & _content_tokens(haystack):
            kept.append(doc)
    return kept or docs


def run_retrieval_agent(user_description: str, k: int = 5) -> list[Document]:
    """
    Expand the user's description into a focused search query,
    then retrieve the top-k relevant scheme chunks from ChromaDB.

    Args:
        user_description: The citizen's plain-language situation.
        k: Number of document chunks to retrieve.

    Returns:
        List of LangChain Document objects (scheme chunks + metadata).
    """
    llm = get_llm(temperature=0.0)

    # Step 1: Expand user description into an optimised search query
    query_chain = QUERY_EXPANSION_PROMPT | llm | StrOutputParser()
    search_query = query_chain.invoke({"user_description": user_description})
    print(f"[RetrieverAgent] Expanded query length: {len(search_query)} characters")

    # Step 2: Retrieve relevant chunks from ChromaDB (fetch extra chunks to reconstruct schemes)
    retriever = get_retriever(k=max(k * 2, 10))
    docs = retriever.invoke(search_query)

    # Deduplicate by scheme id and enrich with full scheme content when available
    from backend.scheme_catalog import get_scheme_by_id

    seen_ids: set[str] = set()
    unique_docs: list[Document] = []
    for doc in docs:
        scheme_id = doc.metadata.get("id", doc.metadata.get("source", "unknown"))
        if scheme_id in seen_ids:
            continue
        seen_ids.add(scheme_id)
        catalog_entry = get_scheme_by_id(scheme_id)
        if catalog_entry:
            enriched_meta = {
                **doc.metadata,
                "official_url": catalog_entry["official_url"],
                "document_name": f"{catalog_entry['title']} — Official Guidelines",
            }
            unique_docs.append(
                Document(page_content=catalog_entry["content"], metadata=enriched_meta)
            )
        else:
            unique_docs.append(doc)
        if len(unique_docs) >= k:
            break

    unique_docs = filter_relevant_docs(unique_docs, user_description)
    print(f"[RetrieverAgent] Retrieved {len(unique_docs)} relevant unique schemes.")
    return unique_docs
