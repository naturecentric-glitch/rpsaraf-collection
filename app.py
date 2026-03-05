"""
R.P. Saraf Collected Works — Unified Web Application
Uses Gemini LLM + simple full-text search (no vector DB needed).
Background restructuring restores logical text structure using Gemini.
"""

import json
import os
import re
import asyncio
import time
import threading
from pathlib import Path
from datetime import datetime
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request, BackgroundTasks
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

# ── Configuration ──────────────────────────────────────────────────────────────

WORKSPACE = Path(__file__).resolve().parent
EXTRACTED_DIR = WORKSPACE / "extracted"
RESTRUCTURED_DIR = WORKSPACE / "restructured"
INDEX_DIR = WORKSPACE / "index"
AUDIO_DIR = WORKSPACE / "audio"
TRANSLATIONS_DIR = WORKSPACE / "translations"
SAVED_DIR = WORKSPACE / "saved"          # Persistent: summaries, presentations, Q&A, indexes
STATIC_DIR = WORKSPACE / "static"

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
AI_MODEL = os.getenv("AI_MODEL", "gemini-3-flash-preview")
RESTRUCTURE_MODEL = "gemini-3-flash-preview"  # Same model for restructuring
TRANSLATE_MODEL = "gemini-3-flash-preview"   # Same model for translations

# Indian + world languages
LANGUAGES = {
    # Indian languages (priority)
    "hi": {"name": "Hindi", "native": "हिन्दी", "tier": 1},
    "ur": {"name": "Urdu", "native": "اردو", "tier": 1},
    "bn": {"name": "Bengali", "native": "বাংলা", "tier": 1},
    "te": {"name": "Telugu", "native": "తెలుగు", "tier": 1},
    "mr": {"name": "Marathi", "native": "मराठी", "tier": 1},
    "ta": {"name": "Tamil", "native": "தமிழ்", "tier": 1},
    "gu": {"name": "Gujarati", "native": "ગુજરાતી", "tier": 1},
    "kn": {"name": "Kannada", "native": "ಕನ್ನಡ", "tier": 1},
    "ml": {"name": "Malayalam", "native": "മലയാളം", "tier": 1},
    "pa": {"name": "Punjabi", "native": "ਪੰਜਾਬੀ", "tier": 1},
    "or": {"name": "Odia", "native": "ଓଡ଼ିଆ", "tier": 1},
    "as": {"name": "Assamese", "native": "অসমীয়া", "tier": 1},
    "ks": {"name": "Kashmiri", "native": "कॉशुर", "tier": 1},
    "doi": {"name": "Dogri", "native": "डोगरी", "tier": 1},
    "mai": {"name": "Maithili", "native": "मैथिली", "tier": 1},
    "ne": {"name": "Nepali", "native": "नेपाली", "tier": 1},
    "si": {"name": "Sinhala", "native": "සිංහල", "tier": 1},
    "sa": {"name": "Sanskrit", "native": "संस्कृतम्", "tier": 2},
    # World languages
    "es": {"name": "Spanish", "native": "Español", "tier": 2},
    "fr": {"name": "French", "native": "Français", "tier": 2},
    "de": {"name": "German", "native": "Deutsch", "tier": 2},
    "ar": {"name": "Arabic", "native": "العربية", "tier": 2},
    "zh": {"name": "Chinese", "native": "中文", "tier": 2},
    "ja": {"name": "Japanese", "native": "日本語", "tier": 2},
    "ru": {"name": "Russian", "native": "Русский", "tier": 2},
    "pt": {"name": "Portuguese", "native": "Português", "tier": 2},
}

# ── Data Loading ───────────────────────────────────────────────────────────────

_master_index = None
_paragraphs = None
_topics = None
_translation_status = {}  # Track background translations
_translation_stop = threading.Event()  # Signal to stop translations
_restructure_status = {}  # Track background restructuring
_restructure_priority = []  # Priority volumes to process next
_audio_status = {}  # Track background audio generation
_tunnel_process = None  # For public access tunnel
_tunnel_url = None  # Stored tunnel URL

# TTS voice configuration — maps language code to edge-tts voice name
# Languages without native edge-tts voices use the closest available voice as fallback
TTS_LANG_VOICES = {
    "en": {"voice": "en-IN-PrabhatNeural", "name": "English (Indian)", "gender": "M"},
    "hi": {"voice": "hi-IN-MadhurNeural", "name": "Hindi", "gender": "M"},
    "ur": {"voice": "ur-IN-SalmanNeural", "name": "Urdu", "gender": "M"},
    "bn": {"voice": "bn-IN-BashkarNeural", "name": "Bengali", "gender": "M"},
    "te": {"voice": "te-IN-MohanNeural", "name": "Telugu", "gender": "M"},
    "mr": {"voice": "mr-IN-ManoharNeural", "name": "Marathi", "gender": "M"},
    "ta": {"voice": "ta-IN-ValluvarNeural", "name": "Tamil", "gender": "M"},
    "gu": {"voice": "gu-IN-NiranjanNeural", "name": "Gujarati", "gender": "M"},
    "kn": {"voice": "kn-IN-GaganNeural", "name": "Kannada", "gender": "M"},
    "ml": {"voice": "ml-IN-MidhunNeural", "name": "Malayalam", "gender": "M"},
    "pa": {"voice": "hi-IN-MadhurNeural", "name": "Punjabi (Hindi voice)", "gender": "M", "fallback": True},
    "or": {"voice": "hi-IN-MadhurNeural", "name": "Odia (Hindi voice)", "gender": "M", "fallback": True},
    "as": {"voice": "bn-IN-BashkarNeural", "name": "Assamese (Bengali voice)", "gender": "M", "fallback": True},
    "ks": {"voice": "ur-IN-SalmanNeural", "name": "Kashmiri (Urdu voice)", "gender": "M", "fallback": True},
    "doi": {"voice": "hi-IN-MadhurNeural", "name": "Dogri (Hindi voice)", "gender": "M", "fallback": True},
    "mai": {"voice": "hi-IN-MadhurNeural", "name": "Maithili (Hindi voice)", "gender": "M", "fallback": True},
    "sa": {"voice": "hi-IN-MadhurNeural", "name": "Sanskrit (Hindi voice)", "gender": "M", "fallback": True},
    "ne": {"voice": "ne-NP-SagarNeural", "name": "Nepali", "gender": "M"},
    "si": {"voice": "si-LK-SameeraNeural", "name": "Sinhala", "gender": "M"},
    "fr": {"voice": "fr-FR-HenriNeural", "name": "French", "gender": "M"},
    "es": {"voice": "es-ES-AlvaroNeural", "name": "Spanish", "gender": "M"},
    "de": {"voice": "de-DE-ConradNeural", "name": "German", "gender": "M"},
    "ar": {"voice": "ar-SA-HamedNeural", "name": "Arabic", "gender": "M"},
    "zh": {"voice": "zh-CN-YunxiNeural", "name": "Chinese", "gender": "M"},
    "ja": {"voice": "ja-JP-KeitaNeural", "name": "Japanese", "gender": "M"},
    "ru": {"voice": "ru-RU-DmitryNeural", "name": "Russian", "gender": "M"},
    "pt": {"voice": "pt-BR-AntonioNeural", "name": "Portuguese", "gender": "M"},
}

# Female TTS voices — mirrors TTS_LANG_VOICES with female counterparts
TTS_FEMALE_VOICES = {
    "en": {"voice": "en-IN-NeerjaExpressiveNeural", "name": "English (Indian)", "gender": "F"},
    "hi": {"voice": "hi-IN-SwaraNeural", "name": "Hindi", "gender": "F"},
    "ur": {"voice": "ur-IN-GulNeural", "name": "Urdu", "gender": "F"},
    "bn": {"voice": "bn-IN-TanishaaNeural", "name": "Bengali", "gender": "F"},
    "te": {"voice": "te-IN-ShrutiNeural", "name": "Telugu", "gender": "F"},
    "mr": {"voice": "mr-IN-AarohiNeural", "name": "Marathi", "gender": "F"},
    "ta": {"voice": "ta-IN-PallaviNeural", "name": "Tamil", "gender": "F"},
    "gu": {"voice": "gu-IN-DhwaniNeural", "name": "Gujarati", "gender": "F"},
    "kn": {"voice": "kn-IN-SapnaNeural", "name": "Kannada", "gender": "F"},
    "ml": {"voice": "ml-IN-SobhanaNeural", "name": "Malayalam", "gender": "F"},
    "pa": {"voice": "hi-IN-SwaraNeural", "name": "Punjabi (Hindi voice)", "gender": "F", "fallback": True},
    "or": {"voice": "hi-IN-SwaraNeural", "name": "Odia (Hindi voice)", "gender": "F", "fallback": True},
    "as": {"voice": "bn-IN-TanishaaNeural", "name": "Assamese (Bengali voice)", "gender": "F", "fallback": True},
    "ks": {"voice": "ur-IN-GulNeural", "name": "Kashmiri (Urdu voice)", "gender": "F", "fallback": True},
    "doi": {"voice": "hi-IN-SwaraNeural", "name": "Dogri (Hindi voice)", "gender": "F", "fallback": True},
    "mai": {"voice": "hi-IN-SwaraNeural", "name": "Maithili (Hindi voice)", "gender": "F", "fallback": True},
    "sa": {"voice": "hi-IN-SwaraNeural", "name": "Sanskrit (Hindi voice)", "gender": "F", "fallback": True},
    "ne": {"voice": "ne-NP-HemkalaNeural", "name": "Nepali", "gender": "F"},
    "si": {"voice": "si-LK-ThiliniNeural", "name": "Sinhala", "gender": "F"},
    "fr": {"voice": "fr-FR-DeniseNeural", "name": "French", "gender": "F"},
    "es": {"voice": "es-ES-ElviraNeural", "name": "Spanish", "gender": "F"},
    "de": {"voice": "de-DE-KatjaNeural", "name": "German", "gender": "F"},
    "ar": {"voice": "ar-SA-ZariyahNeural", "name": "Arabic", "gender": "F"},
    "zh": {"voice": "zh-CN-XiaoxiaoNeural", "name": "Chinese", "gender": "F"},
    "ja": {"voice": "ja-JP-NanamiNeural", "name": "Japanese", "gender": "F"},
    "ru": {"voice": "ru-RU-SvetlanaNeural", "name": "Russian", "gender": "F"},
    "pt": {"voice": "pt-BR-FranciscaNeural", "name": "Portuguese", "gender": "F"},
}

DEFAULT_TTS_VOICE = "en-IN-PrabhatNeural"
DEFAULT_TTS_LANG = "en"


def load_data():
    global _master_index, _paragraphs, _topics
    idx = INDEX_DIR / "master-index.json"
    if idx.exists():
        _master_index = json.loads(idx.read_text(encoding="utf-8"))
    para = INDEX_DIR / "paragraphs.json"
    if para.exists():
        _paragraphs = json.loads(para.read_text(encoding="utf-8"))
    top = INDEX_DIR / "topics.json"
    if top.exists():
        _topics = json.loads(top.read_text(encoding="utf-8"))


# ── Gemini Client ──────────────────────────────────────────────────────────────

def get_gemini_client():
    from google import genai
    import httpx
    return genai.Client(
        api_key=GOOGLE_API_KEY,
        http_options={"timeout": 90_000},  # 90s timeout — fail fast, retry quick
    )


def gemini_generate(prompt: str, system: str = "", temperature: float = 0.3, max_tokens: int = 8192, model: str = "") -> str:
    """Generate text using Gemini with retry on timeout/network errors."""
    from google.genai.types import GenerateContentConfig
    use_model = model or AI_MODEL
    full_prompt = f"{system}\n\n{prompt}" if system else prompt
    max_retries = 6

    for attempt in range(max_retries):
        try:
            client = get_gemini_client()
            response = client.models.generate_content(
                model=use_model,
                contents=full_prompt,
                config=GenerateContentConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                ),
            )
            return response.text
        except Exception as e:
            wait = min(5 * (attempt + 1), 30)  # Linear: 5, 10, 15, 20, 25, 30s
            print(f"    [gemini] API error attempt {attempt+1}/{max_retries} ({use_model}): {e}", flush=True)
            if attempt < max_retries - 1:
                print(f"    [gemini] Retrying in {wait}s...", flush=True)
                time.sleep(wait)
            else:
                raise


# ── Restructuring Engine (LLM-only, background) ───────────────────────────────

RESTRUCTURE_SYSTEM = """You are fixing the formatting of text extracted from a PDF book.

TASK:
1. Join lines within the same paragraph into flowing text (the PDF had ~65 chars per line breaks). Do NOT keep artificial line breaks within paragraphs.
2. Remove page header/footer lines like "collected works of r.p. saraf, vol. ii  1" or "12 collected works of r.p. saraf" or "B Collected Works of R.P. Saraf, Vol. VII" and stray page numbers (standalone numbers on their own line).
3. Fix broken sentences at page boundaries - where a sentence was cut mid-way and continues after a page header/break.
4. Mark essay/article titles with ## (h2) and section headings with ### (h3).
5. Publication dates/issue info (like "Vol. 1, No. 1, November 2002") keep on own line after title.
6. Author's numbered points (1., 2., 3...) and lettered sections ((A), (B)) are intentional structure - preserve them.

ABSOLUTE RULES:
- Keep EVERY word of actual content. Do NOT summarize, abbreviate, skip, or paraphrase anything.
- Only remove page headers/footers and stray page numbers.
- Output the fixed text ONLY. No commentary, no preamble.
- If input has N words of content, output must have approximately N words."""


def _gemini_call_with_retry(prompt: str, system: str, temperature: float = 0.1,
                            max_tokens: int = 32768, retries: int = 6) -> str:
    """Call Gemini with retry logic for restructuring. Uses fast model."""
    from google.genai.types import GenerateContentConfig
    full_prompt = f"{system}\n\n{prompt}" if system else prompt

    for attempt in range(retries):
        try:
            client = get_gemini_client()  # Fresh client each attempt
            response = client.models.generate_content(
                model=RESTRUCTURE_MODEL,
                contents=full_prompt,
                config=GenerateContentConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                ),
            )
            return response.text
        except Exception as e:
            wait = min(5 * (attempt + 1), 30)  # Linear: 5, 10, 15, 20, 25, 30s
            print(f"    [restructure] API error attempt {attempt+1}/{retries}: {e}", flush=True)
            if attempt < retries - 1:
                print(f"    [restructure] Retrying in {wait}s...", flush=True)
                time.sleep(wait)
            else:
                raise


def _split_text_chunks(text: str, target_words: int = 3000, overlap_words: int = 60) -> list[str]:
    """Split text into chunks at paragraph boundaries."""
    paragraphs = text.split('\n\n')
    chunks = []
    current_chunk = []
    current_words = 0

    for para in paragraphs:
        para_words = len(para.split())
        if current_words > 0 and current_words + para_words > target_words:
            chunks.append('\n\n'.join(current_chunk))
            if overlap_words > 0 and current_chunk:
                last = current_chunk[-1]
                current_chunk = [last]
                current_words = len(last.split())
            else:
                current_chunk = []
                current_words = 0
        current_chunk.append(para)
        current_words += para_words

    if current_chunk:
        chunks.append('\n\n'.join(current_chunk))
    return chunks


def _word_retention_score(original: str, output: str) -> float:
    """Calculate what fraction of original words appear in the output (case-insensitive).
    This measures content preservation — how many unique words from original are retained."""
    orig_words = set(original.lower().split())
    out_words = set(output.lower().split())
    if not orig_words:
        return 1.0
    # Remove common formatting artifacts and very short words
    orig_words = {w for w in orig_words if len(w) > 2}
    out_words = {w for w in out_words if len(w) > 2}
    if not orig_words:
        return 1.0
    retained = orig_words & out_words
    return len(retained) / len(orig_words)


def _restructure_one_chunk(chunk: str, vol_num: int, idx: int, total: int) -> str:
    """Restructure a single chunk using Gemini with word retention validation."""
    input_words = len(chunk.split())
    MIN_RETENTION = 0.80  # At least 80% of original unique words must be in output
    MAX_ATTEMPTS = 3

    prompt = f"""Fix the formatting of this text from Volume {vol_num} ({input_words} words). Join hard line breaks within paragraphs. Remove page headers/footers. Mark headings with ## and ###. Keep EVERY content word.

TEXT:
{chunk}"""

    best_result = None
    best_retention = 0.0

    for attempt in range(MAX_ATTEMPTS):
        temp = max(0.05, 0.1 - attempt * 0.02)  # Lower temp on retries
        if attempt == 0:
            this_prompt = prompt
        else:
            this_prompt = f"""CRITICAL: You MUST preserve ALL content words. The previous attempt only retained {best_retention:.0%} of original words.
Output ALL {input_words} content words. Only remove page headers/footers and fix formatting. Do NOT summarize or paraphrase.

TEXT:
{chunk}"""

        result = _gemini_call_with_retry(this_prompt, RESTRUCTURE_SYSTEM, temperature=temp).strip()
        output_words = len(result.split())
        retention = _word_retention_score(chunk, result)

        if retention > best_retention:
            best_retention = retention
            best_result = result

        if retention >= MIN_RETENTION:
            if attempt > 0:
                print(f"\n    [restructure] Retention OK on attempt {attempt+1}: {retention:.0%} ({output_words}w)", flush=True)
            break
        else:
            print(f"\n    [restructure] Low retention {retention:.0%} ({input_words}→{output_words}w), attempt {attempt+1}/{MAX_ATTEMPTS}", flush=True)

    if best_retention < MIN_RETENTION:
        print(f"    [restructure] WARNING: Best retention only {best_retention:.0%} for vol {vol_num} chunk {idx+1}", flush=True)

    return best_result


def _merge_chunks(chunks: list[str]) -> str:
    """Merge restructured chunks, removing overlap duplicates."""
    if not chunks:
        return ""
    if len(chunks) == 1:
        return chunks[0]

    merged = chunks[0]
    for i in range(1, len(chunks)):
        current = chunks[i]
        merged_paras = merged.split('\n\n')
        current_paras = current.split('\n\n')

        if len(merged_paras) >= 2 and len(current_paras) >= 2:
            overlap_found = False
            first_current_words = current_paras[0].split()[:20]
            first_key = ' '.join(first_current_words).lower()

            for j in range(max(0, len(merged_paras) - 5), len(merged_paras)):
                merged_key = ' '.join(merged_paras[j].split()[:20]).lower()
                if first_key and merged_key and first_key == merged_key:
                    merged = '\n\n'.join(merged_paras[:j]) + '\n\n' + current
                    overlap_found = True
                    break

            if not overlap_found:
                merged = merged + '\n\n' + current
        else:
            merged = merged + '\n\n' + current

    return merged


def _identify_articles(text: str) -> list[dict]:
    """Parse restructured text to find article boundaries (## headings)."""
    lines = text.split('\n')
    articles = []
    current_title = None
    current_lines = []

    for line in lines:
        if line.startswith('## ') and not line.startswith('### '):
            if current_title is not None or current_lines:
                title = current_title or "Untitled Section"
                content = '\n'.join(current_lines).strip()
                if content:
                    articles.append({"title": title, "text": content})
            current_title = line[3:].strip()
            current_lines = [line]
        else:
            current_lines.append(line)

    if current_title is not None or current_lines:
        title = current_title or "Untitled Section"
        content = '\n'.join(current_lines).strip()
        if content:
            articles.append({"title": title, "text": content})

    return articles


def _slugify(title: str) -> str:
    s = title.lower().strip()
    s = re.sub(r'[^\w\s-]', '', s)
    s = re.sub(r'[\s_]+', '-', s)
    s = re.sub(r'-+', '-', s)
    return (s[:80].rstrip('-')) or "untitled"


def _save_restructured_volume(vol_num: int, articles: list[dict], full_text: str):
    """Save restructured volume to disk."""
    vol_dir = RESTRUCTURED_DIR / f"vol-{vol_num:02d}"
    vol_dir.mkdir(parents=True, exist_ok=True)
    chapters_dir = vol_dir / "chapters"
    chapters_dir.mkdir(exist_ok=True)

    (vol_dir / "full-text.md").write_text(full_text, encoding="utf-8")

    chapter_meta = []
    for idx, article in enumerate(articles):
        ch_num = idx + 1
        slug = _slugify(article["title"])
        filename = f"{ch_num:03d}-{slug}.md"
        (chapters_dir / filename).write_text(article["text"], encoding="utf-8")
        chapter_meta.append({
            "chapter_number": ch_num,
            "title": article["title"],
            "filename": filename,
            "word_count": len(article["text"].split()),
        })

    orig_meta_path = EXTRACTED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
    orig_meta = {}
    if orig_meta_path.exists():
        orig_meta = json.loads(orig_meta_path.read_text(encoding="utf-8"))

    metadata = {
        "volume_number": vol_num,
        "total_pages": orig_meta.get("total_pages", 0),
        "total_words": len(full_text.split()),
        "total_articles": len(articles),
        "chapters": chapter_meta,
        "source": "restructured-by-gemini",
        "extraction_status": "restructured",
    }
    (vol_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return metadata


def _process_one_volume(vol_num: int, job_key: str) -> bool:
    """Process a single volume for restructuring. Returns True on success, False on failure."""
    vol_dir = EXTRACTED_DIR / f"vol-{vol_num:02d}"
    full_text_path = vol_dir / "full-text.md"

    if not full_text_path.exists():
        _restructure_status[job_key]["errors"].append(f"Vol {vol_num}: no full-text.md")
        return False

    # Skip if already restructured
    out_path = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / "full-text.md"
    if out_path.exists():
        existing_words = len(out_path.read_text(encoding="utf-8").split())
        if existing_words > 1000:
            print(f"[restructure] Vol {vol_num}: already done ({existing_words} words), skipping")
            _restructure_status[job_key]["volumes_done"] += 1
            return True

    _restructure_status[job_key]["current_volume"] = vol_num
    print(f"[restructure] Starting volume {vol_num}...")

    try:
        raw_text = full_text_path.read_text(encoding="utf-8")
        raw_words = len(raw_text.split())
        print(f"[restructure] Vol {vol_num}: {raw_words:,} words")

        # Split into chunks and send to Gemini
        chunks = _split_text_chunks(raw_text, target_words=4000)
        _restructure_status[job_key]["total_chunks"] = len(chunks)
        print(f"[restructure] Vol {vol_num}: {len(chunks)} chunks")

        # Use checkpoint dir to survive restarts
        ckpt_dir = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / ".chunks"
        ckpt_dir.mkdir(parents=True, exist_ok=True)

        restructured_chunks = []
        for i, chunk in enumerate(chunks):
            _restructure_status[job_key]["current_chunk"] = i + 1
            chunk_words = len(chunk.split())

            # Check for cached chunk from previous run
            ckpt_file = ckpt_dir / f"chunk-{i:04d}.md"
            if ckpt_file.exists():
                cached = ckpt_file.read_text(encoding="utf-8")
                cached_retention = _word_retention_score(chunk, cached)
                if len(cached.split()) > chunk_words * 0.5 and cached_retention >= 0.75:
                    print(f"[restructure] Vol {vol_num} chunk {i+1}/{len(chunks)} — cached ({len(cached.split())}w, retention={cached_retention:.0%})")
                    restructured_chunks.append(cached)
                    continue
                else:
                    print(f"[restructure] Vol {vol_num} chunk {i+1}/{len(chunks)} — cached chunk has low retention ({cached_retention:.0%}), re-processing")

            print(f"[restructure] Vol {vol_num} chunk {i+1}/{len(chunks)} ({chunk_words}w)...", end=" ", flush=True)

            # Chunk-level retry: if all inner retries fail, wait and retry the whole chunk
            chunk_success = False
            for chunk_attempt in range(3):
                try:
                    result = _restructure_one_chunk(chunk, vol_num, i, len(chunks))
                    result_words = len(result.split())
                    retention = _word_retention_score(chunk, result)
                    ratio = result_words / chunk_words if chunk_words else 0
                    print(f"→ {result_words}w ({ratio:.0%}) retention={retention:.0%}")
                    # Save checkpoint
                    ckpt_file.write_text(result, encoding="utf-8")
                    restructured_chunks.append(result)
                    chunk_success = True
                    break
                except Exception as chunk_err:
                    if chunk_attempt < 2:
                        cooldown = 60 * (chunk_attempt + 1)  # 60s, 120s
                        print(f"\n    [restructure] Chunk {i+1} failed (round {chunk_attempt+1}/3), cooling down {cooldown}s...")
                        time.sleep(cooldown)
                    else:
                        raise  # Propagate to volume-level handler

            time.sleep(1.5)  # Rate limit

        # Merge and save
        full_restructured = _merge_chunks(restructured_chunks)
        articles = _identify_articles(full_restructured)

        if not articles:
            articles = [{"title": f"Volume {vol_num}", "text": full_restructured}]

        _save_restructured_volume(vol_num, articles, full_restructured)
        final_words = len(full_restructured.split())
        print(f"[restructure] Vol {vol_num}: done — {len(articles)} articles, {final_words:,} words")

        # Clean up chunk checkpoints
        import shutil
        ckpt_cleanup = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / ".chunks"
        if ckpt_cleanup.exists():
            shutil.rmtree(ckpt_cleanup)
            print(f"[restructure] Vol {vol_num}: cleaned up chunk cache")

        _restructure_status[job_key]["volumes_done"] += 1
        return True

    except Exception as e:
        _restructure_status[job_key]["errors"].append(f"Vol {vol_num}: {str(e)}")
        print(f"[restructure] Vol {vol_num}: ERROR — {e}")
        import traceback
        traceback.print_exc()
        # Track failed volumes for retry
        if "_failed" not in _restructure_status[job_key]:
            _restructure_status[job_key]["_failed"] = []
        _restructure_status[job_key]["_failed"].append(vol_num)
        # Wait 5 minutes before moving to next volume (API may recover)
        print(f"[restructure] Vol {vol_num}: waiting 300s before next volume...")
        time.sleep(300)
        return False


def run_restructure_job(volumes: list[int]):
    """Background thread: restructure volumes using Gemini LLM."""
    global _restructure_status
    job_key = "restructure"
    _restructure_status[job_key] = {
        "status": "running",
        "started": datetime.utcnow().isoformat(),
        "volumes_total": len(volumes),
        "volumes_done": 0,
        "current_volume": None,
        "current_chunk": 0,
        "total_chunks": 0,
        "errors": [],
    }

    RESTRUCTURED_DIR.mkdir(exist_ok=True)

    for vol_num in volumes:
        # Check priority queue — process priority volumes before continuing
        while _restructure_priority:
            pv = _restructure_priority.pop(0)
            pv_out = RESTRUCTURED_DIR / f"vol-{pv:02d}" / "full-text.md"
            if pv_out.exists() and len(pv_out.read_text(encoding='utf-8').split()) > 1000:
                print(f"[restructure] Priority vol {pv}: already done, skipping")
                continue
            print(f"[restructure] ★ Processing PRIORITY volume {pv}")
            _process_one_volume(pv, job_key)

        _process_one_volume(vol_num, job_key)

    # Retry failed volumes once (chunks are cached, so mostly picks up where it left off)
    failed = _restructure_status[job_key].get("_failed", [])
    if failed:
        _restructure_status[job_key]["status"] = "retrying"
        print(f"[restructure] Retrying {len(failed)} failed volumes: {failed}")
        for vol_num in failed:
            out_path = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / "full-text.md"
            if out_path.exists() and len(out_path.read_text(encoding='utf-8').split()) > 1000:
                print(f"[restructure] Vol {vol_num}: completed during earlier pass, skipping retry")
                continue
            print(f"[restructure] Retrying volume {vol_num}...")
            _process_one_volume(vol_num, job_key)

    _restructure_status[job_key]["status"] = "completed"
    _restructure_status[job_key]["completed"] = datetime.utcnow().isoformat()
    print(f"[restructure] ALL DONE — {_restructure_status[job_key]['volumes_done']} volumes")


# ── Audio Generation Engine (Edge TTS, background) ────────────────────────────

# Transliteration mapping for fallback TTS voices:
# (source_lang, source_script, target_script)
_TTS_TRANSLITERATE = {}
try:
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import transliterate as _translit
    _TTS_TRANSLITERATE = {
        "pa":  (sanscript.GURMUKHI, sanscript.DEVANAGARI),   # Punjabi → Hindi voice
        "or":  (sanscript.ORIYA, sanscript.DEVANAGARI),      # Odia → Hindi voice
        "sa":  (sanscript.DEVANAGARI, sanscript.DEVANAGARI), # Sanskrit already Devanagari
        "doi": (sanscript.DEVANAGARI, sanscript.DEVANAGARI), # Dogri already Devanagari
        "mai": (sanscript.DEVANAGARI, sanscript.DEVANAGARI), # Maithili already Devanagari
        # Assamese uses Bengali script — same as Bengali voice target, no conversion needed
        # Kashmiri uses Nastaliq/Devanagari — Urdu voice handles Nastaliq, Devanagari→Urdu not needed
    }
except ImportError:
    _translit = None
    print("[audio] Warning: indic-transliteration not installed — fallback TTS may mispronounce")


def _transliterate_for_tts(text: str, lang: str) -> str:
    """Transliterate text to the script expected by the fallback TTS voice."""
    if not _translit or lang not in _TTS_TRANSLITERATE:
        return text
    src_script, tgt_script = _TTS_TRANSLITERATE[lang]
    if src_script == tgt_script:
        return text  # No conversion needed
    try:
        return _translit(text, src_script, tgt_script)
    except Exception as e:
        print(f"[audio] Transliteration error for {lang}: {e}")
        return text


def _strip_markdown_for_tts(text: str) -> str:
    """Remove markdown formatting for cleaner TTS output."""
    # Remove headings markers but keep the text
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    # Remove bold/italic markers
    text = re.sub(r'\*{1,3}(.*?)\*{1,3}', r'\1', text)
    text = re.sub(r'_{1,3}(.*?)_{1,3}', r'\1', text)
    # Remove links [text](url) -> text
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    # Remove horizontal rules
    text = re.sub(r'^[-*_]{3,}\s*$', '', text, flags=re.MULTILINE)
    # Collapse multiple newlines into double newline (natural pause)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


async def _generate_audio_for_text(text: str, output_path: Path, voice: str = DEFAULT_TTS_VOICE, lang: str = ""):
    """Generate MP3 audio from text using edge-tts, with sentence-level timing data."""
    import edge_tts
    clean_text = _strip_markdown_for_tts(text)
    if not clean_text:
        return False
    # Transliterate for fallback languages (e.g. Gurmukhi → Devanagari for Punjabi)
    if lang:
        clean_text = _transliterate_for_tts(clean_text, lang)

    communicate = edge_tts.Communicate(clean_text, voice)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Stream to capture both audio data and sentence boundary events
    audio_data = bytearray()
    boundaries = []
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_data.extend(chunk["data"])
        elif chunk["type"] == "SentenceBoundary":
            boundaries.append({
                "offset": chunk["offset"],
                "duration": chunk["duration"],
                "text": chunk["text"],
            })

    # Write MP3
    with open(output_path, "wb") as f:
        f.write(audio_data)

    # Build paragraph timing from sentence boundaries
    # Split into paragraphs the same way formatText() does (\n{2,})
    paragraphs = [p.strip() for p in re.split(r'\n{2,}', clean_text) if p.strip()]

    if boundaries and paragraphs:
        # Build character ranges for each paragraph in clean_text
        para_char_ranges = []
        search_start = 0
        for para in paragraphs:
            idx = clean_text.find(para, search_start)
            if idx < 0:
                idx = search_start
            para_char_ranges.append((idx, idx + len(para)))
            search_start = idx + len(para)

        # Map each sentence to a paragraph using character position
        para_timing_map = {}  # para_idx -> {start, end}
        sent_search_pos = 0
        for sb in boundaries:
            sent_text = sb["text"].strip()
            offset_s = sb["offset"] / 10_000_000  # 100ns ticks → seconds
            end_s = offset_s + sb["duration"] / 10_000_000

            # Find sentence position in clean_text
            found_pos = clean_text.find(sent_text, max(0, sent_search_pos - 20))
            if found_pos < 0:
                found_pos = clean_text.find(sent_text)
            if found_pos >= 0:
                sent_search_pos = found_pos + len(sent_text)
            else:
                found_pos = sent_search_pos

            # Determine which paragraph this sentence falls in
            para_idx = len(paragraphs) - 1
            for i, (pstart, pend) in enumerate(para_char_ranges):
                if found_pos >= pstart and found_pos < pend:
                    para_idx = i
                    break
                elif found_pos < pstart:
                    para_idx = max(0, i - 1)
                    break

            if para_idx not in para_timing_map:
                para_timing_map[para_idx] = {"start": offset_s, "end": end_s}
            else:
                para_timing_map[para_idx]["end"] = max(para_timing_map[para_idx]["end"], end_s)

        # Build ordered list: one entry per paragraph
        timing_list = []
        for i in range(len(paragraphs)):
            if i in para_timing_map:
                timing_list.append({
                    "start": round(para_timing_map[i]["start"], 3),
                    "end": round(para_timing_map[i]["end"], 3),
                })
            elif timing_list:
                # No timing data for this paragraph — extend previous
                timing_list.append({"start": timing_list[-1]["end"], "end": timing_list[-1]["end"]})
            else:
                timing_list.append({"start": 0, "end": 0})

        # Save timing JSON alongside MP3
        timing_path = output_path.with_suffix(".timing.json")
        timing_path.write_text(json.dumps(timing_list), encoding="utf-8")

    return True


def _generate_audio_sync(text: str, output_path: Path, voice: str = DEFAULT_TTS_VOICE, lang: str = "") -> bool:
    """Synchronous wrapper for async edge-tts generation."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_generate_audio_for_text(text, output_path, voice, lang))
    finally:
        loop.close()


def _get_chapter_text(vol_num: int, ch_num: int, lang: str = "en") -> tuple[str, str]:
    """Get chapter text and title. If lang != 'en', gets translated text."""
    # Non-English: fetch from translations directory
    if lang and lang != "en":
        trans_dir = TRANSLATIONS_DIR / lang / f"vol-{vol_num:02d}"
        if trans_dir.exists():
            # Prefer restructured metadata (translations use restructured filenames)
            r_meta_path = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
            e_meta_path = EXTRACTED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
            meta_path = r_meta_path if r_meta_path.exists() else e_meta_path
            if meta_path.exists():
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                for ch in meta.get("chapters", []):
                    if ch["chapter_number"] == ch_num:
                        trans_path = trans_dir / ch["filename"]
                        if trans_path.exists():
                            return trans_path.read_text(encoding="utf-8"), ch.get("title", f"Chapter {ch_num}")
        # Fallback: return empty so caller knows translation not available
        return "", ""

    # English: prefer restructured content
    r_meta_path = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
    if r_meta_path.exists():
        r_meta = json.loads(r_meta_path.read_text(encoding="utf-8"))
        for ch in r_meta.get("chapters", []):
            if ch["chapter_number"] == ch_num:
                ch_path = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / "chapters" / ch["filename"]
                if ch_path.exists():
                    return ch_path.read_text(encoding="utf-8"), ch.get("title", f"Chapter {ch_num}")

    vol_dir = EXTRACTED_DIR / f"vol-{vol_num:02d}"
    meta_path = vol_dir / "metadata.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        for ch in meta.get("chapters", []):
            if ch["chapter_number"] == ch_num:
                ch_path = vol_dir / "chapters" / ch["filename"]
                if ch_path.exists():
                    return ch_path.read_text(encoding="utf-8"), ch.get("title", f"Chapter {ch_num}")
    return "", ""


def _audio_path(vol_num: int, ch_num: int, lang: str = "en", voice: str = DEFAULT_TTS_VOICE) -> Path:
    """Get the output path for an audio file."""
    voice_slug = re.sub(r'[^a-zA-Z0-9-]', '', voice.lower())
    return AUDIO_DIR / f"vol-{vol_num:02d}" / lang / voice_slug / f"chapter-{ch_num:03d}.mp3"


def _resolve_voice(lang: str = "en", gender: str = "M") -> str:
    """Get the TTS voice for a language code and gender."""
    if gender == "F":
        entry = TTS_FEMALE_VOICES.get(lang)
        if entry:
            return entry["voice"]
    entry = TTS_LANG_VOICES.get(lang)
    if entry:
        return entry["voice"]
    return DEFAULT_TTS_VOICE


def run_audio_job(vol_num: int, lang: str = "en", voice: str = ""):
    """Background thread: generate audio for all chapters in a volume."""
    global _audio_status
    if not voice:
        voice = _resolve_voice(lang)
    job_key = f"audio-{vol_num}-{lang}-{voice}"
    
    # Load volume metadata
    r_meta_path = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
    e_meta_path = EXTRACTED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
    meta_path = r_meta_path if r_meta_path.exists() else e_meta_path
    
    if not meta_path.exists():
        _audio_status[job_key] = {"status": "error", "error": f"Volume {vol_num} not found"}
        return
    
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    chapters = meta.get("chapters", [])
    total = len(chapters)
    
    _audio_status[job_key] = {
        "status": "running",
        "started": datetime.utcnow().isoformat(),
        "volume": vol_num,
        "lang": lang,
        "voice": voice,
        "total_chapters": total,
        "chapters_done": 0,
        "current_chapter": 0,
        "errors": [],
    }
    
    print(f"[audio] Starting volume {vol_num} lang={lang} ({total} chapters, voice={voice})")
    
    for ch in chapters:
        ch_num = ch["chapter_number"]
        _audio_status[job_key]["current_chapter"] = ch_num
        out_path = _audio_path(vol_num, ch_num, lang, voice)
        
        # Skip if already generated
        if out_path.exists() and out_path.stat().st_size > 1000:
            _audio_status[job_key]["chapters_done"] += 1
            continue
        
        try:
            text, title = _get_chapter_text(vol_num, ch_num, lang)
            if not text or len(text.split()) < 5:
                _audio_status[job_key]["chapters_done"] += 1
                continue
            
            print(f"[audio] Vol {vol_num} ch {ch_num}/{total} lang={lang} ({len(text.split())}w)...", end=" ", flush=True)
            success = _generate_audio_sync(text, out_path, voice, lang=lang)
            
            if success and out_path.exists():
                size_kb = out_path.stat().st_size / 1024
                print(f"-> {size_kb:.0f}KB")
            else:
                print("-> FAILED")
            
            _audio_status[job_key]["chapters_done"] += 1
            time.sleep(0.5)  # Small delay between chapters
            
        except Exception as e:
            _audio_status[job_key]["errors"].append(f"Ch {ch_num}: {str(e)}")
            print(f"-> ERROR: {e}")
            _audio_status[job_key]["chapters_done"] += 1
            time.sleep(2)
    
    _audio_status[job_key]["status"] = "completed"
    _audio_status[job_key]["completed"] = datetime.utcnow().isoformat()
    print(f"[audio] Vol {vol_num} lang={lang}: DONE — {_audio_status[job_key]['chapters_done']} chapters")


def run_audio_job_all(volumes: list[int], lang: str = "en", voice: str = ""):
    """Generate audio for multiple volumes sequentially."""
    for vol_num in volumes:
        run_audio_job(vol_num, lang, voice)


# ── Search (simple, no vector DB) ─────────────────────────────────────────────

def search_paragraphs(query: str, volume: Optional[int] = None, limit: int = 20) -> list[dict]:
    """Full-text search across paragraphs. Fast enough for 6K paragraphs."""
    if not _paragraphs:
        return []
    terms = query.lower().split()
    scored = []
    for para in _paragraphs:
        if volume and para["volume"] != volume:
            continue
        text_lower = para["text"].lower()
        score = sum(1 for t in terms if t in text_lower)
        if score > 0:
            scored.append({**para, "score": score / len(terms)})
    scored.sort(key=lambda x: -x["score"])
    return scored[:limit]


def extract_snippet(text: str, query: str, ctx: int = 150) -> str:
    pos = text.lower().find(query.lower().split()[0]) if query else -1
    if pos == -1:
        return text[:ctx * 2]
    s = max(0, pos - ctx)
    e = min(len(text), pos + ctx)
    snip = text[s:e]
    return ("..." if s > 0 else "") + snip + ("..." if e < len(text) else "")


# ── Translation Background Worker ─────────────────────────────────────────────

def translate_chapter_text(text: str, lang_name: str) -> str:
    """Translate a chapter using Gemini Flash for speed."""
    sys_prompt = (
        f"You are an expert translator for philosophical texts. "
        f"Translate the following English text to {lang_name}. "
        f"Maintain philosophical precision. Keep proper nouns. "
        f"Output ONLY the translation, nothing else."
    )
    # Chunk if too long (Flash handles ~30K tokens well)
    max_chars = 20000  # Flash can handle bigger chunks
    if len(text) <= max_chars:
        return gemini_generate(
            prompt=text, system=sys_prompt,
            temperature=0.2, max_tokens=16384,
            model=TRANSLATE_MODEL,
        )

    # Split at paragraph boundaries
    chunks = []
    current = ""
    for para in text.split("\n\n"):
        if len(current) + len(para) > max_chars:
            if current:
                chunks.append(current)
            current = para
        else:
            current += "\n\n" + para if current else para
    if current:
        chunks.append(current)

    translated = []
    for i, chunk in enumerate(chunks):
        t = gemini_generate(
            prompt=chunk, system=sys_prompt,
            temperature=0.2, max_tokens=16384,
            model=TRANSLATE_MODEL,
        )
        translated.append(t)
        time.sleep(0.5)  # Shorter rate limit for Flash

    return "\n\n".join(translated)


def _get_restructured_volumes() -> list[int]:
    """Return list of volume numbers that are fully restructured."""
    done = []
    if RESTRUCTURED_DIR.exists():
        for d in sorted(RESTRUCTURED_DIR.iterdir()):
            if d.is_dir() and (d / "metadata.json").exists() and (d / "full-text.md").exists():
                import re as _re
                m = _re.search(r'vol-(\d+)', d.name)
                if m:
                    done.append(int(m.group(1)))
    return done


def run_translation_job(lang_code: str, lang_name: str, volumes: list[int]):
    """Background job to translate volumes. Only translates restructured volumes."""
    global _translation_status
    job_key = f"translate-{lang_code}"

    # Filter to only restructured volumes
    restructured = _get_restructured_volumes()
    volumes = [v for v in volumes if v in restructured]
    if not volumes:
        _translation_status[job_key] = {
            "language": lang_code, "language_name": lang_name,
            "status": "skipped", "reason": "No restructured volumes available yet",
        }
        print(f"[translate] {lang_name}: skipped — no restructured volumes")
        return

    _translation_status[job_key] = {
        "language": lang_code,
        "language_name": lang_name,
        "status": "running",
        "started": datetime.utcnow().isoformat(),
        "volumes_total": len(volumes),
        "volumes_done": 0,
        "current_volume": None,
        "chapters_done": 0,
        "chapters_total": 0,
        "errors": [],
    }

    for vol_num in volumes:
        # Check stop signal
        if _translation_stop.is_set():
            _translation_status[job_key]["status"] = "stopped"
            print(f"[translate] {lang_name}: stopped by user")
            return

        _translation_status[job_key]["current_volume"] = vol_num

        # Use restructured source (preferred) or extracted
        r_meta = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
        e_meta = EXTRACTED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
        if r_meta.exists():
            meta_path = r_meta
            source_dir = RESTRUCTURED_DIR / f"vol-{vol_num:02d}"
        elif e_meta.exists():
            meta_path = e_meta
            source_dir = EXTRACTED_DIR / f"vol-{vol_num:02d}"
        else:
            continue

        metadata = json.loads(meta_path.read_text(encoding="utf-8"))
        chapters = metadata.get("chapters", [])
        trans_dir = TRANSLATIONS_DIR / lang_code / f"vol-{vol_num:02d}"
        trans_dir.mkdir(parents=True, exist_ok=True)

        _translation_status[job_key]["chapters_total"] = len(chapters)
        skipped = 0

        print(f"[translate] {lang_name} vol-{vol_num:02d}: {len(chapters)} chapters to process")

        for idx, ch in enumerate(chapters, 1):
            if _translation_stop.is_set():
                _translation_status[job_key]["status"] = "stopped"
                return

            ch_path = source_dir / "chapters" / ch["filename"]
            trans_path = trans_dir / ch["filename"]

            # Skip if already translated
            if trans_path.exists():
                _translation_status[job_key]["chapters_done"] += 1
                skipped += 1
                continue

            if not ch_path.exists():
                continue

            try:
                source_text = ch_path.read_text(encoding="utf-8")
                word_count = len(source_text.split())
                if word_count < 10:
                    trans_path.write_text(source_text, encoding="utf-8")
                    _translation_status[job_key]["chapters_done"] += 1
                    continue

                # Chapter-level retry: if all inner retries fail, wait and retry
                ch_done = False
                t0 = time.time()
                for ch_attempt in range(3):
                    try:
                        translated = translate_chapter_text(source_text, lang_name)
                        trans_path.write_text(translated, encoding="utf-8")
                        _translation_status[job_key]["chapters_done"] += 1
                        elapsed = time.time() - t0
                        print(f"    [translate] {lang_name} ch {idx}/{len(chapters)} ({ch['filename'][:40]}...) ✓ {word_count}w → {len(translated)}chars in {elapsed:.0f}s")
                        ch_done = True
                        break
                    except Exception as ch_err:
                        if ch_attempt < 2:
                            cooldown = 30 * (ch_attempt + 1)  # 30s, 60s
                            print(f"    [translate] {lang_name} {ch['filename'][:40]} failed (round {ch_attempt+1}/3): {ch_err}")
                            print(f"    [translate] Cooling down {cooldown}s...")
                            time.sleep(cooldown)
                        else:
                            raise

                time.sleep(1)  # Brief pause between chapters
            except Exception as e:
                _translation_status[job_key]["errors"].append(
                    f"Vol {vol_num}, {ch['filename']}: {str(e)[:100]}"
                )
                print(f"    [translate] {lang_name} {ch['filename'][:40]}: PERMANENT FAIL — {str(e)[:100]}")
                time.sleep(5)

        _translation_status[job_key]["volumes_done"] += 1
        print(f"[translate] {lang_name} vol-{vol_num:02d}: DONE ({skipped} skipped, {len(chapters) - skipped} translated)")

    _translation_status[job_key]["status"] = "completed"
    _translation_status[job_key]["completed"] = datetime.utcnow().isoformat()
    print(f"[translate] {lang_name}: ALL COMPLETE")


# ── Saved Content Engine (summaries, presentations, Q&A, indexes) ──────────────

def _saved_path(kind: str, vol_num: int = 0, extra: str = "") -> Path:
    """Get path for saved content. kind: summaries|presentations|qa|indexes"""
    base = SAVED_DIR / kind
    if vol_num:
        base = base / f"vol-{vol_num:02d}"
    base.mkdir(parents=True, exist_ok=True)
    if extra:
        return base / extra
    return base


def _list_saved(kind: str, vol_num: int = 0) -> list[dict]:
    """List all saved items of a kind."""
    base = _saved_path(kind, vol_num)
    items = []
    for f in sorted(base.glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            data["_filename"] = f.name
            data["_id"] = f.stem
            items.append(data)
        except:
            pass
    return items


def _save_item(kind: str, item_id: str, data: dict, vol_num: int = 0) -> Path:
    """Save an item to disk."""
    path = _saved_path(kind, vol_num, f"{item_id}.json")
    data["_saved_at"] = datetime.utcnow().isoformat()
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def _delete_item(kind: str, item_id: str, vol_num: int = 0) -> bool:
    path = _saved_path(kind, vol_num, f"{item_id}.json")
    if path.exists():
        path.unlink()
        return True
    return False


def generate_volume_summary(vol_num: int) -> dict:
    """Generate a hierarchical summary+index for a volume using Gemini."""
    # Prefer restructured content
    r_meta = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
    e_meta = EXTRACTED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
    meta_path = r_meta if r_meta.exists() else e_meta
    if not meta_path.exists():
        return {"error": "Volume not found"}

    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    chapters = metadata.get("chapters", [])

    # Collect chapter titles and first ~300 words of each
    chapter_previews = []
    source_dir = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" if r_meta.exists() else EXTRACTED_DIR / f"vol-{vol_num:02d}"
    for ch in chapters:
        ch_path = source_dir / "chapters" / ch["filename"]
        if ch_path.exists():
            text = ch_path.read_text(encoding="utf-8")
            words = text.split()[:300]
            chapter_previews.append(f"Chapter {ch['chapter_number']}: {ch.get('title', 'Untitled')}\n{' '.join(words)}...")

    context = "\n\n---\n\n".join(chapter_previews[:40])

    result = gemini_generate(
        prompt=(
            f"Analyze Volume {vol_num} of R.P. Saraf's Collected Works. "
            f"It has {len(chapters)} chapters/articles.\n\n"
            f"Chapter previews:\n{context}\n\n"
            f"Generate a comprehensive analysis in valid JSON with this exact structure:\n"
            f'{{"volume": {vol_num}, '
            f'"title": "Volume title/theme", '
            f'"overview": "2-3 paragraph summary of the volume", '
            f'"themes": ["theme1", "theme2", ...], '
            f'"hierarchical_index": ['
            f'{{"section": "Section Name", "topics": ['
            f'{{"topic": "Topic", "chapters": [1,2,3], "summary": "Brief summary"}}]}}], '
            f'"key_arguments": ["argument1", ...], '
            f'"historical_context": "Brief context of when/why these were written"}}'
        ),
        system=(
            "You are a scholarly analyst of R.P. Saraf's philosophical works about Nature-Human Centric theory, "
            "democracy, and social reform. Produce a detailed, well-structured analysis. "
            "Return ONLY valid JSON."
        ),
        temperature=0.3,
        max_tokens=16384,
    )

    try:
        json_match = re.search(r'\{.*\}', result, re.DOTALL)
        if json_match:
            summary = json.loads(json_match.group())
            summary["chapter_count"] = len(chapters)
            summary["total_words"] = metadata.get("total_words", 0)
            summary["restructured"] = r_meta.exists()
            _save_item("summaries", f"vol-{vol_num:02d}", summary, vol_num)
            return summary
    except json.JSONDecodeError:
        pass

    fallback = {"volume": vol_num, "overview": result, "themes": [], "hierarchical_index": []}
    _save_item("summaries", f"vol-{vol_num:02d}", fallback, vol_num)
    return fallback


def generate_hierarchical_index(vol_num: int) -> dict:
    """Generate a detailed hierarchical index for a volume."""
    r_meta = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
    e_meta = EXTRACTED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
    meta_path = r_meta if r_meta.exists() else e_meta
    if not meta_path.exists():
        return {"error": "Volume not found"}

    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    chapters = metadata.get("chapters", [])
    source_dir = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" if r_meta.exists() else EXTRACTED_DIR / f"vol-{vol_num:02d}"

    # Build detailed chapter listing
    chapter_details = []
    for ch in chapters:
        ch_path = source_dir / "chapters" / ch["filename"]
        if ch_path.exists():
            text = ch_path.read_text(encoding="utf-8")
            # Extract headings from markdown
            headings = re.findall(r'^#{2,3}\s+(.+)$', text, re.MULTILINE)
            chapter_details.append({
                "number": ch["chapter_number"],
                "title": ch.get("title", "Untitled"),
                "word_count": ch.get("word_count", len(text.split())),
                "sub_headings": headings[:20],
            })

    result = gemini_generate(
        prompt=(
            f"Create a comprehensive hierarchical index for Volume {vol_num} of R.P. Saraf's works.\n"
            f"Chapters:\n{json.dumps(chapter_details, indent=1)}\n\n"
            f"Return valid JSON:\n"
            f'{{"volume": {vol_num}, "index": ['
            f'{{"category": "Category Name", "entries": ['
            f'{{"title": "Entry", "chapter": 1, "description": "Brief description"}}]}}]}}'
        ),
        system="Create a detailed, scholarly hierarchical index. Group by themes. Return ONLY valid JSON.",
        temperature=0.3,
        max_tokens=16384,
    )

    try:
        json_match = re.search(r'\{.*\}', result, re.DOTALL)
        if json_match:
            index_data = json.loads(json_match.group())
            index_data["chapter_details"] = chapter_details
            _save_item("indexes", f"vol-{vol_num:02d}", index_data, vol_num)
            return index_data
    except json.JSONDecodeError:
        pass

    fallback = {"volume": vol_num, "index": [], "chapter_details": chapter_details}
    _save_item("indexes", f"vol-{vol_num:02d}", fallback, vol_num)
    return fallback


# ── FastAPI App ────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    load_data()
    STATIC_DIR.mkdir(exist_ok=True)
    RESTRUCTURED_DIR.mkdir(exist_ok=True)
    AUDIO_DIR.mkdir(exist_ok=True)
    SAVED_DIR.mkdir(exist_ok=True)
    TRANSLATIONS_DIR.mkdir(exist_ok=True)

    # Auto-start restructuring in background
    volumes_to_do = []
    for v in range(1, 14):
        ft = EXTRACTED_DIR / f"vol-{v:02d}" / "full-text.md"
        done = RESTRUCTURED_DIR / f"vol-{v:02d}" / "full-text.md"
        if ft.exists() and not done.exists():
            volumes_to_do.append(v)
    # Sort by cached chunk count (descending) so nearly-done volumes go first
    def _cached_chunks(v):
        ckpt = RESTRUCTURED_DIR / f"vol-{v:02d}" / ".chunks"
        return len(list(ckpt.glob("chunk-*.md"))) if ckpt.exists() else 0
    volumes_to_do.sort(key=_cached_chunks, reverse=True)
    if volumes_to_do:
        print(f"[startup] Auto-starting restructuring for volumes: {volumes_to_do}")
        t = threading.Thread(target=run_restructure_job, args=(volumes_to_do,), daemon=True)
        t.start()
    else:
        print("[startup] All volumes already restructured (or no volumes found)")

    # Auto-start translations ONLY for restructured volumes
    _translation_stop.clear()
    TIER1_LANGS = ["hi", "ne", "ur", "bn", "te", "mr", "ta", "gu", "kn", "ml", "pa", "si"]

    def _auto_translate():
        """Translate only restructured volumes into tier 1 languages. Re-checks periodically for new volumes."""
        import time as _time, sys as _sys

        def _log(msg):
            print(msg, flush=True)

        while not _translation_stop.is_set():
            restructured_vols = _get_restructured_volumes()
            if not restructured_vols:
                _log("[auto-translate] No restructured volumes yet — waiting 60s")
                _time.sleep(60)
                continue
            _log(f"[auto-translate] Restructured volumes: {restructured_vols}")

            any_work = False
            for lang_code in TIER1_LANGS:
                if _translation_stop.is_set():
                    _log("[auto-translate] Stopped by user")
                    return
                lang_info = LANGUAGES.get(lang_code)
                if not lang_info:
                    continue
                # Check if this language still has untranslated chapters for any restructured volume
                vols_needed = []
                for v in restructured_vols:
                    r_meta = RESTRUCTURED_DIR / f"vol-{v:02d}" / "metadata.json"
                    if not r_meta.exists():
                        continue
                    meta = json.loads(r_meta.read_text(encoding="utf-8"))
                    total_chapters = len(meta.get("chapters", []))
                    trans_dir = TRANSLATIONS_DIR / lang_code / f"vol-{v:02d}"
                    translated_count = len(list(trans_dir.glob("*.md"))) if trans_dir.exists() else 0
                    if translated_count < total_chapters:
                        vols_needed.append(v)
                        _log(f"[auto-translate] {lang_info['name']} vol-{v:02d}: {translated_count}/{total_chapters} chapters done — needs more")
                if vols_needed:
                    _log(f"[auto-translate] Starting {lang_info['name']} ({lang_code}) for vols: {vols_needed}")
                    run_translation_job(lang_code, lang_info["name"], vols_needed)
                    any_work = True
                    _time.sleep(2)

            if not any_work:
                _log("[auto-translate] All tier-1 translations complete — re-checking in 120s for new volumes")
                _time.sleep(120)
            else:
                _log("[auto-translate] Translation round complete — re-checking for new volumes")
                _time.sleep(5)

    trans_thread = threading.Thread(target=_auto_translate, daemon=True)
    trans_thread.start()
    print(f"[startup] Auto-translation started for restructured volumes only ({len(TIER1_LANGS)} languages)")

    yield


app = FastAPI(title="R.P. Saraf Collected Works", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── API Routes ─────────────────────────────────────────────────────────────────

@app.get("/api/stats")
async def get_stats():
    if not _master_index:
        return {"error": "Index not built"}
    trans_files = sum(1 for _ in TRANSLATIONS_DIR.rglob("*.md")) if TRANSLATIONS_DIR.exists() else 0
    restructured_vols = _get_restructured_volumes()
    audio_files = sum(1 for _ in AUDIO_DIR.rglob("*.mp3")) if AUDIO_DIR.exists() else 0
    # Support both old (top-level) and new (statistics sub-key) index formats
    stats = _master_index.get("statistics", {})
    total_pages = _master_index.get("total_pages") or stats.get("total_pages", 0)
    # Compute total_pages from extracted metadata if not in index
    if not total_pages:
        total_pages = 0
        for vd in sorted(EXTRACTED_DIR.glob("vol-*/metadata.json")):
            try:
                total_pages += json.loads(vd.read_text(encoding="utf-8")).get("total_pages", 0)
            except Exception:
                pass
    return {
        "total_volumes": _master_index.get("total_volumes") or stats.get("total_volumes", len(_master_index.get("volumes", []))),
        "total_pages": total_pages,
        "total_words": _master_index.get("total_words") or stats.get("total_words", 0),
        "total_articles": stats.get("total_articles", 0),
        "total_paragraphs": len(_paragraphs) if _paragraphs else 0,
        "topics": list(_topics.keys()) if _topics else [],
        "translations_available": trans_files,
        "restructured_volumes": len(restructured_vols),
        "audio_files": audio_files,
        "ai_model": AI_MODEL,
    }


@app.get("/api/volumes")
async def list_volumes():
    if not _master_index:
        return {"volumes": []}
    vols = []
    for v in _master_index.get("volumes", []):
        vol_num = v["volume_number"]
        # Get total_pages from extracted metadata if not in index
        total_pages = v.get("total_pages", 0)
        if not total_pages:
            ext_meta = EXTRACTED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
            if ext_meta.exists():
                try:
                    total_pages = json.loads(ext_meta.read_text(encoding="utf-8")).get("total_pages", 0)
                except Exception:
                    pass
        # chapter_count: try 'chapters' (old) or 'articles' (new LLM index)
        chapter_count = len(v.get("chapters", v.get("articles", [])))
        entry = {
            "volume_number": vol_num,
            "total_pages": total_pages,
            "total_words": v.get("total_words", 0),
            "chapter_count": chapter_count,
            "total_articles": v.get("total_articles", chapter_count),
            "period": v.get("period", ""),
            "phase": v.get("phase", ""),
            "status": v.get("extraction_status", "extracted"),
            "restructured": False,
        }
        # Override with restructured metadata when available
        r_meta = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
        if r_meta.exists():
            try:
                rm = json.loads(r_meta.read_text(encoding="utf-8"))
                entry["total_words"] = rm.get("total_words", entry["total_words"])
                entry["chapter_count"] = len(rm.get("chapters", []))
                entry["total_pages"] = rm.get("total_pages", entry["total_pages"])
                entry["restructured"] = True
            except Exception:
                pass
        vols.append(entry)
    return {"volumes": vols}


@app.get("/api/volumes/{vol_num}")
async def get_volume(vol_num: int):
    # Prefer restructured if available
    r_meta = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
    if r_meta.exists():
        data = json.loads(r_meta.read_text(encoding="utf-8"))
        data["restructured"] = True
        return data
    vol_dir = EXTRACTED_DIR / f"vol-{vol_num:02d}"
    meta = vol_dir / "metadata.json"
    if not meta.exists():
        raise HTTPException(404, "Volume not found")
    data = json.loads(meta.read_text(encoding="utf-8"))
    data["restructured"] = False
    return data


@app.get("/api/volumes/{vol_num}/chapters/{ch_num}")
async def get_chapter(vol_num: int, ch_num: int):
    # Try restructured first
    r_meta_path = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
    if r_meta_path.exists():
        r_metadata = json.loads(r_meta_path.read_text(encoding="utf-8"))
        for ch in r_metadata.get("chapters", []):
            if ch["chapter_number"] == ch_num:
                ch_path = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / "chapters" / ch["filename"]
                if ch_path.exists():
                    return {
                        "chapter": ch,
                        "text": ch_path.read_text(encoding="utf-8"),
                        "restructured": True,
                    }

    # Fallback to original extracted
    vol_dir = EXTRACTED_DIR / f"vol-{vol_num:02d}"
    meta = vol_dir / "metadata.json"
    if not meta.exists():
        raise HTTPException(404)
    metadata = json.loads(meta.read_text(encoding="utf-8"))
    for ch in metadata.get("chapters", []):
        if ch["chapter_number"] == ch_num:
            ch_path = vol_dir / "chapters" / ch["filename"]
            if ch_path.exists():
                return {
                    "chapter": ch,
                    "text": ch_path.read_text(encoding="utf-8"),
                    "restructured": False,
                }
    raise HTTPException(404, "Chapter not found")


@app.get("/api/search")
async def search(q: str = Query(...), volume: Optional[int] = None, limit: int = 20):
    results = search_paragraphs(q, volume, limit)
    return {
        "query": q,
        "total": len(results),
        "results": [
            {
                "id": r["id"],
                "volume": r["volume"],
                "score": round(r["score"], 3),
                "snippet": extract_snippet(r["text"], q),
            }
            for r in results
        ],
    }


class QARequest(BaseModel):
    question: str
    volume: Optional[int] = None


@app.post("/api/qa")
async def ask_question(req: QARequest):
    # Find relevant passages
    passages = search_paragraphs(req.question, req.volume, limit=15)
    if not passages:
        return {"answer": "No relevant content found.", "sources": []}

    context = "\n\n---\n\n".join(
        f"[Volume {p['volume']}]: {p['text']}" for p in passages[:10]
    )

    answer = gemini_generate(
        prompt=f"Context from R.P. Saraf's works:\n\n{context}\n\n---\nQuestion: {req.question}",
        system=(
            "You are a scholarly assistant for the works of R.P. Saraf, an Indian philosopher "
            "known for writings on humanism, democracy, secularism, and Kashmir. "
            "Answer based ONLY on the provided passages. Cite volume numbers. "
            "If insufficient context, say so honestly."
        ),
    )

    return {
        "answer": answer,
        "sources": [
            {"volume": p["volume"], "snippet": p["text"][:200], "score": round(p["score"], 3)}
            for p in passages[:5]
        ],
    }


class TranslateRequest(BaseModel):
    text: str
    target_language: str


@app.post("/api/translate")
async def translate_text(req: TranslateRequest):
    lang = LANGUAGES.get(req.target_language)
    if not lang:
        raise HTTPException(400, f"Unsupported language: {req.target_language}")
    translated = gemini_generate(
        prompt=req.text,
        system=f"Translate the following English text to {lang['name']}. Output ONLY the translation.",
        temperature=0.2,
    )
    return {"translated": translated, "language": lang["name"]}


@app.get("/api/languages")
async def get_languages():
    return {
        "languages": [
            {"code": c, **info} for c, info in LANGUAGES.items()
        ]
    }


@app.post("/api/translations/start")
async def start_translations(
    background_tasks: BackgroundTasks,
    lang: str = Query(..., description="Language code"),
    volumes: str = Query("1,2,3,4,5,6,7,8,9,10,11,13", description="Comma-separated volume numbers"),
):
    lang_info = LANGUAGES.get(lang)
    if not lang_info:
        raise HTTPException(400, f"Unsupported: {lang}")

    vol_list = [int(v.strip()) for v in volumes.split(",") if v.strip()]
    import threading
    t = threading.Thread(
        target=run_translation_job,
        args=(lang, lang_info["name"], vol_list),
        daemon=True,
    )
    t.start()

    return {"status": "started", "language": lang, "volumes": vol_list}


@app.get("/api/translations/status")
async def get_translation_status():
    # Count actual files on disk per language (ground truth)
    on_disk = {}
    if TRANSLATIONS_DIR.exists():
        for lang_dir in sorted(TRANSLATIONS_DIR.iterdir()):
            if lang_dir.is_dir():
                lang_code = lang_dir.name
                total = 0
                vols = {}
                for vol_dir in sorted(lang_dir.iterdir()):
                    if vol_dir.is_dir():
                        count = len(list(vol_dir.glob("*.md")))
                        if count > 0:
                            vols[vol_dir.name] = count
                            total += count
                if total > 0:
                    on_disk[lang_code] = {"total": total, "volumes": vols}
    return {
        "jobs": _translation_status,
        "on_disk": on_disk,
        "stopped": _translation_stop.is_set(),
        "restructured_volumes": _get_restructured_volumes(),
    }


@app.post("/api/translations/stop")
async def stop_translations():
    """Stop all running background translations."""
    _translation_stop.set()
    for key, job in _translation_status.items():
        if job.get("status") == "running":
            job["status"] = "stopping"
    return {"status": "stopping", "message": "Translation stop signal sent. Running jobs will finish current chapter and stop."}


@app.post("/api/translations/resume")
async def resume_translations():
    """Clear the stop flag and restart auto-translation for restructured volumes.

    Priority strategy:
    - Phase 1: Vol 1 & 2 → ALL languages (subcontinent + world)
    - Phase 2: Vol 3+ → Subcontinent languages only
    - Skips volumes with inflated chapter counts (restructured > extracted)
    """
    _translation_stop.clear()
    # Reset status for stopped jobs so they can be re-queued
    for key, job in _translation_status.items():
        if job.get("status") in ("stopped", "stopping"):
            job["status"] = "queued"

    SUBCONTINENT_LANGS = [
        "hi", "ur", "bn", "te", "mr", "ta", "gu", "kn", "ml", "pa",
        "or", "as", "ks", "doi", "mai", "ne", "si",
    ]
    ALL_LANGS = list(LANGUAGES.keys())

    # Volumes to skip: restructured chapter count > extracted chapter count (inflated)
    SKIP_VOLUMES = set()
    for v in range(1, 14):
        ext_dir = EXTRACTED_DIR / f"vol-{v:02d}" / "chapters"
        rst_dir = RESTRUCTURED_DIR / f"vol-{v:02d}" / "chapters"
        if ext_dir.exists() and rst_dir.exists():
            ext_count = len(list(ext_dir.glob("*.md")))
            rst_count = len(list(rst_dir.glob("*.md")))
            if rst_count > ext_count:
                SKIP_VOLUMES.add(v)
                print(f"[translate] Skipping vol-{v:02d}: inflated restructured ({rst_count} > {ext_count} extracted)")

    def _get_vols_needed(lang_code: str, candidate_vols: list[int]) -> list[int]:
        """Return volumes that still need translation for this language."""
        needed = []
        for v in candidate_vols:
            if v in SKIP_VOLUMES:
                continue
            trans_dir = TRANSLATIONS_DIR / lang_code / f"vol-{v:02d}"
            rst_meta = RESTRUCTURED_DIR / f"vol-{v:02d}" / "metadata.json"
            if not rst_meta.exists():
                continue  # Not restructured yet
            # Check if already fully translated
            if trans_dir.exists():
                rst_metadata = json.loads(rst_meta.read_text(encoding="utf-8"))
                expected = len(rst_metadata.get("chapters", []))
                actual = len(list(trans_dir.glob("*.md")))
                if actual >= expected:
                    continue  # Already complete
            needed.append(v)
        return needed

    def _resume():
        restructured_vols = _get_restructured_volumes()

        # ── Phase 0: Vol 1 — ALL languages (TOP PRIORITY, redo) ──
        print("[translate] === Phase 0: Vol 1, ALL languages (TOP PRIORITY) ===")
        for lang_code in ALL_LANGS:
            if _translation_stop.is_set():
                return
            lang_info = LANGUAGES.get(lang_code)
            if not lang_info:
                continue
            vols_needed = _get_vols_needed(lang_code, [1])
            if vols_needed:
                print(f"[translate] Phase 0: {lang_info['name']} — vol 1")
                run_translation_job(lang_code, lang_info["name"], vols_needed)
                time.sleep(2)

        # ── Phase 1: Vol 2 — ALL languages ──
        print("[translate] === Phase 1: Vol 2, ALL languages ===")
        priority_vols = [v for v in [2] if v in restructured_vols]
        for lang_code in ALL_LANGS:
            if _translation_stop.is_set():
                return
            lang_info = LANGUAGES.get(lang_code)
            if not lang_info:
                continue
            vols_needed = _get_vols_needed(lang_code, priority_vols)
            if vols_needed:
                print(f"[translate] Phase 1: {lang_info['name']} — vols {vols_needed}")
                run_translation_job(lang_code, lang_info["name"], vols_needed)
                time.sleep(2)

        # ── Phase 2: Vol 3+ — Subcontinent languages only ──
        print("[translate] === Phase 2: Vol 3+, subcontinent languages only ===")
        later_vols = sorted([v for v in restructured_vols if v >= 3])
        for lang_code in SUBCONTINENT_LANGS:
            if _translation_stop.is_set():
                return
            lang_info = LANGUAGES.get(lang_code)
            if not lang_info:
                continue
            vols_needed = _get_vols_needed(lang_code, later_vols)
            if vols_needed:
                print(f"[translate] Phase 2: {lang_info['name']} — vols {vols_needed}")
                run_translation_job(lang_code, lang_info["name"], vols_needed)
                time.sleep(2)

        print("[translate] === All translation phases complete ===")

    t = threading.Thread(target=_resume, daemon=True)
    t.start()
    return {
        "status": "resumed",
        "message": "Translation resumed: Phase 1 (Vol 1-2, all languages) then Phase 2 (Vol 3+, subcontinent only). Skipping inflated volumes.",
        "skipped_volumes": sorted(SKIP_VOLUMES),
    }


@app.get("/api/translations/{lang_code}/{vol_num}")
async def get_translation(lang_code: str, vol_num: int):
    trans_dir = TRANSLATIONS_DIR / lang_code / f"vol-{vol_num:02d}"
    if not trans_dir.exists():
        raise HTTPException(404, "Translation not found")
    files = sorted(trans_dir.glob("*.md"))
    chapters = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        # Extract chapter number from filename (e.g. 001-slug.md → 1)
        m = re.match(r'^(\d+)', f.stem)
        ch_num = int(m.group(1)) if m else len(chapters) + 1
        chapters.append({
            "chapter_number": ch_num,
            "filename": f.name,
            "text": text,
            "word_count": len(text.split()),
        })
    return {"language": lang_code, "volume": vol_num, "chapters": chapters}


@app.get("/api/topics")
async def get_topics():
    if not _topics:
        return {"topics": {}}
    return {
        "topics": {
            k: {"paragraph_count": v["paragraph_count"], "keywords": v["keywords"]}
            for k, v in _topics.items()
        }
    }


class PresentationRequest(BaseModel):
    topic: str
    num_slides: int = 8


@app.post("/api/presentation")
async def generate_presentation(req: PresentationRequest):
    passages = search_paragraphs(req.topic, limit=15)
    context = "\n\n".join(p["text"][:500] for p in passages[:10])

    result = gemini_generate(
        prompt=(
            f"Create a {req.num_slides}-slide presentation on '{req.topic}' "
            f"based on R.P. Saraf's works.\n\nSource material:\n{context}\n\n"
            f"Return valid JSON with this structure: "
            f'{{"title": "...", "slides": [{{"title": "...", "content": "...", "bullet_points": ["..."]}}]}}'
        ),
        system="You create scholarly presentations. Return ONLY valid JSON.",
        temperature=0.5,
    )

    try:
        # Extract JSON from response
        json_match = re.search(r'\{.*\}', result, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
    except json.JSONDecodeError:
        pass

    return {"title": req.topic, "slides": [{"title": req.topic, "content": result, "bullet_points": []}]}


# ── Restructuring API ──────────────────────────────────────────────────────────

@app.post("/api/restructure/start")
async def start_restructure(
    volumes: str = Query("1,2,3,4,5,6,7,8,9,10,11,13", description="Comma-separated volume numbers"),
):
    vol_list = [int(v.strip()) for v in volumes.split(",") if v.strip()]
    t = threading.Thread(target=run_restructure_job, args=(vol_list,), daemon=True)
    t.start()
    return {"status": "started", "volumes": vol_list}


@app.post("/api/restructure/prioritize")
async def prioritize_restructure(
    volumes: str = Query(..., description="Comma-separated volume numbers to process next"),
):
    """Inject volumes into the priority queue so they're processed next by the running job."""
    vol_list = [int(v.strip()) for v in volumes.split(",") if v.strip()]
    _restructure_priority.extend(vol_list)
    return {"status": "queued", "priority_queue": list(_restructure_priority)}


@app.get("/api/restructure/status")
async def get_restructure_status():
    job = dict(_restructure_status.get("restructure", {}))

    # Build per-volume detail for ALL 13 volumes
    volume_details = []
    for v in range(1, 14):
        vname = f"vol-{v:02d}"
        ext_dir = EXTRACTED_DIR / vname
        rst_dir = RESTRUCTURED_DIR / vname
        ext_meta_path = ext_dir / "metadata.json"
        rst_meta_path = rst_dir / "metadata.json"

        detail = {
            "volume": v,
            "name": vname,
            "status": "pending",       # pending | restructuring | done | failed | not-extracted
            "extracted_chapters": 0,
            "restructured_chapters": 0,
            "extracted_words": 0,
            "restructured_words": 0,
            "has_chunks_cache": False,
            "chunks_cached": 0,
        }

        # Extracted info
        if ext_meta_path.exists():
            try:
                emeta = json.loads(ext_meta_path.read_text(encoding="utf-8"))
                detail["extracted_chapters"] = len(emeta.get("chapters", []))
                detail["extracted_words"] = emeta.get("total_words", 0)
            except Exception:
                pass
        else:
            detail["status"] = "not-extracted"
            volume_details.append(detail)
            continue

        # Restructured info
        if rst_meta_path.exists():
            try:
                rmeta = json.loads(rst_meta_path.read_text(encoding="utf-8"))
                detail["restructured_chapters"] = len(rmeta.get("chapters", []))
                detail["restructured_words"] = rmeta.get("total_words", 0)
                detail["status"] = "done"
            except Exception:
                detail["status"] = "done"
        elif (rst_dir / ".chunks").exists():
            # Has partial chunk cache — in progress or failed midway
            cached = list((rst_dir / ".chunks").glob("chunk-*.md"))
            detail["has_chunks_cache"] = True
            detail["chunks_cached"] = len(cached)
            detail["status"] = "partial"

        # Override with live job status if currently processing
        if job and job.get("status") in ("running", "retrying"):
            if job.get("current_volume") == v:
                detail["status"] = "restructuring"
                detail["current_chunk"] = job.get("current_chunk", 0)
                detail["total_chunks"] = job.get("total_chunks", 0)
            elif v in job.get("_failed", []) and detail["status"] != "done":
                detail["status"] = "failed"

        volume_details.append(detail)

    # Summary counts
    done_count = sum(1 for d in volume_details if d["status"] == "done")
    failed_count = sum(1 for d in volume_details if d["status"] == "failed")
    in_progress = sum(1 for d in volume_details if d["status"] == "restructuring")

    result = {
        "status": job.get("status", "idle") if job else "idle",
        "volumes": volume_details,
        "summary": {
            "total": 13,
            "done": done_count,
            "failed": failed_count,
            "in_progress": in_progress,
            "pending": 13 - done_count - failed_count - in_progress,
        },
    }

    # Include live job info if running
    if job:
        result["started"] = job.get("started")
        result["completed"] = job.get("completed")
        result["current_volume"] = job.get("current_volume")
        result["current_chunk"] = job.get("current_chunk", 0)
        result["total_chunks"] = job.get("total_chunks", 0)
        result["volumes_done"] = job.get("volumes_done", 0)
        result["volumes_total"] = job.get("volumes_total", 0)
        result["errors"] = job.get("errors", [])

    return result


# ── Audio API ──────────────────────────────────────────────────────────────────

@app.get("/api/audio/voices")
async def list_voices():
    """Return available TTS voices (male + female) for all languages."""
    voices = []
    for lang_code, info in TTS_LANG_VOICES.items():
        lang_info = LANGUAGES.get(lang_code, {})
        native = lang_info.get("native", info["name"])
        voices.append({
            "lang": lang_code,
            "voice": info["voice"],
            "name": info["name"],
            "native": native,
            "gender": "M",
            "default": lang_code == DEFAULT_TTS_LANG,
            "fallback": info.get("fallback", False),
        })
        # Add female voice if available
        female = TTS_FEMALE_VOICES.get(lang_code)
        if female:
            voices.append({
                "lang": lang_code,
                "voice": female["voice"],
                "name": female["name"],
                "native": native,
                "gender": "F",
                "default": False,
                "fallback": female.get("fallback", False),
            })
    return {"voices": voices, "default_lang": DEFAULT_TTS_LANG, "default_voice": DEFAULT_TTS_VOICE}


@app.post("/api/audio/generate/chapter")
async def generate_chapter_audio(
    vol: int = Query(...), ch: int = Query(...),
    lang: str = Query("en"), voice: str = Query(""),
    gender: str = Query("M")
):
    """Generate audio for a single chapter (on-demand). Supports translated chapters."""
    # Resolve voice from language + gender if not explicitly given
    if not voice:
        voice = _resolve_voice(lang, gender)
    out_path = _audio_path(vol, ch, lang, voice)
    if out_path.exists() and out_path.stat().st_size > 1000:
        return {"status": "ready", "url": f"/api/audio/file/{vol}/{ch}?lang={lang}&voice={voice}"}

    text, title = _get_chapter_text(vol, ch, lang)
    if not text:
        msg = "Translation not available" if lang != "en" else "Chapter not found"
        raise HTTPException(404, msg)

    # Generate in background thread
    job_key = f"audio-ch-{vol}-{ch}-{lang}-{voice}"
    if job_key in _audio_status and _audio_status[job_key].get("status") == "running":
        return {"status": "generating", "message": "Audio generation already in progress", "poll_key": job_key}

    _audio_status[job_key] = {"status": "running", "volume": vol, "chapter": ch, "lang": lang, "voice": voice}

    def _gen():
        try:
            _generate_audio_sync(text, out_path, voice, lang=lang)
            _audio_status[job_key]["status"] = "ready"
            _audio_status[job_key]["url"] = f"/api/audio/file/{vol}/{ch}?lang={lang}&voice={voice}"
            print(f"[audio] On-demand: vol {vol} ch {ch} lang={lang} done ({out_path.stat().st_size/1024:.0f}KB)")
        except Exception as e:
            _audio_status[job_key]["status"] = "error"
            _audio_status[job_key]["error"] = str(e)
            print(f"[audio] On-demand error: vol {vol} ch {ch} lang={lang}: {e}")

    t = threading.Thread(target=_gen, daemon=True)
    t.start()
    return {"status": "generating", "message": "Audio generation started", "poll_key": job_key}


@app.get("/api/audio/generate/status")
async def audio_generate_status(key: str = Query(...)):
    """Poll status of a single chapter audio generation."""
    info = _audio_status.get(key)
    if not info:
        return {"status": "unknown"}
    return info


@app.post("/api/audio/generate/volume")
async def generate_volume_audio(
    vol: int = Query(...), lang: str = Query("en"), voice: str = Query(""),
    gender: str = Query("M")
):
    """Start background generation of audio for an entire volume."""
    if not voice:
        voice = _resolve_voice(lang, gender)
    job_key = f"audio-{vol}-{lang}-{voice}"
    if job_key in _audio_status and _audio_status[job_key].get("status") == "running":
        return {"status": "already_running", "info": _audio_status[job_key]}

    t = threading.Thread(target=run_audio_job, args=(vol, lang, voice), daemon=True)
    t.start()
    return {"status": "started", "volume": vol, "voice": voice}


@app.get("/api/audio/status")
async def audio_bulk_status():
    """Get status of all audio generation jobs."""
    # Also check what's on disk
    on_disk = {}
    if AUDIO_DIR.exists():
        for vol_dir in sorted(AUDIO_DIR.iterdir()):
            if vol_dir.is_dir():
                vol_name = vol_dir.name  # e.g., vol-01
                for voice_dir in vol_dir.iterdir():
                    if voice_dir.is_dir():
                        mp3s = list(voice_dir.glob("*.mp3"))
                        if mp3s:
                            on_disk[f"{vol_name}/{voice_dir.name}"] = len(mp3s)
    return {"jobs": _audio_status, "on_disk": on_disk}


@app.get("/api/audio/file/{vol_num}/{ch_num}")
async def serve_audio_file(
    vol_num: int, ch_num: int,
    lang: str = Query("en"), voice: str = Query(""),
    gender: str = Query("M")
):
    """Serve an audio MP3 file."""
    if not voice:
        voice = _resolve_voice(lang, gender)
    path = _audio_path(vol_num, ch_num, lang, voice)
    if not path.exists():
        raise HTTPException(404, "Audio not generated yet")
    lang_label = TTS_LANG_VOICES.get(lang, {}).get("name", lang)
    return FileResponse(path, media_type="audio/mpeg", filename=f"vol{vol_num}-ch{ch_num}-{lang}.mp3")


@app.get("/api/audio/timing/{vol_num}/{ch_num}")
async def serve_audio_timing(
    vol_num: int, ch_num: int,
    lang: str = Query("en"), voice: str = Query(""),
    gender: str = Query("M")
):
    """Serve paragraph timing JSON for text-audio sync."""
    if not voice:
        voice = _resolve_voice(lang, gender)
    mp3_path = _audio_path(vol_num, ch_num, lang, voice)
    timing_path = mp3_path.with_suffix(".timing.json")
    if timing_path.exists():
        return JSONResponse(json.loads(timing_path.read_text(encoding="utf-8")))
    # No timing file — return empty so frontend uses fallback estimation
    return JSONResponse([])


@app.get("/api/audio/volume/{vol_num}/chapters")
async def list_volume_audio_chapters(vol_num: int, lang: str = Query("en"), voice: str = Query(DEFAULT_TTS_VOICE)):
    """List which chapters have audio available for a volume."""
    voice_slug = re.sub(r'[^a-zA-Z0-9-]', '', voice.lower())
    audio_vol_dir = AUDIO_DIR / f"vol-{vol_num:02d}" / lang / voice_slug
    available = []
    if audio_vol_dir.exists():
        for mp3 in sorted(audio_vol_dir.glob("chapter-*.mp3")):
            # Extract chapter number from filename
            m = re.search(r'chapter-(\d+)', mp3.name)
            if m:
                ch_num = int(m.group(1))
                available.append({
                    "chapter": ch_num,
                    "size_kb": round(mp3.stat().st_size / 1024),
                    "url": f"/api/audio/file/{vol_num}/{ch_num}?voice={voice}",
                })
    return {"volume": vol_num, "voice": voice, "chapters": available}


# ── Saved Content API ──────────────────────────────────────────────────────────

@app.get("/api/saved/summary/{vol_num}")
async def get_saved_summary(vol_num: int, regenerate: bool = False):
    """Get or generate volume summary."""
    cached = _saved_path("summaries", vol_num, f"vol-{vol_num:02d}.json")
    if cached.exists() and not regenerate:
        return json.loads(cached.read_text(encoding="utf-8"))
    return generate_volume_summary(vol_num)


@app.get("/api/saved/index/{vol_num}")
async def get_saved_index(vol_num: int, regenerate: bool = False):
    """Get or generate hierarchical index."""
    cached = _saved_path("indexes", vol_num, f"vol-{vol_num:02d}.json")
    if cached.exists() and not regenerate:
        return json.loads(cached.read_text(encoding="utf-8"))
    return generate_hierarchical_index(vol_num)


class SavePresentationRequest(BaseModel):
    title: str
    slides: list
    topic: str = ""
    notes: str = ""


@app.post("/api/saved/presentations")
async def save_presentation(req: SavePresentationRequest):
    """Save a presentation for later use/editing."""
    item_id = f"pres-{int(time.time())}"
    data = {"title": req.title, "slides": req.slides, "topic": req.topic, "notes": req.notes}
    _save_item("presentations", item_id, data)
    return {"id": item_id, **data}


@app.get("/api/saved/presentations")
async def list_presentations():
    """List all saved presentations."""
    return {"presentations": _list_saved("presentations")}


@app.get("/api/saved/presentations/{pres_id}")
async def get_presentation(pres_id: str):
    path = _saved_path("presentations", 0, f"{pres_id}.json")
    if not path.exists():
        raise HTTPException(404, "Presentation not found")
    return json.loads(path.read_text(encoding="utf-8"))


@app.put("/api/saved/presentations/{pres_id}")
async def update_presentation(pres_id: str, req: SavePresentationRequest):
    """Edit an existing saved presentation."""
    path = _saved_path("presentations", 0, f"{pres_id}.json")
    if not path.exists():
        raise HTTPException(404, "Presentation not found")
    data = {"title": req.title, "slides": req.slides, "topic": req.topic, "notes": req.notes}
    _save_item("presentations", pres_id, data)
    return {"id": pres_id, **data}


@app.delete("/api/saved/presentations/{pres_id}")
async def delete_presentation(pres_id: str):
    if _delete_item("presentations", pres_id):
        return {"deleted": True}
    raise HTTPException(404, "Presentation not found")


class SaveQARequest(BaseModel):
    question: str
    answer: str
    sources: list = []
    volume: Optional[int] = None
    notes: str = ""


@app.post("/api/saved/qa")
async def save_qa(req: SaveQARequest):
    """Save a Q&A exchange for later reference."""
    item_id = f"qa-{int(time.time())}"
    data = {"question": req.question, "answer": req.answer, "sources": req.sources,
            "volume": req.volume, "notes": req.notes}
    _save_item("qa", item_id, data)
    return {"id": item_id, **data}


@app.get("/api/saved/qa")
async def list_qa():
    return {"qa_items": _list_saved("qa")}


@app.delete("/api/saved/qa/{qa_id}")
async def delete_qa(qa_id: str):
    if _delete_item("qa", qa_id):
        return {"deleted": True}
    raise HTTPException(404)


@app.get("/api/saved/all")
async def get_all_saved():
    """Overview of all saved content."""
    summaries = {}
    indexes = {}
    for v in range(1, 14):
        s_path = _saved_path("summaries", v, f"vol-{v:02d}.json")
        i_path = _saved_path("indexes", v, f"vol-{v:02d}.json")
        if s_path.exists():
            summaries[v] = True
        if i_path.exists():
            indexes[v] = True
    return {
        "summaries": summaries,
        "indexes": indexes,
        "presentations_count": len(_list_saved("presentations")),
        "qa_count": len(_list_saved("qa")),
    }


# ── Public Access (Tunnel) ─────────────────────────────────────────────────────

import subprocess
import signal


@app.post("/api/tunnel/start")
async def start_tunnel():
    """Start a cloudflared tunnel for public access. Falls back to SSH tunnel info."""
    global _tunnel_process
    if _tunnel_process and _tunnel_process.poll() is None:
        return {"status": "already_running", "message": "Tunnel is already active. Check /api/tunnel/status"}

    # Try cloudflared first
    cf_bin = "cloudflared"
    local_cf = Path(__file__).parent / "cloudflared"
    if local_cf.is_file():
        cf_bin = str(local_cf)
    try:
        _tunnel_process = subprocess.Popen(
            [cf_bin, "tunnel", "--url", "http://localhost:8000", "--no-autoupdate"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        # Read stderr in background thread to find the URL
        import re as _re
        def _read_tunnel_stderr():
            global _tunnel_url
            try:
                for line in _tunnel_process.stderr:
                    m = _re.search(r'(https://[a-z0-9-]+\.trycloudflare\.com)', line)
                    if m:
                        _tunnel_url = m.group(1)
                        break
            except:
                pass
        _tunnel_url = None
        t = threading.Thread(target=_read_tunnel_stderr, daemon=True)
        t.start()
        t.join(timeout=35)
        if _tunnel_url:
            return {"status": "running", "url": _tunnel_url, "method": "cloudflared"}
        else:
            return {"status": "running", "url": "(URL pending — check /api/tunnel/status in a few seconds)", "method": "cloudflared"}
    except FileNotFoundError:
        _tunnel_process = None
        return {
            "status": "not_available",
            "message": "cloudflared not installed. Install it for free public access:",
            "install_commands": {
                "debian/ubuntu": "curl -fsSL https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb -o /tmp/cf.deb && sudo dpkg -i /tmp/cf.deb",
                "snap": "sudo snap install cloudflared",
                "binary": "curl -fsSL https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -o /usr/local/bin/cloudflared && chmod +x /usr/local/bin/cloudflared",
            },
            "alternative": "Or use SSH tunneling: ssh -R 80:localhost:8000 serveo.net",
        }


@app.post("/api/tunnel/stop")
async def stop_tunnel():
    """Stop the public access tunnel."""
    global _tunnel_process, _tunnel_url
    if _tunnel_process and _tunnel_process.poll() is None:
        _tunnel_process.terminate()
        try:
            _tunnel_process.wait(timeout=5)
        except:
            _tunnel_process.kill()
        _tunnel_process = None
        _tunnel_url = None
        return {"status": "stopped"}
    _tunnel_process = None
    _tunnel_url = None
    return {"status": "not_running"}


@app.get("/api/tunnel/status")
async def tunnel_status():
    """Check tunnel status."""
    global _tunnel_process, _tunnel_url
    if _tunnel_process and _tunnel_process.poll() is None:
        if _tunnel_url:
            return {"status": "running", "url": _tunnel_url, "method": "cloudflared"}
        return {"status": "running", "method": "cloudflared"}
    return {"status": "not_running"}


# ── Serve UI ───────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def serve_ui():
    html_path = STATIC_DIR / "index.html"
    if html_path.exists():
        return html_path.read_text(encoding="utf-8")
    return "<h1>UI not found. Place index.html in static/</h1>"


# Mount static files
STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
