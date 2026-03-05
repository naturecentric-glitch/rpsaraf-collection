#!/usr/bin/env python3
"""
Reorganize Volume 13 restructured chapters to match the PDF's Table of Contents.
Volume 13 has a unique structure: 6 Books (not flat articles) + Foreword = 39 entries.
Current restructured: 66 chapters.

Skipped chapters:
  Ch 1  – Title page (110w)
  Ch 3  – Contents page (407w)
  Ch 25 – Title page "The Present Indian Society" (16w)
  Ch 61 – Hindi header "v/;k; n¨" (3w)
  Ch 63 – Hindi header "v/;k; rhu" (3w)
  Ch 65 – Hindi header "v/;k; pkj" (3w)

Book I "Scientific Dialectics": Preface + 13 chapters (Ch 4-24)
Book II "The Present Indian Society": 11 chapters (Ch 26-43)
Book III single entry (Ch 44)
Book IV "Situation of Indian People's Democratic Revolution": 6 chapters (Ch 45-57)
Book V single entry (Ch 58)
Book VI (Hindi text): Preface + 4 chapters (Ch 59-66)
"""

import json
import re
import shutil
from pathlib import Path
from datetime import datetime

BASE = Path("/home/pawan/Documents/rpsaraf-collection")
RESTRUCTURED_DIR = BASE / "restructured" / "vol-13"
CHAPTERS_DIR = RESTRUCTURED_DIR / "chapters"
BACKUP_DIR = BASE / "restructured" / ("vol-13-backup-" + datetime.now().strftime("%Y%m%d_%H%M%S"))

ARTICLE_MAP = [
    # Foreword
    {"title": "Foreword", "sources": [2], "mode": "single"},

    # Book I: Scientific Dialectics (Preface + 13 chapters)
    {"title": "Book I: Scientific Dialectics \u2013 Preface", "sources": [4], "mode": "single"},
    {"title": "Book I, Chapter 1: The First and Foremost Question of Motive Force", "sources": [5], "mode": "single"},
    {"title": "Book I, Chapter 2: The Basic Question of Human Knowledge", "sources": [6], "mode": "single"},
    {"title": "Book I, Chapter 3: The Question of Philosophy", "sources": [7], "mode": "single"},
    {"title": "Book I, Chapter 4: Metaphysics and Dialectics\u2014the Two Opposing World Outlooks", "sources": [8], "mode": "single"},
    {"title": "Book I, Chapter 5: Contradiction: The Fundamental Law of the Universe", "sources": [9], "mode": "single"},
    {"title": "Book I, Chapter 6: Nature: A Never-Ending Process of Struggle of the New Superseding the Old", "sources": [10, 11], "mode": "keep_largest"},
    {"title": "Book I, Chapter 7: Society: A Continuous Process of Class Struggle of the New Classes Substituting the Old", "sources": [12, 13, 14, 15, 16, 17, 18], "mode": "concatenate"},
    {"title": "Book I, Chapter 8: Thought: A Never-Ending Process of Struggle of the New Ideas Displacing the Old", "sources": [19], "mode": "single"},
    {"title": "Book I, Chapter 9: Truth in Nature, Society and Thought: An Expression of the New Superseding the Old", "sources": [20], "mode": "single"},
    {"title": "Book I, Chapter 10: The General Concepts of Logic: A Reflection of the Universal Law", "sources": [21], "mode": "single"},
    {"title": "Book I, Chapter 11: Concrete Investigation and Study\u2014the Only Way to Get Near the Truth", "sources": [22], "mode": "single"},
    {"title": "Book I, Chapter 12: The Historic Responsibility of the Proletariat and Marxist-Leninists", "sources": [23], "mode": "single"},
    {"title": "Book I, Chapter 13: The Verdict of History", "sources": [24], "mode": "single"},

    # Book II: The Present Indian Society (11 chapters)
    {"title": "Book II, Chapter 1: The Fundamental Question of Our Study", "sources": [26, 27], "mode": "keep_largest"},
    {"title": "Book II, Chapter 2: The Enemies of Our Social Progress", "sources": [28], "mode": "single"},
    {"title": "Book II, Chapter 3: The Social Imperialist, Imperialist, Comprador Bureaucratic and Feudal Stranglehold", "sources": [29, 30, 31, 32, 33, 34], "mode": "concatenate"},
    {"title": "Book II, Chapter 4: The Crisis-Ridden Economy", "sources": [35, 36], "mode": "concatenate"},
    {"title": "Book II, Chapter 5: The Miserable Living Conditions", "sources": [37], "mode": "single"},
    {"title": "Book II, Chapter 6: The Degenerated Ruling Culture", "sources": [38], "mode": "single"},
    {"title": "Book II, Chapter 7: The Alignment in External Affairs", "sources": [39], "mode": "single"},
    {"title": "Book II, Chapter 8: The Exploiting Classes\u2019 State", "sources": [40], "mode": "single"},
    {"title": "Book II, Chapter 9: The Indian People on the March", "sources": [41], "mode": "single"},
    {"title": "Book II, Chapter 10: The Character of the Present Indian Society", "sources": [42], "mode": "single"},
    {"title": "Book II, Chapter 11: The Path of Our Social Progress", "sources": [43], "mode": "single"},

    # Book III (single entry)
    {"title": "Book III: Why is It that Indian Revolution could not Attain Its Goal as Yet?", "sources": [44], "mode": "single"},

    # Book IV: Situation of Indian People's Democratic Revolution (6 chapters)
    {"title": "Book IV, Chapter 1: Situation of Indian People\u2019s Democratic Revolution", "sources": [45, 46], "mode": "concatenate"},
    {"title": "Book IV, Chapter 2: Historical Situation", "sources": [47, 48], "mode": "keep_largest"},
    {"title": "Book IV, Chapter 3: Objective Situation", "sources": [49], "mode": "single"},
    {"title": "Book IV, Chapter 4: Subjective Situation", "sources": [50, 51, 52, 53], "mode": "concatenate"},
    {"title": "Book IV, Chapter 5: Situation of General, Tactical and Organisational Lines", "sources": [54, 55, 56], "mode": "concatenate"},
    {"title": "Book IV, Chapter 6: Situation Regarding the Development of Different Possibilities", "sources": [57], "mode": "single"},

    # Book V (single entry)
    {"title": "Book V: The Nature of the Present Indian Classes", "sources": [58], "mode": "single"},

    # Book VI (Hindi text): Preface + 4 chapters
    {"title": "Book VI: \u092d\u0942\u092e\u093f\u0915\u093e \u2013 \u0935\u0930\u094d\u0924\u092e\u093e\u0928 \u0939\u093f\u0928\u094d\u0926\u094b\u0938\u094d\u0924\u093e\u0928\u0940 \u0930\u093e\u091c\u094d\u092f, \u0935\u0930\u094d\u0917\u094b\u0902, \u0930\u093e\u091c\u0928\u0948\u0924\u093f\u0915 \u092a\u093e\u0930\u094d\u091f\u093f\u092f\u094b\u0902 \u0914\u0930 \u0915\u094d\u0930\u093e\u0902\u0924\u093f \u0915\u093e \u091a\u0930\u093f\u0924\u094d\u0930", "sources": [59], "mode": "single"},
    {"title": "Book VI, \u0905\u0927\u094d\u092f\u093e\u092f 1: \u0910\u0924\u093f\u0939\u093e\u0938\u093f\u0915 \u0918\u091f\u0928\u093e\u0915\u094d\u0930\u092e", "sources": [60], "mode": "single"},
    {"title": "Book VI, \u0905\u0927\u094d\u092f\u093e\u092f 2: \u0935\u0930\u094d\u0924\u092e\u093e\u0928 \u0939\u093f\u0928\u094d\u0926\u094b\u0938\u094d\u0924\u093e\u0928\u0940 \u0935\u0930\u094d\u0917\u094b\u0902 \u0915\u093e \u091a\u0930\u093f\u0924\u094d\u0930", "sources": [62], "mode": "single"},
    {"title": "Book VI, \u0905\u0927\u094d\u092f\u093e\u092f 3: \u0935\u0930\u094d\u0924\u092e\u093e\u0928 \u0939\u093f\u0928\u094d\u0926\u094b\u0938\u094d\u0924\u093e\u0928\u0940 \u0930\u093e\u091c\u0928\u0948\u0924\u093f\u0915 \u092a\u093e\u0930\u094d\u091f\u093f\u092f\u094b\u0902 \u0915\u093e \u091a\u0930\u093f\u0924\u094d\u0930", "sources": [64], "mode": "single"},
    {"title": "Book VI, \u0905\u0927\u094d\u092f\u093e\u092f 4: \u0935\u0930\u094d\u0924\u092e\u093e\u0928 \u0939\u093f\u0928\u094d\u0926\u094b\u0938\u094d\u0924\u093e\u0928\u0940 \u0915\u094d\u0930\u093e\u0902\u0924\u093f \u0915\u093e \u091a\u0930\u093f\u0924\u094d\u0930", "sources": [66], "mode": "single"},
]


def slugify(text, max_len=80):
    text = text.lower()
    text = re.sub(r'[\u2018\u2019\u201c\u201d]', '', text)
    text = re.sub(r'[\u2014\u2013]', '-', text)
    # Keep basic ascii + hyphens
    text = re.sub(r'[^a-z0-9]+', '-', text)
    text = text.strip('-')
    if len(text) > max_len:
        text = text[:max_len].rsplit('-', 1)[0]
    return text or "untitled"


def read_chapter_from_backup(ch_num, backup_meta, backup_chapters_dir):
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
    s_words = set(re.findall(r'\w+', smaller.lower()))
    l_words = set(re.findall(r'\w+', larger.lower()))
    if not s_words:
        return True
    overlap = len(s_words & l_words) / len(s_words)
    return overlap > 0.85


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
                    print(f"    Removing duplicate ch {chapters_data[idx][0]} ({wc}w) "
                          f"- subset of ch {chapters_data[largest_idx][0]} ({word_counts[0][1]}w)")
    return [chapters_data[i] for i in sorted(keep)]


def process_article(article_def, backup_meta, backup_chapters_dir, verbose=True):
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
    print("REORGANIZING VOLUME 13 RESTRUCTURED CHAPTERS")
    print("=" * 70)

    meta_path = RESTRUCTURED_DIR / "metadata.json"
    with open(meta_path) as f:
        old_meta = json.load(f)
    print(f"\nCurrent state: {len(old_meta['chapters'])} chapters")

    all_sources = set()
    for art in ARTICLE_MAP:
        all_sources.update(art["sources"])
    all_chapter_nums = {ch["chapter_number"] for ch in old_meta["chapters"]}
    skipped = {1, 3, 25, 61, 63, 65}
    uncovered = all_chapter_nums - all_sources - skipped
    if uncovered:
        print(f"\n  WARNING: Chapters not mapped: {sorted(uncovered)}")
    else:
        print(f"\n  All chapters mapped (skipping {sorted(skipped)})")

    print(f"\nBacking up to: {BACKUP_DIR}")
    shutil.copytree(RESTRUCTURED_DIR, BACKUP_DIR)

    backup_meta_path = BACKUP_DIR / "metadata.json"
    backup_chapters_dir = BACKUP_DIR / "chapters"
    with open(backup_meta_path) as f:
        backup_meta = json.load(f)

    print(f"\nProcessing {len(ARTICLE_MAP)} entries from PDF Table of Contents...\n")
    new_chapters = []

    for idx, article_def in enumerate(ARTICLE_MAP):
        new_num = idx + 1
        title = article_def["title"]
        sources = article_def["sources"]
        mode = article_def["mode"]

        src_display = sources if len(sources) <= 5 else f"{sources[:3]}...{sources[-1]}"
        print(f"  [{new_num:3d}] {title[:70]}...")
        print(f"        Sources: ch {src_display} ({mode})")

        final_content = process_article(article_def, backup_meta, backup_chapters_dir)
        if final_content and not final_content.strip().startswith('#'):
            final_content = f"# {title}\n\n{final_content}"

        wc = len(final_content.split()) if final_content else 0
        slug = slugify(title)
        filename = f"{new_num:03d}-{slug}.md"

        ch_entry = {"chapter_number": new_num, "title": title, "filename": filename, "word_count": wc, "_content": final_content}
        new_chapters.append(ch_entry)
        print(f"        \u2192 {filename} ({wc}w)\n")

    print("Removing old chapter files...")
    for f in CHAPTERS_DIR.glob("*.md"):
        f.unlink()

    print(f"Writing {len(new_chapters)} new chapter files...")
    for ch_info in new_chapters:
        output_path = CHAPTERS_DIR / ch_info["filename"]
        output_path.write_text(ch_info["_content"] or "", encoding="utf-8")
        del ch_info["_content"]

    new_meta = {
        "volume_number": 13,
        "total_pages": old_meta.get("total_pages", 0),
        "total_words": sum(ch["word_count"] for ch in new_chapters),
        "total_articles": len(new_chapters),
        "chapters": new_chapters,
        "reorganized": True,
        "reorganized_date": datetime.now().isoformat(),
        "reorganization_note": "Restructured to match PDF Table of Contents (6 Books + Foreword = 39 entries). Book I: Scientific Dialectics (14 entries), Book II: Present Indian Society (11), Book III: Why Revolution Not Yet (1), Book IV: Situation of Revolution (6), Book V: Nature of Indian Classes (1), Book VI: Hindi text (5)."
    }
    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump(new_meta, f, indent=2, ensure_ascii=False)

    parts = []
    for ch in new_chapters:
        fp = CHAPTERS_DIR / ch["filename"]
        if fp.exists():
            parts.append(fp.read_text(encoding="utf-8").strip())
    (RESTRUCTURED_DIR / "full-text.md").write_text("\n\n---\n\n".join(parts), encoding="utf-8")

    print("\n" + "=" * 70)
    print("REORGANIZATION COMPLETE")
    print("=" * 70)
    old_total = old_meta.get("total_words", 0)
    new_total = new_meta["total_words"]
    skipped_words = sum(ch.get("word_count", 0) for ch in old_meta["chapters"] if ch["chapter_number"] in skipped)
    print(f"  Old chapters: {len(old_meta['chapters'])}")
    print(f"  New chapters: {len(new_chapters)}")
    print(f"  Total words:  {new_meta['total_words']:,}")
    print(f"  Backup at:    {BACKUP_DIR}")
    print(f"\n  Word count check:")
    print(f"    Old total:         {old_total:,}")
    print(f"    Skipped:           {skipped_words:,}")
    print(f"    New total:         {new_total:,}")
    print(f"    Net difference:    {old_total - new_total:,} words")
    if (old_total - new_total) > old_total * 0.15:
        print(f"    \u26a0 WARNING: Loss exceeds 15%!")
    else:
        print(f"    \u2713 Difference within expected range")


if __name__ == "__main__":
    main()
