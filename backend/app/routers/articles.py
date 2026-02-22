"""Articles API — individual articles/essays."""

import json
from fastapi import APIRouter, HTTPException, Query
from app.config import settings

router = APIRouter()


@router.get("/")
async def list_articles(
    volume: int = Query(None, description="Filter by volume number"),
    topic: str = Query(None, description="Filter by topic"),
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
):
    """List all articles across all volumes."""
    index_path = settings.INDEX_DIR / "master-index.json"
    if not index_path.exists():
        return {"articles": [], "total": 0}

    master = json.loads(index_path.read_text(encoding="utf-8"))
    articles = []

    for vol in master.get("volumes", []):
        if volume and vol["volume_number"] != volume:
            continue
        for ch in vol.get("chapters", []):
            articles.append({
                "id": f"v{vol['volume_number']}-c{ch['chapter_number']}",
                "volume": vol["volume_number"],
                "chapter_number": ch["chapter_number"],
                "title": ch["title"],
                "start_page": ch["start_page"],
                "end_page": ch["end_page"],
                "word_count": ch["word_count"],
            })

    # Apply topic filter if provided
    if topic:
        topics_path = settings.INDEX_DIR / "topics.json"
        if topics_path.exists():
            topics_data = json.loads(topics_path.read_text(encoding="utf-8"))
            if topic in topics_data:
                # Filter articles by topic (simplified — in production, use proper DB)
                pass

    total = len(articles)
    articles = articles[offset:offset + limit]

    return {"articles": articles, "total": total, "limit": limit, "offset": offset}


@router.get("/{article_id}")
async def get_article(article_id: str):
    """Get a specific article by ID (format: v1-c1)."""
    try:
        parts = article_id.split("-")
        vol_num = int(parts[0][1:])
        ch_num = int(parts[1][1:])
    except (IndexError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid article ID. Use format: v1-c1")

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
    text = ch_path.read_text(encoding="utf-8") if ch_path.exists() else ""

    return {
        "id": article_id,
        "volume": vol_num,
        "chapter": chapter,
        "text": text,
    }
