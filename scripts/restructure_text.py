#!/usr/bin/env python3
"""
Restructure extracted text using Gemini 3.1 Pro Preview.

Phase 1: Regex cleanup — remove page headers/footers, stray page numbers
Phase 2: Gemini — fix line breaks at page boundaries, identify headings, restore paragraphs
Phase 3: Save restructured output with proper article/chapter structure

Usage:
    python scripts/restructure_text.py                  # Process all volumes
    python scripts/restructure_text.py --volume 2       # Process single volume
    python scripts/restructure_text.py --volume 2 --dry-run  # Preview only
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

WORKSPACE = Path(__file__).resolve().parent.parent
EXTRACTED_DIR = WORKSPACE / "extracted"
RESTRUCTURED_DIR = WORKSPACE / "restructured"
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
AI_MODEL = os.getenv("AI_MODEL", "gemini-3.1-pro-preview")

# ── Gemini Client ──────────────────────────────────────────────────────────────

_client = None

def get_client():
    global _client
    if _client is None:
        from google import genai
        _client = genai.Client(api_key=GOOGLE_API_KEY)
    return _client


def gemini_call(prompt: str, system: str = "", temperature: float = 0.1,
                max_tokens: int = 16384, retries: int = 3) -> str:
    """Call Gemini with retry logic."""
    from google.genai.types import GenerateContentConfig
    client = get_client()
    full_prompt = f"{system}\n\n{prompt}" if system else prompt

    for attempt in range(retries):
        try:
            response = client.models.generate_content(
                model=AI_MODEL,
                contents=full_prompt,
                config=GenerateContentConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                ),
            )
            return response.text
        except Exception as e:
            wait = 2 ** (attempt + 1) * 5
            print(f"    ⚠ API error (attempt {attempt+1}/{retries}): {e}")
            if attempt < retries - 1:
                print(f"    Waiting {wait}s before retry...")
                time.sleep(wait)
            else:
                raise


# ── Phase 1: Regex Pre-processing ─────────────────────────────────────────────

# Pattern to match page headers/footers like:
#   "collected works of r.p. saraf  iii"
#   "iv collected works of r.p. saraf"
#   "collected works of r.p. saraf, vol. ii  1"
#   "2 collected works of r.p. saraf, vol. ii"
#   "B Collected Works of R.P. Saraf, Vol. vii"
#   "Collected Works of R.P. Saraf, Vol. vii C"
#   "12  Collected Works of R.P. Saraf, Vol. X"

PAGE_HEADER_PATTERN = re.compile(
    r'^\s*'
    r'(?:[A-Z0-9]{1,4}\s+)?'                     # Optional leading page number/letter
    r'[Cc]ollected\s+[Ww]orks\s+'
    r'(?:of\s+[Rr]\.?\s*[Pp]\.?\s*[Ss]araf)?'    # "of R.P. Saraf" (optional)
    r'(?:\s*,?\s*[Vv]ol\.?\s*[IVXLCDM\d]+)?'     # Optional ", Vol. VII" or ", vol. 4"
    r'\s*'
    r'(?:[A-Z0-9]{1,6}|[ivxlcdm]{1,6})?'         # Optional trailing page number/letter
    r'\s*$',
    re.IGNORECASE | re.MULTILINE
)

# Pattern for standalone page numbers (Roman or Arabic) on their own line
# Only match if surrounded by blank lines (to avoid removing actual numbered content)
STANDALONE_PAGE_NUM = re.compile(
    r'(?<=\n\n)\s*(?:[ivxlcdm]{1,6}|\d{1,4})\s*(?=\n\n)',
    re.IGNORECASE
)

# Pattern for the markdown title line we added during extraction
TITLE_LINE = re.compile(r'^# R\.P\. Saraf Collected Works .* Volume \d+\s*$', re.MULTILINE)

# Pattern for the title-page block (COLLECTED\nWORKS\nOF\nR.P. SARAF...)
TITLE_BLOCK = re.compile(
    r'COLLECTED\s*\nWORKS\s*\nOF\s*\nR\.?P\.?\s*SARAF.*?(?=\n\n[A-Z])',
    re.DOTALL | re.IGNORECASE
)


def regex_cleanup(text: str, vol_num: int) -> str:
    """Phase 1: Remove page headers/footers and normalize whitespace."""
    # Remove the extraction-added title line
    text = TITLE_LINE.sub('', text)

    # Remove page header/footer lines
    lines = text.split('\n')
    cleaned_lines = []
    for line in lines:
        if PAGE_HEADER_PATTERN.match(line):
            # Replace with empty line to preserve paragraph boundaries
            cleaned_lines.append('')
        else:
            cleaned_lines.append(line)

    text = '\n'.join(cleaned_lines)

    # Collapse runs of 3+ blank lines down to 2
    text = re.sub(r'\n{4,}', '\n\n\n', text)

    return text.strip()


# ── Phase 2: Chunk + Gemini Restructure ────────────────────────────────────────

SYSTEM_PROMPT = """You are restoring the logical structure of text that was extracted from a printed PDF book. The extraction preserved every word correctly, but introduced formatting problems at page boundaries.

YOUR ONLY JOB: Fix the formatting/structure. Every single word from the input MUST appear in your output.

FORMATTING PROBLEMS TO FIX:
1. HARD LINE BREAKS: The PDF preserved column-width line breaks (about 60-70 characters per line). Lines within the same paragraph should be joined into one flowing paragraph. Do NOT keep these artificial line breaks.
2. BROKEN SENTENCES AT PAGE BOUNDARIES: Sometimes a sentence ends on one page and continues on the next page. These show up as a line that ends mid-sentence (no period), followed by a blank line, followed by the continuation. Join these into one flowing sentence.
3. BROKEN PARAGRAPHS: A paragraph may be split by a blank line where a page break was. If two text blocks are clearly the same paragraph (e.g., the first block ends without a period and the second begins with a lowercase word), merge them.

WHAT TO MARK AS HEADINGS:
- Article/essay TITLES (the main title of each article/essay): Mark with ## (h2)
- Section headings within an article (often ALL CAPS or with letter labels like (A), (B)): Mark with ### (h3)
- Sub-section headings: Mark with #### (h4)
- Publication dates/issue info like "Vol. 1, No. 1, November 2002": Keep on own line after title

ABSOLUTE RULES — VIOLATION IS FAILURE:
1. OUTPUT EVERY SINGLE WORD from the input. Do NOT skip, summarize, abbreviate, or omit ANY text.
2. Do NOT add any new words, commentary, or explanations.
3. Do NOT paraphrase or reword anything.
4. The author uses numbered points (1., 2., 3...) and lettered sections ((A), (B), (a), (b)...) — these are part of the content. Keep them exactly.
5. Include ALL frontmatter, forewords, publisher information, addresses, phone numbers, everything.
6. Output ONLY the restructured text. No preamble like "Here is the restructured text:".
7. If the input has N words, your output must have approximately N words (within 5%).

OUTPUT FORMAT:
- Clean markdown with ## for titles, ### for section headings, #### for sub-headings
- Flowing paragraphs (join the hard line breaks within each paragraph into one continuous block)
- One blank line between paragraphs
- Author's numbered/lettered points preserved exactly"""


def split_into_chunks(text: str, target_words: int = 6000, overlap_words: int = 100) -> list[str]:
    """Split text into chunks at paragraph boundaries, with small overlap for context."""
    paragraphs = text.split('\n\n')
    chunks = []
    current_chunk = []
    current_words = 0

    for para in paragraphs:
        para_words = len(para.split())

        # If adding this paragraph exceeds target, start new chunk
        if current_words > 0 and current_words + para_words > target_words:
            chunks.append('\n\n'.join(current_chunk))
            # Keep last paragraph as overlap for context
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


def restructure_chunk(chunk: str, vol_num: int, chunk_idx: int, total_chunks: int) -> str:
    """Send a chunk to Gemini for restructuring with word-count validation."""
    input_words = len(chunk.split())
    context_note = f"[Chunk {chunk_idx+1}/{total_chunks}, Volume {vol_num}. Input: {input_words} words. Your output MUST contain approximately {input_words} words.]"

    prompt = f"""{context_note}

Fix the formatting of this text. Join hard line breaks within paragraphs. Mark headings. Keep EVERY word.

---BEGIN TEXT---
{chunk}
---END TEXT---"""

    # First attempt
    result = gemini_call(
        prompt=prompt,
        system=SYSTEM_PROMPT,
        temperature=0.1,
        max_tokens=65536,
    )
    result = result.strip()

    # Validate word count — if we lost more than 25%, retry with stronger emphasis
    output_words = len(result.split())
    if output_words < input_words * 0.75:
        print(f"\n    ⚠ Word loss detected ({input_words}→{output_words}). Retrying with stronger prompt...", end=" ", flush=True)
        retry_prompt = f"""CRITICAL: Your previous attempt lost words. The input has {input_words} words. You MUST output ALL {input_words} words.

DO NOT SUMMARIZE. DO NOT SKIP ANY TEXT. Output EVERY SINGLE WORD from the input, just with fixed formatting.

---BEGIN TEXT---
{chunk}
---END TEXT---"""

        result = gemini_call(
            prompt=retry_prompt,
            system=SYSTEM_PROMPT,
            temperature=0.05,
            max_tokens=65536,
        )
        result = result.strip()
        output_words = len(result.split())

        # If still losing too much, just do minimal cleanup and return
        if output_words < input_words * 0.75:
            print(f"still losing ({output_words}w). Using regex-only cleanup.", flush=True)
            result = minimal_restructure(chunk)
            output_words = len(result.split())

    return result


def minimal_restructure(text: str) -> str:
    """Fallback: just merge line breaks within paragraphs using regex."""
    paragraphs = text.split('\n\n')
    cleaned = []
    for para in paragraphs:
        # Join lines within a paragraph (soft line breaks)
        merged = re.sub(r'\n(?!\n)', ' ', para.strip())
        # Clean up multiple spaces
        merged = re.sub(r'  +', ' ', merged)
        cleaned.append(merged.strip())
    return '\n\n'.join(p for p in cleaned if p)


# ── Phase 3: Identify Articles & Save ──────────────────────────────────────────

def identify_articles(restructured_text: str) -> list[dict]:
    """Parse the restructured text to find article boundaries (## headings)."""
    lines = restructured_text.split('\n')
    articles = []
    current_title = None
    current_lines = []
    current_start = 0

    for i, line in enumerate(lines):
        if line.startswith('## ') and not line.startswith('### '):
            # Save previous article
            if current_title is not None or current_lines:
                title = current_title or "Untitled Section"
                text = '\n'.join(current_lines).strip()
                if text:
                    articles.append({
                        "title": title,
                        "text": text,
                        "start_line": current_start,
                    })
            current_title = line[3:].strip()
            current_lines = [line]
            current_start = i
        else:
            current_lines.append(line)

    # Save last article
    if current_title is not None or current_lines:
        title = current_title or "Untitled Section"
        text = '\n'.join(current_lines).strip()
        if text:
            articles.append({
                "title": title,
                "text": text,
                "start_line": current_start,
            })

    return articles


def slugify(title: str) -> str:
    """Convert title to filename-safe slug."""
    s = title.lower().strip()
    s = re.sub(r'[^\w\s-]', '', s)
    s = re.sub(r'[\s_]+', '-', s)
    s = re.sub(r'-+', '-', s)
    s = s[:80].rstrip('-')
    return s or "untitled"


def save_volume(vol_num: int, articles: list[dict], full_text: str):
    """Save restructured volume."""
    vol_dir = RESTRUCTURED_DIR / f"vol-{vol_num:02d}"
    vol_dir.mkdir(parents=True, exist_ok=True)
    chapters_dir = vol_dir / "chapters"
    chapters_dir.mkdir(exist_ok=True)

    # Save full restructured text
    (vol_dir / "full-text.md").write_text(full_text, encoding="utf-8")

    # Save individual articles as chapters
    chapter_meta = []
    for idx, article in enumerate(articles):
        ch_num = idx + 1
        slug = slugify(article["title"])
        filename = f"{ch_num:03d}-{slug}.md"
        ch_path = chapters_dir / filename
        ch_path.write_text(article["text"], encoding="utf-8")

        chapter_meta.append({
            "chapter_number": ch_num,
            "title": article["title"],
            "filename": filename,
            "word_count": len(article["text"].split()),
        })

    # Save metadata
    orig_meta_path = EXTRACTED_DIR / f"vol-{vol_num:02d}" / "metadata.json"
    if orig_meta_path.exists():
        orig_meta = json.loads(orig_meta_path.read_text(encoding="utf-8"))
    else:
        orig_meta = {}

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
        json.dumps(metadata, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    return metadata


# ── Main Processing ────────────────────────────────────────────────────────────

def process_volume(vol_num: int, dry_run: bool = False) -> dict:
    """Process a single volume end-to-end."""
    vol_dir = EXTRACTED_DIR / f"vol-{vol_num:02d}"
    full_text_path = vol_dir / "full-text.md"

    if not full_text_path.exists():
        print(f"  ✗ No full-text.md found for volume {vol_num}")
        return {"status": "missing"}

    print(f"\n{'='*60}")
    print(f"  VOLUME {vol_num}")
    print(f"{'='*60}")

    # Read original text
    raw_text = full_text_path.read_text(encoding="utf-8")
    raw_words = len(raw_text.split())
    print(f"  Original: {raw_words:,} words, {len(raw_text):,} chars")

    # Phase 1: Regex cleanup
    print(f"  Phase 1: Regex cleanup (remove page headers/footers)...")
    cleaned = regex_cleanup(raw_text, vol_num)
    cleaned_words = len(cleaned.split())
    removed = raw_words - cleaned_words
    print(f"  Cleaned: {cleaned_words:,} words ({removed:,} header/footer words removed)")

    if dry_run:
        # Show a preview of what was cleaned
        chunks = split_into_chunks(cleaned, target_words=4000)
        print(f"  Would process {len(chunks)} chunks via Gemini")
        print(f"  First 500 chars of cleaned text:")
        print(f"  {cleaned[:500]}")
        return {"status": "dry-run", "chunks": len(chunks), "words": cleaned_words}

    # Check if already processed
    output_full = RESTRUCTURED_DIR / f"vol-{vol_num:02d}" / "full-text.md"
    if output_full.exists():
        existing = output_full.read_text(encoding="utf-8")
        if len(existing.split()) > cleaned_words * 0.7:
            print(f"  ✓ Already restructured ({len(existing.split()):,} words). Skipping.")
            print(f"    Delete {output_full} to re-process.")
            return {"status": "skipped"}

    # Phase 2: Gemini restructuring
    chunks = split_into_chunks(cleaned, target_words=4000)
    print(f"  Phase 2: Gemini restructuring ({len(chunks)} chunks)...")

    restructured_chunks = []
    total_in = 0
    total_out = 0
    for i, chunk in enumerate(chunks):
        chunk_words = len(chunk.split())
        total_in += chunk_words
        print(f"    Chunk {i+1}/{len(chunks)} ({chunk_words:,} words)...", end=" ", flush=True)

        result = restructure_chunk(chunk, vol_num, i, len(chunks))
        restructured_chunks.append(result)
        result_words = len(result.split())
        total_out += result_words
        ratio = result_words / chunk_words if chunk_words > 0 else 0
        indicator = "✓" if ratio > 0.85 else "△" if ratio > 0.7 else "✗"
        print(f"→ {result_words:,} words ({ratio:.0%}) {indicator}")

        # Rate limiting: 1.5 seconds between calls
        if i < len(chunks) - 1:
            time.sleep(1.5)

    overall_ratio = total_out / total_in if total_in > 0 else 0
    print(f"  Word preservation: {total_in:,} → {total_out:,} ({overall_ratio:.0%})")

    # Merge chunks, handling overlap
    full_restructured = merge_chunks(restructured_chunks)
    final_words = len(full_restructured.split())
    print(f"  Merged: {final_words:,} words")

    # Phase 3: Identify articles and save
    print(f"  Phase 3: Identifying articles and saving...")
    articles = identify_articles(full_restructured)
    print(f"  Found {len(articles)} articles/sections")

    if not articles:
        # If no ## headings found, treat entire text as one article
        articles = [{
            "title": f"Volume {vol_num} — Complete Text",
            "text": full_restructured,
            "start_line": 0,
        }]

    metadata = save_volume(vol_num, articles, full_restructured)
    print(f"  ✓ Saved to {RESTRUCTURED_DIR / f'vol-{vol_num:02d}'}")
    print(f"    {len(articles)} chapters, {final_words:,} words")

    return {
        "status": "completed",
        "original_words": raw_words,
        "cleaned_words": cleaned_words,
        "final_words": final_words,
        "chunks_processed": len(chunks),
        "articles_found": len(articles),
    }


def merge_chunks(chunks: list[str]) -> str:
    """Merge restructured chunks, removing overlap duplicates."""
    if not chunks:
        return ""
    if len(chunks) == 1:
        return chunks[0]

    merged = chunks[0]
    for i in range(1, len(chunks)):
        current = chunks[i]
        # Try to find overlap between end of merged and start of current
        # Use last 2 paragraphs of merged as overlap detection
        merged_paras = merged.split('\n\n')
        current_paras = current.split('\n\n')

        if len(merged_paras) >= 2 and len(current_paras) >= 2:
            # Check if first paragraph of current matches a late paragraph of merged
            overlap_found = False
            first_current_words = current_paras[0].split()[:20]  # First 20 words
            first_current_key = ' '.join(first_current_words).lower()

            for j in range(max(0, len(merged_paras) - 5), len(merged_paras)):
                merged_para_words = merged_paras[j].split()[:20]
                merged_para_key = ' '.join(merged_para_words).lower()

                if first_current_key and merged_para_key and first_current_key == merged_para_key:
                    # Found overlap — take merged up to this point, then all of current
                    merged = '\n\n'.join(merged_paras[:j]) + '\n\n' + current
                    overlap_found = True
                    break

            if not overlap_found:
                merged = merged + '\n\n' + current
        else:
            merged = merged + '\n\n' + current

    return merged


def main():
    parser = argparse.ArgumentParser(description="Restructure R.P. Saraf text using Gemini")
    parser.add_argument("--volume", "-v", type=int, help="Process single volume (1-13)")
    parser.add_argument("--dry-run", "-d", action="store_true", help="Preview only, no API calls")
    args = parser.parse_args()

    print("╔══════════════════════════════════════════════════════╗")
    print("║  R.P. Saraf — Text Structure Restoration            ║")
    print("║  Using Gemini 3.1 Pro Preview                       ║")
    print("╚══════════════════════════════════════════════════════╝")
    print(f"  Model: {AI_MODEL}")
    print(f"  Output: {RESTRUCTURED_DIR}")
    if args.dry_run:
        print(f"  Mode: DRY RUN (no API calls)")

    RESTRUCTURED_DIR.mkdir(exist_ok=True)
    results = {}

    if args.volume:
        volumes = [args.volume]
    else:
        volumes = [v for v in range(1, 14) if (EXTRACTED_DIR / f"vol-{v:02d}" / "full-text.md").exists()]

    total_start = time.time()
    for vol_num in volumes:
        try:
            result = process_volume(vol_num, dry_run=args.dry_run)
            results[vol_num] = result
        except Exception as e:
            print(f"  ✗ Error processing volume {vol_num}: {e}")
            results[vol_num] = {"status": "error", "error": str(e)}
            import traceback
            traceback.print_exc()

    elapsed = time.time() - total_start

    # Summary
    print(f"\n{'='*60}")
    print(f"  SUMMARY")
    print(f"{'='*60}")
    for vol, res in results.items():
        status = res.get("status", "unknown")
        if status == "completed":
            print(f"  Vol {vol:2d}: ✓ {res['articles_found']} articles, "
                  f"{res['final_words']:,} words ({res['chunks_processed']} chunks)")
        elif status == "skipped":
            print(f"  Vol {vol:2d}: ⊘ Already done")
        elif status == "dry-run":
            print(f"  Vol {vol:2d}: ◇ {res['chunks']} chunks, {res['words']:,} words")
        else:
            print(f"  Vol {vol:2d}: ✗ {status}")

    print(f"\n  Total time: {elapsed:.1f}s ({elapsed/60:.1f}m)")
    print(f"  Output: {RESTRUCTURED_DIR}")


if __name__ == "__main__":
    main()
