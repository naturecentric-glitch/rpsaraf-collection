"""Search API — full-text and semantic search."""

import json
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.config import settings

router = APIRouter()


@router.get("/")
async def search(
    q: str = Query(..., description="Search query"),
    type: str = Query("fulltext", description="Search type: fulltext or semantic"),
    volume: Optional[int] = Query(None, description="Filter by volume"),
    limit: int = Query(20, le=100),
):
    """Search across all volumes."""
    if type == "semantic":
        return await _semantic_search(q, volume, limit)
    else:
        return await _fulltext_search(q, volume, limit)


async def _fulltext_search(query: str, volume: Optional[int], limit: int):
    """Full-text search across paragraphs."""
    paras_path = settings.INDEX_DIR / "paragraphs.json"
    if not paras_path.exists():
        return {"results": [], "total": 0, "query": query}

    paragraphs = json.loads(paras_path.read_text(encoding="utf-8"))
    query_lower = query.lower()
    query_terms = query_lower.split()

    results = []
    for para in paragraphs:
        if volume and para["volume"] != volume:
            continue

        text_lower = para["text"].lower()
        # Simple relevance: count matching terms
        score = sum(1 for term in query_terms if term in text_lower)

        if score > 0:
            # Extract a snippet around the first match
            snippet = _extract_snippet(para["text"], query_terms[0])
            results.append({
                "id": para["id"],
                "volume": para["volume"],
                "score": score / len(query_terms),
                "snippet": snippet,
                "word_count": para["word_count"],
            })

    # Sort by relevance score
    results.sort(key=lambda x: -x["score"])
    total = len(results)
    results = results[:limit]

    return {"results": results, "total": total, "query": query, "type": "fulltext"}


async def _semantic_search(query: str, volume: Optional[int], limit: int):
    """Semantic search using vector embeddings."""
    try:
        import chromadb
        from chromadb.utils import embedding_functions
    except ImportError:
        raise HTTPException(
            status_code=503,
            detail="Semantic search requires ChromaDB. Install with: pip install chromadb"
        )

    db_path = str(settings.DATA_DIR / "chromadb")
    try:
        client = chromadb.PersistentClient(path=db_path)
        collection = client.get_collection(
            name="saraf_paragraphs",
            embedding_function=embedding_functions.DefaultEmbeddingFunction(),
        )
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Vector store not available. Run build_index.py first. Error: {str(e)}"
        )

    # Build where filter
    where_filter = None
    if volume:
        where_filter = {"volume": volume}

    # Query
    results = collection.query(
        query_texts=[query],
        n_results=limit,
        where=where_filter,
    )

    formatted_results = []
    if results["documents"] and results["documents"][0]:
        for i, doc in enumerate(results["documents"][0]):
            meta = results["metadatas"][0][i] if results["metadatas"] else {}
            distance = results["distances"][0][i] if results["distances"] else 0

            formatted_results.append({
                "id": results["ids"][0][i],
                "volume": meta.get("volume"),
                "score": 1 - distance,  # Convert distance to similarity
                "snippet": doc[:500],
                "word_count": meta.get("word_count", 0),
            })

    return {
        "results": formatted_results,
        "total": len(formatted_results),
        "query": query,
        "type": "semantic",
    }


@router.get("/similar/{article_id}")
async def find_similar(article_id: str, limit: int = Query(10, le=50)):
    """Find articles similar to a given article."""
    # Parse article ID
    try:
        parts = article_id.split("-")
        vol_num = int(parts[0][1:])
        ch_num = int(parts[1][1:])
    except (IndexError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid article ID")

    # Read article text
    vol_dir = settings.EXTRACTED_DIR / f"vol-{vol_num:02d}"
    metadata_path = vol_dir / "metadata.json"
    if not metadata_path.exists():
        raise HTTPException(status_code=404, detail="Volume not found")

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    chapter = None
    for ch in metadata.get("chapters", []):
        if ch["chapter_number"] == ch_num:
            chapter = ch
            break
    if not chapter:
        raise HTTPException(status_code=404, detail="Article not found")

    ch_path = vol_dir / "chapters" / chapter["filename"]
    if not ch_path.exists():
        raise HTTPException(status_code=404, detail="Article text not found")

    text = ch_path.read_text(encoding="utf-8")
    # Use first 500 chars as query for similarity
    return await _semantic_search(text[:500], None, limit)


def _extract_snippet(text: str, term: str, context_chars: int = 200) -> str:
    """Extract a snippet around the first occurrence of a term."""
    lower = text.lower()
    pos = lower.find(term.lower())
    if pos == -1:
        return text[:context_chars * 2]

    start = max(0, pos - context_chars)
    end = min(len(text), pos + len(term) + context_chars)

    snippet = text[start:end]
    if start > 0:
        snippet = "..." + snippet
    if end < len(text):
        snippet = snippet + "..."

    return snippet
