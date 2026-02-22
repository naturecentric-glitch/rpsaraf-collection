"""Audio API — audiobook generation and streaming."""

import json
from pathlib import Path
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from typing import Optional
from app.config import settings

router = APIRouter()


class AudioGenerateRequest(BaseModel):
    article_id: str
    engine: str = "edge"  # "openai" or "edge"
    voice: Optional[str] = None


@router.post("/generate")
async def generate_audio(req: AudioGenerateRequest):
    """Generate audio for an article."""
    try:
        parts = req.article_id.split("-")
        vol_num = int(parts[0][1:])
        ch_num = int(parts[1][1:])
    except (IndexError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid article ID")

    # Check if audio already exists
    audio_dir = settings.AUDIO_DIR / f"vol-{vol_num:02d}"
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

    mp3_name = chapter["filename"].replace(".md", ".mp3")
    mp3_path = audio_dir / mp3_name

    if mp3_path.exists():
        return {
            "status": "exists",
            "article_id": req.article_id,
            "audio_path": str(mp3_path),
            "stream_url": f"/api/audio/stream/{req.article_id}",
        }

    # Read article text
    ch_path = vol_dir / "chapters" / chapter["filename"]
    if not ch_path.exists():
        raise HTTPException(status_code=404, detail="Article text not found")

    text = ch_path.read_text(encoding="utf-8")

    # Generate audio (this would normally be a background task)
    audio_dir.mkdir(parents=True, exist_ok=True)

    if req.engine == "edge":
        success = await _generate_edge_tts(text, mp3_path, req.voice)
    else:
        success = await _generate_openai_tts(text, mp3_path, req.voice)

    if success:
        return {
            "status": "generated",
            "article_id": req.article_id,
            "audio_path": str(mp3_path),
            "stream_url": f"/api/audio/stream/{req.article_id}",
        }
    else:
        raise HTTPException(status_code=500, detail="Audio generation failed")


@router.get("/stream/{article_id}")
async def stream_audio(article_id: str):
    """Stream audio for an article."""
    try:
        parts = article_id.split("-")
        vol_num = int(parts[0][1:])
        ch_num = int(parts[1][1:])
    except (IndexError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid article ID")

    vol_dir = settings.EXTRACTED_DIR / f"vol-{vol_num:02d}"
    metadata_path = vol_dir / "metadata.json"
    if not metadata_path.exists():
        raise HTTPException(status_code=404, detail="Volume not found")

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    for ch in metadata.get("chapters", []):
        if ch["chapter_number"] == ch_num:
            mp3_name = ch["filename"].replace(".md", ".mp3")
            mp3_path = settings.AUDIO_DIR / f"vol-{vol_num:02d}" / mp3_name
            if mp3_path.exists():
                return FileResponse(
                    str(mp3_path),
                    media_type="audio/mpeg",
                    filename=mp3_name,
                )
            break

    raise HTTPException(status_code=404, detail="Audio not found. Generate it first.")


@router.get("/playlist/volume/{volume_number}")
async def get_volume_playlist(volume_number: int):
    """Get playlist for an entire volume."""
    audio_dir = settings.AUDIO_DIR / f"vol-{volume_number:02d}"
    if not audio_dir.exists():
        raise HTTPException(status_code=404, detail="No audio found for this volume")

    files = sorted(audio_dir.glob("*.mp3"))
    playlist = [
        {
            "filename": f.name,
            "stream_url": f"/api/audio/stream/v{volume_number}-c{i+1}",
            "size_bytes": f.stat().st_size,
        }
        for i, f in enumerate(files)
    ]

    return {"volume": volume_number, "tracks": playlist, "total": len(playlist)}


async def _generate_edge_tts(text: str, output_path: Path, voice: Optional[str]) -> bool:
    """Generate audio using Edge TTS."""
    try:
        import edge_tts
        import asyncio
        voice = voice or "en-US-GuyNeural"
        # Clean text for TTS
        import re
        text = re.sub(r'^#+\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'[*_]{1,3}', '', text)
        text = re.sub(r'\[PAGE \d+\]', '', text)

        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(output_path))
        return True
    except Exception as e:
        print(f"Edge TTS error: {e}")
        return False


async def _generate_openai_tts(text: str, output_path: Path, voice: Optional[str]) -> bool:
    """Generate audio using OpenAI TTS."""
    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        voice = voice or "onyx"

        response = client.audio.speech.create(
            model="tts-1-hd",
            voice=voice,
            input=text[:4096],
            response_format="mp3",
        )
        response.write_to_file(str(output_path))
        return True
    except Exception as e:
        print(f"OpenAI TTS error: {e}")
        return False
