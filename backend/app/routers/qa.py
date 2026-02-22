"""Q&A API — RAG-based question answering with citations."""

import json
from datetime import datetime
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.config import settings

router = APIRouter()


class QuestionRequest(BaseModel):
    question: str
    volume: Optional[int] = None  # Optionally restrict to a volume
    max_sources: int = 5


class FollowUpRequest(BaseModel):
    question: str
    conversation_id: str


class FactCheckRequest(BaseModel):
    claim: str


@router.post("/ask")
async def ask_question(req: QuestionRequest):
    """
    Ask a question about R.P. Saraf's works.
    Uses RAG (Retrieval-Augmented Generation) to find relevant passages
    and generate an answer with citations.
    """
    # Step 1: Retrieve relevant passages
    passages = await _retrieve_passages(req.question, req.volume, req.max_sources)

    if not passages:
        return {
            "answer": "I couldn't find relevant passages in the collected works to answer this question.",
            "sources": [],
            "confidence": 0.0,
        }

    # Step 2: Generate answer using LLM
    answer, confidence = await _generate_answer(req.question, passages)

    # Step 3: Format response with citations
    sources = [
        {
            "volume": p.get("volume"),
            "snippet": p.get("text", "")[:300],
            "relevance_score": p.get("score", 0),
        }
        for p in passages
    ]

    return {
        "answer": answer,
        "sources": sources,
        "confidence": confidence,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.post("/fact-check")
async def fact_check(req: FactCheckRequest):
    """Verify a claim against R.P. Saraf's texts."""
    passages = await _retrieve_passages(req.claim, None, 10)

    if not passages:
        return {
            "verdict": "unverifiable",
            "explanation": "No relevant passages found to verify this claim.",
            "sources": [],
        }

    verdict, explanation = await _verify_claim(req.claim, passages)

    return {
        "claim": req.claim,
        "verdict": verdict,  # "supported", "contradicted", "partially_supported", "unverifiable"
        "explanation": explanation,
        "sources": [
            {"volume": p.get("volume"), "snippet": p.get("text", "")[:300]}
            for p in passages[:5]
        ],
    }


async def _retrieve_passages(query: str, volume: Optional[int], limit: int) -> list[dict]:
    """Retrieve relevant passages using vector search."""
    try:
        import chromadb
        from chromadb.utils import embedding_functions

        db_path = str(settings.DATA_DIR / "chromadb")
        client = chromadb.PersistentClient(path=db_path)
        collection = client.get_collection(
            name="saraf_paragraphs",
            embedding_function=embedding_functions.DefaultEmbeddingFunction(),
        )

        where_filter = {"volume": volume} if volume else None
        results = collection.query(
            query_texts=[query],
            n_results=limit,
            where=where_filter,
        )

        passages = []
        if results["documents"] and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                meta = results["metadatas"][0][i] if results["metadatas"] else {}
                distance = results["distances"][0][i] if results["distances"] else 1
                passages.append({
                    "text": doc,
                    "volume": meta.get("volume"),
                    "score": 1 - distance,
                })
        return passages

    except Exception:
        # Fallback to full-text search
        return await _fallback_search(query, volume, limit)


async def _fallback_search(query: str, volume: Optional[int], limit: int) -> list[dict]:
    """Fallback full-text search when vector DB is unavailable."""
    paras_path = settings.INDEX_DIR / "paragraphs.json"
    if not paras_path.exists():
        return []

    paragraphs = json.loads(paras_path.read_text(encoding="utf-8"))
    query_terms = query.lower().split()

    scored = []
    for para in paragraphs:
        if volume and para["volume"] != volume:
            continue
        text_lower = para["text"].lower()
        score = sum(1 for term in query_terms if term in text_lower)
        if score > 0:
            scored.append({
                "text": para["text"],
                "volume": para["volume"],
                "score": score / len(query_terms),
            })

    scored.sort(key=lambda x: -x["score"])
    return scored[:limit]


async def _generate_answer(question: str, passages: list[dict]) -> tuple[str, float]:
    """Generate answer using LLM with retrieved context."""
    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.OPENAI_API_KEY)

        context = "\n\n---\n\n".join(
            f"[Source: Volume {p.get('volume', '?')}]\n{p['text']}"
            for p in passages
        )

        response = client.chat.completions.create(
            model=settings.DEFAULT_LLM_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a scholarly assistant specializing in the works of R.P. Saraf, "
                        "an Indian philosopher known for writings on humanism, democracy, secularism, "
                        "and the Kashmir question. Answer questions based ONLY on the provided source "
                        "passages. Always cite the volume number when referencing specific ideas. "
                        "If the passages don't contain enough information, say so honestly."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Context passages:\n\n{context}\n\n---\n\nQuestion: {question}",
                },
            ],
            temperature=0.3,
        )

        answer = response.choices[0].message.content
        # Simple confidence heuristic based on passage relevance
        avg_score = sum(p.get("score", 0) for p in passages) / len(passages)
        confidence = min(avg_score * 1.5, 1.0)
        return answer, confidence

    except Exception as e:
        # Fallback: return concatenated passages
        combined = " ".join(p["text"][:200] for p in passages[:3])
        return (
            f"(LLM unavailable — showing relevant excerpts)\n\n{combined}",
            0.3,
        )


async def _verify_claim(claim: str, passages: list[dict]) -> tuple[str, str]:
    """Verify a claim against retrieved passages."""
    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.OPENAI_API_KEY)

        context = "\n\n".join(p["text"] for p in passages[:5])

        response = client.chat.completions.create(
            model=settings.DEFAULT_LLM_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a fact-checker for claims about R.P. Saraf's philosophical works. "
                        "Given source passages and a claim, determine if the claim is: "
                        "'supported' (clearly backed by text), 'contradicted' (text says opposite), "
                        "'partially_supported' (some truth but nuance missing), or "
                        "'unverifiable' (text doesn't address this). "
                        "Provide a brief explanation with citations."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Source passages:\n{context}\n\nClaim to verify: {claim}",
                },
            ],
            temperature=0.2,
        )

        result = response.choices[0].message.content
        # Parse verdict from response
        for verdict in ["supported", "contradicted", "partially_supported", "unverifiable"]:
            if verdict in result.lower():
                return verdict, result
        return "unverifiable", result

    except Exception:
        return "unverifiable", "LLM service unavailable for fact-checking."
