#!/usr/bin/env python3
"""
Restructure Volume 12 chapters using Gemini LLM.
Cleans up raw PDF-extracted text into proper flowing markdown
while retaining ALL content. Processes each chapter individually.
"""

import json
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

WORKSPACE = Path(__file__).resolve().parent.parent
RESTRUCTURED_DIR = WORKSPACE / "restructured" / "vol-12"
CHAPTERS_DIR = RESTRUCTURED_DIR / "chapters"
CKPT_DIR = RESTRUCTURED_DIR / ".restructure_ckpt"

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
RESTRUCTURE_MODEL = "gemini-3-flash-preview"

# ── System prompt — same as app.py ─────────────────────────────────────────────

RESTRUCTURE_SYSTEM = """You are fixing the formatting of text extracted from a PDF book.

TASK:
1. Join lines within the same paragraph into flowing text (the PDF had ~65 chars per line breaks). Do NOT keep artificial line breaks within paragraphs.
2. Remove page header/footer lines like "collected works of r.p. saraf" or "the indian society" or standalone page numbers.
3. Fix broken sentences at page boundaries - where a sentence was cut mid-way and continues after a page header/break.
4. Mark the chapter/section title with ## (h2) and sub-section headings with ### (h3).
5. Preserve the author's numbered points (1., 2., 3...) and lettered sections ((A), (B), (a), (b)) as intentional structure.
6. Fix spaced-out headings like "F O R E W O R D" → "FOREWORD", "C H A P T E R  1" → "CHAPTER 1", etc.
7. Fix obvious OCR artifacts and broken words at line breaks (e.g., "devel-\\nopment" → "development").
8. Preserve all footnotes, references, dates and quotations exactly.

ABSOLUTE RULES:
- Keep EVERY word of actual content. Do NOT summarize, abbreviate, skip, or paraphrase anything.
- Only remove page headers/footers and stray page numbers.
- Output the fixed text ONLY. No commentary, no preamble.
- If input has N words of content, output must have approximately N words."""


# ── Gemini client ──────────────────────────────────────────────────────────────

def get_client():
    from google import genai
    return genai.Client(
        api_key=GOOGLE_API_KEY,
        http_options={"timeout": 180_000},
    )


def gemini_call(prompt: str, system: str, temperature: float = 0.1,
                max_tokens: int = 32768, retries: int = 6) -> str:
    from google.genai.types import GenerateContentConfig
    full_prompt = f"{system}\n\n{prompt}" if system else prompt

    for attempt in range(retries):
        try:
            client = get_client()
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
            wait = min(5 * (attempt + 1), 30)
            print(f"      API error attempt {attempt+1}/{retries}: {e}", flush=True)
            if attempt < retries - 1:
                print(f"      Retrying in {wait}s...", flush=True)
                time.sleep(wait)
            else:
                raise


# ── Chunking ───────────────────────────────────────────────────────────────────

def split_chunks(text: str, target_words: int = 3500, overlap_words: int = 50) -> list[str]:
    paragraphs = text.split('\n\n')
    chunks = []
    current_chunk = []
    current_words = 0

    for para in paragraphs:
        pw = len(para.split())
        if current_words > 0 and current_words + pw > target_words:
            chunks.append('\n\n'.join(current_chunk))
            if overlap_words > 0 and current_chunk:
                last = current_chunk[-1]
                current_chunk = [last]
                current_words = len(last.split())
            else:
                current_chunk = []
                current_words = 0
        current_chunk.append(para)
        current_words += pw

    if current_chunk:
        chunks.append('\n\n'.join(current_chunk))
    return chunks


def word_retention(original: str, output: str) -> float:
    orig_words = {w for w in original.lower().split() if len(w) > 2}
    out_words = {w for w in output.lower().split() if len(w) > 2}
    if not orig_words:
        return 1.0
    return len(orig_words & out_words) / len(orig_words)


def merge_chunks(chunks: list[str]) -> str:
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
            first_key = ' '.join(current_paras[0].split()[:20]).lower()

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


# ── Process one chapter ────────────────────────────────────────────────────────

def restructure_chunk(chunk: str, ch_title: str, idx: int, total: int) -> str:
    input_words = len(chunk.split())
    MIN_RETENTION = 0.80
    MAX_ATTEMPTS = 3

    prompt = f"""Fix the formatting of this text from "The Indian Society" by R.P. Saraf, chapter: {ch_title} ({input_words} words).
Join hard line breaks within paragraphs. Remove page headers/footers. Mark headings with ## and ###. Keep EVERY content word.

TEXT:
{chunk}"""

    best_result = None
    best_retention = 0.0

    for attempt in range(MAX_ATTEMPTS):
        temp = max(0.05, 0.1 - attempt * 0.02)
        if attempt > 0:
            this_prompt = f"""CRITICAL: You MUST preserve ALL content words. The previous attempt only retained {best_retention:.0%}.
Output ALL {input_words} content words. Only remove page headers/footers and fix formatting.

TEXT:
{chunk}"""
        else:
            this_prompt = prompt

        result = gemini_call(this_prompt, RESTRUCTURE_SYSTEM, temperature=temp).strip()
        output_words = len(result.split())
        retention = word_retention(chunk, result)

        if retention > best_retention:
            best_retention = retention
            best_result = result

        if retention >= MIN_RETENTION:
            if attempt > 0:
                print(f"      Retention OK on attempt {attempt+1}: {retention:.0%} ({output_words}w)", flush=True)
            break
        else:
            print(f"      Low retention {retention:.0%} ({input_words}→{output_words}w), attempt {attempt+1}/{MAX_ATTEMPTS}", flush=True)

    if best_retention < MIN_RETENTION:
        print(f"      WARNING: Best retention only {best_retention:.0%}", flush=True)

    return best_result


def process_chapter(filepath: Path, ch_title: str, ch_idx: int, total_chapters: int) -> bool:
    """Restructure a single chapter file."""
    ckpt_file = CKPT_DIR / filepath.name
    if ckpt_file.exists():
        print(f"  [{ch_idx+1}/{total_chapters}] {ch_title} — already done (cached), skipping", flush=True)
        return True

    raw = filepath.read_text(encoding="utf-8")
    raw_words = len(raw.split())
    print(f"  [{ch_idx+1}/{total_chapters}] {ch_title} ({raw_words:,} words)", flush=True)

    # For small chapters (<2500 words), process as single chunk
    if raw_words <= 2500:
        result = restructure_chunk(raw, ch_title, 0, 1)
        result_words = len(result.split())
        retention = word_retention(raw, result)
        print(f"    → {result_words:,}w, retention={retention:.0%}", flush=True)
    else:
        # Split into chunks (smaller chunks to avoid API timeouts)
        chunks = split_chunks(raw, target_words=2000)
        print(f"    Splitting into {len(chunks)} chunks...", flush=True)
        restructured_chunks = []
        for i, chunk in enumerate(chunks):
            cw = len(chunk.split())
            print(f"    Chunk {i+1}/{len(chunks)} ({cw}w)...", end=" ", flush=True)

            for chunk_attempt in range(3):
                try:
                    r = restructure_chunk(chunk, ch_title, i, len(chunks))
                    rw = len(r.split())
                    ret = word_retention(chunk, r)
                    print(f"→ {rw}w, retention={ret:.0%}", flush=True)
                    restructured_chunks.append(r)
                    break
                except Exception as e:
                    if chunk_attempt < 2:
                        wait = 60 * (chunk_attempt + 1)
                        print(f"\n      Chunk failed (attempt {chunk_attempt+1}/3), waiting {wait}s...", flush=True)
                        time.sleep(wait)
                    else:
                        print(f"\n      FAILED after 3 attempts: {e}", flush=True)
                        restructured_chunks.append(chunk)  # Keep raw as fallback
            time.sleep(1.5)  # Rate limit

        result = merge_chunks(restructured_chunks)
        result_words = len(result.split())
        retention = word_retention(raw, result)
        print(f"    Merged: {result_words:,}w, retention={retention:.0%}", flush=True)

    # Write the restructured content back
    filepath.write_text(result, encoding="utf-8")

    # Mark as done
    ckpt_file.write_text("done", encoding="utf-8")

    return True


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    print("=" * 70)
    print("RESTRUCTURING VOLUME 12: THE INDIAN SOCIETY")
    print("=" * 70)

    if not GOOGLE_API_KEY:
        print("ERROR: GOOGLE_API_KEY not set in .env")
        sys.exit(1)

    if not CHAPTERS_DIR.exists():
        print(f"ERROR: {CHAPTERS_DIR} not found")
        sys.exit(1)

    # Load metadata to get chapter titles
    meta_path = RESTRUCTURED_DIR / "metadata.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        chapters = meta.get("chapters", [])
    else:
        chapters = []

    # Build mapping of filename → title
    title_map = {}
    for ch in chapters:
        title_map[ch["filename"]] = ch["title"]

    # Get all chapter files sorted
    chapter_files = sorted(CHAPTERS_DIR.glob("*.md"))
    print(f"\nChapters to process: {len(chapter_files)}")

    # Create checkpoint dir
    CKPT_DIR.mkdir(parents=True, exist_ok=True)

    # Count already done
    already_done = sum(1 for f in chapter_files if (CKPT_DIR / f.name).exists())
    if already_done:
        print(f"Already restructured: {already_done}/{len(chapter_files)}")
    print()

    # Backup originals (once)
    backup_dir = RESTRUCTURED_DIR / ".raw_backup"
    if not backup_dir.exists():
        backup_dir.mkdir(parents=True)
        for f in chapter_files:
            (backup_dir / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
        print(f"Backed up {len(chapter_files)} original files to .raw_backup/\n")

    # Process each chapter
    success_count = 0
    for idx, cf in enumerate(chapter_files):
        title = title_map.get(cf.name, cf.stem.replace("-", " ").title())
        try:
            if process_chapter(cf, title, idx, len(chapter_files)):
                success_count += 1
        except Exception as e:
            print(f"  ERROR processing {cf.name}: {e}", flush=True)
            import traceback
            traceback.print_exc()
            # Continue with next chapter
            time.sleep(30)

    # Update metadata with new word counts
    print(f"\nUpdating metadata...")
    total_words = 0
    for ch in chapters:
        cf = CHAPTERS_DIR / ch["filename"]
        if cf.exists():
            wc = len(cf.read_text(encoding="utf-8").split())
            ch["word_count"] = wc
            total_words += wc

    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["total_words"] = total_words
        meta["chapters"] = chapters
        meta["restructured"] = True
        meta["restructured_by"] = "gemini-3-flash-preview"
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    # Also rebuild full-text.md from chapters
    full_text_parts = []
    for cf in chapter_files:
        full_text_parts.append(cf.read_text(encoding="utf-8"))
    full_text = "\n\n---\n\n".join(full_text_parts)
    (RESTRUCTURED_DIR / "full-text.md").write_text(full_text, encoding="utf-8")

    # Clean up checkpoints
    import shutil
    if CKPT_DIR.exists():
        shutil.rmtree(CKPT_DIR)

    print(f"\n{'=' * 70}")
    print(f"RESTRUCTURING COMPLETE")
    print(f"  Chapters: {success_count}/{len(chapter_files)}")
    print(f"  Total words: {total_words:,}")
    print(f"{'=' * 70}")


if __name__ == "__main__":
    main()
