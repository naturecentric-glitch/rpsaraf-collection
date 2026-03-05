#!/usr/bin/env python3
"""
Reorganize Volume 2 restructured chapters to match the PDF's Table of Contents (44 articles).
Same approach as Vol 1: remove duplicates, merge split sub-sections.
"""

import json
import os
import re
import shutil
from pathlib import Path
from datetime import datetime

BASE = Path("/home/pawan/Documents/rpsaraf-collection")
RESTRUCTURED_DIR = BASE / "restructured" / "vol-02"
CHAPTERS_DIR = RESTRUCTURED_DIR / "chapters"
BACKUP_DIR = BASE / "restructured" / ("vol-02-backup-" + datetime.now().strftime("%Y%m%d_%H%M%S"))

# ──────────────────────────────────────────────
# MAPPING: PDF article → old chapter numbers + mode
# ──────────────────────────────────────────────

ARTICLE_MAP = [
    # Frontmatter
    {"title": "Foreword", "sources": [2], "mode": "single"},

    # PDF Article 1 (Sep 2000)
    {"title": "Marxism—A Theory Of Economic Fundamentalism; Introspection Time For Marxists",
     "sources": [4], "mode": "single"},

    # PDF Article 2 (Sep 2000) - Ch 5 is main, 6-9 are sub-sections
    {"title": "Gandhism—A Theory Of Reformed Hindu Humanism",
     "sources": [5, 6, 7, 8, 9], "mode": "concatenate"},

    # PDF Article 3 (Sep 2000)
    {"title": "RSS' Hindutva—A Theory Of Hindu Fundamentalism; Truth Demands Introspection From Sangh Parivar",
     "sources": [10], "mode": "single"},

    # PDF Article 4 (Sep 2000)
    {"title": "Mandalism—A Caste-Based Theory Of Fake Justice",
     "sources": [11], "mode": "single"},

    # PDF Article 5 (Sep 2000)
    {"title": "Caste Hierarchy—An Outgoing Unjust And Oppressive Theory",
     "sources": [12], "mode": "single"},

    # PDF Article 6 (Feb 1999)
    {"title": "Indo-Pak Summit: The Issue Is Clear—Either Build A Bright Future Together Or Perish By Fighting Each Other",
     "sources": [13], "mode": "single"},

    # PDF Article 7 (Feb 1999)
    {"title": "Indian Budget 1999-2000 On The Fiscal Brink",
     "sources": [14], "mode": "single"},

    # PDF Article 8 (May 1999)
    {"title": "India's 1999-General Elections: Change For The Better Or Face Gradual Destabilisation",
     "sources": [15], "mode": "single"},

    # PDF Article 9 (May 1999)
    {"title": "Kargil Conflict And Festering Jammu-Kashmir Problem: Product Of Jingoist Indo-Pak Nationalisms; Way Out In Inter-Dependent National Vision",
     "sources": [16], "mode": "single"},

    # PDF Article 10 (May 1999)
    {"title": "Quality Of Human Rights Reflects The Nature Of A Social System, Peoples Awakening Main Guarantee For Ensuring Human Rights",
     "sources": [17], "mode": "single"},

    # PDF Article 11 (Aug 1999) - Ch 18 main, 19-21 sub-sections
    {"title": "Challenges Facing India At The Threshold Of 3rd Millennium; Heading Towards An Uncertain Future; Needed A New Vision Of Inter-Dependence Of Nations",
     "sources": [18, 19, 20, 21], "mode": "concatenate"},

    # PDF Article 12 (Oct 1999) - Ch 22 main, 23-24 sub-sections
    {"title": "Humanity Entering A New Millennium",
     "sources": [22, 23, 24], "mode": "concatenate"},

    # PDF Article 13 (Dec 1999)
    {"title": "N-weapons—A Threat To All Living Organisms, A Product Of Hawkish Nationalism, Demand Time-Bound Destruction And Interim UN Control",
     "sources": [25], "mode": "single"},

    # PDF Article 14 (Dec 1999)
    {"title": "1999-Peoples Message: No Single Party Worthy Of Ruling Alone",
     "sources": [26], "mode": "single"},

    # PDF Article 15 (Dec 1999)
    {"title": "Jammu-Kashmir Problem: Hawkish Line Will Doom Us All, Common Solution Saves Jammu-Kashmir, Pakistan And India",
     "sources": [27], "mode": "single"},

    # PDF Article 16 (Dec 1999) - Ch 28 main, 29-34 sub-sections
    {"title": "Presidential Address: Vajpayee Government's Misdirected Agenda",
     "sources": [28, 29, 30, 31, 32, 33, 34], "mode": "concatenate"},

    # PDF Article 17 (Jan 2000) - Ch 35 main, 36 sub-section
    {"title": "More On Trade Unionism Today: Main Issue Is To End Labour Subordination And Establish Labour-Capital Partnership",
     "sources": [35, 36], "mode": "concatenate"},

    # PDF Article 18 (Feb 2000) - Ch 37 is tiny intro, 38 is full article
    {"title": "Rationality And Relevance Of Autonomy In The Context Of Jammu-Kashmir Problem (Social Truth Always Lies In Realism, Not Conformism)",
     "sources": [37, 38], "mode": "keep_largest"},

    # PDF Article 19 (Feb 2000)
    {"title": "Problem Of Child Labour—The Worst Social Crime",
     "sources": [39], "mode": "single"},

    # PDF Article 20 (Apr 2000) - Ch 40 main, 41-42 sub-sections
    {"title": "Jammu-Kashmir Problem: The Choice Is Clear—Conciliation And Development Or Confrontation And Destabilisation",
     "sources": [40, 41, 42], "mode": "concatenate"},

    # PDF Article 21 (May 2000)
    {"title": "A Note To APHC Executive",
     "sources": [43], "mode": "single"},

    # PDF Article 22 (May 2000)
    {"title": "Our Party's Chronic Problem (A Rolling Stone Gathers No Mass)",
     "sources": [44], "mode": "single"},

    # PDF Article 23 (Feb 2001)
    {"title": "National Formulas Are Not Answers To Global Problems; Times Call For An Environment And Human-Friendly Agenda",
     "sources": [45], "mode": "single"},

    # PDF Article 24 (Feb 2001)
    {"title": "A Pro-Nature And Pro-Human Agriculture Alone Can Serve Human Community",
     "sources": [46], "mode": "single"},

    # PDF Article 25 (Feb 2001) - Ch 47+48+49+50 sub-sections of same article
    {"title": "Programme And Constitution Of The Kheti Bari And Kisan Vikas Front, Punjab",
     "sources": [47, 48, 49, 50], "mode": "concatenate"},

    # PDF Article 26 (Feb 2001)
    {"title": "Situation Of Electric Power Sector With Particular Reference To Punjab: Needed An Environment And Human-Friendly Development Model",
     "sources": [51], "mode": "single"},

    # PDF Article 27 (Feb 2001)
    {"title": "State Of The Telecom Sector In India: Both Corporate And Government-Led Sectors Have Lost Their Validity, Needed An Environment And Human-Based Model",
     "sources": [52], "mode": "single"},

    # PDF Article 28 (Jul 2001)
    {"title": "Basic Declaration Of The Front For Trilateral Resolution Of JK Problem, Its Evolutionary Process And Future",
     "sources": [53], "mode": "single"},

    # PDF Article 29 (Jul 2001)
    {"title": "Tripartite Dialogue—A Realistic Way To Solve JK Problem; Tripartite Solution—The Most Appropriate Answer To JK Problem",
     "sources": [54], "mode": "single"},

    # PDF Article 30 (Jul 2001)
    {"title": "World's General Trend Points Out A Common Future Of India, Pakistan And JK People",
     "sources": [55], "mode": "single"},

    # PDF Article 31 (Jul 2001)
    {"title": "Front For The Trilateral Resolution Of JK Problem, Press Release",
     "sources": [56], "mode": "single"},

    # PDF Article 32 (Jul 2001)
    {"title": "An Appeal To The Indo-Pak Summit By The Front For The Trilateral Resolution Of JK Problem",
     "sources": [57], "mode": "single"},

    # PDF Article 33 (Jul 2001)
    {"title": "Agra Summit And Thereafter",
     "sources": [58], "mode": "single"},

    # PDF Article 34 (Jul 2001)
    {"title": "Declaration Of Jammu Division As A Disturbed Area Is No Answer To JK Problem",
     "sources": [59], "mode": "single"},

    # PDF Article 35 (Sep 2001) - Ch 60 main, 61-62 sub-sections
    {"title": "Defining Moment For The World: Both Super-Powerism And Terrorism Are Socially Undesirable; Needed A Pro-Human And Pro-Nature Agenda",
     "sources": [60, 61, 62], "mode": "concatenate"},

    # PDF Article 36 (Nov 2001)
    {"title": "Nation-State: Main Factor Of Creating Terrorism; Both State And Group Terrorisms Are Equally Inhuman; Military Solution Has Become A Non-Solution",
     "sources": [63], "mode": "single"},

    # PDF Article 37 (Jan 2002)
    {"title": "Peace And Reconciliation Is The Demand Of Our Times; Today Dialogue Is The Only Proper Way To Resolve All Human Conflicts",
     "sources": [64], "mode": "single"},

    # PDF Article 38 (Jan 2002)
    {"title": "Rising Tension Between India And Pakistan And The Way-Out",
     "sources": [65], "mode": "single"},

    # PDF Article 39 (Jan 2002)
    {"title": "A Letter From Front For The Trilateral Resolution Of JK Problem Addressed To Mr. Colin Powell, The US Foreign Secretary On Present Indo-Pak Stand-off And JK Problem",
     "sources": [66], "mode": "single"},

    # PDF Article 40 (Mar 2002)
    {"title": "Way-Out Of Workers Spiraling Depression: Ending Labour Subordination And Establishing Labour-Capital Partnership",
     "sources": [67], "mode": "single"},

    # PDF Article 41 (May 2002) - Ch 68 main, 69-73 sub-sections
    {"title": "An Attempt To Understand Change And Development In Human Society",
     "sources": [68, 69, 70, 71, 72, 73], "mode": "concatenate"},

    # PDF Article 42 (Jun 2002) - Ch 74 main, 75-76 sub-sections
    {"title": "2002-Themes Of World Economic Forum, UN-World Summit And World Social Forum On World Inequality And Poverty And An Alternative Nature-Human Centric Model",
     "sources": [74, 75, 76], "mode": "concatenate"},

    # PDF Article 43 (Aug 2002) - Ch 77 intro, 78-80 sub-sections
    {"title": "An Appeal To 2002-UN World Summit On Sustainable Development In Johannesburg: Choice Is Clear—Survival Or Extinction; There Is No Third Alternative",
     "sources": [77, 78, 79, 80], "mode": "concatenate"},

    # PDF Article 44 (Oct 2002) - Ch 81 intro, 82-84 sub-sections
    {"title": "2002-Johannesburg UN Earth Summit Pushes Human Community Towards A Dangerous Course By Adopting Corporate Agenda As The Engine Of Sustainable Development",
     "sources": [81, 82, 83, 84], "mode": "concatenate"},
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


def main():
    print("=" * 70)
    print("REORGANIZING VOLUME 2 RESTRUCTURED CHAPTERS")
    print("=" * 70)

    meta_path = RESTRUCTURED_DIR / "metadata.json"
    with open(meta_path) as f:
        old_meta = json.load(f)
    print(f"\nCurrent state: {len(old_meta['chapters'])} chapters")

    # Check for unmapped chapters
    all_sources = set()
    for art in ARTICLE_MAP:
        all_sources.update(art["sources"])
    all_chapter_nums = {ch["chapter_number"] for ch in old_meta["chapters"]}
    uncovered = all_chapter_nums - all_sources - {1, 3}  # Skip Untitled + Contents
    if uncovered:
        print(f"\n  WARNING: Chapters not mapped: {sorted(uncovered)}")

    # Backup
    print(f"\nBacking up to: {BACKUP_DIR}")
    shutil.copytree(RESTRUCTURED_DIR, BACKUP_DIR)

    # Read backup metadata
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

        # Read source chapters from backup
        chapters_data = []
        for ch_num in sources:
            content, wc = read_chapter_from_backup(ch_num, backup_meta, backup_chapters_dir)
            if content.strip():
                chapters_data.append((ch_num, content, wc))

        # Process based on mode
        if mode == "single" and chapters_data:
            final_content = chapters_data[0][1]
        elif mode == "keep_largest" and chapters_data:
            chapters_data.sort(key=lambda x: x[2], reverse=True)
            final_content = chapters_data[0][1]
            for ch_num, content, wc in chapters_data[1:]:
                if not is_subset(content, final_content):
                    print(f"    Ch {ch_num} ({wc}w) has unique content, appending")
                    final_content += "\n\n" + content
                else:
                    print(f"    Removing duplicate ch {ch_num} ({wc}w)")
        elif mode == "concatenate" and chapters_data:
            cleaned = deduplicate_within_group(chapters_data)
            filtered = [(n, c, w) for n, c, w in cleaned if w >= 20]
            final_content = "\n\n---\n\n".join(c.strip() for _, c, _ in filtered) if filtered else ""
        else:
            final_content = ""

        # Ensure title at top
        if final_content and not final_content.strip().startswith('#'):
            final_content = f"# {title}\n\n{final_content}"

        wc = len(final_content.split())
        slug = slugify(title)
        filename = f"{new_num:03d}-{slug}.md"

        new_chapters.append({
            "chapter_number": new_num,
            "title": title,
            "filename": filename,
            "word_count": wc
        })

        print(f"       → {filename} ({wc}w)\n")

    # Delete old chapter files and write new ones
    print("Removing old chapter files...")
    for f in CHAPTERS_DIR.glob("*.md"):
        f.unlink()

    print(f"Writing {len(new_chapters)} new chapter files...")
    # Re-process and write (need to redo since we deleted originals)
    for idx, article_def in enumerate(ARTICLE_MAP):
        ch_info = new_chapters[idx]
        sources = article_def["sources"]
        mode = article_def["mode"]

        chapters_data = []
        for ch_num in sources:
            content, wc = read_chapter_from_backup(ch_num, backup_meta, backup_chapters_dir)
            if content.strip():
                chapters_data.append((ch_num, content, wc))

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

        if final_content and not final_content.strip().startswith('#'):
            final_content = f"# {ch_info['title']}\n\n{final_content}"

        ch_info["word_count"] = len(final_content.split())
        output_path = CHAPTERS_DIR / ch_info["filename"]
        output_path.write_text(final_content, encoding="utf-8")

    # Write new metadata
    new_meta = {
        "volume_number": 2,
        "total_pages": old_meta.get("total_pages", 0),
        "total_words": sum(ch["word_count"] for ch in new_chapters),
        "total_articles": len(new_chapters),
        "chapters": new_chapters,
        "reorganized": True,
        "reorganized_date": datetime.now().isoformat(),
        "reorganization_note": "Restructured to match PDF Table of Contents (44 articles + foreword = 45). Duplicates removed, split sections merged."
    }

    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump(new_meta, f, indent=2, ensure_ascii=False)

    # Rebuild full-text.md
    parts = []
    for ch in new_chapters:
        fp = CHAPTERS_DIR / ch["filename"]
        if fp.exists():
            parts.append(fp.read_text(encoding="utf-8").strip())
    full_text = "\n\n---\n\n".join(parts)
    (RESTRUCTURED_DIR / "full-text.md").write_text(full_text, encoding="utf-8")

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
    skipped_chapters = {1, 3}
    skipped_words = sum(ch.get("word_count", 0) for ch in old_meta["chapters"]
                        if ch["chapter_number"] in skipped_chapters)
    actual_loss = old_total - new_total
    print(f"\n  Word count check:")
    print(f"    Old total:      {old_total:,}")
    print(f"    Skipped (1,3):  {skipped_words:,}")
    print(f"    New total:      {new_total:,}")
    print(f"    Net reduction:  {actual_loss:,} words")
    if actual_loss > old_total * 0.15:
        print(f"    ⚠ WARNING: Loss exceeds 15%! Please verify manually.")
    else:
        print(f"    ✓ Loss within expected range (< 15%)")


if __name__ == "__main__":
    main()
