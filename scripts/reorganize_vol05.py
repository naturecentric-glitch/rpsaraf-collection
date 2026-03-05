#!/usr/bin/env python3
"""
Reorganize Volume 5 restructured chapters to match the PDF's Table of Contents.
PDF has 44 articles. Current restructured: 73 chapters.
"""

import json
import re
import shutil
from pathlib import Path
from datetime import datetime

BASE = Path("/home/pawan/Documents/rpsaraf-collection")
RESTRUCTURED_DIR = BASE / "restructured" / "vol-05"
CHAPTERS_DIR = RESTRUCTURED_DIR / "chapters"
BACKUP_DIR = BASE / "restructured" / ("vol-05-backup-" + datetime.now().strftime("%Y%m%d_%H%M%S"))

# ──────────────────────────────────────────────
# MAPPING: PDF article → old chapter numbers + mode
#
# Skip: Ch 1 (Untitled 75w), Ch 3 (Contents 618w), Ch 73 (bio 207w)
#
# Major splits to merge:
#   Ch 4-7 (4 ch) → Article 1 "Theory Needs Constant Testing..."
#   Ch 8-22 (15 ch) → Article 2 "Post-1947 India's Social Reality"
#   Ch 24-28 (5 ch) → Article 4 "India at the Crossroads"
#   Ch 30-32 (3 ch) → Article 6 "Election Manifesto"
#
# Duplicates (keep_largest):
#   Ch 45(316w)/46(1076w) – Issue Based Politics
#   Ch 60(295w)/61(2306w) – 1991-92 Budget
# ──────────────────────────────────────────────

ARTICLE_MAP = [
    # Foreword
    {"title": "Foreword", "sources": [2], "mode": "single"},

    # PDF 1 - Ch 4-7: "Theory Needs Constant Testing" split into sections
    {"title": "Theory Needs Constant Testing And Retesting In Experience; New And Old Facts Demand Reevaluation Of Marxism",
     "sources": [4, 5, 6, 7], "mode": "concatenate"},

    # PDF 2 - Ch 8-22: "Post-1947 India's Social Reality" (15 sub-chapters)
    {"title": "Post-1947 India's Social Reality—A Historical Analysis",
     "sources": [8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22], "mode": "concatenate"},

    # PDF 3 (Jan 1989)
    {"title": "Indo-Pak Confederation On An Equal Basis—A New Course Of Social Advancement Of Two Countries",
     "sources": [23], "mode": "single"},

    # PDF 4 - Ch 24-28: "India at the Crossroads" split into 5 sub-sections
    {"title": "India At The Crossroads: Forty-Two Years After Its 'Tryst With Destiny'",
     "sources": [24, 25, 26, 27, 28], "mode": "concatenate"},

    # PDF 5 (Jun 1989)
    {"title": "A Post-National World; Both Liberal And Communist Models In Retreat",
     "sources": [29], "mode": "single"},

    # PDF 6 - Ch 30-32: "Election Manifesto" split into 3 parts
    {"title": "Election Manifesto Of The Internationalist Democratic Party",
     "sources": [30, 31, 32], "mode": "concatenate"},

    # PDF 7 (Dec 1989)
    {"title": "Nation Building Agenda In The Era Of An Interdependent World",
     "sources": [33], "mode": "single"},

    # PDF 8 (Dec 1989)
    {"title": "East-West Structural Changes: Movement Towards A New World Order",
     "sources": [34], "mode": "single"},

    # PDF 9 (Jan 1990)
    {"title": "Punjab And Kashmir Problems Demand A Democratic Solution",
     "sources": [35], "mode": "single"},

    # PDF 10 (Feb 1990)
    {"title": "Secessionist Challenge—A Democratic Solution Is Possible And Necessary",
     "sources": [36], "mode": "single"},

    # PDF 11 (Feb 1990)
    {"title": "Draft Statement Of IDP's Fifth Congress",
     "sources": [37], "mode": "single"},

    # PDF 12 (May 1990)
    {"title": "Fourth Indo-Pak War Will Be Suicidal; An Indo-Pak Confederation Is The Way Out",
     "sources": [38], "mode": "single"},

    # PDF 13 (Jun 1990)
    {"title": "Are We In The Right Direction?",
     "sources": [39], "mode": "single"},

    # PDF 14 (Jun 1990)
    {"title": "Where We Want To Go?",
     "sources": [40], "mode": "single"},

    # PDF 15 (Jun 1990)
    {"title": "Statement Issued By The Internationalist Democratic Party",
     "sources": [41], "mode": "single"},

    # PDF 16 (Jun 1990)
    {"title": "Let Us Tune 1990 And Stop Replaying 1947, 1965 And 1971",
     "sources": [42], "mode": "single"},

    # PDF 17 (Jul 1990)
    {"title": "Foreign Capital's Role—Theories And Evidence",
     "sources": [43], "mode": "single"},

    # PDF 18 (Jul 1990)
    {"title": "Indo-Pak Confrontation Or Indo-Pak Confederation",
     "sources": [44], "mode": "single"},

    # PDF 19 (Aug 1990) - Ch 45 (316w intro) + Ch 46 (1076w full)
    {"title": "Issue Based Politics Pushing India Towards Disaster",
     "sources": [45, 46], "mode": "keep_largest"},

    # PDF 20 (Aug 1990)
    {"title": "Caste Based Reservation Undermines India's National Cohesion",
     "sources": [47], "mode": "single"},

    # PDF 21 (Aug 1990)
    {"title": "Indo-Pak Future Lies Not In War But In Cooperation",
     "sources": [48], "mode": "single"},

    # PDF 22 (Sep 1990)
    {"title": "Is Adi-Dharma Relevant Today?",
     "sources": [49], "mode": "single"},

    # PDF 23 (Sep 1990)
    {"title": "Mandalism Will Spell Disaster",
     "sources": [50], "mode": "single"},

    # PDF 24 (Oct 1990)
    {"title": "Caste—A Remnant Or Reality",
     "sources": [51], "mode": "single"},

    # PDF 25 (Nov 1990)
    {"title": "Communalism And Casteism Challenge India's Existence",
     "sources": [52], "mode": "single"},

    # PDF 26 (Nov 1990)
    {"title": "The New Indian Situation",
     "sources": [53], "mode": "single"},

    # PDF 27 (Jan 1991)
    {"title": "Gulf War—First War Of Our Interdependent World",
     "sources": [54], "mode": "single"},

    # PDF 28 (Feb 1991)
    {"title": "Where Our Nation Is Heading To?",
     "sources": [55], "mode": "single"},

    # PDF 29 (Feb 1991)
    {"title": "Kashmir—World's High Voltage Flashpoint",
     "sources": [56], "mode": "single"},

    # PDF 30 (Mar 1991)
    {"title": "An Irrelevant Social System And Opportunist Politics Leading India To Disaster",
     "sources": [57], "mode": "single"},

    # PDF 31 (Jun 1991)
    {"title": "Post-Election India's Short And Long-Term Agenda",
     "sources": [58], "mode": "single"},

    # PDF 32 (Jul 1991)
    {"title": "India's Economic Agenda In The New Historical Era",
     "sources": [59], "mode": "single"},

    # PDF 33 (Jul 1991) - Ch 60 (295w intro) + Ch 61 (2306w full)
    {"title": "1991-92 Budget—A Move Towards Economic Reality",
     "sources": [60, 61], "mode": "keep_largest"},

    # PDF 34 (Aug 1991)
    {"title": "Jammu-Kashmir Tangle: Need For A Realistic Approach",
     "sources": [62], "mode": "single"},

    # PDF 35 (Aug 1991)
    {"title": "The Memorandum Submitted To Mr. Gerald Kauffman, Leader, British Labour Party, On His Visit To Jammu",
     "sources": [63], "mode": "single"},

    # PDF 36 (Aug 1991)
    {"title": "World Shaking Soviet Developments",
     "sources": [64], "mode": "single"},

    # PDF 37 (Sep 1991)
    {"title": "Soviet Union Sets A New Agenda Before The World",
     "sources": [65], "mode": "single"},

    # PDF 38 (Sep 1991)
    {"title": "Need For India's Re-Structuring",
     "sources": [66], "mode": "single"},

    # PDF 39 (Sep 1991)
    {"title": "Introspection Time For Marxists",
     "sources": [67], "mode": "single"},

    # PDF 40 (Nov 1991)
    {"title": "Time To Act On The Jammu-Kashmir Problem",
     "sources": [68], "mode": "single"},

    # PDF 41 (Nov 1991)
    {"title": "Nehruvian Model: Forty-Four Years After Its 'Tryst With Destiny'",
     "sources": [69], "mode": "single"},

    # PDF 42 (Dec 1991)
    {"title": "Jammu At The Crossroads Of History",
     "sources": [70], "mode": "single"},

    # PDF 43 (Dec 1991)
    {"title": "Turning Kashmir Crisis Into An Opportunity",
     "sources": [71], "mode": "single"},

    # PDF 44 (Dec 1991)
    {"title": "Memorandum To The Delegation Of European Parliament",
     "sources": [72], "mode": "single"},
]


def slugify(text, max_len=80):
    s = text.lower()
    s = re.sub(r'[^a-z0-9\s-]', '', s)
    s = re.sub(r'[\s]+', '-', s).strip('-')
    return s[:max_len].rstrip('-')


def read_chapter_from_backup(ch_num, backup_meta, backup_chapters_dir):
    for ch in backup_meta["chapters"]:
        if ch["chapter_number"] == ch_num:
            filepath = backup_chapters_dir / ch["filename"]
            if filepath.exists():
                content = filepath.read_text(encoding="utf-8")
                return content, len(content.split())
            else:
                print(f"  WARNING: File not found: {filepath}")
                return "", 0
    print(f"  WARNING: Chapter {ch_num} not found in metadata")
    return "", 0


def is_subset(smaller_text, larger_text, threshold=0.6):
    s_clean = re.sub(r'^#+\s+.*$', '', smaller_text, flags=re.MULTILINE).strip()
    l_clean = re.sub(r'^#+\s+.*$', '', larger_text, flags=re.MULTILINE).strip()
    if len(s_clean) < 30:
        return True
    paragraphs = [p.strip() for p in s_clean.split('\n\n') if len(p.strip()) > 30]
    if not paragraphs:
        return True
    matches = sum(1 for p in paragraphs if p[:100] in l_clean)
    return matches / len(paragraphs) >= threshold


def deduplicate_within_group(chapters_data):
    if len(chapters_data) <= 1:
        return chapters_data
    from collections import defaultdict
    title_groups = defaultdict(list)
    for idx, (num, content, wc) in enumerate(chapters_data):
        first_line = content.split('\n')[0].strip('#').strip()
        key = re.sub(r'[^a-z0-9]', '', first_line.lower())[:50]
        title_groups[key].append(idx)

    keep = set(range(len(chapters_data)))
    for key, indices in title_groups.items():
        if len(indices) > 1:
            word_counts = [(i, chapters_data[i][2]) for i in indices]
            word_counts.sort(key=lambda x: x[1], reverse=True)
            largest_idx = word_counts[0][0]
            largest_content = chapters_data[largest_idx][1]
            for idx, wc in word_counts[1:]:
                smaller_content = chapters_data[idx][1]
                if is_subset(smaller_content, largest_content):
                    keep.discard(idx)
                    print(f"    Removing duplicate ch {chapters_data[idx][0]} ({wc}w) - subset of ch {chapters_data[largest_idx][0]} ({word_counts[0][1]}w)")
    return [chapters_data[i] for i in sorted(keep)]


def process_article(article_def, backup_meta, backup_chapters_dir, verbose=True):
    """Process one article definition and return final content string."""
    sources = article_def["sources"]
    mode = article_def["mode"]

    chapters_data = []
    for ch_num in sources:
        content, wc = read_chapter_from_backup(ch_num, backup_meta, backup_chapters_dir)
        if content.strip():
            chapters_data.append((ch_num, content, wc))

    if mode == "single" and chapters_data:
        return chapters_data[0][1]

    elif mode == "keep_largest" and chapters_data:
        chapters_data.sort(key=lambda x: x[2], reverse=True)
        final = chapters_data[0][1]
        for ch_num, content, wc in chapters_data[1:]:
            if not is_subset(content, final):
                if verbose:
                    print(f"    Ch {ch_num} ({wc}w) has unique content, appending")
                final += "\n\n" + content
            else:
                if verbose:
                    print(f"    Removing duplicate ch {ch_num} ({wc}w)")
        return final

    elif mode == "concatenate" and chapters_data:
        cleaned = deduplicate_within_group(chapters_data)
        filtered = [(n, c, w) for n, c, w in cleaned if w >= 20]
        return "\n\n---\n\n".join(c.strip() for _, c, _ in filtered) if filtered else ""

    return ""


def main():
    print("=" * 70)
    print("REORGANIZING VOLUME 5 RESTRUCTURED CHAPTERS")
    print("=" * 70)

    meta_path = RESTRUCTURED_DIR / "metadata.json"
    with open(meta_path) as f:
        old_meta = json.load(f)
    print(f"\nCurrent state: {len(old_meta['chapters'])} chapters")

    # Check unmapped chapters
    all_sources = set()
    for art in ARTICLE_MAP:
        all_sources.update(art["sources"])
    all_chapter_nums = {ch["chapter_number"] for ch in old_meta["chapters"]}
    uncovered = all_chapter_nums - all_sources - {1, 3, 73}  # Skip Untitled + Contents + Bio
    if uncovered:
        print(f"\n  WARNING: Chapters not mapped: {sorted(uncovered)}")

    # Backup
    print(f"\nBacking up to: {BACKUP_DIR}")
    shutil.copytree(RESTRUCTURED_DIR, BACKUP_DIR)

    backup_meta_path = BACKUP_DIR / "metadata.json"
    backup_chapters_dir = BACKUP_DIR / "chapters"
    with open(backup_meta_path) as f:
        backup_meta = json.load(f)

    print(f"\nProcessing {len(ARTICLE_MAP)} articles from PDF Table of Contents...\n")
    new_chapters = []

    for idx, article_def in enumerate(ARTICLE_MAP):
        new_num = idx + 1
        title = article_def["title"]
        sources = article_def["sources"]
        mode = article_def["mode"]

        print(f"  [{new_num:2d}] {title[:70]}...")
        print(f"       Sources: ch {sources} ({mode})")

        final_content = process_article(article_def, backup_meta, backup_chapters_dir)

        if final_content and not final_content.strip().startswith('#'):
            final_content = f"# {title}\n\n{final_content}"

        wc = len(final_content.split()) if final_content else 0
        slug = slugify(title)
        filename = f"{new_num:03d}-{slug}.md"

        new_chapters.append({
            "chapter_number": new_num,
            "title": title,
            "filename": filename,
            "word_count": wc,
            "_content": final_content
        })

        print(f"       → {filename} ({wc}w)\n")

    # Delete old and write new
    print("Removing old chapter files...")
    for f in CHAPTERS_DIR.glob("*.md"):
        f.unlink()

    print(f"Writing {len(new_chapters)} new chapter files...")
    for ch_info in new_chapters:
        output_path = CHAPTERS_DIR / ch_info["filename"]
        output_path.write_text(ch_info["_content"] or "", encoding="utf-8")
        del ch_info["_content"]

    # Write metadata
    new_meta = {
        "volume_number": 5,
        "total_pages": old_meta.get("total_pages", 0),
        "total_words": sum(ch["word_count"] for ch in new_chapters),
        "total_articles": len(new_chapters),
        "chapters": new_chapters,
        "reorganized": True,
        "reorganized_date": datetime.now().isoformat(),
        "reorganization_note": "Restructured to match PDF Table of Contents (44 articles + foreword). Duplicates removed, split sections merged."
    }
    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump(new_meta, f, indent=2, ensure_ascii=False)

    # Rebuild full-text.md
    parts = []
    for ch in new_chapters:
        fp = CHAPTERS_DIR / ch["filename"]
        if fp.exists():
            parts.append(fp.read_text(encoding="utf-8").strip())
    (RESTRUCTURED_DIR / "full-text.md").write_text("\n\n---\n\n".join(parts), encoding="utf-8")

    # Summary
    print("\n" + "=" * 70)
    print("REORGANIZATION COMPLETE")
    print("=" * 70)
    print(f"  Old chapters: {len(old_meta['chapters'])}")
    print(f"  New chapters: {len(new_chapters)}")
    print(f"  Total words:  {new_meta['total_words']:,}")
    print(f"  Backup at:    {BACKUP_DIR}")

    old_total = old_meta.get("total_words", 0)
    new_total = new_meta["total_words"]
    skipped_words = sum(ch.get("word_count", 0) for ch in old_meta["chapters"]
                        if ch["chapter_number"] in {1, 3, 73})
    actual_loss = old_total - new_total
    print(f"\n  Word count check:")
    print(f"    Old total:      {old_total:,}")
    print(f"    Skipped (1,3,73): {skipped_words:,}")
    print(f"    New total:      {new_total:,}")
    print(f"    Net reduction:  {actual_loss:,} words")
    if actual_loss > old_total * 0.15:
        print(f"    ⚠ WARNING: Loss exceeds 15%! Verify manually.")
    else:
        print(f"    ✓ Loss within expected range (< 15%)")


if __name__ == "__main__":
    main()
