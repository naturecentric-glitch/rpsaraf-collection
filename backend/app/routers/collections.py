"""Collections API — curated thematic collections."""

import json
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from app.config import settings

router = APIRouter()

# Pre-defined thematic collections
DEFAULT_COLLECTIONS = {
    "humanism": {
        "id": "humanism",
        "title": "Philosophy of Humanism",
        "description": "R.P. Saraf's writings on humanism, human values, and humanist philosophy",
        "keywords": ["humanism", "humanist", "human values", "human dignity"],
        "icon": "🧠",
    },
    "kashmir": {
        "id": "kashmir",
        "title": "The Kashmir Question",
        "description": "Writings on Kashmir's political situation, self-determination, and identity",
        "keywords": ["kashmir", "self-determination", "autonomy", "accession"],
        "icon": "🏔️",
    },
    "democracy": {
        "id": "democracy",
        "title": "Democracy & Governance",
        "description": "Analysis of democratic institutions, elections, and political systems",
        "keywords": ["democracy", "democratic", "parliament", "elections", "constitution"],
        "icon": "🏛️",
    },
    "secularism": {
        "id": "secularism",
        "title": "Secularism & Communalism",
        "description": "Writings on secular values, communal harmony, and religious politics",
        "keywords": ["secular", "secularism", "communal", "communalism", "religion"],
        "icon": "☮️",
    },
    "economics": {
        "id": "economics",
        "title": "Economic Thought",
        "description": "Analysis of economic systems, capitalism, socialism, and development",
        "keywords": ["economy", "economic", "capitalism", "socialism", "development"],
        "icon": "📊",
    },
    "social_justice": {
        "id": "social_justice",
        "title": "Social Justice & Equality",
        "description": "Writings on caste, discrimination, equality, and human rights",
        "keywords": ["justice", "equality", "caste", "discrimination", "rights"],
        "icon": "⚖️",
    },
    "international": {
        "id": "international",
        "title": "International Relations",
        "description": "Analysis of global politics, UN, Cold War, and international order",
        "keywords": ["international", "united nations", "global", "foreign policy", "cold war"],
        "icon": "🌍",
    },
    "philosophy": {
        "id": "philosophy",
        "title": "Philosophical Foundations",
        "description": "Core philosophical arguments: materialism, dialectics, rationalism",
        "keywords": ["philosophy", "dialectic", "materialism", "rationalism", "idealism"],
        "icon": "📖",
    },
    "culture": {
        "id": "culture",
        "title": "Culture & Society",
        "description": "Writings on cultural analysis, tradition, modernity, and social reform",
        "keywords": ["culture", "cultural", "tradition", "modernity", "society"],
        "icon": "🎭",
    },
    "education": {
        "id": "education",
        "title": "Education & Knowledge",
        "description": "Views on education, scientific temper, and knowledge systems",
        "keywords": ["education", "school", "university", "science", "knowledge"],
        "icon": "📚",
    },
}


class CollectionCreateRequest(BaseModel):
    title: str
    description: str
    keywords: list[str]
    article_ids: list[str] = []


class CollectionGenerateRequest(BaseModel):
    topic: str
    description: Optional[str] = None
    max_articles: int = 20


@router.get("/")
async def list_collections():
    """List all available collections (default + custom)."""
    collections = list(DEFAULT_COLLECTIONS.values())

    # Load custom collections if they exist
    custom_path = settings.WORKSPACE_DIR / "collections" / "custom.json"
    if custom_path.exists():
        custom = json.loads(custom_path.read_text(encoding="utf-8"))
        collections.extend(custom)

    return {"collections": collections, "total": len(collections)}


@router.get("/{collection_id}")
async def get_collection(collection_id: str):
    """Get a collection with its articles."""
    # Check default collections
    if collection_id in DEFAULT_COLLECTIONS:
        collection = DEFAULT_COLLECTIONS[collection_id]
    else:
        raise HTTPException(status_code=404, detail="Collection not found")

    # Find matching articles using keywords
    articles = await _find_articles_by_keywords(collection["keywords"])

    return {
        **collection,
        "articles": articles,
        "article_count": len(articles),
    }


@router.post("/generate")
async def generate_collection(req: CollectionGenerateRequest):
    """Auto-generate a collection based on a topic using AI."""
    # Use semantic search to find relevant articles
    articles = await _find_articles_by_keywords(req.topic.split())

    return {
        "id": f"auto-{req.topic.lower().replace(' ', '-')}",
        "title": req.topic,
        "description": req.description or f"Auto-generated collection on: {req.topic}",
        "articles": articles[:req.max_articles],
        "article_count": min(len(articles), req.max_articles),
        "generated": True,
    }


@router.post("/custom")
async def create_custom_collection(req: CollectionCreateRequest):
    """Create a custom collection."""
    collections_dir = settings.WORKSPACE_DIR / "collections"
    collections_dir.mkdir(exist_ok=True)

    custom_path = collections_dir / "custom.json"
    existing = []
    if custom_path.exists():
        existing = json.loads(custom_path.read_text(encoding="utf-8"))

    new_collection = {
        "id": f"custom-{len(existing) + 1}",
        "title": req.title,
        "description": req.description,
        "keywords": req.keywords,
        "article_ids": req.article_ids,
        "icon": "📁",
    }
    existing.append(new_collection)

    custom_path.write_text(
        json.dumps(existing, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    return new_collection


async def _find_articles_by_keywords(keywords: list[str]) -> list[dict]:
    """Find articles matching keywords."""
    paras_path = settings.INDEX_DIR / "paragraphs.json"
    if not paras_path.exists():
        return []

    paragraphs = json.loads(paras_path.read_text(encoding="utf-8"))

    # Score paragraphs by keyword matches
    volume_scores = {}
    for para in paragraphs:
        text_lower = para["text"].lower()
        score = sum(1 for kw in keywords if kw.lower() in text_lower)
        if score > 0:
            vol = para["volume"]
            if vol not in volume_scores:
                volume_scores[vol] = {"volume": vol, "score": 0, "sample_text": ""}
            volume_scores[vol]["score"] += score
            if not volume_scores[vol]["sample_text"]:
                volume_scores[vol]["sample_text"] = para["text"][:200]

    results = sorted(volume_scores.values(), key=lambda x: -x["score"])
    return results[:20]
