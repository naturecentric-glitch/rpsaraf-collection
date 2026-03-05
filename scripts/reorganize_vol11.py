#!/usr/bin/env python3
"""
Reorganize Volume 11 restructured chapters to match the PDF's Table of Contents.
PDF has 49 articles + Foreword + 11 Annexures = 61 entries. Current restructured: 76 chapters.

Skipped chapters:
  Ch 1 – Title page (46w)
  Ch 3 – Contents page (852w)

Key merges:
  Art 4:    Ch 7+8 (General Programme – keep_largest)
  Art 7:    Ch 11+12+13+14 (Party Constitution Draft + sub-chapters – concatenate)
  Art 8:    Ch 15+16 (It is High-time + Current Deviations – concatenate)
  Art 27:   Ch 35+36 (CPM's "Progressive" Rule – keep_largest)
  Art 34:   Ch 43+44+45 (Russian Social Imperialism + First/Second Manifestation – concatenate)
  Annex 1:  Ch 61+62+63+64 (CPC documents by volume – concatenate)
  Annex 3:  Ch 66+67 (Present Situation + Our Immediate Tasks – concatenate)
  Annex 5:  Ch 69+70 (Hua Kuo-feng's Message to Tito – keep_largest)
"""

import json
import re
import shutil
from pathlib import Path
from datetime import datetime

BASE = Path("/home/pawan/Documents/rpsaraf-collection")
RESTRUCTURED_DIR = BASE / "restructured" / "vol-11"
CHAPTERS_DIR = RESTRUCTURED_DIR / "chapters"
BACKUP_DIR = BASE / "restructured" / ("vol-11-backup-" + datetime.now().strftime("%Y%m%d_%H%M%S"))

ARTICLE_MAP = [
    # Foreword
    {"title": "Foreword", "sources": [2], "mode": "single", "date": ""},

    # Articles 1-6: March 1978
    {"title": "Why A Revolutionary Viewpoint?", "sources": [4], "mode": "single", "date": "March 1978"},
    {"title": "The Present Situation and Our Tasks", "sources": [5], "mode": "single", "date": "March 1978"},
    {"title": "The General Line of the Indian Revolution (Draft)", "sources": [6], "mode": "single", "date": "March 1978"},
    {"title": "The General Programme of the Indian Revolution (Draft)", "sources": [7, 8], "mode": "keep_largest", "date": "March 1978"},
    {"title": "Why is it that, despite a Favourable Historical Process, the Communist Movement has been Unable to Achieve a Decisive Breakthrough", "sources": [9], "mode": "single", "date": "March 1978"},
    {"title": "One Year of Janata Party Rule: Feudal, Imperialist, Bureaucrat Capitalist Oppression Continues Unabated", "sources": [10], "mode": "single", "date": "March 1978"},

    # Articles 7-8: June 1978 (multi-chapter merges)
    {"title": "Party Constitution (Draft)", "sources": [11, 12, 13, 14], "mode": "concatenate", "date": "June 1978"},
    {"title": "It is High-time to Challenge the Tide and Face the Storm", "sources": [15, 16], "mode": "concatenate", "date": "June 1978"},

    # Articles 9-18: June 1978
    {"title": "Defence of Marxism-Leninism, Mao Tse-tung Thought\u2014a Precondition for the Victory of the Indian Revolution", "sources": [17], "mode": "single", "date": "June 1978"},
    {"title": "The Question of Proletarian Hegemony\u2014the Most Fundamental Question in Every Revolution", "sources": [18], "mode": "single", "date": "June 1978"},
    {"title": "Oppose Imperialist War Preparation, Prepare for Revolution", "sources": [19], "mode": "single", "date": "June 1978"},
    {"title": "Proletariat on the Barricades of Class Struggle", "sources": [20], "mode": "single", "date": "June 1978"},
    {"title": "Mounting Resistance Struggles of the Indian Working Class", "sources": [21], "mode": "single", "date": "June 1978"},
    {"title": "Chinese Revisionism on the Treacherous Course", "sources": [22], "mode": "single", "date": "June 1978"},
    {"title": "Our Views on the Two Worlds Theory", "sources": [23], "mode": "single", "date": "June 1978"},
    {"title": "Reference Material for Study", "sources": [24], "mode": "single", "date": "June 1978"},
    {"title": "Our Comments on SN Clique\u2019s Line", "sources": [25], "mode": "single", "date": "June 1978"},
    {"title": "Our Comments on UCCRI Line", "sources": [26], "mode": "single", "date": "June 1978"},

    # Articles 19-33: September 1978
    {"title": "India in the Valley of Turmoil", "sources": [27], "mode": "single", "date": "September 1978"},
    {"title": "Imperialism Runs Rampant by Squeezing Our People\u2019s Blood", "sources": [28], "mode": "single", "date": "September 1978"},
    {"title": "Compradorism Gets Richer by Extracting Our People\u2019s Blood", "sources": [29], "mode": "single", "date": "September 1978"},
    {"title": "Feudalism Fattens by Drinking Our People\u2019s Blood", "sources": [30], "mode": "single", "date": "September 1978"},
    {"title": "Down with State-organised Barbarous Attacks on Harijans", "sources": [31], "mode": "single", "date": "September 1978"},
    {"title": "All-round Degeneration and Corruption", "sources": [32], "mode": "single", "date": "September 1978"},
    {"title": "When the Thieves Fall Out", "sources": [33], "mode": "single", "date": "September 1978"},
    {"title": "Reform or Revolution", "sources": [34], "mode": "single", "date": "September 1978"},
    {"title": "CPM\u2019s \u201cProgressive\u201d Rule", "sources": [35, 36], "mode": "keep_largest", "date": "September 1978"},
    {"title": "\u201cLeft and Democratic Front\u201d of the CPI and CPM", "sources": [37], "mode": "single", "date": "September 1978"},
    {"title": "The CPI and CPM\u2019s 11th and 10th Congresses Respectively", "sources": [38], "mode": "single", "date": "September 1978"},
    {"title": "Some Features of the Worsening World Capitalist Crisis", "sources": [39], "mode": "single", "date": "September 1978"},
    {"title": "Cambodia-Vietnam Border Clashes and Sino-Vietnamese Conflict", "sources": [40], "mode": "single", "date": "September 1978"},
    {"title": "The Fraud of \u201cNon\u201d-Alignment", "sources": [41], "mode": "single", "date": "September 1978"},

    # Articles 33-49: December 1978
    {"title": "Fall of the World Capitalist System is Inevitable", "sources": [42], "mode": "single", "date": "December 1978"},
    {"title": "Some Salient Features of Russian Social Imperialism", "sources": [43, 44, 45], "mode": "concatenate", "date": "December 1978"},
    {"title": "Concrete Investigation and Study\u2014 Our Only Starting-point in all Sorts of Work", "sources": [46], "mode": "single", "date": "December 1978"},
    {"title": "Chinese Revisionism on the Treacherous Course", "sources": [47], "mode": "single", "date": "December 1978"},
    {"title": "Our Comments on the Three Worlds Theory", "sources": [48], "mode": "single", "date": "December 1978"},
    {"title": "Our Comments on CPC\u2019s Message to Renegade Tito", "sources": [49], "mode": "single", "date": "December 1978"},
    {"title": "Albanian \u201cLeft\u201d Deviationism on a Reckless Course", "sources": [50], "mode": "single", "date": "December 1978"},
    {"title": "Our Comments on \u201cThe Theory and Practice of Revolution\u201d", "sources": [51], "mode": "single", "date": "December 1978"},
    {"title": "Our Comments on \u201cThe Revolution\u2014a Question Taken up for Solution\u201d", "sources": [52], "mode": "single", "date": "December 1978"},
    {"title": "Our Comments on \u201cThe Broadening and Deepening of the Struggle against all the Currents of Modern Revisionism\u201d", "sources": [53], "mode": "single", "date": "December 1978"},
    {"title": "Our Comments on \u201cALP\u2019s Letter to the CPC\u201d", "sources": [54], "mode": "single", "date": "December 1978"},
    {"title": "Our Comments on Enver Hoxha\u2019s Letter to Mao Tse-tung", "sources": [55], "mode": "single", "date": "December 1978"},
    {"title": "Our Comments on the pro-CM Bhojpur Group\u2019s Line", "sources": [56], "mode": "single", "date": "December 1978"},
    {"title": "The Question of Life and Death Struggle", "sources": [57], "mode": "single", "date": "December 1978"},
    {"title": "The Question of the International Orientation", "sources": [58], "mode": "single", "date": "December 1978"},
    {"title": "The Question of India\u2019s Principal Class Contradiction", "sources": [59], "mode": "single", "date": "December 1978"},
    {"title": "The Question of Counter-Revolutionary Coup in China", "sources": [60], "mode": "single", "date": "December 1978"},

    # Annexures
    {"title": "Annexure 1: CPC on India\u2019s Principal Contradiction", "sources": [61, 62, 63, 64], "mode": "concatenate", "date": ""},
    {"title": "Annexure 2: New Situation and Our Tasks", "sources": [65], "mode": "single", "date": ""},
    {"title": "Annexure 3: The Present Situation and Our Immediate Tasks", "sources": [66, 67], "mode": "concatenate", "date": ""},
    {"title": "Annexure 4: Summary of the Three Worlds Theory", "sources": [68], "mode": "single", "date": ""},
    {"title": "Annexure 5: Hua Kuo-feng\u2019s Message to Josip Broz Tito", "sources": [69, 70], "mode": "keep_largest", "date": ""},
    {"title": "Annexure 6: The Theory and Practice of Revolution", "sources": [71], "mode": "single", "date": ""},
    {"title": "Annexure 7: The Revolution, a Question Taken up for Solution", "sources": [72], "mode": "single", "date": ""},
    {"title": "Annexure 8: Broadening and Deepening of the Struggle against all the Currents of Modern Revisionism", "sources": [73], "mode": "single", "date": ""},
    {"title": "Annexure 9: ALP\u2019s Serious Allegations against the CPC", "sources": [74], "mode": "single", "date": ""},
    {"title": "Annexure 10: Enver Hoxha\u2019s Letter to Mao Tse-tung", "sources": [75], "mode": "single", "date": ""},
    {"title": "Annexure 11: Three Worlds Theory of Chairman Mao", "sources": [76], "mode": "single", "date": ""},
]


def slugify(text, max_len=80):
    text = text.lower()
    text = re.sub(r'[\u2018\u2019\u201c\u201d]', '', text)
    text = re.sub(r'[\u2014\u2013]', '-', text)
    text = re.sub(r'[^a-z0-9]+', '-', text)
    text = text.strip('-')
    if len(text) > max_len:
        text = text[:max_len].rsplit('-', 1)[0]
    return text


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
    print("REORGANIZING VOLUME 11 RESTRUCTURED CHAPTERS")
    print("=" * 70)

    meta_path = RESTRUCTURED_DIR / "metadata.json"
    with open(meta_path) as f:
        old_meta = json.load(f)
    print(f"\nCurrent state: {len(old_meta['chapters'])} chapters")

    all_sources = set()
    for art in ARTICLE_MAP:
        all_sources.update(art["sources"])
    all_chapter_nums = {ch["chapter_number"] for ch in old_meta["chapters"]}
    skipped = {1, 3}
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

    print(f"\nProcessing {len(ARTICLE_MAP)} articles from PDF Table of Contents...\n")
    new_chapters = []

    for idx, article_def in enumerate(ARTICLE_MAP):
        new_num = idx + 1
        title = article_def["title"]
        sources = article_def["sources"]
        mode = article_def["mode"]
        date = article_def.get("date", "")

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
        if date:
            ch_entry["date"] = date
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
        "volume_number": 11,
        "total_pages": old_meta.get("total_pages", 0),
        "total_words": sum(ch["word_count"] for ch in new_chapters),
        "total_articles": len(new_chapters),
        "chapters": new_chapters,
        "reorganized": True,
        "reorganized_date": datetime.now().isoformat(),
        "reorganization_note": "Restructured to match PDF Table of Contents (49 articles + Foreword + 11 Annexures = 61 entries). Duplicates removed, split sections merged."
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
