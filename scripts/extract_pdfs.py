"""
R.P. Saraf Collected Works — PDF Extraction Pipeline
Extracts text from all 13 volumes, preserving structure.
"""

import json
import os
import re
import sys
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional

# Try PyMuPDF first (best quality), fall back to pdftotext
try:
    import fitz  # PyMuPDF
    PDF_ENGINE = "pymupdf"
except ImportError:
    PDF_ENGINE = "pdftotext_cli"

WORKSPACE = Path(__file__).resolve().parent.parent
PDF_DIR = WORKSPACE / "pdfs"
OUTPUT_DIR = WORKSPACE / "extracted"


@dataclass
class PageContent:
    page_number: int
    text: str
    word_count: int = 0


@dataclass
class Chapter:
    chapter_number: int
    title: str
    start_page: int
    end_page: int
    text: str = ""
    word_count: int = 0


@dataclass
class VolumeMetadata:
    volume_number: int
    filename: str
    total_pages: int = 0
    total_words: int = 0
    chapters: list = field(default_factory=list)
    extraction_engine: str = ""
    extraction_status: str = "pending"


# Ordered list of PDF files mapped to volume numbers
VOLUME_MAP = {
    1: "1. R.P. Saraf Collected Works, Vol. 1, English.pdf",
    2: "2. R.P. Saraf Collected Works, Vol. 2, English.pdf",
    3: "3. R.P. Saraf Collected Works, Vol. 3, English.pdf",
    4: "4. R.P. Saraf Collected Works, Vol. 4, English.pdf",
    5: "5. R.P. Saraf Collected Works, Vol. 5, English.pdf",
    6: "R.P. Saraf Collected Works, Vol. 6.pdf",
    7: "R.P. Saraf Collected Works, Vol. 7.pdf",
    8: "R.P. Saraf Collected Works_ Vol. 8.pdf",
    9: "R.P. Saraf Collected Works_ Vol. 9.pdf",
    10: "R.P. Saraf Collected Works_ Vol. 10_Full&Final.pdf",
    11: "R.P. Saraf Collected Works_ Vol. 11_Full&Final.pdf",
    12: "1. Cover_R.P. Saraf Collected Works_ Vol. 12.pdf",
    13: "R.P. Saraf Collected Works_ Vol. 13_withCover.pdf",
}


def extract_with_pymupdf(pdf_path: Path) -> list[PageContent]:
    """Extract text from PDF using PyMuPDF (fitz)."""
    import fitz
    doc = fitz.open(str(pdf_path))
    pages = []
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        text = page.get_text("text")
        pages.append(PageContent(
            page_number=page_num + 1,
            text=text.strip(),
            word_count=len(text.split())
        ))
    doc.close()
    return pages


def extract_with_pdftotext(pdf_path: Path) -> list[PageContent]:
    """Extract text from PDF using pdftotext CLI (poppler)."""
    import subprocess
    import tempfile

    pages = []
    # First get page count
    result = subprocess.run(
        ["pdfinfo", str(pdf_path)],
        capture_output=True, text=True
    )
    total_pages = 0
    for line in result.stdout.split("\n"):
        if line.startswith("Pages:"):
            total_pages = int(line.split(":")[1].strip())
            break

    # Extract each page separately for page-level granularity
    for page_num in range(1, total_pages + 1):
        result = subprocess.run(
            ["pdftotext", "-f", str(page_num), "-l", str(page_num),
             "-layout", str(pdf_path), "-"],
            capture_output=True, text=True
        )
        text = result.stdout.strip()
        pages.append(PageContent(
            page_number=page_num,
            text=text,
            word_count=len(text.split())
        ))

    return pages


def detect_chapters(pages: list[PageContent]) -> list[Chapter]:
    """
    Heuristic chapter detection based on common patterns:
    - Lines starting with 'Chapter', 'CHAPTER', roman numerals
    - All-caps lines that look like titles
    - Numbered sections
    """
    chapters = []
    current_chapter = None
    chapter_num = 0

    # Common chapter heading patterns
    chapter_patterns = [
        re.compile(r'^(?:CHAPTER|Chapter)\s+(\d+|[IVXLC]+)', re.MULTILINE),
        re.compile(r'^(?:PART|Part)\s+(\d+|[IVXLC]+)', re.MULTILINE),
        re.compile(r'^(\d+)\.\s+[A-Z]', re.MULTILINE),
        re.compile(r'^[A-Z][A-Z\s]{10,}$', re.MULTILINE),  # All-caps titles
    ]

    full_text = "\n\n".join(f"[PAGE {p.page_number}]\n{p.text}" for p in pages)

    # Try to find chapter boundaries
    for page in pages:
        for pattern in chapter_patterns:
            matches = pattern.findall(page.text)
            if matches:
                # Found a potential chapter start
                if current_chapter:
                    current_chapter.end_page = page.page_number - 1
                    current_chapter.word_count = len(current_chapter.text.split())
                    chapters.append(current_chapter)

                chapter_num += 1
                # Try to extract title (first substantial line on the page)
                lines = [l.strip() for l in page.text.split("\n") if l.strip()]
                title = lines[0] if lines else f"Chapter {chapter_num}"

                current_chapter = Chapter(
                    chapter_number=chapter_num,
                    title=title[:200],  # Cap title length
                    start_page=page.page_number,
                    end_page=page.page_number,
                    text=page.text,
                )
                break
        else:
            if current_chapter:
                current_chapter.text += "\n\n" + page.text

    # Close last chapter
    if current_chapter:
        current_chapter.end_page = pages[-1].page_number if pages else 0
        current_chapter.word_count = len(current_chapter.text.split())
        chapters.append(current_chapter)

    # If no chapters detected, treat entire volume as one chapter
    if not chapters and pages:
        full_text = "\n\n".join(p.text for p in pages)
        chapters.append(Chapter(
            chapter_number=1,
            title="Full Volume",
            start_page=1,
            end_page=pages[-1].page_number,
            text=full_text,
            word_count=len(full_text.split())
        ))

    return chapters


def extract_volume(vol_num: int, filename: str) -> VolumeMetadata:
    """Extract a single volume and save structured output."""
    pdf_path = PDF_DIR / filename
    if not pdf_path.exists():
        print(f"  [SKIP] File not found: {filename}")
        return VolumeMetadata(
            volume_number=vol_num,
            filename=filename,
            extraction_status="file_not_found"
        )

    print(f"  Extracting Vol. {vol_num}: {filename}")
    print(f"  Engine: {PDF_ENGINE}")

    # Extract pages
    if PDF_ENGINE == "pymupdf":
        pages = extract_with_pymupdf(pdf_path)
    else:
        pages = extract_with_pdftotext(pdf_path)

    total_words = sum(p.word_count for p in pages)
    print(f"  Pages: {len(pages)}, Words: {total_words:,}")

    # Detect chapters
    chapters = detect_chapters(pages)
    print(f"  Chapters detected: {len(chapters)}")

    # Create output directory
    vol_dir = OUTPUT_DIR / f"vol-{vol_num:02d}"
    vol_dir.mkdir(parents=True, exist_ok=True)
    chapters_dir = vol_dir / "chapters"
    chapters_dir.mkdir(exist_ok=True)

    # Save full text
    full_text = "\n\n".join(p.text for p in pages)
    (vol_dir / "full-text.md").write_text(
        f"# R.P. Saraf Collected Works — Volume {vol_num}\n\n{full_text}",
        encoding="utf-8"
    )

    # Save page-level JSON
    pages_data = [asdict(p) for p in pages]
    (vol_dir / "pages.json").write_text(
        json.dumps(pages_data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    # Save chapters as individual Markdown files
    chapter_summaries = []
    for ch in chapters:
        ch_filename = f"{ch.chapter_number:02d}-{_slugify(ch.title)}.md"
        (chapters_dir / ch_filename).write_text(
            f"# {ch.title}\n\n"
            f"*Volume {vol_num}, Pages {ch.start_page}–{ch.end_page}*\n\n"
            f"{ch.text}",
            encoding="utf-8"
        )
        chapter_summaries.append({
            "chapter_number": ch.chapter_number,
            "title": ch.title,
            "start_page": ch.start_page,
            "end_page": ch.end_page,
            "word_count": ch.word_count,
            "filename": ch_filename,
        })

    # Create metadata
    metadata = VolumeMetadata(
        volume_number=vol_num,
        filename=filename,
        total_pages=len(pages),
        total_words=total_words,
        chapters=chapter_summaries,
        extraction_engine=PDF_ENGINE,
        extraction_status="success"
    )

    # Save metadata
    (vol_dir / "metadata.json").write_text(
        json.dumps(asdict(metadata), indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    return metadata


def _slugify(text: str) -> str:
    """Convert text to URL-friendly slug."""
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[\s_]+', '-', text)
    text = re.sub(r'-+', '-', text)
    return text[:80]


def build_master_index(volumes: list[VolumeMetadata]):
    """Build the master index from all extracted volumes."""
    index_dir = WORKSPACE / "index"
    index_dir.mkdir(exist_ok=True)

    master = {
        "title": "R.P. Saraf Collected Works",
        "author": "R.P. Saraf",
        "total_volumes": len(volumes),
        "total_pages": sum(v.total_pages for v in volumes),
        "total_words": sum(v.total_words for v in volumes),
        "extraction_engine": PDF_ENGINE,
        "volumes": [asdict(v) for v in volumes],
    }

    (index_dir / "master-index.json").write_text(
        json.dumps(master, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"\n{'='*60}")
    print(f"MASTER INDEX BUILT")
    print(f"{'='*60}")
    print(f"Volumes: {master['total_volumes']}")
    print(f"Pages:   {master['total_pages']:,}")
    print(f"Words:   {master['total_words']:,}")
    print(f"Output:  {index_dir / 'master-index.json'}")


def main():
    """Extract all volumes and build master index."""
    print("=" * 60)
    print("R.P. SARAF COLLECTED WORKS — PDF EXTRACTION")
    print("=" * 60)
    print(f"PDF Directory: {PDF_DIR}")
    print(f"Output Directory: {OUTPUT_DIR}")
    print(f"Engine: {PDF_ENGINE}")
    print()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    volumes = []
    for vol_num, filename in sorted(VOLUME_MAP.items()):
        print(f"\n--- Volume {vol_num} ---")
        metadata = extract_volume(vol_num, filename)
        volumes.append(metadata)
        print(f"  Status: {metadata.extraction_status}")

    build_master_index(volumes)

    # Summary
    print(f"\n{'='*60}")
    print("EXTRACTION COMPLETE")
    print(f"{'='*60}")
    successful = sum(1 for v in volumes if v.extraction_status == "success")
    print(f"Successful: {successful}/{len(volumes)}")
    print(f"Output: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
