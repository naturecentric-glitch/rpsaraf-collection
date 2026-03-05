#!/usr/bin/env python3
"""
Reorganize Volume 6 restructured chapters to match the PDF's Table of Contents.
PDF has 65 articles + Foreword + Annexure. Current restructured: 105 chapters.

PDF TOC (from "R.P. Saraf Collected Works, Vol. 6.pdf"):
  1-65 numbered articles (June 1986 – March 1988)
  Annexure 1: Facts Concerning Wars + Facts Concerning English

Skipped chapters:
  Ch 1  – Title page (39w)
  Ch 3  – Contents page (799w)
  Ch 105 – Vol VII placeholder (315w)

Key merges:
  Art 2:  Ch 5-12  (Second Congress minutes, 8 day-by-day chapters)
  Art 3:  Ch 13-15 (Document adopted + sub-sections II, III)
  Art 4:  Ch 16-17 (Ideological-Political report + IMB)
  Art 6:  Ch 19-21 (Programme draft + sub-sections II, III)
  Art 12: Ch 27-28 (Crisis in Punjab – duplicate, keep_largest)
  Art 16: Ch 32-33 (Assam Accord – duplicate, keep_largest)
  Art 28: Ch 45-46 (LDC Debt – duplicate, keep_largest)
  Art 35: Ch 53-56 (IDF Programme + constitution + charter)
  Art 36: Ch 57-59 (IFARW Programme + constitution + charter)
  Art 47: Ch 70-71 (Key Points + Mass Demands)
  Art 48: Ch 72-74 (IDWF Programme + constitution + charter)
  Art 49: Ch 75-78 (IDSF Programme + constitution + charter)
  Art 50: Ch 79-80 (Centre-State Relations + Modifications)
  Art 61: Ch 91-93 (Third Congress minutes)
  Art 62: Ch 94-97 (Inaugural Address + concepts; 96/97 duplicate)
  Art 63: Ch 98-99 (Programme + sub-section III)
"""

import json
import re
import shutil
from pathlib import Path
from datetime import datetime

BASE = Path("/home/pawan/Documents/rpsaraf-collection")
RESTRUCTURED_DIR = BASE / "restructured" / "vol-06"
CHAPTERS_DIR = RESTRUCTURED_DIR / "chapters"
BACKUP_DIR = BASE / "restructured" / ("vol-06-backup-" + datetime.now().strftime("%Y%m%d_%H%M%S"))

# ──────────────────────────────────────────────────────────────────────────────
# MAPPING: PDF article → old chapter numbers + mode
#
# Skip: Ch 1 (Title 39w), Ch 3 (Contents 799w), Ch 105 (Vol VII 315w)
# ──────────────────────────────────────────────────────────────────────────────

ARTICLE_MAP = [
    # Foreword
    {"title": "Foreword", "sources": [2], "mode": "single",
     "date": ""},

    # PDF 1 – June 1986
    {"title": "From Proletarian Viewpoint to Internationalist Democratic Viewpoint",
     "sources": [4], "mode": "single",
     "date": "June 1986"},

    # PDF 2 – June 1986 (8 sub-chapters: intro, GS speech, day-by-day, decisions)
    {"title": "Minutes of the Second Congress of the Internationalist Democratic Party",
     "sources": [5, 6, 7, 8, 9, 10, 11, 12], "mode": "concatenate",
     "date": "June 1986"},

    # PDF 3 – June 1986 (main doc + sections II, III)
    {"title": "Document Adopted at the Second Congress of the Internationalist Democratic Party",
     "sources": [13, 14, 15], "mode": "concatenate",
     "date": "June 1986"},

    # PDF 4 – June 1986 (report + IMB appendix)
    {"title": "Ideological-Political-Organisational Report of the Second Congress",
     "sources": [16, 17], "mode": "concatenate",
     "date": "June 1986"},

    # PDF 5 – Sep 1986
    {"title": "Introduction to Party Programme and Rules (Drafts)",
     "sources": [18], "mode": "single",
     "date": "September 1986"},

    # PDF 6 – Sep 1986 (programme draft + sections II, III)
    {"title": "Programme of the Internationalist Democratic Party (Draft)",
     "sources": [19, 20, 21], "mode": "concatenate",
     "date": "September 1986"},

    # PDF 7 – Sep 1986
    {"title": "Rules of the Internationalist Democratic Party (Draft)",
     "sources": [22], "mode": "single",
     "date": "September 1986"},

    # PDF 8 – Dec 1986
    {"title": "Popularise Party's Plan for India's Democratisation",
     "sources": [23], "mode": "single",
     "date": "December 1986"},

    # PDF 9 – Dec 1986
    {"title": "The Issue of India's Official Language",
     "sources": [24], "mode": "single",
     "date": "December 1986"},

    # PDF 10 – Dec 1986
    {"title": "The Issue of National Anthem",
     "sources": [25], "mode": "single",
     "date": "December 1986"},

    # PDF 11 – Dec 1986
    {"title": "The Issue in Punjab",
     "sources": [26], "mode": "single",
     "date": "December 1986"},

    # PDF 12 – Dec 1986 (Ch 27/28 are duplicate split; keep largest)
    {"title": "Crisis in Punjab Gets Deeper",
     "sources": [27, 28], "mode": "keep_largest",
     "date": "December 1986"},

    # PDF 13 – Dec 1986
    {"title": "The Issue of Gorkhaland",
     "sources": [29], "mode": "single",
     "date": "December 1986"},

    # PDF 14 – Dec 1986
    {"title": "Linguistic Turmoil in Goa",
     "sources": [30], "mode": "single",
     "date": "December 1986"},

    # PDF 15 – Dec 1986
    {"title": "Tripura Insurgency Intensifies",
     "sources": [31], "mode": "single",
     "date": "December 1986"},

    # PDF 16 – Dec 1986 (Ch 32/33 are duplicate split; keep largest)
    {"title": "Assam Accord in Danger",
     "sources": [32, 33], "mode": "keep_largest",
     "date": "December 1986"},

    # PDF 17 – Dec 1986
    {"title": "Private Mail Censorship—An Undemocratic Move",
     "sources": [34], "mode": "single",
     "date": "December 1986"},

    # PDF 18 – Dec 1986
    {"title": "Supreme Court Declares Unlawful the Practice of Ordinance Raj",
     "sources": [35], "mode": "single",
     "date": "December 1986"},

    # PDF 19 – Dec 1986
    {"title": "Hazardous Firms Liable to Compensate Victims",
     "sources": [36], "mode": "single",
     "date": "December 1986"},

    # PDF 20 – Dec 1986
    {"title": "Indian Economy's 1986 Performance Unsatisfactory",
     "sources": [37], "mode": "single",
     "date": "December 1986"},

    # PDF 21 – Dec 1986
    {"title": "Karachi's Ghastly Ethnic Riot",
     "sources": [38], "mode": "single",
     "date": "December 1986"},

    # PDF 22 – Dec 1986
    {"title": "Demand for Democracy in China",
     "sources": [39], "mode": "single",
     "date": "December 1986"},

    # PDF 23 – Dec 1986
    {"title": "Andrei Sakharov's Release",
     "sources": [40], "mode": "single",
     "date": "December 1986"},

    # PDF 24 – Dec 1986
    {"title": "Big Powers Gain Dominant Say in UN Budget",
     "sources": [41], "mode": "single",
     "date": "December 1986"},

    # PDF 25 – Dec 1986
    {"title": "Reagan Faces Crisis of Public Confidence",
     "sources": [42], "mode": "single",
     "date": "December 1986"},

    # PDF 26 – Dec 1986
    {"title": "Settlement Chances of Tamil Problem Increase in Sri Lanka",
     "sources": [43], "mode": "single",
     "date": "December 1986"},

    # PDF 27 – Dec 1986
    {"title": "Call for a Government of National Unity in Afghanistan",
     "sources": [44], "mode": "single",
     "date": "December 1986"},

    # PDF 28 – Dec 1986 (Ch 45/46 are duplicate split; keep largest)
    {"title": "Less Developed Countries Owe Over One Trillion Dollar Debt",
     "sources": [45, 46], "mode": "keep_largest",
     "date": "December 1986"},

    # PDF 29 – Dec 1986
    {"title": "Cuba Faces Serious Economic Difficulties",
     "sources": [47], "mode": "single",
     "date": "December 1986"},

    # PDF 30 – Dec 1986
    {"title": "World Economic Growth Sluggish in 1986-87",
     "sources": [48], "mode": "single",
     "date": "December 1986"},

    # PDF 31 – Dec 1986
    {"title": "\u201cAll or Nothing\u201d Approach of Superpowers on Disarmament",
     "sources": [49], "mode": "single",
     "date": "December 1986"},

    # PDF 32 – Dec 1986
    {"title": "Russia Follows China in Opening Its Door to Western Capital",
     "sources": [50], "mode": "single",
     "date": "December 1986"},

    # PDF 33 – March 1987
    {"title": "Reshaping India's Unfair Electoral Process",
     "sources": [51], "mode": "single",
     "date": "March 1987"},

    # PDF 34 – March 1987
    {"title": "Dim Prospects for the 1987 Global Economy",
     "sources": [52], "mode": "single",
     "date": "March 1987"},

    # PDF 35 – March 1987 (programme + constitution norms + charter)
    {"title": "Programme and Constitution of the Internationalist Democratic Front (IDF) (Draft)",
     "sources": [53, 54, 55, 56], "mode": "concatenate",
     "date": "March 1987"},

    # PDF 36 – March 1987 (programme + constitution + charter)
    {"title": "Programme and Constitution of the Internationalist Front against Reactionary Wars (IFARW) (Draft)",
     "sources": [57, 58, 59], "mode": "concatenate",
     "date": "March 1987"},

    # PDF 37 – March 1987
    {"title": "The Issue between the President and the Prime Minister",
     "sources": [60], "mode": "single",
     "date": "March 1987"},

    # PDF 38 – March 1987
    {"title": "A Partial Commission's Unscrupulous Report",
     "sources": [61], "mode": "single",
     "date": "March 1987"},

    # PDF 39 – March 1987
    {"title": "Babri Masjid Issue",
     "sources": [62], "mode": "single",
     "date": "March 1987"},

    # PDF 40 – March 1987
    {"title": "Both Communist Parties Again in a Dilemma",
     "sources": [63], "mode": "single",
     "date": "March 1987"},

    # PDF 41 – March 1987
    {"title": "War Scare between India and Pakistan",
     "sources": [64], "mode": "single",
     "date": "March 1987"},

    # PDF 42 – March 1987
    {"title": "What Should be India's Response to Pak A-Bomb",
     "sources": [65], "mode": "single",
     "date": "March 1987"},

    # PDF 43 – March 1987
    {"title": "Relation between Religion and Politics",
     "sources": [66], "mode": "single",
     "date": "March 1987"},

    # PDF 44 – March 1987
    {"title": "The Slogan of a Presidential Form of Government",
     "sources": [67], "mode": "single",
     "date": "March 1987"},

    # PDF 45 – March 1987
    {"title": "The Problem of Unemployment",
     "sources": [68], "mode": "single",
     "date": "March 1987"},

    # PDF 46 – March 1987
    {"title": "Exposure of the Weaknesses of an Unfair Social Order; Time for Stock-taking",
     "sources": [69], "mode": "single",
     "date": "March 1987"},

    # PDF 47 – March 1987 (Key Points + Mass Demands tail section)
    {"title": "Key Points in Our Present Mass Explanation",
     "sources": [70, 71], "mode": "concatenate",
     "date": "March 1987"},

    # PDF 48 – March 1987 (programme + constitution + charter)
    {"title": "Programme and Constitution of the Internationalist Democratic Workers Federation (Draft)",
     "sources": [72, 73, 74], "mode": "concatenate",
     "date": "March 1987"},

    # PDF 49 – March 1987 (header + programme + constitution + charter)
    {"title": "Programme and Constitution of the Internationalist Democratic Students Front (Draft)",
     "sources": [75, 76, 77, 78], "mode": "concatenate",
     "date": "March 1987"},

    # PDF 50 – March 1987 (main article + constitutional modifications)
    {"title": "The Question of Centre-State Relations",
     "sources": [79, 80], "mode": "concatenate",
     "date": "March 1987"},

    # PDF 51 – June 1987
    {"title": "Spectre of Famine over India and Our Task",
     "sources": [81], "mode": "single",
     "date": "June 1987"},

    # PDF 52 – June 1987
    {"title": "Rout of the Congress in Haryana Poll",
     "sources": [82], "mode": "single",
     "date": "June 1987"},

    # PDF 53 – June 1987
    {"title": "The Problem of Corruption in India",
     "sources": [83], "mode": "single",
     "date": "June 1987"},

    # PDF 54 – June 1987
    {"title": "How is the Indian Economy Today?",
     "sources": [84], "mode": "single",
     "date": "June 1987"},

    # PDF 55 – June 1987
    {"title": "Political Turmoil in India's Social Process",
     "sources": [85], "mode": "single",
     "date": "June 1987"},

    # PDF 56 – Sep 1987
    {"title": "Question of Building a National Alternative in India",
     "sources": [86], "mode": "single",
     "date": "September 1987"},

    # PDF 57 – Sep 1987
    {"title": "Rajiv's Lankan Accord Proves a Misadventure",
     "sources": [87], "mode": "single",
     "date": "September 1987"},

    # PDF 58 – Sep 1987
    {"title": "Problems of Nationalities, Minorities and Dalits and Restructuring of India on the Principles of Federalism and Autonomy",
     "sources": [88], "mode": "single",
     "date": "September 1987"},

    # PDF 59 – Sep 1987
    {"title": "Formation of Jammu State Would Benefit the People of Jammu-Kashmir as well as India",
     "sources": [89], "mode": "single",
     "date": "September 1987"},

    # PDF 60 – Sep 1987
    {"title": "Centre Should Open Dialogue with All Sikh Organisations and Suggest Regional Autonomy as Solution of Punjab Problem",
     "sources": [90], "mode": "single",
     "date": "September 1987"},

    # PDF 61 – March 1988 (Third Congress minutes + discussion + concluding speech)
    {"title": "Minutes of the Third Congress of the Internationalist Democratic Party",
     "sources": [91, 92, 93], "mode": "concatenate",
     "date": "March 1988"},

    # PDF 62 – March 1988 (inaugural address + concept sections; Ch 96/97 duplicate)
    {"title": "Inaugural Address by the General Secretary",
     "sources": [94, 95, 96, 97], "mode": "concatenate",
     "date": "March 1988"},

    # PDF 63 – March 1988 (programme + section III sub-chapter)
    {"title": "Programme of the Internationalist Democratic Party",
     "sources": [98, 99], "mode": "concatenate",
     "date": "March 1988"},

    # PDF 64 – March 1988
    {"title": "Rules of the Internationalist Democratic Party",
     "sources": [100], "mode": "single",
     "date": "March 1988"},

    # PDF 65 – March 1988
    {"title": "Present Situation and Our Tasks on the Party and Mass Fronts",
     "sources": [101], "mode": "single",
     "date": "March 1988"},

    # Annexure
    {"title": "Annexure: Facts Concerning Wars and Facts Concerning English",
     "sources": [102, 103, 104], "mode": "concatenate",
     "date": ""},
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
    """Check if smaller_text content is mostly contained within larger_text."""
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
    """Remove duplicate sub-chapters within a concatenation group."""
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
                    print(f"    Removing duplicate ch {chapters_data[idx][0]} ({wc}w) "
                          f"- subset of ch {chapters_data[largest_idx][0]} ({word_counts[0][1]}w)")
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
    print("REORGANIZING VOLUME 6 RESTRUCTURED CHAPTERS")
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
    skipped = {1, 3, 105}
    uncovered = all_chapter_nums - all_sources - skipped
    if uncovered:
        print(f"\n  WARNING: Chapters not mapped: {sorted(uncovered)}")
    else:
        print(f"\n  All chapters mapped (skipping {sorted(skipped)})")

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
        date = article_def.get("date", "")

        print(f"  [{new_num:2d}] {title[:70]}...")
        print(f"       Sources: ch {sources} ({mode})")

        final_content = process_article(article_def, backup_meta, backup_chapters_dir)

        if final_content and not final_content.strip().startswith('#'):
            final_content = f"# {title}\n\n{final_content}"

        wc = len(final_content.split()) if final_content else 0
        slug = slugify(title)
        filename = f"{new_num:03d}-{slug}.md"

        ch_entry = {
            "chapter_number": new_num,
            "title": title,
            "filename": filename,
            "word_count": wc,
            "_content": final_content
        }
        if date:
            ch_entry["date"] = date

        new_chapters.append(ch_entry)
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
        "volume_number": 6,
        "total_pages": old_meta.get("total_pages", 0),
        "total_words": sum(ch["word_count"] for ch in new_chapters),
        "total_articles": len(new_chapters),
        "chapters": new_chapters,
        "reorganized": True,
        "reorganized_date": datetime.now().isoformat(),
        "reorganization_note": (
            "Restructured to match PDF Table of Contents "
            "(65 articles + Foreword + Annexure = 67 entries). "
            "Duplicates removed, split sections merged."
        )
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
                        if ch["chapter_number"] in skipped)
    actual_loss = old_total - new_total
    print(f"\n  Word count check:")
    print(f"    Old total:        {old_total:,}")
    print(f"    Skipped (1,3,105): {skipped_words:,}")
    print(f"    New total:        {new_total:,}")
    print(f"    Net difference:   {actual_loss:,} words")
    if actual_loss > old_total * 0.15:
        print(f"    ⚠ WARNING: Loss exceeds 15%! Verify manually.")
    else:
        print(f"    ✓ Difference within expected range (< 15%)")

    # Print index table
    print("\n" + "=" * 70)
    print("INDEX TABLE — Volume 6")
    print("=" * 70)
    print(f"{'#':>3}  {'Date':<16} {'Title':<65} {'Words':>6}")
    print("-" * 95)
    for ch in new_chapters:
        d = ch.get("date", "")
        print(f"{ch['chapter_number']:3d}  {d:<16} {ch['title'][:65]:<65} {ch['word_count']:6,}")
    print("-" * 95)
    print(f"{'':>3}  {'':16} {'TOTAL':<65} {new_meta['total_words']:6,}")


if __name__ == "__main__":
    main()
