#!/usr/bin/env python3
"""
Reorganize Volume 1 restructured chapters to match the PDF's Table of Contents.

The restructurer over-split the 65 articles into 145 chapters by:
1. Creating duplicate intro stubs (e.g., 210w intro + 3424w full article with same title)
2. Splitting multi-section articles into separate chapters
3. Including frontmatter (title page, foreword, contents)

This script:
1. Maps the 145 current chapters to the 65 PDF article groupings
2. For duplicate pairs: keeps the larger chapter (smaller is a subset)
3. For split articles: concatenates sub-sections back into one chapter
4. Writes new chapter files and metadata.json
5. Backs up the old state first
"""

import json
import os
import re
import shutil
from pathlib import Path
from datetime import datetime

BASE = Path("/home/pawan/Documents/rpsaraf-collection")
RESTRUCTURED_DIR = BASE / "restructured" / "vol-01"
CHAPTERS_DIR = RESTRUCTURED_DIR / "chapters"
BACKUP_DIR = BASE / "restructured" / ("vol-01-backup-" + datetime.now().strftime("%Y%m%d_%H%M%S"))

# ──────────────────────────────────────────────
# MAPPING: New chapter → old chapter numbers + mode
# Mode:
#   "single"       – one source chapter, copy as-is
#   "keep_largest"  – multiple sources with same content; keep largest
#   "concatenate"   – multiple sources are sections of one article; join
# ──────────────────────────────────────────────

ARTICLE_MAP = [
    # Frontmatter
    {"title": "Foreword", "sources": [2], "mode": "single"},

    # PDF Article 1  (Dec 2002)
    {"title": "Present World Corporate System—The Root Of All Ills; Needs To Be Restructured On The Basis Of \"A Nature-Human Centric Agenda\"",
     "sources": [4], "mode": "single"},

    # PDF Article 2  (Jan 2003)
    {"title": "Why From Internationalist Democratic Viewpoint To Nature-Human Centric Viewpoint",
     "sources": [5], "mode": "single"},

    # PDF Article 3  (Jan 2003)
    {"title": "Another World Is Quite Possible On The Basis Of A Nature-Human Centric Agenda But It Is Really Impossible If Approached Through Irrelevant Issues & Incoherent Themes",
     "sources": [6], "mode": "single"},

    # PDF Article 4  (Feb 2003)
    {"title": "Programme And Constitution Of The Nature-Human Centric Peoples Movement",
     "sources": [7, 8], "mode": "keep_largest"},

    # PDF Article 5  (Sep 2003)
    {"title": "Supreme Court Decision Denying Right Of Strike To Workers Is Flawed Both In Terms Of Law As Well As Fact",
     "sources": [9], "mode": "single"},

    # PDF Article 6  (Sep 2003) – User confirmed Ch 10 is subset of Ch 11
    {"title": "Challenges Before The Working Class, India In General And Jammu-Kashmir In Particular",
     "sources": [10, 11], "mode": "keep_largest"},

    # PDF Article 7  (Oct 2003) – User confirmed Ch 12 is subset of Ch 13
    {"title": "Time To Look At The Writing On Jammu-Kashmir Wall, A Just Solution To Jammu-Kashmir Problem Is Certainly Possible",
     "sources": [12, 13], "mode": "keep_largest"},

    # PDF Article 8  (Oct 2003) – User said combine 14 and 15
    {"title": "A Brief Note For The Consideration Of 'Kashmir Peace Conference' In New York",
     "sources": [14, 15], "mode": "concatenate"},

    # PDF Article 9  (Oct 2003)
    {"title": "An Appeal To The Prime Minister Of India On The Issue Of Jammu-Kashmir",
     "sources": [16], "mode": "single"},

    # PDF Article 10  (Oct 2003)
    {"title": "Jammu-Kashmir People Can Play A Crucial & Effective Role In Sorting Out A Realistic & Just Negotiated Solution To Jammu-Kashmir Problem",
     "sources": [17], "mode": "single"},

    # PDF Article 11  (Dec 2003)
    {"title": "Three Fundamental Theories Of Social Development—Corporate Capitalist, Communist And Nature-Human Centric",
     "sources": [18], "mode": "single"},

    # PDF Article 12  (Jan 2004) – User said combine 19-24
    {"title": "A Comment On World Social Forum Agenda; A Justice-Based World Is Possible On The Basis Of A Nature-Human Centric Agenda",
     "sources": [19, 20, 21, 22, 23, 24], "mode": "concatenate"},

    # PDF Article 13  (Mar 2004)
    {"title": "Future Of India, Pakistan And Jammu-Kashmir People Lies Together",
     "sources": [25], "mode": "single"},

    # PDF Article 14  (Mar 2004)
    {"title": "Press Note By The Agenda Preparing Peoples Adhoc Committee Of SAARC Countries In WSF",
     "sources": [26], "mode": "single"},

    # PDF Article 15  (Mar 2004)
    {"title": "Eradication Of Bonded Labour System—A System Being Shielded & Protected By Power Hungry Politicians Today",
     "sources": [27], "mode": "single"},

    # PDF Article 16  (Mar 2004) – User confirmed Ch 28 is subset of Ch 29
    {"title": "New Delhi's Two-sided New Initiative; All Military Solutions Have Lost Relevance Today; 21st Century Calls For A Conciliatory Wayout",
     "sources": [28, 29], "mode": "keep_largest"},

    # PDF Article 17  (Apr 2004)
    {"title": "Ongoing Democracy's Vague & Confused Concepts Have Provided Opportunities To Wealth Owners And Corruption & Crime-Oriented Politicians",
     "sources": [30, 31, 32, 33], "mode": "concatenate"},

    # PDF Article 18  (Aug 2004)
    {"title": "The BJP-Led NDA's Overthrow Is A Welcome Change; Sonia's Renunciation Is An Appreciable Act Yet UPA's Pro-Corporate Agenda Will Lead To Nowhere",
     "sources": [34, 35], "mode": "concatenate"},

    # PDF Article 19  (Oct 2004)
    {"title": "Our General Approach On The Question Of Water",
     "sources": [36, 37], "mode": "concatenate"},

    # PDF Article 20  (Oct 2004)
    {"title": "Roadmap For Resolving Jammu-Kashmir Problem",
     "sources": [38, 39, 40], "mode": "concatenate"},

    # PDF Article 21  (Oct 2004)
    {"title": "Question Of Distinguishing Right From Wrong",
     "sources": [41], "mode": "single"},

    # PDF Article 22  (Dec 2004)
    {"title": "World Unemployment Today—A Problem Threatening Human Community, Its Cause & Solution",
     "sources": [42, 43], "mode": "concatenate"},

    # PDF Article 23  (Dec 2004)
    {"title": "Unemployment: A Non-Issue In History Before The Advent Of Capitalism",
     "sources": [44], "mode": "single"},

    # PDF Article 24  (Dec 2004)
    {"title": "Unemployment—Its Definition, Types, Reason And Solution",
     "sources": [45], "mode": "single"},

    # PDF Article 25  (Dec 2004)
    {"title": "Proposed Agenda For Agenda Preparing Peoples Adhoc Committee Of SAARC Countries",
     "sources": [46], "mode": "single"},

    # PDF Article 26  (Feb 2005)
    {"title": "Crisis Of Agriculture With Special Reference To Punjab, Its Cause And Wayout",
     "sources": [47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60], "mode": "concatenate"},

    # PDF Article 27  (Mar 2005)
    {"title": "A Fatal Eco-Bio Crisis Hangs Over Our Planet; The Writing On The Wall Is Quite Clear: Reform Or Get Perished",
     "sources": [61], "mode": "single"},

    # PDF Article 28  (Mar 2005)
    {"title": "Problem Of Burgeoning Population Growth May Soon Outstrip Fatal Environmental Threat And Destabilise Human Community By 2050",
     "sources": [62], "mode": "single"},

    # PDF Article 29  (Mar 2005)
    {"title": "Nature-Human Centric Viewpoint's General Approach On Trade Unionism",
     "sources": [63], "mode": "single"},

    # PDF Article 30  (Apr 2005)
    {"title": "Electric Power Today—Biggest Source Of Energy As Well As Biggest Source Of Pollution In Human Society",
     "sources": [64, 65, 66, 67, 68, 69, 70], "mode": "concatenate"},

    # PDF Article 31  (May 2005)
    {"title": "Challenges Before The Realignment Process Of Democratic Movement",
     "sources": [71], "mode": "single"},

    # PDF Article 32  (Jun 2005)
    {"title": "World Agriculture—Its Crisis, Cause And Solution",
     "sources": [72, 73, 74, 75, 76, 77, 78], "mode": "concatenate"},

    # PDF Article 33  (Aug 2005)
    {"title": "A Brief Note For The Consideration Of Washington Conference On The Future Prospects Of Jammu-Kashmir",
     "sources": [79], "mode": "single"},

    # PDF Article 34  (Aug 2005)
    {"title": "Kashmir Struggle No Terrorism—What Is The Solution?",
     "sources": [80], "mode": "single"},

    # PDF Article 35  (Aug 2005)
    {"title": "Visit by United Hurriyat Would Be Fruitful",
     "sources": [81, 82], "mode": "keep_largest"},

    # PDF Article 36  (Aug 2005)
    {"title": "An Appeal To The President of Pakistan And The Prime Minister of India On Jammu-Kashmir",
     "sources": [83], "mode": "single"},

    # PDF Article 37  (Dec 2005)
    {"title": "Future Of Humankind: Ongoing Reality Only Suggests A Two-Sided Possibility—Survival Or Extinction",
     "sources": [84, 85, 86, 87], "mode": "concatenate"},

    # PDF Article 38  (Dec 2005)
    {"title": "State Of Inequality In The Free And Open Corporate Capitalist Society Demonstrates Increasing Gap Between Rich And Poor",
     "sources": [88], "mode": "single"},

    # PDF Article 39  (Dec 2005)
    {"title": "Question Before SAARC; What First—Humanitarian And Environmental Issues Or Trading And Economic Concerns",
     "sources": [89], "mode": "single"},

    # PDF Article 40  (Dec 2005)
    {"title": "Gender Equality: First Need Of A Fair And Just Society",
     "sources": [90], "mode": "single"},

    # PDF Article 41  (Dec 2005)
    {"title": "General Approach On Human Rights: Peoples Awakening Main Guarantee For Ensuring Human Rights",
     "sources": [91, 92], "mode": "concatenate"},

    # PDF Article 42  (Dec 2005)
    {"title": "General Approach On Trade Unionism",
     "sources": [93], "mode": "single"},

    # PDF Article 43  (Dec 2005)
    {"title": "Terrorism Today: An Evil Product Of Corporate Superpowerism",
     "sources": [94], "mode": "single"},

    # PDF Article 44  (Dec 2005)
    {"title": "Unprecedentedly Increasing Human Population And Depleting Environmental Resources Pose An Immediate Grave Threat To Human Community",
     "sources": [95], "mode": "single"},

    # PDF Article 45  (Dec 2005)
    {"title": "US Superpowerism: A Phenomenon With An Unprecedented Record Of Crime Against Humanity & Environment",
     "sources": [96], "mode": "single"},

    # PDF Article 46  (Mar 2006)
    {"title": "Punjab Faces A Dreadful Agricultural Crisis, Its Cause Lies In Anti-Farmer Policy Of State And Central Governments",
     "sources": [97, 98, 99, 100], "mode": "concatenate"},

    # PDF Article 47  (Mar 2006)
    {"title": "Indian Agriculture In A Steep Crisis; Its Cause Lies In New Delhi's Corporate Capitalist Agricultural Policy",
     "sources": [101], "mode": "single"},

    # PDF Article 48  (Mar 2006)
    {"title": "World Agriculture And The Way Ahead",
     "sources": [102], "mode": "single"},

    # PDF Article 49  (Mar 2006)
    {"title": "Evolution Of Agriculture In History",
     "sources": [103], "mode": "single"},

    # PDF Article 50 (numbered 46 in PDF)  (Mar 2006)
    {"title": "Why Ten Thousand Indian Farmers Committed Suicides (1995-2005) And Why 40 Percent Farmers Of India Want To Quit Farming?",
     "sources": [104], "mode": "single"},

    # PDF Article 51 (numbered 47 in PDF)  (Apr 2006)
    {"title": "Nature-Human Centric Peoples Movement, Pakistan Raises Certain Questions And NHCV's Response To Them",
     "sources": [105], "mode": "single"},

    # PDF Article 52 (numbered 48 in PDF)  (May 2006)
    {"title": "Working Peoples Movement—Challenges And The Way Ahead",
     "sources": [106], "mode": "single"},

    # PDF Article 53 (numbered 49 in PDF)  (Jun 2006)
    {"title": "US Superpower Terrorism Posing An Immediate Threat To World People",
     "sources": [107, 108], "mode": "keep_largest"},

    # PDF Article 54 (numbered 50 in PDF)  (Nov 2006)
    {"title": "WSF's Unrealistic And Harmful Agenda Will Further Worsen World Problems",
     "sources": [109, 110, 111, 112, 113], "mode": "concatenate"},

    # PDF Article 55 (numbered 51 in PDF)  (Mar 2007)
    {"title": "Draft Agenda For The Consideration Of Nature-Human Centric Peoples Movement In Every Member Country Of SAARC",
     "sources": [114, 115, 116, 117, 118, 119, 120, 121], "mode": "concatenate"},

    # PDF Article 56 (numbered 52 in PDF)  (Jun 2007)
    {"title": "Challenge Of Global Warming Or Climate Change",
     "sources": [122], "mode": "single"},

    # PDF Article 57 (numbered 53 in PDF)  (Jun 2007)
    {"title": "A Realistic, Viable And Rational Approach Concerning Jammu-Kashmir Problem",
     "sources": [123], "mode": "single"},

    # PDF Article 58 (numbered 54 in PDF)  (Oct 2007)
    {"title": "An Appeal To UN World Summit Of The Heads Of National Governments: Present Bali Summit Provides Us The Last Chance",
     "sources": [124, 125, 126, 127, 128], "mode": "concatenate"},

    # PDF Article 59 (numbered 55 in PDF)  (Dec 2007)
    {"title": "Working Peoples Movement—Challenges And The Way Ahead (2007)",
     "sources": [129], "mode": "single"},

    # PDF Article 60 (numbered 56 in PDF)  (Feb 2008)
    {"title": "Bali Roadmap Prepares The Way Towards A Deadly Future By Forging A Fake Unity In A Politically, Economically And Culturally Divided Human World",
     "sources": [130], "mode": "single"},

    # PDF Article 61 (numbered 57 in PDF)  (Aug 2008)
    {"title": "The Problem Facing Jammu-Kashmir Today; Its Immediate And Long-Term Solution",
     "sources": [131], "mode": "single"},

    # PDF Article 62 (numbered 58 in PDF)  (Oct 2008)
    {"title": "State Of Our Earth Today: Human Community Faced With An Unprecedented Challenge; Possibility Of Its Non-Existence Outweighs The Possibility Of Its Continuity",
     "sources": [132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142], "mode": "concatenate"},

    # PDF Article 63 (numbered 59 in PDF)  (Mar 2009)
    {"title": "A Just, Realistic, Viable And Rational Solution To Jammu-Kashmir Problem",
     "sources": [143], "mode": "single"},

    # PDF Article 64 (numbered 60 in PDF)
    {"title": "A Brief Comment On A Note Concerning Science Communication Prepared By The First Peoples Education Congress",
     "sources": [144], "mode": "single"},

    # PDF Article 65 (numbered 61 in PDF)
    {"title": "Some Notes On Peoples SAARC Conference, June 2010",
     "sources": [145], "mode": "single"},
]


def slugify(text, max_len=80):
    """Create a filename-safe slug from title."""
    s = text.lower()
    s = re.sub(r'[^a-z0-9\s-]', '', s)
    s = re.sub(r'[\s]+', '-', s).strip('-')
    return s[:max_len].rstrip('-')


def read_chapter(chapter_num):
    """Read a chapter file by its number. Returns (content, word_count)."""
    # Find the filename from metadata
    meta_path = RESTRUCTURED_DIR / "metadata.json"
    with open(meta_path) as f:
        meta = json.load(f)

    for ch in meta["chapters"]:
        if ch["chapter_number"] == chapter_num:
            filepath = CHAPTERS_DIR / ch["filename"]
            if filepath.exists():
                content = filepath.read_text(encoding="utf-8")
                wc = len(content.split())
                return content, wc
            else:
                print(f"  WARNING: File not found: {filepath}")
                return "", 0

    print(f"  WARNING: Chapter {chapter_num} not found in metadata")
    return "", 0


def is_subset(smaller_text, larger_text, threshold=0.6):
    """Check if the meaningful content of smaller_text appears within larger_text."""
    # Strip markdown headers and whitespace
    s_clean = re.sub(r'^#+\s+.*$', '', smaller_text, flags=re.MULTILINE).strip()
    l_clean = re.sub(r'^#+\s+.*$', '', larger_text, flags=re.MULTILINE).strip()

    if len(s_clean) < 30:
        return True  # Too small to matter

    # Check if first substantial paragraph of smaller appears in larger
    paragraphs = [p.strip() for p in s_clean.split('\n\n') if len(p.strip()) > 30]
    if not paragraphs:
        return True

    matches = sum(1 for p in paragraphs if p[:100] in l_clean)
    return matches / len(paragraphs) >= threshold


def deduplicate_within_group(chapters_data):
    """Within a group of chapters, remove duplicates (same title, smaller is subset of larger)."""
    if len(chapters_data) <= 1:
        return chapters_data

    # Group by similar titles
    from collections import defaultdict
    title_groups = defaultdict(list)
    for idx, (num, content, wc) in enumerate(chapters_data):
        # Normalize title for comparison (first line of content is usually the title)
        first_line = content.split('\n')[0].strip('#').strip()
        # Use simplified key
        key = re.sub(r'[^a-z0-9]', '', first_line.lower())[:50]
        title_groups[key].append(idx)

    keep = set(range(len(chapters_data)))
    for key, indices in title_groups.items():
        if len(indices) > 1:
            # Multiple chapters with similar titles - keep the largest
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


def process_article(article_def):
    """Process one article definition and return (title, content, word_count)."""
    sources = article_def["sources"]
    mode = article_def["mode"]
    title = article_def["title"]

    # Read all source chapters
    chapters_data = []  # [(chapter_num, content, word_count)]
    for ch_num in sources:
        content, wc = read_chapter(ch_num)
        if content.strip():
            chapters_data.append((ch_num, content, wc))

    if not chapters_data:
        print(f"  WARNING: No content for article '{title[:60]}'")
        return title, "", 0

    if mode == "single":
        _, content, wc = chapters_data[0]
        return title, content, wc

    elif mode == "keep_largest":
        # Find the largest chapter
        chapters_data.sort(key=lambda x: x[2], reverse=True)
        largest_num, largest_content, largest_wc = chapters_data[0]

        for ch_num, content, wc in chapters_data[1:]:
            if is_subset(content, largest_content):
                print(f"    Removing duplicate ch {ch_num} ({wc}w) - subset of ch {largest_num} ({largest_wc}w)")
            else:
                # Not a subset - append unique content
                print(f"    Ch {ch_num} ({wc}w) has unique content, appending to ch {largest_num}")
                largest_content += "\n\n" + content
                largest_wc += wc

        return title, largest_content, largest_wc

    elif mode == "concatenate":
        # First remove within-group duplicates
        cleaned = deduplicate_within_group(chapters_data)

        # Filter out near-empty chapters (< 20 words)
        filtered = []
        for ch_num, content, wc in cleaned:
            if wc < 20:
                print(f"    Skipping near-empty ch {ch_num} ({wc}w)")
                continue
            filtered.append((ch_num, content, wc))

        if not filtered:
            return title, "", 0

        # Concatenate remaining chapters
        combined_parts = []
        for ch_num, content, wc in filtered:
            combined_parts.append(content.strip())

        combined = "\n\n---\n\n".join(combined_parts)
        total_wc = sum(wc for _, _, wc in filtered)
        return title, combined, total_wc


def main():
    print("=" * 70)
    print("REORGANIZING VOLUME 1 RESTRUCTURED CHAPTERS")
    print("=" * 70)

    # Read current metadata
    meta_path = RESTRUCTURED_DIR / "metadata.json"
    with open(meta_path) as f:
        old_meta = json.load(f)
    print(f"\nCurrent state: {len(old_meta['chapters'])} chapters")

    # Verify all source chapters exist
    all_sources = set()
    for art in ARTICLE_MAP:
        all_sources.update(art["sources"])

    # Check for any chapters not covered
    all_chapter_nums = {ch["chapter_number"] for ch in old_meta["chapters"]}
    uncovered = all_chapter_nums - all_sources - {1, 3}  # 1=Untitled, 3=Contents (skipped)
    if uncovered:
        print(f"\n  WARNING: Chapters not mapped to any article: {sorted(uncovered)}")
        print("  These will NOT be included. Verify they are truly unwanted (frontmatter, TOC, etc.)")

    # Backup current state
    print(f"\nBacking up to: {BACKUP_DIR}")
    shutil.copytree(RESTRUCTURED_DIR, BACKUP_DIR)

    # Process each article
    print(f"\nProcessing {len(ARTICLE_MAP)} articles from PDF Table of Contents...\n")
    new_chapters = []

    for idx, article_def in enumerate(ARTICLE_MAP):
        new_num = idx + 1
        title = article_def["title"]
        print(f"  [{new_num:2d}] {title[:70]}...")
        print(f"       Sources: ch {article_def['sources']} ({article_def['mode']})")

        title_out, content, wc = process_article(article_def)

        # Create filename
        slug = slugify(title_out)
        filename = f"{new_num:03d}-{slug}.md"

        new_chapters.append({
            "chapter_number": new_num,
            "title": title_out,
            "filename": filename,
            "word_count": wc,
            "source_chapters": article_def["sources"],
            "merge_mode": article_def["mode"]
        })

        print(f"       → {filename} ({wc}w)")
        print()

    # Delete old chapter files
    print("Removing old chapter files...")
    for f in CHAPTERS_DIR.glob("*.md"):
        f.unlink()

    # Write new chapter files
    print(f"Writing {len(new_chapters)} new chapter files...")
    for ch in new_chapters:
        # Re-read and process (we need to do this again since we deleted files)
        pass

    # Actually, let's do it properly - process and write in one pass
    # Re-read from backup
    backup_chapters_dir = BACKUP_DIR / "chapters"
    backup_meta_path = BACKUP_DIR / "metadata.json"

    # Re-read metadata from backup for chapter file lookups
    with open(backup_meta_path) as f:
        backup_meta = json.load(f)

    chapter_file_map = {}
    for ch in backup_meta["chapters"]:
        chapter_file_map[ch["chapter_number"]] = ch["filename"]

    # Process and write each new chapter
    for ch_info in new_chapters:
        sources = ch_info["source_chapters"]
        mode = ch_info["merge_mode"]

        # Read source chapters from backup
        chapters_data = []
        for ch_num in sources:
            if ch_num in chapter_file_map:
                filepath = backup_chapters_dir / chapter_file_map[ch_num]
                if filepath.exists():
                    content = filepath.read_text(encoding="utf-8")
                    wc = len(content.split())
                    chapters_data.append((ch_num, content, wc))

        # Process based on mode
        if mode == "single" and chapters_data:
            final_content = chapters_data[0][1]
        elif mode == "keep_largest" and chapters_data:
            chapters_data.sort(key=lambda x: x[2], reverse=True)
            final_content = chapters_data[0][1]
            for ch_num, content, wc in chapters_data[1:]:
                if not is_subset(content, final_content):
                    final_content += "\n\n" + content
        elif mode == "concatenate" and chapters_data:
            cleaned = deduplicate_within_group(chapters_data)
            filtered = [(n, c, w) for n, c, w in cleaned if w >= 20]
            final_content = "\n\n---\n\n".join(c.strip() for _, c, _ in filtered) if filtered else ""
        else:
            final_content = ""

        # Ensure title is at the top
        if final_content and not final_content.strip().startswith('#'):
            final_content = f"# {ch_info['title']}\n\n{final_content}"

        # Update word count
        ch_info["word_count"] = len(final_content.split())

        # Write file
        output_path = CHAPTERS_DIR / ch_info["filename"]
        output_path.write_text(final_content, encoding="utf-8")

    # Remove merge metadata from chapter entries (clean up)
    clean_chapters = []
    for ch in new_chapters:
        clean_chapters.append({
            "chapter_number": ch["chapter_number"],
            "title": ch["title"],
            "filename": ch["filename"],
            "word_count": ch["word_count"]
        })

    # Write new metadata
    new_meta = {
        "volume_number": 1,
        "total_pages": old_meta.get("total_pages", 626),
        "total_words": sum(ch["word_count"] for ch in clean_chapters),
        "total_articles": len(clean_chapters),
        "chapters": clean_chapters,
        "reorganized": True,
        "reorganized_date": datetime.now().isoformat(),
        "reorganization_note": "Restructured to match PDF Table of Contents (65 articles). Duplicates removed, split sections merged."
    }

    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump(new_meta, f, indent=2, ensure_ascii=False)

    # Summary
    print("\n" + "=" * 70)
    print("REORGANIZATION COMPLETE")
    print("=" * 70)
    print(f"  Old chapters: {len(old_meta['chapters'])}")
    print(f"  New chapters: {len(clean_chapters)}")
    print(f"  Total words:  {new_meta['total_words']:,}")
    print(f"  Backup at:    {BACKUP_DIR}")
    print()

    # Verify no content lost
    old_total = old_meta.get("total_words", 0)
    new_total = new_meta["total_words"]
    # New total should be less (removed duplicates, frontmatter) but not drastically less
    skipped_chapters = {1, 3}  # Untitled + Contents
    skipped_words = sum(ch.get("word_count", 0) for ch in old_meta["chapters"]
                        if ch["chapter_number"] in skipped_chapters)
    expected_loss = skipped_words  # The chapters we intentionally skipped
    print(f"  Word count check:")
    print(f"    Old total:      {old_total:,}")
    print(f"    Skipped (1,3):  {skipped_words:,}")
    print(f"    New total:      {new_total:,}")
    # Duplicate removal reduces word count further, which is expected
    actual_loss = old_total - new_total
    print(f"    Net reduction:  {actual_loss:,} words (from duplicate removal + frontmatter skip)")
    if actual_loss > old_total * 0.15:
        print(f"    ⚠ WARNING: Loss exceeds 15%! Please verify manually.")
    else:
        print(f"    ✓ Loss within expected range (< 15%)")


if __name__ == "__main__":
    main()
