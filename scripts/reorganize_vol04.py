#!/usr/bin/env python3
"""
Reorganize Volume 4 restructured chapters to match the PDF's Table of Contents.
PDF has 72 articles (numbered 1-71, with #71 duplicated) + 7 appendices.
Current restructured: 104 chapters → target: 80 (1 foreword + 72 articles + 7 appendices).
"""

import json
import re
import shutil
from pathlib import Path
from datetime import datetime

BASE = Path("/home/pawan/Documents/rpsaraf-collection")
RESTRUCTURED_DIR = BASE / "restructured" / "vol-04"
CHAPTERS_DIR = RESTRUCTURED_DIR / "chapters"
BACKUP_DIR = BASE / "restructured" / ("vol-04-backup-" + datetime.now().strftime("%Y%m%d_%H%M%S"))

# ──────────────────────────────────────────────
# MAPPING: PDF article → old chapter numbers + mode
#
# Skip: Ch 1 (title 104w), Ch 3 (contents 979w), Ch 90 (APPENDICES 2w)
#
# Duplicates (keep_largest):
#   Ch 6(308w)/7(2075w) – Punjab Elections
#   Ch 21(268w)/22(6387w) – Emerging Global Reality
#   Ch 55(259w)/56(1413w) – Forum Statement
#   Ch 59(299w)/60(1109w) – Sustainable Lifestyle
#   Ch 91(247w)/92(1154w) – UN Declaration appendix
#
# Split sub-sections (concatenate):
#   Ch 9-19 (11 ch) – Nature and Man
#   Ch 94(674w)/95(1092w) – Dunkel Draft appendix
#   Ch 98-103 (6 ch) – JK Historical Documents
# ──────────────────────────────────────────────

ARTICLE_MAP = [
    # Foreword
    {"title": "Foreword", "sources": [2], "mode": "single"},

    # PDF 1 (Mar 1992)
    {"title": "1991-92 Central Budget: National Gains & Pains",
     "sources": [4], "mode": "single"},

    # PDF 2 (Apr 1992)
    {"title": "New Context Demands A New Approach On Jammu-Kashmir",
     "sources": [5], "mode": "single"},

    # PDF 3 (Apr 1992) - Ch 6 (308w intro) + Ch 7 (2075w full)
    {"title": "On Punjab Elections",
     "sources": [6, 7], "mode": "keep_largest"},

    # PDF 4 (Jun 1992)
    {"title": "Historic Earth Summit—First Step Towards A New Environmental & Developmental International Order",
     "sources": [8], "mode": "single"},

    # PDF 5 (Jul 1992) - Ch 9-19: "Nature and Man" split into 11 sub-sections
    {"title": "Nature And Man—An Attempt To Understand Reality",
     "sources": [9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19], "mode": "concatenate"},

    # PDF 6 (Sep 1992)
    {"title": "Sustained Development Model Calls For An Agenda",
     "sources": [20], "mode": "single"},

    # PDF 7 (Sep 1992) - Ch 21 (268w intro) + Ch 22 (6387w full)
    {"title": "Emerging Global Reality—Implications And Options",
     "sources": [21, 22], "mode": "keep_largest"},

    # PDF 8 (Sep 1992)
    {"title": "Historical March Of Human Rights With Special Reference To Kashmir And Punjab",
     "sources": [23], "mode": "single"},

    # PDF 9 (Dec 1992)
    {"title": "India's Future Demands A Just Kashmir Solution, That Is Fair To All Concerned Entities",
     "sources": [24], "mode": "single"},

    # PDF 10 (Dec 1992)
    {"title": "Supreme Court's Ambiguous Verdict On Reservations",
     "sources": [25], "mode": "single"},

    # PDF 11 (Dec 1992)
    {"title": "Ayodhya Mandir-Masjid Dispute: A Totally Unproductive But Highly Emotive Agenda",
     "sources": [26], "mode": "single"},

    # PDF 12 (Dec 1992)
    {"title": "Nation's Survival At Stake",
     "sources": [27], "mode": "single"},

    # PDF 13 (Mar 1993)
    {"title": "Trade Unionism Today",
     "sources": [28], "mode": "single"},

    # PDF 14 (Mar 1993)
    {"title": "India's Survival Calls For Two Types Of Democratic Unity",
     "sources": [29], "mode": "single"},

    # PDF 15 (Mar 1993)
    {"title": "A Moment Of Truth For Our Nation",
     "sources": [30], "mode": "single"},

    # PDF 16 (Mar 1993)
    {"title": "Need To Get To The Root Of Our National Malady",
     "sources": [31], "mode": "single"},

    # PDF 17 (Mar 1993)
    {"title": "What Realism Demands Of Our Nation",
     "sources": [32], "mode": "single"},

    # PDF 18 (Mar 1993)
    {"title": "Union Budget 1993-94: Dual Perspective, Correct Priorities And Dubious Style",
     "sources": [33], "mode": "single"},

    # PDF 19 (Apr 1993)
    {"title": "Dunkel Draft—An Attempt At Recolonisation Or Globalisation?",
     "sources": [34], "mode": "single"},

    # PDF 20 (Apr 1993)
    {"title": "Indian Economy's Modernisation Demands Agricultural Restructuring",
     "sources": [35], "mode": "single"},

    # PDF 21 (Apr 1993)
    {"title": "The Eighth Congress Of The IDP",
     "sources": [36], "mode": "single"},

    # PDF 22 (May 1993)
    {"title": "Constitution Of The I.D.P.",
     "sources": [37], "mode": "single"},

    # PDF 23 (Jun 1993)
    {"title": "Politics Of Scam Stars: Country Heading Towards Destabilisation",
     "sources": [38], "mode": "single"},

    # PDF 24 (Jun 1993)
    {"title": "Pollution And Population Challenge To Bio-Survival",
     "sources": [39], "mode": "single"},

    # PDF 25 (Jun 1993)
    {"title": "Realism Demands A Joint Indo-Pak Control Over Kashmir",
     "sources": [40], "mode": "single"},

    # PDF 26 (Jul 1993)
    {"title": "Bloody Saga Of Bosnian-Yugoslavian Tragedy—Culpability Of Germany, EC & US",
     "sources": [41], "mode": "single"},

    # PDF 27 (Jul 1993)
    {"title": "Pakistani Politics Towards A Positive Direction",
     "sources": [42], "mode": "single"},

    # PDF 28 (Jul 1993)
    {"title": "Indian Nationalism Faces Its Moment Of Truth",
     "sources": [43], "mode": "single"},

    # PDF 29 (Jul 1993)
    {"title": "Issues In Focus: Cryogenic Rocket Deal And G-7 Tokyo Summit",
     "sources": [44], "mode": "single"},

    # PDF 30 (Aug 1993)
    {"title": "National Scenario: Communalisation Of Politics",
     "sources": [45], "mode": "single"},

    # PDF 31 (Aug 1993)
    {"title": "Politics Of Gun Will Complicate Kashmir Problem",
     "sources": [46], "mode": "single"},

    # PDF 32 (Sep 1993)
    {"title": "Sino-Indian Border Agreement: A Great Step Taken After Huge National Loss",
     "sources": [47], "mode": "single"},

    # PDF 33 (Sep 1993)
    {"title": "Israeli-Palestinian Accord: Opening To A Historic Mid-East Peace",
     "sources": [48], "mode": "single"},

    # PDF 34 (Sep 1993)
    {"title": "PSLV Fad: Should It Be A Priority For A Poor Country?",
     "sources": [49], "mode": "single"},

    # PDF 35 (Sep 1993)
    {"title": "Seven Time Bombs Ticking Before Our Country",
     "sources": [50], "mode": "single"},

    # PDF 36 (Oct 1993)
    {"title": "National Human Rights Commission: A Cosmetic Entity",
     "sources": [51], "mode": "single"},

    # PDF 37 (Oct 1993)
    {"title": "Question Of Jammu-Kashmir's Accession To India",
     "sources": [52], "mode": "single"},

    # PDF 38 (Dec 1993)
    {"title": "1993 Assembly Elections: Further Boost To Primordialism And Devaluation",
     "sources": [53], "mode": "single"},

    # PDF 39 (Dec 1993)
    {"title": "Armed Confrontation In Kashmir: No End Of Tunnel In Sight",
     "sources": [54], "mode": "single"},

    # PDF 40 (Dec 1993) - Ch 55 (259w intro) + Ch 56 (1413w full)
    {"title": "Statement By Forum For Peaceful Resolution Of Jammu-Kashmir Problem",
     "sources": [55, 56], "mode": "keep_largest"},

    # PDF 41 (Jan 1994)
    {"title": "GATT's New Global Trade Order",
     "sources": [57], "mode": "single"},

    # PDF 42 (Jan 1994)
    {"title": "JPC Report Indicates Scams Will Go On Happening",
     "sources": [58], "mode": "single"},

    # PDF 43 (Jan 1994) - Ch 59 (299w intro) + Ch 60 (1109w full)
    {"title": "Sustainable Lifestyle: The Way Out",
     "sources": [59, 60], "mode": "keep_largest"},

    # PDF 44 (Jan 1994)
    {"title": "East Asia Economic Miracle",
     "sources": [61], "mode": "single"},

    # PDF 45 (Jan 1994)
    {"title": "South Asia: World's Poorest Region",
     "sources": [62], "mode": "single"},

    # PDF 46 (Jan 1994)
    {"title": "Possibility Of An Indo-Pak Conflict Goes Up",
     "sources": [63], "mode": "single"},

    # PDF 47 (Mar 1994)
    {"title": "Should We Support Parties That Criminalise Political Life",
     "sources": [64], "mode": "single"},

    # PDF 48 (Mar 1994)
    {"title": "Geneva UNHRC Meet: Need To Draw Correct Lessons",
     "sources": [65], "mode": "single"},

    # PDF 49 (Mar 1994)
    {"title": "Union Budget 1994-95: Why Manmohanomics Is Going Bust",
     "sources": [66], "mode": "single"},

    # PDF 50 (Apr 1994)
    {"title": "GATT's Myths And Realities",
     "sources": [67], "mode": "single"},

    # PDF 51 (May 1994)
    {"title": "Judiciary Needs Cleansing Effect Of Peoples' Sunlight",
     "sources": [68], "mode": "single"},

    # PDF 52 (May 1994)
    {"title": "A Desirable And Viable Jammu-Kashmir Solution—Indo-Pak Condominium Over The State With Full Autonomy To Each Ethnic Identity",
     "sources": [69], "mode": "single"},

    # PDF 53 (May 1994)
    {"title": "For A N-Weapons Free World Vest N-Weapons Control In UN",
     "sources": [70], "mode": "single"},

    # PDF 54 (Jun 1994)
    {"title": "Seshan-Khairnar Phenomenon Highlights Rottenness Of Indian System",
     "sources": [71], "mode": "single"},

    # PDF 55 (Jun 1994)
    {"title": "VP-Mulayam-Kanshi Parivar Caste Politics In Crisis",
     "sources": [72], "mode": "single"},

    # PDF 56 (Jun 1994)
    {"title": "Narsimha Rao's Three Years: High On Corruption, Low On Human Development",
     "sources": [73], "mode": "single"},

    # PDF 57 (Jun 1994)
    {"title": "Khalistani Militancy: Punjab Crisis, Minorities And Unity Of India",
     "sources": [74], "mode": "single"},

    # PDF 58 (Jul 1994)
    {"title": "Unitary Indian Nationalism: Basis Of Hindu-Muslim Discord",
     "sources": [75], "mode": "single"},

    # PDF 59 (Aug 1994)
    {"title": "Constitutional Aspect: Demand For Special Status To Punjab",
     "sources": [76], "mode": "single"},

    # PDF 60 (Aug 1994)
    {"title": "Jammu-Kashmir Problem: Defuse Last Flashpoint Of Cold War",
     "sources": [77], "mode": "single"},

    # PDF 61 (Aug 1994)
    {"title": "TADA: State Terrorist (Perpetuation) Law",
     "sources": [78], "mode": "single"},

    # PDF 62 (Aug 1994)
    {"title": "Population Problem: Needed A People-Oriented, Women-Centred, Rational Approach",
     "sources": [79], "mode": "single"},

    # PDF 63 (Oct 1994)
    {"title": "Purpose Of Education To Promote Search For Truth",
     "sources": [80], "mode": "single"},

    # PDF 64 (Oct 1994)
    {"title": "Riots And Law Enforcement",
     "sources": [81], "mode": "single"},

    # PDF 65 (Oct 1994)
    {"title": "India's Chronic Price Rise",
     "sources": [82], "mode": "single"},

    # PDF 66 (Oct 1994)
    {"title": "Poverty Alleviation Demands Change In Anti-Poor, Anti-Ecology Model",
     "sources": [83], "mode": "single"},

    # PDF 67 (Oct 1994)
    {"title": "Sustainable Development: A Pro-Nature Pro-People Process",
     "sources": [84], "mode": "single"},

    # PDF 68 (Dec 1994)
    {"title": "India, Pakistan And Jammu-Kashmir: All Would Gain In Partnership",
     "sources": [85], "mode": "single"},

    # PDF 69 (Dec 1994)
    {"title": "Human Gender Equity: Need Of A Fair And Just Society",
     "sources": [86], "mode": "single"},

    # PDF 70 (Dec 1994)
    {"title": "Where Corruption Holds Sway; Fairness And Justice Run Away",
     "sources": [87], "mode": "single"},

    # PDF 71a (Dec 1994)
    {"title": "World Unemployment Solution Lies In Sustainable Development",
     "sources": [88], "mode": "single"},

    # PDF 71b (Dec 1994) - duplicate numbering in PDF
    {"title": "Will The Centre Hold Together?",
     "sources": [89], "mode": "single"},

    # ── APPENDICES ──

    # Appendix 1 - Ch 91 (247w intro) + Ch 92 (1154w full)
    {"title": "Appendix 1: Declaration Adopted At The UN Conference On Environment And Development",
     "sources": [91, 92], "mode": "keep_largest"},

    # Appendix 2
    {"title": "Appendix 2: Universal Declaration Of Human Rights",
     "sources": [93], "mode": "single"},

    # Appendix 3 - Ch 94 (674w) + Ch 95 (1092w) parts of Dunkel Draft
    {"title": "Appendix 3: Dunkel Draft By A. V. Ganesan",
     "sources": [94, 95], "mode": "concatenate"},

    # Appendix 4
    {"title": "Appendix 4: Some GATT Related Concepts",
     "sources": [96], "mode": "single"},

    # Appendix 5
    {"title": "Appendix 5: Referendum And Sovereign Kashmir Not Feasible: US",
     "sources": [97], "mode": "single"},

    # Appendix 6 - Ch 98-103 (6 chapters) all parts of JK Historical Documents
    {"title": "Appendix 6: Historical Documents Regarding Jammu-Kashmir's Accession To India",
     "sources": [98, 99, 100, 101, 102, 103], "mode": "concatenate"},

    # Appendix 7
    {"title": "Appendix 7: Terrorism And Law Enforcement",
     "sources": [104], "mode": "single"},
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
    print("REORGANIZING VOLUME 4 RESTRUCTURED CHAPTERS")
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
    uncovered = all_chapter_nums - all_sources - {1, 3, 90}  # Skip title + contents + appendices header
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
        "volume_number": 4,
        "total_pages": old_meta.get("total_pages", 0),
        "total_words": sum(ch["word_count"] for ch in new_chapters),
        "total_articles": len(new_chapters),
        "chapters": new_chapters,
        "reorganized": True,
        "reorganized_date": datetime.now().isoformat(),
        "reorganization_note": "Restructured to match PDF Table of Contents (72 articles + 7 appendices + foreword). Duplicates removed, split sections merged."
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
                        if ch["chapter_number"] in {1, 3, 90})
    actual_loss = old_total - new_total
    print(f"\n  Word count check:")
    print(f"    Old total:      {old_total:,}")
    print(f"    Skipped (1,3,90): {skipped_words:,}")
    print(f"    New total:      {new_total:,}")
    print(f"    Net reduction:  {actual_loss:,} words")
    if actual_loss > old_total * 0.15:
        print(f"    ⚠ WARNING: Loss exceeds 15%! Verify manually.")
    else:
        print(f"    ✓ Loss within expected range (< 15%)")


if __name__ == "__main__":
    main()
