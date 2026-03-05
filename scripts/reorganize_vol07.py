#!/usr/bin/env python3
"""
Reorganize Volume 7 restructured chapters to match the PDF's Table of Contents.
PDF has 81 articles + Foreword + 2 Annexures. Current restructured: 154 chapters.

PDF TOC (from "R.P. Saraf Collected Works, Vol. 7.pdf"):
  1-81 numbered articles (March 1984 – March 1986)
  Annexure 1: Facts Speak for Themselves
  Annexure 2: Facts Concerning Science, Imperialist Rearmament and System and India

Skipped chapters:
  Ch 1   – Title page (38w)
  Ch 3   – Contents page (925w)
  Ch 154 – Bio/placeholder (211w)

Key merges:
  Art 19:  Ch 22 (World Monopoly Capitalism, 11743w)
  Art 20:  Ch 23 (Our Reply to RCP criticism, titled differently but content is the reply)
  Art 22:  Ch 25-41 (On Our Party Methodology + all Charters, Charts, Study Circles)
  Art 42:  Ch 61+62 (Present State of Global Economy – duplicate, keep_largest)
  Art 53:  Ch 73+74 (Rajiv-Longowal Pact + 11-point agreement)
  Art 67:  Ch 88+89 (UNO Population Report – duplicate, keep_largest)
  Art 74:  Ch 96+97 (Expose Parliamentarianism – duplicate, keep_largest)
  Art 80:  Ch 103+104 (IDF Programme + Charter of Mass Demands)
  Annex 2: Ch 107-153 (all statistical/factual sub-sections)
"""

import json
import re
import shutil
from pathlib import Path
from datetime import datetime

BASE = Path("/home/pawan/Documents/rpsaraf-collection")
RESTRUCTURED_DIR = BASE / "restructured" / "vol-07"
CHAPTERS_DIR = RESTRUCTURED_DIR / "chapters"
BACKUP_DIR = BASE / "restructured" / ("vol-07-backup-" + datetime.now().strftime("%Y%m%d_%H%M%S"))

# ──────────────────────────────────────────────────────────────────────────────
# MAPPING: PDF article → old chapter numbers + mode
#
# Skip: Ch 1 (Title 38w), Ch 3 (Contents 925w), Ch 154 (Bio 211w)
# ──────────────────────────────────────────────────────────────────────────────

ARTICLE_MAP = [
    # Foreword
    {"title": "Foreword", "sources": [2], "mode": "single",
     "date": ""},

    # PDF 1 – March 1984
    {"title": "Nuclear World Imperialist War is Not Inevitable; It can, and must, be Averted through Mass Action",
     "sources": [4], "mode": "single",
     "date": "March 1984"},

    # PDF 2 – March 1984
    {"title": "Declining Economic Position of US Monopoly Capital",
     "sources": [5], "mode": "single",
     "date": "March 1984"},

    # PDF 3 – March 1984
    {"title": "Andropov's Demise and Chernenko's Succession",
     "sources": [6], "mode": "single",
     "date": "March 1984"},

    # PDF 4 – March 1984
    {"title": "Russian Claim on Aid to LDCs Challenged",
     "sources": [7], "mode": "single",
     "date": "March 1984"},

    # PDF 5 – March 1984
    {"title": "Surfacing of Russo-Cuban Differences",
     "sources": [8], "mode": "single",
     "date": "March 1984"},

    # PDF 6 – March 1984
    {"title": "1,400 Hangings in China in 1983",
     "sources": [9], "mode": "single",
     "date": "March 1984"},

    # PDF 7 – March 1984
    {"title": "China Offers to Store Nuclear Waste",
     "sources": [10], "mode": "single",
     "date": "March 1984"},

    # PDF 8 – March 1984
    {"title": "China's Increasing Collaboration with US Capital",
     "sources": [11], "mode": "single",
     "date": "March 1984"},

    # PDF 9 – March 1984
    {"title": "Non-aligned Countries the Biggest Customers for Arms",
     "sources": [12], "mode": "single",
     "date": "March 1984"},

    # PDF 10 – March 1984
    {"title": "War-Mongering by \u201cNon-Aligned\u201d Ruling Groups",
     "sources": [13], "mode": "single",
     "date": "March 1984"},

    # PDF 11 – March 1984
    {"title": "Debt Crisis in the LDCs",
     "sources": [14], "mode": "single",
     "date": "March 1984"},

    # PDF 12 – March 1984
    {"title": "Ruling Group's War-Mongering and War Preparations",
     "sources": [15], "mode": "single",
     "date": "March 1984"},

    # PDF 13 – March 1984
    {"title": "Ustinov in India and Li in Pakistan",
     "sources": [16], "mode": "single",
     "date": "March 1984"},

    # PDF 14 – March 1984
    {"title": "Myth of Russian Economic Aid to India",
     "sources": [17], "mode": "single",
     "date": "March 1984"},

    # PDF 15 – March 1984
    {"title": "Saddam Clique's Criminal Use of Chemical Weapons",
     "sources": [18], "mode": "single",
     "date": "March 1984"},

    # PDF 16 – March 1984
    {"title": "South Africa's New Multi-Sided Manipulations",
     "sources": [19], "mode": "single",
     "date": "March 1984"},

    # PDF 17 – March 1984
    {"title": "Deadlock Continues in the EEC",
     "sources": [20], "mode": "single",
     "date": "March 1984"},

    # PDF 18 – March 1984
    {"title": "Superpowers Striving to Make UN Defunct",
     "sources": [21], "mode": "single",
     "date": "March 1984"},

    # PDF 19 – March 1984 (large theoretical article)
    {"title": "World Monopoly Capitalism and its Essential Elements",
     "sources": [22], "mode": "single",
     "date": "March 1984"},

    # PDF 20 – March 1984 (Ch 23 titled differently but content is reply to RCP)
    {"title": "Our Reply to the Criticism Made by RCP, Punjab",
     "sources": [23], "mode": "single",
     "date": "March 1984"},

    # PDF 21 – June 1984
    {"title": "Introduction to PCC's Resolution on Party Methodology",
     "sources": [24], "mode": "single",
     "date": "June 1984"},

    # PDF 22 – June 1984 (methodology document + all charters, charts, study circles)
    {"title": "On Our Party Methodology",
     "sources": list(range(25, 42)), "mode": "concatenate",
     "date": "June 1984"},

    # PDF 23 – June 1984
    {"title": "A Reign of Terror in Punjab",
     "sources": [42], "mode": "single",
     "date": "June 1984"},

    # PDF 24 – June 1984
    {"title": "On the \u201cPositions of the International Communist Current\u201d",
     "sources": [43], "mode": "single",
     "date": "June 1984"},

    # PDF 25 – June 1984
    {"title": "On the Declaration of Maoist RIM",
     "sources": [44], "mode": "single",
     "date": "June 1984"},

    # PDF 26 – June 1984
    {"title": "National Question in History and Theory",
     "sources": [45], "mode": "single",
     "date": "June 1984"},

    # PDF 27 – Sep 1984
    {"title": "In India's Coming Election, Our Party's Task is to Expose Parliamentarianism, Without Putting Up Any Candidate",
     "sources": [46], "mode": "single",
     "date": "September 1984"},

    # PDF 28 – Sep 1984
    {"title": "World Bank's 1984 World Development Report",
     "sources": [47], "mode": "single",
     "date": "September 1984"},

    # PDF 29 – Sep 1984
    {"title": "Fourth Conference of UN Industrial Development Organisation",
     "sources": [48], "mode": "single",
     "date": "September 1984"},

    # PDF 30 – Sep 1984
    {"title": "Second Global Conference on Population",
     "sources": [49], "mode": "single",
     "date": "September 1984"},

    # PDF 31 – Sep 1984
    {"title": "UNCTAD's 1984 Trade and Development Report",
     "sources": [50], "mode": "single",
     "date": "September 1984"},

    # PDF 32 – Sep 1984
    {"title": "IMF's 1984 Annual Report",
     "sources": [51], "mode": "single",
     "date": "September 1984"},

    # PDF 33 – Sep 1984
    {"title": "GATT's Assessment of International Trade Situation, 1984",
     "sources": [52], "mode": "single",
     "date": "September 1984"},

    # PDF 34 – Sep 1984
    {"title": "Commonwealth Expert Group Report, 1984",
     "sources": [53], "mode": "single",
     "date": "September 1984"},

    # PDF 35 – Sep 1984
    {"title": "Two Imperialist Summits",
     "sources": [54], "mode": "single",
     "date": "September 1984"},

    # PDF 36 – Sep 1984
    {"title": "Moscow's Tricky Attitude towards Disarmament and Detente",
     "sources": [55], "mode": "single",
     "date": "September 1984"},

    # PDF 37 – Sep 1984
    {"title": "Disillusionment of pro-Russian Regimes in Africa",
     "sources": [56], "mode": "single",
     "date": "September 1984"},

    # PDF 38 – Sep 1984
    {"title": "Another Instance of Sino-US Collision",
     "sources": [57], "mode": "single",
     "date": "September 1984"},

    # PDF 39 – Sep 1984
    {"title": "Libya-Morocco Union Treaty",
     "sources": [58], "mode": "single",
     "date": "September 1984"},

    # PDF 40 – Sep 1984
    {"title": "Another CPM Duplicity",
     "sources": [59], "mode": "single",
     "date": "September 1984"},

    # PDF 41 – Sep 1984
    {"title": "Toppling Game in Sikkim, Kashmir and Andhra",
     "sources": [60], "mode": "single",
     "date": "September 1984"},

    # PDF 42 – Sep 1984 (Ch 61/62 duplicate, keep largest)
    {"title": "Present State of Global Economy and Political Economics",
     "sources": [61, 62], "mode": "keep_largest",
     "date": "September 1984"},

    # PDF 43 – March 1985
    {"title": "Indira Gandhi's Assassination and Its Aftermath\u2014A Historical Review",
     "sources": [63], "mode": "single",
     "date": "March 1985"},

    # PDF 44 – March 1985
    {"title": "India's Post-Election Situation and Our Immediate Tasks",
     "sources": [64], "mode": "single",
     "date": "March 1985"},

    # PDF 45 – March 1985
    {"title": "State of World Monopoly Capitalism",
     "sources": [65], "mode": "single",
     "date": "March 1985"},

    # PDF 46 – June 1985
    {"title": "Oppose Manufacture of A-Bomb, Pak or Indian; Campaign for an Anti-Imperialist Confederation of India and Pakistan",
     "sources": [66], "mode": "single",
     "date": "June 1985"},

    # PDF 47 – June 1985
    {"title": "Organise Movement against 2 Super-Imperialist Powers",
     "sources": [67], "mode": "single",
     "date": "June 1985"},

    # PDF 48 – June 1985
    {"title": "Air India Tragedy Being Used for Nefarious Aims",
     "sources": [68], "mode": "single",
     "date": "June 1985"},

    # PDF 49 – June 1985
    {"title": "India's High Cost Economy",
     "sources": [69], "mode": "single",
     "date": "June 1985"},

    # PDF 50 – June 1985
    {"title": "Rs 37,000 Crore Black Money in India",
     "sources": [70], "mode": "single",
     "date": "June 1985"},

    # PDF 51 – June 1985
    {"title": "Sarkaria Commission Indicts Government",
     "sources": [71], "mode": "single",
     "date": "June 1985"},

    # PDF 52 – June 1985
    {"title": "Rajiv's Neo-Colonial Approach All Along the Line",
     "sources": [72], "mode": "single",
     "date": "June 1985"},

    # PDF 53 – June 1985 (article + appendix with 11-point agreement)
    {"title": "Rajiv-Longowal Pact is Unlikely to Lessen Tension",
     "sources": [73, 74], "mode": "concatenate",
     "date": "June 1985"},

    # PDF 54 – June 1985
    {"title": "Setback for Tripura Ruling Left Front",
     "sources": [75], "mode": "single",
     "date": "June 1985"},

    # PDF 55 – June 1985
    {"title": "AITUC Delegation Visits China",
     "sources": [76], "mode": "single",
     "date": "June 1985"},

    # PDF 56 – June 1985
    {"title": "45% of Private Corporate Sector Owned by Govt.",
     "sources": [77], "mode": "single",
     "date": "June 1985"},

    # PDF 57 – June 1985
    {"title": "243.2 Lakh Workers in Organised Sector in 1984",
     "sources": [78], "mode": "single",
     "date": "June 1985"},

    # PDF 58 – June 1985
    {"title": "Bulging Arsenals of US and Russia",
     "sources": [79], "mode": "single",
     "date": "June 1985"},

    # PDF 59 – June 1985
    {"title": "US Budget Deficits Threaten Global Economy",
     "sources": [80], "mode": "single",
     "date": "June 1985"},

    # PDF 60 – June 1985
    {"title": "USA's Foreign Debt Nearing 500 Billion Dollar",
     "sources": [81], "mode": "single",
     "date": "June 1985"},

    # PDF 61 – June 1985
    {"title": "Dollar's \u201cSpeculative Bubble\u201d May Create Financial Turmoil",
     "sources": [82], "mode": "single",
     "date": "June 1985"},

    # PDF 62 – June 1985
    {"title": "US Stands Fourth in World Per Capita Income",
     "sources": [83], "mode": "single",
     "date": "June 1985"},

    # PDF 63 – June 1985
    {"title": "Eleven Million US Youth Live in Poverty",
     "sources": [84], "mode": "single",
     "date": "June 1985"},

    # PDF 64 – June 1985
    {"title": "Moscow Relates One More Misinformation",
     "sources": [85], "mode": "single",
     "date": "June 1985"},

    # PDF 65 – June 1985
    {"title": "Russian Block Takes More UN Aid than Its Contribution",
     "sources": [86], "mode": "single",
     "date": "June 1985"},

    # PDF 66 – June 1985
    {"title": "Fall in World Bank Lending",
     "sources": [87], "mode": "single",
     "date": "June 1985"},

    # PDF 67 – June 1985 (Ch 88/89 duplicate, keep largest)
    {"title": "UNO's 1985 World Population Report",
     "sources": [88, 89], "mode": "keep_largest",
     "date": "June 1985"},

    # PDF 68 – June 1985
    {"title": "Situation of the World Poverty, Malnutrition and Disease",
     "sources": [90], "mode": "single",
     "date": "June 1985"},

    # PDF 69 – June 1985
    {"title": "Crime Rate Rises in Developed Countries",
     "sources": [91], "mode": "single",
     "date": "June 1985"},

    # PDF 70 – June 1985
    {"title": "Indonesia Violating Human Rights in East Timor",
     "sources": [92], "mode": "single",
     "date": "June 1985"},

    # PDF 71 – June 1985
    {"title": "Women\u2014A Highly Oppressed Lot",
     "sources": [93], "mode": "single",
     "date": "June 1985"},

    # PDF 72 – June 1985
    {"title": "A Robot Goes Wild",
     "sources": [94], "mode": "single",
     "date": "June 1985"},

    # PDF 73 – June 1985
    {"title": "Trends and Tendencies in the Movement of Capital",
     "sources": [95], "mode": "single",
     "date": "June 1985"},

    # PDF 74 – Dec 1985 (Ch 96/97 duplicate, keep largest)
    {"title": "Expose Bourgeois Parliamentarianism by Rousing the Masses on Important Mass Demands",
     "sources": [96, 97], "mode": "keep_largest",
     "date": "December 1985"},

    # PDF 75 – Dec 1985
    {"title": "Programme and Constitution of the Front against Imperialist War (Draft)",
     "sources": [98], "mode": "single",
     "date": "December 1985"},

    # PDF 76 – Dec 1985
    {"title": "Challenge of Education\u2014A Policy Perspective (Summary)",
     "sources": [99], "mode": "single",
     "date": "December 1985"},

    # PDF 77 – Dec 1985
    {"title": "On the Conception of Reality",
     "sources": [100], "mode": "single",
     "date": "December 1985"},

    # PDF 78 – March 1986
    {"title": "Political Change Demands Broad Mass Unity Based on Both Non-Armed and Armed Struggle",
     "sources": [101], "mode": "single",
     "date": "March 1986"},

    # PDF 79 – March 1986
    {"title": "On Two Documents Authored by Some Comrades",
     "sources": [102], "mode": "single",
     "date": "March 1986"},

    # PDF 80 – March 1986 (programme + charter of mass demands)
    {"title": "Programme and Constitution of the Internationalist Democratic Front (IDF) (Draft)",
     "sources": [103, 104], "mode": "concatenate",
     "date": "March 1986"},

    # PDF 81 – March 1986
    {"title": "Relation between Nature and Society and between Man and Man",
     "sources": [105], "mode": "single",
     "date": "March 1986"},

    # Annexure 1
    {"title": "Annexure 1: Facts Speak for Themselves",
     "sources": [106], "mode": "single",
     "date": ""},

    # Annexure 2 (all statistical/factual sub-sections)
    {"title": "Annexure 2: Facts Concerning Science, Imperialist Rearmament and System and India",
     "sources": list(range(107, 154)), "mode": "concatenate",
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
    print("REORGANIZING VOLUME 7 RESTRUCTURED CHAPTERS")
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
    skipped = {1, 3, 154}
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

        src_display = sources if len(sources) <= 5 else f"{sources[:3]}...{sources[-1]}"
        print(f"  [{new_num:2d}] {title[:70]}...")
        print(f"       Sources: ch {src_display} ({mode})")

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
        "volume_number": 7,
        "total_pages": old_meta.get("total_pages", 0),
        "total_words": sum(ch["word_count"] for ch in new_chapters),
        "total_articles": len(new_chapters),
        "chapters": new_chapters,
        "reorganized": True,
        "reorganized_date": datetime.now().isoformat(),
        "reorganization_note": (
            "Restructured to match PDF Table of Contents "
            "(81 articles + Foreword + 2 Annexures = 84 entries). "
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
    print(f"    Old total:         {old_total:,}")
    print(f"    Skipped (1,3,154): {skipped_words:,}")
    print(f"    New total:         {new_total:,}")
    print(f"    Net difference:    {actual_loss:,} words")
    if actual_loss > old_total * 0.15:
        print(f"    ⚠ WARNING: Loss exceeds 15%! Verify manually.")
    else:
        print(f"    ✓ Difference within expected range (< 15%)")

    # Print index table
    print("\n" + "=" * 70)
    print("INDEX TABLE — Volume 7")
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
