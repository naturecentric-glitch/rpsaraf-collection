#!/usr/bin/env python3
"""
Reorganize Volume 8 restructured chapters to match the PDF's Table of Contents.
PDF has 57 articles + Foreword. Current restructured: 75 chapters.

PDF TOC (from "R.P. Saraf Collected Works_ Vol. 8.pdf"):
  Contents pages list 57 numbered articles (March 1983 – December 1983)

Skipped chapters:
  Ch 1   – Title page (28w)
  Ch 2   – Title page duplicate (38w)
  Ch 4   – Contents page (707w)
  Ch 71  – Empty "PCC Resolution—January 7-8, 1984" header (5w)
  Ch 75  – Bio/placeholder (207w)

Key merges:
  Art 2:  Ch 6-15 (First Congress proceedings – all fragments concatenated)
  Art 23: Ch 36+37 (Kurd National Movement – duplicate, keep_largest)
  Art 54: Ch 68+69 (US Invasion of Grenada – duplicate, keep_largest)
  Art 57: Ch 73+74 (Historical Interpretation of Russia's Model + subsection)
"""

import json
import re
import shutil
from pathlib import Path
from datetime import datetime

BASE = Path("/home/pawan/Documents/rpsaraf-collection")
RESTRUCTURED_DIR = BASE / "restructured" / "vol-08"
CHAPTERS_DIR = RESTRUCTURED_DIR / "chapters"
BACKUP_DIR = BASE / "restructured" / ("vol-08-backup-" + datetime.now().strftime("%Y%m%d_%H%M%S"))

# ──────────────────────────────────────────────────────────────────────────────
# MAPPING: PDF article → old chapter numbers + mode
#
# Skip: Ch 1 (Title 28w), Ch 2 (Title 38w), Ch 4 (Contents 707w),
#        Ch 71 (Empty header 5w), Ch 75 (Bio 207w)
# ──────────────────────────────────────────────────────────────────────────────

ARTICLE_MAP = [
    # Foreword
    {"title": "Foreword", "sources": [3], "mode": "single",
     "date": ""},

    # PDF 1 – March 1983
    {"title": "From A Revolutionary Viewpoint to Proletarian Viewpoint",
     "sources": [5], "mode": "single",
     "date": "March 1983"},

    # PDF 2 – March 1983 (Congress proceedings split across Ch 6-15)
    {"title": "The First Congress of the Proletariat Party",
     "sources": [6, 7, 8, 9, 10, 11, 12, 13, 14, 15], "mode": "concatenate",
     "date": "March 1983"},

    # PDF 3 – March 1983
    {"title": "Programme of the Proletariat Party",
     "sources": [16], "mode": "single",
     "date": "March 1983"},

    # PDF 4 – March 1983
    {"title": "General Tactics of the Proletariat Party",
     "sources": [17], "mode": "single",
     "date": "March 1983"},

    # PDF 5 – March 1983
    {"title": "Manifesto of the Proletariat Party in India",
     "sources": [18], "mode": "single",
     "date": "March 1983"},

    # PDF 6 – March 1983
    {"title": "The Present Situation and Policy of the Proletariat Party in India",
     "sources": [19], "mode": "single",
     "date": "March 1983"},

    # PDF 7 – March 1983
    {"title": "Rules of the Proletariat Party in India",
     "sources": [20], "mode": "single",
     "date": "March 1983"},

    # PDF 8 – March 1983
    {"title": "A Brief Review of the Communist Movement in India",
     "sources": [21], "mode": "single",
     "date": "March 1983"},

    # PDF 9 – March 1983
    {"title": "Historical Background of the Proletariat Party in India",
     "sources": [22], "mode": "single",
     "date": "March 1983"},

    # PDF 10 – March 1983
    {"title": "On the Practice and Theory of Stalinism and Mao Tse-tung Thought\u2014Approach of the Proletariat Party",
     "sources": [23], "mode": "single",
     "date": "March 1983"},

    # PDF 11 – June 1983
    {"title": "Three Interrelated Strategic Tasks\u2014Party Building, Winning Over Proletarian Majority and Forming Broadest Possible United Front",
     "sources": [24], "mode": "single",
     "date": "June 1983"},

    # PDF 12 – June 1983
    {"title": "Role of Inefficiency in Russia\u2019s Economy",
     "sources": [25], "mode": "single",
     "date": "June 1983"},

    # PDF 13 – June 1983
    {"title": "Russian Ruling Party\u2019s Words and Deeds",
     "sources": [26], "mode": "single",
     "date": "June 1983"},

    # PDF 14 – June 1983
    {"title": "Challenge to US Hegemony in Central America",
     "sources": [27], "mode": "single",
     "date": "June 1983"},

    # PDF 15 – June 1983
    {"title": "China\u2019s Ailing Economy",
     "sources": [28], "mode": "single",
     "date": "June 1983"},

    # PDF 16 – June 1983
    {"title": "Williamsburg Summit of Seven Big Imperialist Powers",
     "sources": [29], "mode": "single",
     "date": "June 1983"},

    # PDF 17 – June 1983
    {"title": "Sixth UN Conference on Trade and Development",
     "sources": [30], "mode": "single",
     "date": "June 1983"},

    # PDF 18 – June 1983
    {"title": "Imperialist Control of the \u201cThird World\u201d Trade",
     "sources": [31], "mode": "single",
     "date": "June 1983"},

    # PDF 19 – June 1983
    {"title": "Imperialist Control of the \u201cThird World\u201d Finance",
     "sources": [32], "mode": "single",
     "date": "June 1983"},

    # PDF 20 – June 1983
    {"title": "The New International Economic Order",
     "sources": [33], "mode": "single",
     "date": "June 1983"},

    # PDF 21 – June 1983
    {"title": "US and Russia are Endangering Mankind\u2019s Existence",
     "sources": [34], "mode": "single",
     "date": "June 1983"},

    # PDF 22 – June 1983
    {"title": "Militarisation Damaging US Economy",
     "sources": [35], "mode": "single",
     "date": "June 1983"},

    # PDF 23 – June 1983 (duplicate chapters, keep largest)
    {"title": "Kurd National Movement",
     "sources": [36, 37], "mode": "keep_largest",
     "date": "June 1983"},

    # PDF 24 – June 1983
    {"title": "Fretilin\u2019s Heroic Struggle",
     "sources": [38], "mode": "single",
     "date": "June 1983"},

    # PDF 25 – June 1983
    {"title": "Rift in the Palestine Liberation Organisation",
     "sources": [39], "mode": "single",
     "date": "June 1983"},

    # PDF 26 – June 1983
    {"title": "New Reflections from Iran",
     "sources": [40], "mode": "single",
     "date": "June 1983"},

    # PDF 27 – June 1983
    {"title": "Capitalist Takeover Upheaval in India",
     "sources": [41], "mode": "single",
     "date": "June 1983"},

    # PDF 28 – June 1983
    {"title": "Vijayawada Meeting of \u201cOpposition\u201d Leaders",
     "sources": [42], "mode": "single",
     "date": "June 1983"},

    # PDF 29 – June 1983
    {"title": "Morarji Desai\u2019s \u201cMoral Integrity\u201d Challenged",
     "sources": [43], "mode": "single",
     "date": "June 1983"},

    # PDF 30 – June 1983
    {"title": "CPC-CPM Accord\u2014an Unprincipled Act",
     "sources": [44], "mode": "single",
     "date": "June 1983"},

    # PDF 31 – June 1983
    {"title": "Current Imperialist Crisis\u2014A Fundamental Political-Economic Crisis",
     "sources": [45], "mode": "single",
     "date": "June 1983"},

    # PDF 32 – October 1983
    {"title": "Introduction to PCC\u2019s Five Latest Resolutions",
     "sources": [46], "mode": "single",
     "date": "October 1983"},

    # PDF 33 – October 1983
    {"title": "The Problem of Revolutionary Unity (or United Front)",
     "sources": [47], "mode": "single",
     "date": "October 1983"},

    # PDF 34 – October 1983
    {"title": "The Present Method of Work among the Proletariat and its Class Allies",
     "sources": [48], "mode": "single",
     "date": "October 1983"},

    # PDF 35 – October 1983
    {"title": "The Issue of World Imperialist War Today",
     "sources": [49], "mode": "single",
     "date": "October 1983"},

    # PDF 36 – October 1983
    {"title": "The Question of Election",
     "sources": [50], "mode": "single",
     "date": "October 1983"},

    # PDF 37 – October 1983
    {"title": "Some Facts for the Consideration of the Conference of \u2018AILRC\u2019",
     "sources": [51], "mode": "single",
     "date": "October 1983"},

    # PDF 38 – October 1983
    {"title": "A Comment on the Draft Manifesto of the \u2018AILRC\u2019",
     "sources": [52], "mode": "single",
     "date": "October 1983"},

    # PDF 39 – October 1983
    {"title": "KAL\u2019s Tragedy\u2014a Crime Equally Shared by Russia and US",
     "sources": [53], "mode": "single",
     "date": "October 1983"},

    # PDF 40 – October 1983
    {"title": "Longevity Crisis in Russia and Its Controlled Bloc",
     "sources": [54], "mode": "single",
     "date": "October 1983"},

    # PDF 41 – October 1983
    {"title": "Reality about Russia\u2019s Cheap \u2018Socialist\u2019 Credit",
     "sources": [55], "mode": "single",
     "date": "October 1983"},

    # PDF 42 – October 1983
    {"title": "Polish Ruling Group Changes Its Dress",
     "sources": [56], "mode": "single",
     "date": "October 1983"},

    # PDF 43 – October 1983
    {"title": "Mass Upheaval against pro-US Pinochet Group",
     "sources": [57], "mode": "single",
     "date": "October 1983"},

    # PDF 44 – October 1983
    {"title": "Three Years of Iran-Iraq War",
     "sources": [58], "mode": "single",
     "date": "October 1983"},

    # PDF 45 – October 1983
    {"title": "The pro-Imperialist War in Chad",
     "sources": [59], "mode": "single",
     "date": "October 1983"},

    # PDF 46 – October 1983
    {"title": "Hundreds of Fretilin Fighters Tortured and Executed by the pro-US Suharto Group",
     "sources": [60], "mode": "single",
     "date": "October 1983"},

    # PDF 47 – October 1983
    {"title": "A Distressing Situation in Punjab",
     "sources": [61], "mode": "single",
     "date": "October 1983"},

    # PDF 48 – October 1983
    {"title": "Sad anti-Tamil Riots in Sri Lanka",
     "sources": [62], "mode": "single",
     "date": "October 1983"},

    # PDF 49 – October 1983
    {"title": "A Comment on the Draft Programme of RCP, India",
     "sources": [63], "mode": "single",
     "date": "October 1983"},

    # PDF 50 – November 1982
    {"title": "Three Marxist-Leninist Contemporary Historical Theories: Capitalism/Imperialism, Proletarian Revolution and Communism \u2013 I",
     "sources": [64], "mode": "single",
     "date": "November 1982"},

    # PDF 51 – October 1983
    {"title": "Three Marxist-Leninist Contemporary Historical Theories: Capitalism/Imperialism, Proletarian Revolution and Communism \u2013 II",
     "sources": [65], "mode": "single",
     "date": "October 1983"},

    # PDF 52 – December 1983
    {"title": "Concentrate on Mass Awakening and Mass Organising against Imperialist War",
     "sources": [66], "mode": "single",
     "date": "December 1983"},

    # PDF 53 – December 1983
    {"title": "Structural Nature of Imperialism",
     "sources": [67], "mode": "single",
     "date": "December 1983"},

    # PDF 54 – December 1983 (duplicate chapters, keep largest)
    {"title": "US Invasion of Grenada\u2014another Bandit-like Imperialist Act",
     "sources": [68, 69], "mode": "keep_largest",
     "date": "December 1983"},

    # PDF 55 – December 1983
    {"title": "US and Russia Step-up Conditions for Nuclear War",
     "sources": [70], "mode": "single",
     "date": "December 1983"},

    # PDF 56 – December 1983
    {"title": "The Question of Enhancing the Dialectical Consciousness of Our Party (or On Party Education)",
     "sources": [72], "mode": "single",
     "date": "December 1983"},

    # PDF 57 – December 1983 (Ch 73 intro + Ch 74 subsection)
    {"title": "On the Historical Interpretation of Russia\u2019s Existing Model",
     "sources": [73, 74], "mode": "concatenate",
     "date": "December 1983"},
]


# ──────────────────────────────────────────────────────────────────────────────
# Helper functions
# ──────────────────────────────────────────────────────────────────────────────

def slugify(text, max_len=80):
    """Convert title to a filename-safe slug."""
    text = text.lower()
    text = re.sub(r'[\u2018\u2019\u201c\u201d]', '', text)
    text = re.sub(r'[\u2014\u2013]', '-', text)
    text = re.sub(r'[^a-z0-9]+', '-', text)
    text = text.strip('-')
    if len(text) > max_len:
        text = text[:max_len].rsplit('-', 1)[0]
    return text


def read_chapter_from_backup(ch_num, backup_meta, backup_chapters_dir):
    """Read a chapter from the backup, returning (content, word_count)."""
    ch_info = None
    for ch in backup_meta["chapters"]:
        if ch["chapter_number"] == ch_num:
            ch_info = ch
            break
    if not ch_info:
        print(f"    WARNING: Chapter {ch_num} not found in backup metadata!")
        return "", 0
    fpath = backup_chapters_dir / ch_info["filename"]
    if not fpath.exists():
        print(f"    WARNING: File not found: {fpath}")
        return "", 0
    content = fpath.read_text(encoding="utf-8")
    return content, ch_info.get("word_count", len(content.split()))


def is_subset(smaller, larger):
    """Check if the smaller text is substantially contained in the larger text."""
    s_words = set(re.findall(r'\w+', smaller.lower()))
    l_words = set(re.findall(r'\w+', larger.lower()))
    if not s_words:
        return True
    overlap = len(s_words & l_words) / len(s_words)
    return overlap > 0.85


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
    print("REORGANIZING VOLUME 8 RESTRUCTURED CHAPTERS")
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
    skipped = {1, 2, 4, 71, 75}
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
        "volume_number": 8,
        "total_pages": old_meta.get("total_pages", 0),
        "total_words": sum(ch["word_count"] for ch in new_chapters),
        "total_articles": len(new_chapters),
        "chapters": new_chapters,
        "reorganized": True,
        "reorganized_date": datetime.now().isoformat(),
        "reorganization_note": (
            "Restructured to match PDF Table of Contents "
            "(57 articles + Foreword = 58 entries). "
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
    print(f"    Old total:           {old_total:,}")
    print(f"    Skipped (1,2,4,71,75): {skipped_words:,}")
    print(f"    New total:           {new_total:,}")
    print(f"    Net difference:      {actual_loss:,} words")
    if actual_loss > old_total * 0.15:
        print(f"    ⚠ WARNING: Loss exceeds 15%! Verify manually.")
    else:
        print(f"    ✓ Difference within expected range (< 15%)")

    # Print index table
    print("\n" + "=" * 70)
    print("INDEX TABLE — Volume 8")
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
