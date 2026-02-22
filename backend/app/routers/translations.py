"""Translations API — translate articles to multiple languages."""

import json
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from app.config import settings

router = APIRouter()

SUPPORTED_LANGUAGES = {
    "hi": "Hindi", "ur": "Urdu", "ks": "Kashmiri", "es": "Spanish",
    "ar": "Arabic", "zh": "Chinese", "fr": "French", "de": "German",
    "pt": "Portuguese", "ru": "Russian", "ja": "Japanese", "ko": "Korean",
    "tr": "Turkish", "fa": "Persian", "pa": "Punjabi",
}


class TranslateRequest(BaseModel):
    article_id: str
    target_language: str
    engine: str = "openai"  # "openai" or "google"


@router.get("/languages")
async def list_languages():
    """List supported translation languages."""
    return {"languages": [
        {"code": code, "name": name} for code, name in SUPPORTED_LANGUAGES.items()
    ]}


@router.post("/article")
async def translate_article(req: TranslateRequest):
    """Translate an article to a target language."""
    if req.target_language not in SUPPORTED_LANGUAGES:
        raise HTTPException(status_code=400, detail=f"Unsupported language: {req.target_language}")

    # Parse article ID
    try:
        parts = req.article_id.split("-")
        vol_num = int(parts[0][1:])
        ch_num = int(parts[1][1:])
    except (IndexError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid article ID")

    # Check if translation already exists
    trans_path = (
        settings.TRANSLATIONS_DIR / req.target_language
        / f"vol-{vol_num:02d}" / "chapters"
    )
    # Look for existing translation
    if trans_path.exists():
        for f in trans_path.iterdir():
            if f.suffix == ".md":
                return {
                    "status": "cached",
                    "article_id": req.article_id,
                    "language": req.target_language,
                    "text": f.read_text(encoding="utf-8"),
                }

    # Read source article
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

    source_text = ch_path.read_text(encoding="utf-8")

    # Translate
    lang_name = SUPPORTED_LANGUAGES[req.target_language]
    translated = await _translate_text(source_text, lang_name, req.engine)

    # Cache translation
    trans_path.mkdir(parents=True, exist_ok=True)
    (trans_path / chapter["filename"]).write_text(translated, encoding="utf-8")

    return {
        "status": "translated",
        "article_id": req.article_id,
        "language": req.target_language,
        "language_name": lang_name,
        "text": translated,
    }


async def _translate_text(text: str, target_lang: str, engine: str) -> str:
    """Translate text using the specified engine."""
    if engine == "openai":
        try:
            from openai import OpenAI
            client = OpenAI(api_key=settings.OPENAI_API_KEY)

            response = client.chat.completions.create(
                model=settings.DEFAULT_LLM_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            f"You are an expert translator specializing in philosophical texts. "
                            f"Translate the following text to {target_lang}. "
                            f"Maintain philosophical precision and the author's style. "
                            f"Keep proper nouns untranslated unless standard translations exist."
                        ),
                    },
                    {"role": "user", "content": text},
                ],
                temperature=0.3,
            )
            return response.choices[0].message.content
        except Exception as e:
            raise HTTPException(status_code=503, detail=f"Translation failed: {str(e)}")
    else:
        try:
            from deep_translator import GoogleTranslator
            # Map full language name to Google Translate code
            lang_codes = {
                "Hindi": "hi", "Urdu": "ur", "Spanish": "es", "Arabic": "ar",
                "Chinese": "zh-CN", "French": "fr", "German": "de",
                "Portuguese": "pt", "Russian": "ru", "Japanese": "ja",
                "Korean": "ko", "Turkish": "tr", "Persian": "fa",
            }
            code = lang_codes.get(target_lang, "en")
            return GoogleTranslator(source="en", target=code).translate(text[:5000])
        except Exception as e:
            raise HTTPException(status_code=503, detail=f"Translation failed: {str(e)}")
