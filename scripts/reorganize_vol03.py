#!/usr/bin/env python3
"""
Reorganize Volume 3 restructured chapters to match the PDF's Table of Contents (80 articles).
Same approach as Vol 1 & 2: remove duplicates, merge split sub-sections.
"""

import json
import re
import shutil
from pathlib import Path
from datetime import datetime

BASE = Path("/home/pawan/Documents/rpsaraf-collection")
RESTRUCTURED_DIR = BASE / "restructured" / "vol-03"
CHAPTERS_DIR = RESTRUCTURED_DIR / "chapters"
BACKUP_DIR = BASE / "restructured" / ("vol-03-backup-" + datetime.now().strftime("%Y%m%d_%H%M%S"))

# ──────────────────────────────────────────────
# MAPPING: PDF article → old chapter numbers + mode
#
# Current chapters (93):
#   1=Untitled, 2=Foreword, 3=Contents, 4-93=articles
#
# PDF TOC has 80 articles. Key issues:
#   - Ch 22+23+24: Article 19 split into 3 sub-sections
#   - Ch 52+53: Article 47 split (main + section V)
#   - Ch 57(6w)+58: Article 51 duplicate intro stub
#   - Ch 62(298w)+63(2650w): Article 55 duplicate pair
#   - Ch 65(270w)+66(7322w)+67(370w)+68(4354w): Article 57 split + duplicates
#   - Ch 71+72: Article 60 split into 2 parts
#   - Ch 78(271w)+79(5387w): Article 66 duplicate pair
#   - Ch 90(283w)+91(4007w): Article 78 duplicate pair
# ──────────────────────────────────────────────

ARTICLE_MAP = [
    # Frontmatter
    {"title": "Foreword", "sources": [2], "mode": "single"},

    # PDF 1 (Feb 1995)
    {"title": "Future Of India And Pakistan Lies In Cooperation",
     "sources": [4], "mode": "single"},

    # PDF 2 (Feb 1995)
    {"title": "Problem Of Minorities In India, Pakistan And Bangladesh",
     "sources": [5], "mode": "single"},

    # PDF 3 (May 1995)
    {"title": "Copenhagen Social Summit",
     "sources": [6], "mode": "single"},

    # PDF 4 (May 1995)
    {"title": "More On Question Of Human Rights With Special Reference To Punjab & Kashmir",
     "sources": [7], "mode": "single"},

    # PDF 5 (May 1995)
    {"title": "What Type Of Future Awaits Our Nation?",
     "sources": [8], "mode": "single"},

    # PDF 6 (May 1995)
    {"title": "Eighth SAARC Summit",
     "sources": [9], "mode": "single"},

    # PDF 7 (May 1995)
    {"title": "An Uncertain Future",
     "sources": [10], "mode": "single"},

    # PDF 8 (May 1995)
    {"title": "Cherar-e-Sharief Tragedy Reiterates Need For Trilateral Talks And Not Elections",
     "sources": [11], "mode": "single"},

    # PDF 9 (May 1995)
    {"title": "NPT—An Unjust Pact, Needs UN Assembly Control",
     "sources": [12], "mode": "single"},

    # PDF 10 (May 1995)
    {"title": "Supreme Court Directive On Common Civil Code; Real Issue Is Gender Equality",
     "sources": [13], "mode": "single"},

    # PDF 11 (Jun 1995)
    {"title": "\"An Undeclared Indo-Pak War In Kashmir\"; Jammu-Kashmir People Can Be The Best Mediators",
     "sources": [14], "mode": "single"},

    # PDF 12 (Jun 1995)
    {"title": "Forging Cooperation In South Asia—Problems And Prospects",
     "sources": [15], "mode": "single"},

    # PDF 13 (Aug 1995)
    {"title": "An Unprecedented National Crisis And Our Option",
     "sources": [16], "mode": "single"},

    # PDF 14 (Aug 1995)
    {"title": "Major Parties' Credibility Crisis And Our Option",
     "sources": [17], "mode": "single"},

    # PDF 15 (Aug 1995)
    {"title": "Still An Inequalitarian And Irrational World",
     "sources": [18], "mode": "single"},

    # PDF 16 (Oct 1995)
    {"title": "Jammu-Kashmir Problem—Exploring It From A New Angle",
     "sources": [19], "mode": "single"},

    # PDF 17 (Nov 1995)
    {"title": "Gender Equality—A Top Item Of World Agenda",
     "sources": [20], "mode": "single"},

    # PDF 18 (Nov 1995)
    {"title": "Punjab Today—Standing Between Chaos And Order",
     "sources": [21], "mode": "single"},

    # PDF 19 (Feb 1996) - Ch 22 main, 23+24 sub-sections
    {"title": "India's Moment Of Satyamev Jayate",
     "sources": [22, 23, 24], "mode": "concatenate"},

    # PDF 20 (May 1996)
    {"title": "Hindutva Politics Vs False Secular Politics: Two Faces Of Political Opportunism",
     "sources": [25], "mode": "single"},

    # PDF 21 (May 1996)
    {"title": "1996 Poll Verdict Initiates A New Federal/Confederal Process",
     "sources": [26], "mode": "single"},

    # PDF 22 (May 1996)
    {"title": "Lok Sabha Elections in Jammu-Kashmir—Neither Free Nor Fair",
     "sources": [27], "mode": "single"},

    # PDF 23 (May 1996)
    {"title": "A Note From The IDP To The APHC",
     "sources": [28], "mode": "single"},

    # PDF 24 (Aug 1996)
    {"title": "IDP's Second Note To APHC For Discussion",
     "sources": [29], "mode": "single"},

    # PDF 25 (Aug 1996)
    {"title": "IDP's Third Note To APHC For Discussion",
     "sources": [30], "mode": "single"},

    # PDF 26 (Aug 1996)
    {"title": "Jammu-Kashmir Assembly Elections: Facts Speak For Themselves",
     "sources": [31], "mode": "single"},

    # PDF 27 (Aug 1996)
    {"title": "Jammu-Kashmir Assembly Elections: No Genuine Democratic Process Possible Unless Preceded By Trilateral Talks",
     "sources": [32], "mode": "single"},

    # PDF 28 (Aug 1996)
    {"title": "Jammu-Kashmir Assembly Elections: Old Wine In New Bottles",
     "sources": [33], "mode": "single"},

    # PDF 29 (Aug 1996)
    {"title": "Jammu-Kashmir Assembly Elections: Neither Gun Nor Fake Elections Can Be A Route To Jammu-Kashmir Solution",
     "sources": [34], "mode": "single"},

    # PDF 30 (Aug 1996)
    {"title": "Jammu-Kashmir Assembly Elections: Ballot And Bullet Going Together",
     "sources": [35], "mode": "single"},

    # PDF 31 (Aug 1996)
    {"title": "Jammu-Kashmir Problem: Social Reality Demands A Politics Of Peace",
     "sources": [36], "mode": "single"},

    # PDF 32 (Oct 1996)
    {"title": "How Is Human Society Behaving Today",
     "sources": [37], "mode": "single"},

    # PDF 33 (Oct 1996)
    {"title": "India's Hour Of Crisis",
     "sources": [38], "mode": "single"},

    # PDF 34 (Oct 1996)
    {"title": "IDP's Eleventh Congress",
     "sources": [39], "mode": "single"},

    # PDF 35 (Jan 1997)
    {"title": "Post-Election Jammu-Kashmir Scenario And Its Demands (A Note To APHC, November 26, 1996)",
     "sources": [40], "mode": "single"},

    # PDF 36 (Jan 1997)
    {"title": "India's National Process Heading Towards An Uncertain Future",
     "sources": [41], "mode": "single"},

    # PDF 37 (Jan 1997)
    {"title": "On Punjab Assembly Elections: IDP's Standpoint",
     "sources": [42], "mode": "single"},

    # PDF 38 (Jan 1997)
    {"title": "Why Should The People Of Barnala Vote For The Internationalist Democratic Party And Its Candidate",
     "sources": [43], "mode": "single"},

    # PDF 39 (Jan 1997)
    {"title": "IDP's Agenda For India's Democratisation",
     "sources": [44], "mode": "single"},

    # PDF 40 (Jan 1997)
    {"title": "IDP's Approach On Woman-Man Relations",
     "sources": [45], "mode": "single"},

    # PDF 41 (Jan 1997)
    {"title": "IDP's Programme Concerning Poor, Houseless, Disabled, Refugees, SCs & STs, Religious And Cultural Minorities, Health-Care And Population Control",
     "sources": [46], "mode": "single"},

    # PDF 42 (Jan 1997)
    {"title": "IDP's Approach Concerning Agriculture And Small, Middle And Rich Farmers And Rural Development In Punjab",
     "sources": [47], "mode": "single"},

    # PDF 43 (Jan 1997)
    {"title": "IDP's Programme For Urban Infrastructure, Unemployed, Students, Youth, Administrative Services, Armed Forces, Ex-Soldiers And Trade And Industry",
     "sources": [48], "mode": "single"},

    # PDF 44 (Jan 1997)
    {"title": "IDP's Programme For Urban And Rural Workers",
     "sources": [49], "mode": "single"},

    # PDF 45 (Feb 1997)
    {"title": "Indo-Pak Peace Process And Jammu-Kashmir Problem",
     "sources": [50], "mode": "single"},

    # PDF 46 (Feb 1997)
    {"title": "Post-Election Punjab Situation And Its Demands",
     "sources": [51], "mode": "single"},

    # PDF 47 (Mar 1997) - Ch 52 main + Ch 53 sub-section V
    {"title": "An Attempt To Understand Historic Reality",
     "sources": [52, 53], "mode": "concatenate"},

    # PDF 48 (May 1997)
    {"title": "Peace And Harmony In South Asia",
     "sources": [54], "mode": "single"},

    # PDF 49 (May 1997)
    {"title": "Peace And Harmony In Jammu-Kashmir",
     "sources": [55], "mode": "single"},

    # PDF 50 (May 1997)
    {"title": "1997 Budget Not Grounded In Economic Realities",
     "sources": [56], "mode": "single"},

    # PDF 51 (May 1997) - Ch 57 is 6w stub, Ch 58 is full article
    {"title": "Deve Gowda Replaced By Gujaral: India's Fumbling Political Process",
     "sources": [57, 58], "mode": "keep_largest"},

    # PDF 52 (Jun 1997)
    {"title": "Regional Autonomy—An Agenda Of Peaceful, Not Confrontationist Situation",
     "sources": [59], "mode": "single"},

    # PDF 53 (Jun 1997)
    {"title": "Jammu-Kashmir Problem: New Social Realities And Past Lessons Demand New Initiatives",
     "sources": [60], "mode": "single"},

    # PDF 54 (Jun 1997)
    {"title": "Fifty Years Of Indian Independence: Indian Minorities, Punjab Problem And Human Rights",
     "sources": [61], "mode": "single"},

    # PDF 55 (Jul 1997) - Ch 62 (298w) duplicate intro, Ch 63 (2650w) full
    {"title": "What Should Be Done And How It Is To Be Done",
     "sources": [62, 63], "mode": "keep_largest"},

    # PDF 56 (Jul 1997)
    {"title": "A Review Of IDP's Theoretical And Practical Line",
     "sources": [64], "mode": "single"},

    # PDF 57 (Aug 1997) - Ch 65 (270w) intro, Ch 66 (7322w) parts I-III, Ch 67 (370w) intro, Ch 68 (4354w) part IV
    # Two pairs with same title: (65,66) and (67,68). Concatenate with dedup keeps 66+68.
    {"title": "Pre-1947 And Post-1947 Indian Nationalism",
     "sources": [65, 66, 67, 68], "mode": "concatenate"},

    # PDF 58 (Nov 1997)
    {"title": "Science-Technology And Engineering For Achieving Sustainable And Equitable Development",
     "sources": [69], "mode": "single"},

    # PDF 59 (Jan 1998)
    {"title": "An Unsuitable System And Unscrupulous Style Pushing India Towards Disaster; India Needs A Restructuring Agenda",
     "sources": [70], "mode": "single"},

    # PDF 60 (Mar 1998) - Ch 71 main + Ch 72 sub-section VII
    {"title": "India's Instability Reflects Voters Troubled Mindset, Federalism Alone Provides Answer",
     "sources": [71, 72], "mode": "concatenate"},

    # PDF 61 (May 1998)
    {"title": "Future Of India And Pakistan Lies Together But JK Is A Sine Qua Non For Both; Solution Lies In Joint Indo-Pak Control Over Jammu-Kashmir",
     "sources": [73], "mode": "single"},

    # PDF 62 (May 1998)
    {"title": "Threat Comes From Inside, Not Outside (IDP's Statement On Indo-Pak N-Explosions)",
     "sources": [74], "mode": "single"},

    # PDF 63 (May 1998)
    {"title": "Right And Wrong Of N-Weaponry",
     "sources": [75], "mode": "single"},

    # PDF 64 (May 1998)
    {"title": "For Building A Prosperous South Asia, Make It A Conflict And Nuclear-Free Zone",
     "sources": [76], "mode": "single"},

    # PDF 65 (May 1998)
    {"title": "Demand UN Assembly Control Over N-Weapons",
     "sources": [77], "mode": "single"},

    # PDF 66 (Aug 1998) - Ch 78 (271w intro stub) + first part of Ch 79 (up to "State Of Indian Agriculture")
    # Ch 79 contains BOTH articles 66 and 67 merged. Split at "### State Of Indian Agriculture Today".
    {"title": "Evolution Of Agriculture In History",
     "sources": [78, 79], "mode": "split_first"},

    # PDF 67 (Aug 1998) - Second part of Ch 79, starting from "### State Of Indian Agriculture Today"
    {"title": "State Of Indian Agriculture Today",
     "sources": [79], "mode": "split_second"},

    # PDF 68 (Aug 1998)
    {"title": "What Has Gone Wrong With Indian Agriculture",
     "sources": [80], "mode": "single"},

    # PDF 69 (Aug 1998)
    {"title": "What Indian Agriculture Demands Today",
     "sources": [81], "mode": "single"},

    # PDF 70 (Aug 1998)
    {"title": "India's 'Green Revolution' Agriculture In A Bind; Punjab Faces A Serious Agricultural Crisis",
     "sources": [82], "mode": "single"},

    # PDF 71 (Aug 1998)
    {"title": "Challenges Of India's Dryland Farming",
     "sources": [83], "mode": "single"},

    # PDF 72 (Aug 1998)
    {"title": "Indian Forests Demand A Joint Management Of Forest Dwellers And Officials",
     "sources": [84], "mode": "single"},

    # PDF 73 (Dec 1998)
    {"title": "Asia In A Multi-Polar World",
     "sources": [85], "mode": "single"},

    # PDF 74 (Dec 1998)
    {"title": "New Economic & Political Situation In Asia—Its Tendencies And Prospects Of Development",
     "sources": [86], "mode": "single"},

    # PDF 75 (Dec 1998)
    {"title": "Role Of NGOs In Strengthening Mutual Understanding, Security And Cooperation In Asia",
     "sources": [87], "mode": "single"},

    # PDF 76 (Dec 1998)
    {"title": "Present State Of Human Interdependence And Its Priorities",
     "sources": [88], "mode": "single"},

    # PDF 77 (Dec 1998)
    {"title": "State Of Affairs In South Asia And Its Needs",
     "sources": [89], "mode": "single"},

    # PDF 78 (Dec 1998) - Ch 90 (283w) intro, Ch 91 (4007w) full
    {"title": "Present Indian Realities And Their Demands",
     "sources": [90, 91], "mode": "keep_largest"},

    # PDF 79 (Dec 1998)
    {"title": "Signals From November 1998 Assembly Elections",
     "sources": [92], "mode": "single"},

    # PDF 80 (Dec 1998)
    {"title": "On Jammu-Kashmir",
     "sources": [93], "mode": "single"},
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


SPLIT_MARKER = "### State Of Indian Agriculture Today"


def split_chapter_79(content):
    """Split ch 79 at the 'State Of Indian Agriculture Today' heading.
    Returns (part1_evolution, part2_state)."""
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if line.strip().startswith(SPLIT_MARKER):
            part1 = '\n'.join(lines[:i]).strip()
            part2 = '\n'.join(lines[i:]).strip()
            return part1, part2
    # If marker not found, return full content as part1
    return content, ""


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

    elif mode == "split_first" and chapters_data:
        # Ch 78 (intro stub) + first part of ch 79 (before "State Of Indian Agriculture Today")
        # Sources: [78, 79]. Keep ch 78 if not subset, + first part of 79.
        ch79_content = ""
        ch78_content = ""
        for ch_num, content, wc in chapters_data:
            if ch_num == 79:
                ch79_content = content
            elif ch_num == 78:
                ch78_content = content
        part1, _ = split_chapter_79(ch79_content)
        # ch78 (271w) is likely subset of part1 (1864w)
        if ch78_content and not is_subset(ch78_content, part1):
            if verbose:
                print(f"    Ch 78 has unique content, prepending")
            return ch78_content.strip() + "\n\n---\n\n" + part1
        else:
            if verbose and ch78_content:
                print(f"    Removing duplicate ch 78 (subset of ch 79 part 1)")
            return part1

    elif mode == "split_second" and chapters_data:
        # Second part of ch 79; from "State Of Indian Agriculture Today" onward
        for ch_num, content, wc in chapters_data:
            if ch_num == 79:
                _, part2 = split_chapter_79(content)
                return part2
        return ""

    return ""


def main():
    print("=" * 70)
    print("REORGANIZING VOLUME 3 RESTRUCTURED CHAPTERS")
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
    uncovered = all_chapter_nums - all_sources - {1, 3}  # Skip Untitled + Contents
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
            "_content": final_content  # stash for writing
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
        del ch_info["_content"]  # remove stash before saving metadata

    # Write metadata
    new_meta = {
        "volume_number": 3,
        "total_pages": old_meta.get("total_pages", 0),
        "total_words": sum(ch["word_count"] for ch in new_chapters),
        "total_articles": len(new_chapters),
        "chapters": new_chapters,
        "reorganized": True,
        "reorganized_date": datetime.now().isoformat(),
        "reorganization_note": "Restructured to match PDF Table of Contents (80 articles + foreword). Duplicates removed, split sections merged."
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
                        if ch["chapter_number"] in {1, 3})
    actual_loss = old_total - new_total
    print(f"\n  Word count check:")
    print(f"    Old total:      {old_total:,}")
    print(f"    Skipped (1,3):  {skipped_words:,}")
    print(f"    New total:      {new_total:,}")
    print(f"    Net reduction:  {actual_loss:,} words")
    if actual_loss > old_total * 0.15:
        print(f"    ⚠ WARNING: Loss exceeds 15%! Verify manually.")
    else:
        print(f"    ✓ Loss within expected range (< 15%)")


if __name__ == "__main__":
    main()
