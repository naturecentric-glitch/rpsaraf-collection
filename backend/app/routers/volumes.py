"""Volumes API — browse and read volumes."""

import json
from pathlib import Path
from fastapi import APIRouter, HTTPException

from app.config import settings

router = APIRouter()


def _load_master_index() -> dict:
    index_path = settings.INDEX_DIR / "master-index.json"
    if not index_path.exists():
        return {"volumes": []}
    return json.loads(index_path.read_text(encoding="utf-8"))


@router.get("/")
async def list_volumes():
    """List all available volumes with metadata."""
    master = _load_master_index()
    volumes = []
    for v in master.get("volumes", []):
        volumes.append({
            "volume_number": v["volume_number"],
            "filename": v["filename"],
            "total_pages": v["total_pages"],
            "total_words": v["total_words"],
            "chapter_count": len(v.get("chapters", [])),
            "extraction_status": v["extraction_status"],
        })
    return {
        "total_volumes": len(volumes),
        "total_pages": sum(v["total_pages"] for v in volumes),
        "total_words": sum(v["total_words"] for v in volumes),
        "volumes": volumes,
    }


@router.get("/{volume_number}")
async def get_volume(volume_number: int):
    """Get detailed information about a specific volume."""
    vol_dir = settings.EXTRACTED_DIR / f"vol-{volume_number:02d}"
    metadata_path = vol_dir / "metadata.json"

    if not metadata_path.exists():
        raise HTTPException(status_code=404, detail=f"Volume {volume_number} not found")

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    return metadata


@router.get("/{volume_number}/chapters")
async def get_volume_chapters(volume_number: int):
    """List chapters in a volume."""
    vol_dir = settings.EXTRACTED_DIR / f"vol-{volume_number:02d}"
    metadata_path = vol_dir / "metadata.json"

    if not metadata_path.exists():
        raise HTTPException(status_code=404, detail=f"Volume {volume_number} not found")

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    return {"volume": volume_number, "chapters": metadata.get("chapters", [])}


@router.get("/{volume_number}/chapters/{chapter_number}")
async def get_chapter_text(volume_number: int, chapter_number: int):
    """Get the full text of a specific chapter."""
    vol_dir = settings.EXTRACTED_DIR / f"vol-{volume_number:02d}"
    metadata_path = vol_dir / "metadata.json"

    if not metadata_path.exists():
        raise HTTPException(status_code=404, detail=f"Volume {volume_number} not found")

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    chapters = metadata.get("chapters", [])

    chapter = None
    for ch in chapters:
        if ch["chapter_number"] == chapter_number:
            chapter = ch
            break

    if not chapter:
        raise HTTPException(status_code=404, detail=f"Chapter {chapter_number} not found")

    # Read chapter file
    ch_path = vol_dir / "chapters" / chapter["filename"]
    if not ch_path.exists():
        raise HTTPException(status_code=404, detail="Chapter file not found")

    text = ch_path.read_text(encoding="utf-8")
    return {
        "volume": volume_number,
        "chapter": chapter,
        "text": text,
    }


@router.get("/{volume_number}/full-text")
async def get_volume_full_text(volume_number: int):
    """Get the full text of an entire volume."""
    vol_dir = settings.EXTRACTED_DIR / f"vol-{volume_number:02d}"
    text_path = vol_dir / "full-text.md"

    if not text_path.exists():
        raise HTTPException(status_code=404, detail=f"Volume {volume_number} text not found")

    text = text_path.read_text(encoding="utf-8")
    return {"volume": volume_number, "text": text, "word_count": len(text.split())}
