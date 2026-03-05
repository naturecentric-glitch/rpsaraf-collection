#!/usr/bin/env python3
"""
Process Volume 12 of R.P. Saraf Collected Works.

Steps:
1. Extract text from the 536-page PDF using PyMuPDF
2. Split into chapters based on the PDF TOC (from index PDF)
3. Save structured output to extracted/vol-12/ and restructured/vol-12/
4. Update the LLM index (articles-index.csv and articles-index.json)

PDF: pdfs/8. R.P. Saraf Collected Works_Vol. 12_Corrected.pdf (536 pages)
Index: /home/pawan/Documents/8. R.P. Saraf Collected Works_Vol. 12_Corrected.pdf (4 pages, TOC)
"""

import json
import os
import re
import shutil
import time
import csv
from pathlib import Path
from datetime import datetime

try:
    import fitz  # PyMuPDF
except ImportError:
    print("ERROR: PyMuPDF (fitz) not installed. Run: pip install PyMuPDF")
    exit(1)

BASE = Path("/home/pawan/Documents/rpsaraf-collection")
PDF_PATH = BASE / "pdfs" / "8. R.P. Saraf Collected Works_Vol. 12_Corrected.pdf"
EXTRACTED_DIR = BASE / "extracted" / "vol-12"
RESTRUCTURED_DIR = BASE / "restructured" / "vol-12"
INDEX_DIR = BASE / "index"

# ── Table of Contents from the Index PDF ──────────────────────────
# Page numbers are PDF page numbers (1-indexed).
# The TOC shows logical page numbers; actual PDF pages have offset.
# We'll detect the offset by finding the Foreword header.

TOC_ENTRIES = [
    {"title": "Foreword", "start_page": 3, "end_page": 20},
    {"title": "Postscript 1: An Attempt to Understand Change and Development in Human Society",
     "start_page": 21, "end_page": 48},
    {"title": "Postscript 2: Question of Distinguishing Right from Wrong",
     "start_page": 49, "end_page": 52},
    {"title": "Preface: What It Says and How It Says", "start_page": 53, "end_page": 71},
    {"title": "Chapter 1: The Historical Perspective", "start_page": 72, "end_page": 91},
    {"title": "Chapter 2: The Origin and Development of the Process of Life",
     "start_page": 92, "end_page": 106},
    {"title": "Chapter 3: The Geo-Political Moulding of Our Homeland",
     "start_page": 107, "end_page": 127},
    {"title": "Chapter 4: The Different Stages of the Development of Indian Society",
     "start_page": 128, "end_page": 134},
    {"title": "Chapter 5: The Primitive Communist Society in India: 400000 to 3000 B.C.",
     "start_page": 135, "end_page": 163},
    {"title": "Chapter 6: The Slave-owning Society in India: 3000 to 542 B.C.",
     "start_page": 164, "end_page": 204},
    {"title": "Chapter 7: The Feudal Society in India: 542 B.C. to 1757 A.D.",
     "start_page": 205, "end_page": 264},
    {"title": "Chapter 8: The Colonial and Semifeudal Society in India: 1757 to 1947",
     "start_page": 265, "end_page": 368},
    {"title": "Chapter 9: The History of Indian Polity (the Statecraft)",
     "start_page": 369, "end_page": 392},
    {"title": "Chapter 10: The Process of Two Fundamentally Different Class Cultures in India",
     "start_page": 393, "end_page": 400},
    {"title": "Chapter 11: The True Face of the Exploiting Class Culture in Various Aspects of Social Life",
     "start_page": 401, "end_page": 480},
    {"title": "Chapter 12: The History of Philosophy in India",
     "start_page": 481, "end_page": 493},
    {"title": "Chapter 13: An Explanatory Note on Certain Questions Arising out of Our Study",
     "start_page": 494, "end_page": 514},
    {"title": "Chapter 14: What Lessons does the Indian History Teach Us?",
     "start_page": 515, "end_page": 523},
    {"title": "Appendix 1: The Communist Party of India's Memorandum to the Cabinet Mission",
     "start_page": 524, "end_page": 527},
    {"title": "Appendix 2: The Prime Minister's Letter of Instructions to Lord Mountbatten",
     "start_page": 528, "end_page": 530},
    {"title": "Appendix 3: Various Viewpoints", "start_page": 531, "end_page": 536},
]


def slugify(text, max_len=80):
    """Convert title to filename-friendly slug."""
    slug = text.lower()
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)
    slug = re.sub(r'[\s]+', '-', slug).strip('-')
    return slug[:max_len]


def detect_page_offset(doc):
    """
    Detect the offset between logical page numbers (from TOC)
    and PDF page indices (0-based).
    
    The TOC says Foreword starts at page 3. We look for the
    "FOREWORD" text in the first 10 pages to find the offset.
    """
    for i in range(min(15, len(doc))):
        text = doc[i].get_text()
        if re.search(r'F\s*O\s*R\s*E\s*W\s*O\s*R\s*D', text):
            # This PDF page index corresponds to logical page 3
            offset = i - 2  # logical page 3 → 0-based index (3-1=2), offset = i - 2
            print(f"  Detected page offset: {offset} (Foreword at PDF index {i}, logical page 3)")
            return offset
    
    # Fallback: assume no offset (first page is page 1)
    print("  WARNING: Could not detect offset, assuming 0")
    return 0


def extract_chapter_text(doc, start_page, end_page, offset):
    """Extract text for a range of logical pages."""
    texts = []
    for logical_page in range(start_page, end_page + 1):
        pdf_idx = logical_page - 1 + offset
        if 0 <= pdf_idx < len(doc):
            page_text = doc[pdf_idx].get_text()
            # Clean page numbers and headers
            # Remove "Collected Works of R.P. Saraf, Vol. XII" header/footer
            page_text = re.sub(
                r'(?:Collected Works of R\.P\. Saraf,? Vol\.?\s*(?:XII|12))\s*\d*',
                '', page_text
            )
            page_text = re.sub(r'^\d+\s*$', '', page_text, flags=re.MULTILINE)
            texts.append(page_text.strip())
    return '\n\n'.join(texts)


def main():
    print("=" * 70)
    print("PROCESSING VOLUME 12: THE INDIAN SOCIETY")
    print("=" * 70)

    if not PDF_PATH.exists():
        print(f"ERROR: PDF not found at {PDF_PATH}")
        return

    # ── Phase 1: Extract text from PDF ──────────────────────────────
    print(f"\n[Phase 1] Extracting text from PDF ({PDF_PATH.name})...")
    doc = fitz.open(str(PDF_PATH))
    total_pages = len(doc)
    print(f"  Total pages: {total_pages}")

    # Detect page offset
    offset = detect_page_offset(doc)

    # ── Phase 2: Extract all pages for full-text and pages.json ─────
    print("\n[Phase 2] Extracting all pages...")
    pages_data = []
    full_text_parts = []
    total_words = 0

    for i in range(total_pages):
        text = doc[i].get_text().strip()
        wc = len(text.split())
        total_words += wc
        pages_data.append({
            "page_number": i + 1,
            "text": text,
            "word_count": wc,
        })
        full_text_parts.append(text)

    print(f"  Extracted {total_pages} pages, {total_words:,} words total")

    # Save extracted data
    EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)
    (EXTRACTED_DIR / "chapters").mkdir(exist_ok=True)

    full_text = "\n\n".join(full_text_parts)
    (EXTRACTED_DIR / "full-text.md").write_text(
        f"# R.P. Saraf Collected Works — Volume 12\n\n{full_text}",
        encoding="utf-8"
    )
    (EXTRACTED_DIR / "pages.json").write_text(
        json.dumps(pages_data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )
    print(f"  Saved full-text.md and pages.json to extracted/vol-12/")

    # ── Phase 3: Split into chapters using TOC ──────────────────────
    print(f"\n[Phase 3] Splitting into {len(TOC_ENTRIES)} chapters/sections...")

    # Backup existing restructured dir
    if RESTRUCTURED_DIR.exists():
        backup_name = f"vol-12-backup-{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        backup_path = BASE / "restructured" / backup_name
        shutil.copytree(RESTRUCTURED_DIR, backup_path)
        print(f"  Backed up existing to {backup_name}")
        shutil.rmtree(RESTRUCTURED_DIR)

    RESTRUCTURED_DIR.mkdir(parents=True, exist_ok=True)
    chapters_dir = RESTRUCTURED_DIR / "chapters"
    chapters_dir.mkdir(exist_ok=True)

    chapter_metadata = []
    extracted_chapters = []

    for idx, entry in enumerate(TOC_ENTRIES):
        ch_num = idx + 1
        title = entry["title"]
        start = entry["start_page"]
        end = entry["end_page"]

        text = extract_chapter_text(doc, start, end, offset)
        wc = len(text.split())

        # Create filename
        filename = f"{ch_num:03d}-{slugify(title)}.md"

        # Write chapter file
        md_content = f"# {title}\n\n{text}"
        (chapters_dir / filename).write_text(md_content, encoding="utf-8")

        # Also save to extracted
        ext_filename = f"{ch_num:02d}-{slugify(title)}.md"
        (EXTRACTED_DIR / "chapters" / ext_filename).write_text(md_content, encoding="utf-8")

        chapter_metadata.append({
            "chapter_number": ch_num,
            "title": title,
            "filename": filename,
            "word_count": wc,
        })

        extracted_chapters.append({
            "chapter_number": ch_num,
            "title": title,
            "start_page": start,
            "end_page": end,
            "word_count": wc,
            "filename": ext_filename,
        })

        print(f"  Ch {ch_num:2d}: [{wc:6,} words] {title[:70]}")

    doc.close()

    # ── Phase 4: Save metadata ──────────────────────────────────────
    print("\n[Phase 4] Saving metadata...")

    total_restructured_words = sum(c["word_count"] for c in chapter_metadata)

    restructured_meta = {
        "volume_number": 12,
        "total_pages": total_pages,
        "total_words": total_restructured_words,
        "total_articles": len(chapter_metadata),
        "chapters": chapter_metadata,
        "source": "pdf-toc-extraction",
        "extraction_date": datetime.now().isoformat(),
        "pdf_file": PDF_PATH.name,
        "extraction_status": "restructured",
    }

    (RESTRUCTURED_DIR / "metadata.json").write_text(
        json.dumps(restructured_meta, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    # Also save full-text.md in restructured
    (RESTRUCTURED_DIR / "full-text.md").write_text(
        f"# R.P. Saraf Collected Works — Volume 12\n\n{full_text}",
        encoding="utf-8"
    )

    # Update extracted metadata
    extracted_meta = {
        "volume_number": 12,
        "filename": PDF_PATH.name,
        "total_pages": total_pages,
        "total_words": total_words,
        "chapters": extracted_chapters,
        "extraction_engine": "pymupdf",
        "extraction_status": "success",
    }

    (EXTRACTED_DIR / "metadata.json").write_text(
        json.dumps(extracted_meta, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"  Saved metadata: {len(chapter_metadata)} chapters, {total_restructured_words:,} words")

    # ── Phase 5: LLM-classify Vol-12 articles ───────────────────────
    print("\n[Phase 5] Classifying Vol-12 articles via LLM...")

    try:
        from google import genai

        # Load API key
        env_path = BASE / ".env"
        api_key = ""
        if env_path.exists():
            for line in env_path.read_text().splitlines():
                if line.startswith("GOOGLE_API_KEY="):
                    api_key = line.split("=", 1)[1].strip()
                    break

        if not api_key:
            print("  WARNING: No API key found, skipping LLM classification")
            return

        client = genai.Client(api_key=api_key)
        MODEL = "gemini-3-flash-preview"

        TOPIC_TAXONOMY = {
            "jammu-kashmir": "Jammu & Kashmir",
            "indian-political-economy": "Indian Political Economy",
            "agriculture": "Agriculture & Farming",
            "labour-workers": "Labour & Workers' Movement",
            "us-imperialism": "US Imperialism & Superpowerism",
            "soviet-russian-imperialism": "Soviet/Russian Social Imperialism",
            "china": "China & Chinese Politics",
            "indo-pak-relations": "India-Pakistan Relations",
            "communist-movement-india": "Indian Communist Movement",
            "party-organization": "Party Organization & Documents",
            "marxism-leninism-theory": "Marxism-Leninism & Revolutionary Theory",
            "nature-human-centric": "Nature-Human Centric Viewpoint",
            "environment-climate": "Environment & Climate",
            "world-affairs": "World Affairs & Geopolitics",
            "indian-democracy-politics": "Indian Democracy & Domestic Politics",
            "social-issues": "Social Issues",
            "punjab": "Punjab",
            "northeast-india": "Northeast India",
            "terrorism-security": "Terrorism & Security",
            "indian-society-analysis": "Indian Society Analysis",
            "energy-infrastructure": "Energy & Infrastructure",
        }

        TOPICS_LIST = "\n".join(f"  - {tid}: {desc}" for tid, desc in TOPIC_TAXONOMY.items())

        SYSTEM_PROMPT = f"""You are an expert librarian indexing the Collected Works of R.P. Saraf.
Volume 12 is a single book: "The Indian Society—a Process of People's Revolutionary Struggle through the Ages"
written in 1974. It covers pre-1947 Indian history through a Marxist-Leninist lens.

TOPIC TAXONOMY (assign 1-4 most relevant topics from these IDs):
{TOPICS_LIST}

Return ONLY valid JSON, no markdown fences."""

        # Process in batches of 5
        BATCH_SIZE = 5
        llm_results = {}

        for batch_start in range(0, len(chapter_metadata), BATCH_SIZE):
            batch = chapter_metadata[batch_start:batch_start + BATCH_SIZE]
            articles_text = []

            for ch in batch:
                ch_path = chapters_dir / ch["filename"]
                text = ch_path.read_text(encoding="utf-8")[:2000]
                article_id = f"v12-c{ch['chapter_number']:03d}"
                articles_text.append(
                    f"--- ARTICLE ---\n"
                    f"Article ID: {article_id}\n"
                    f"Volume: 12 (Period: 1974, book published April 1974)\n"
                    f"Title: {ch['title']}\n"
                    f"Word count: {ch['word_count']}\n"
                    f"Opening text:\n{text}\n"
                )

            prompt = (
                f"Analyze the following {len(batch)} articles and return a JSON array.\n"
                f"Each object must have:\n"
                f'  "article_id": string,\n'
                f'  "topics": array of 1-4 topic ID strings,\n'
                f'  "date": string like "April 1974" or "1974" or "",\n'
                f'  "summary": string (2-3 sentences, ~80 words),\n'
                f'  "key_themes": array of 3-6 theme phrases\n\n'
                + "\n".join(articles_text)
                + "\n\nReturn ONLY the JSON array."
            )

            for attempt in range(3):
                try:
                    response = client.models.generate_content(
                        model=MODEL,
                        contents=prompt,
                        config={
                            "system_instruction": SYSTEM_PROMPT,
                            "temperature": 0.1,
                            "response_mime_type": "application/json",
                        },
                    )
                    items = json.loads(response.text.strip())
                    for item in items:
                        aid = item.get("article_id", "")
                        if aid:
                            llm_results[aid] = item
                    print(f"  Batch {batch_start // BATCH_SIZE + 1}: {len(items)} classified ✓")
                    break
                except Exception as e:
                    print(f"  Batch {batch_start // BATCH_SIZE + 1} attempt {attempt + 1} error: {e}")
                    time.sleep(5)

            time.sleep(1)

        print(f"  LLM classified: {len(llm_results)}/{len(chapter_metadata)} articles")

        # ── Phase 6: Update CSV and JSON indexes ───────────────────
        print("\n[Phase 6] Updating article indexes...")

        # Read existing CSV
        csv_path = INDEX_DIR / "articles-index.csv"
        json_path = INDEX_DIR / "articles-index.json"

        existing_rows = []
        if csv_path.exists():
            with open(csv_path, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Remove old vol-12 entries
                    if row.get("volume") != "12":
                        existing_rows.append(row)

        # Add new vol-12 entries
        new_rows = []
        for ch in chapter_metadata:
            article_id = f"v12-c{ch['chapter_number']:03d}"
            llm = llm_results.get(article_id, {})
            topics = [t for t in llm.get("topics", []) if t in TOPIC_TAXONOMY]

            new_rows.append({
                "article_id": article_id,
                "volume": "12",
                "chapter": str(ch["chapter_number"]),
                "title": ch["title"],
                "date": llm.get("date", "1974"),
                "word_count": str(ch["word_count"]),
                "topics": "; ".join(topics),
                "key_themes": "; ".join(llm.get("key_themes", [])),
                "summary": llm.get("summary", ""),
                "volume_period": "1974",
                "volume_phase": "Revolutionary Phase (Historical Study)",
                "file_path": f"restructured/vol-12/chapters/{ch['filename']}",
            })

        all_rows = existing_rows + new_rows

        # Write updated CSV
        fieldnames = [
            "article_id", "volume", "chapter", "title", "date",
            "word_count", "topics", "key_themes", "summary",
            "volume_period", "volume_phase", "file_path",
        ]
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_rows)

        print(f"  Updated CSV: {len(all_rows)} total rows ({len(new_rows)} new for vol-12)")

        # Update JSON index
        if json_path.exists():
            with open(json_path) as f:
                index_json = json.load(f)
        else:
            index_json = {"articles": []}

        # Remove old vol-12 entries
        index_json["articles"] = [a for a in index_json["articles"] if a.get("volume") != 12]

        # Add new vol-12 entries
        for ch in chapter_metadata:
            article_id = f"v12-c{ch['chapter_number']:03d}"
            llm = llm_results.get(article_id, {})
            topics = [t for t in llm.get("topics", []) if t in TOPIC_TAXONOMY]

            index_json["articles"].append({
                "id": article_id,
                "volume": 12,
                "chapter": ch["chapter_number"],
                "title": ch["title"],
                "date": llm.get("date", "1974"),
                "word_count": ch["word_count"],
                "topics": topics,
                "key_themes": llm.get("key_themes", []),
                "summary": llm.get("summary", ""),
                "volume_period": "1974",
                "volume_phase": "Revolutionary Phase (Historical Study)",
                "file_path": f"restructured/vol-12/chapters/{ch['filename']}",
            })

        # Update statistics
        index_json["statistics"] = {
            "total_articles": len(index_json["articles"]),
            "total_words": sum(a.get("word_count", 0) for a in index_json["articles"]),
            "articles_with_dates": sum(1 for a in index_json["articles"] if a.get("date")),
            "articles_with_topics": sum(1 for a in index_json["articles"] if a.get("topics")),
        }

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(index_json, f, indent=2, ensure_ascii=False)

        print(f"  Updated JSON: {len(index_json['articles'])} total articles")

    except ImportError:
        print("  WARNING: google-genai not available, skipping LLM classification")
    except Exception as e:
        print(f"  ERROR in LLM classification: {e}")
        import traceback
        traceback.print_exc()

    # ── Summary ─────────────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("VOLUME 12 PROCESSING COMPLETE")
    print(f"  PDF: {PDF_PATH.name} ({total_pages} pages)")
    print(f"  Extracted: {EXTRACTED_DIR}")
    print(f"  Restructured: {RESTRUCTURED_DIR}")
    print(f"  Chapters: {len(chapter_metadata)}")
    print(f"  Total words: {total_restructured_words:,}")
    print("=" * 70)


if __name__ == "__main__":
    main()
