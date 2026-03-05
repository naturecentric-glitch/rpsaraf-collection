#!/usr/bin/env python3
"""
Reorganize Volume 9 restructured chapters to match the PDF's Table of Contents.
PDF has 102 articles + Foreword + 3 Annexures. Current restructured: 119 chapters.

PDF TOC (from "R.P. Saraf Collected Works_ Vol. 9.pdf"):
  Contents pages list 102 numbered articles (March 1981 – December 1982)
  Annexure 1: Communique to the Marxist-Leninists...
  Annexure 2: Unite to Oppose the Autocratic Indira Government...
  Annexure 3: Facts Speak for Themselves

Skipped chapters:
  Ch 1   – Title page (45w)
  Ch 3   – Contents page (1218w)
  Ch 115 – "Annexures" header (2w)

Key merges (keep_largest = duplicates):
  Art 7:   Ch 10+11  (Teng Revisionist Clique's Court Room Drama Ends)
  Art 17:  Ch 21+22  (Teng Clique in the Valley of Turmoil)
  Art 30:  Ch 35+36  (Formation of Communist Ghadar Party of India)
  Art 35:  Ch 41+42  (Anti-US Tremors in Central America)
  Art 42:  Ch 49+50  (Iran's anti-Imperialist Revolution on the Brink)
  Art 49:  Ch 57+58  (UCCRI Style of "Revolutionary" Unity)
  Art 61:  Ch 70+71  (China's Teng Group's "Socialism" in Action)
  Art 73:  Ch 83+84  (Historical Character of Imperialism and Proletarian Revolution)
  Art 74:  Ch 85+86  (Our Urgent Tasks and Practical Activities)
  Annex3:  Ch 118+119 (Facts Speak for Themselves)
"""

import json
import re
import shutil
from pathlib import Path
from datetime import datetime

BASE = Path("/home/pawan/Documents/rpsaraf-collection")
RESTRUCTURED_DIR = BASE / "restructured" / "vol-09"
CHAPTERS_DIR = RESTRUCTURED_DIR / "chapters"
BACKUP_DIR = BASE / "restructured" / ("vol-09-backup-" + datetime.now().strftime("%Y%m%d_%H%M%S"))

ARTICLE_MAP = [
    # Foreword
    {"title": "Foreword", "sources": [2], "mode": "single", "date": ""},

    # 1-6: March 1981
    {"title": "The Question of Revolutionary Unity", "sources": [4], "mode": "single", "date": "March 1981"},
    {"title": "The \u2018non\u2019-Aligned Club\u2019s Latest Deception", "sources": [5], "mode": "single", "date": "March 1981"},
    {"title": "El Salvador\u2014another Flashpoint against US Imperialism", "sources": [6], "mode": "single", "date": "March 1981"},
    {"title": "Libya-Chad Union\u2014a New Tension Point in North Africa", "sources": [7], "mode": "single", "date": "March 1981"},
    {"title": "Imperialism Creates Split inside Iran\u2019s Ruling National Bourgeoisie", "sources": [8], "mode": "single", "date": "March 1981"},
    {"title": "More on Poland\u2019s All-round Crisis", "sources": [9], "mode": "single", "date": "March 1981"},

    # 7: duplicate
    {"title": "Teng Revisionist Clique\u2019s Court Room Drama Ends", "sources": [10, 11], "mode": "keep_largest", "date": "March 1981"},

    # 8-14: March 1981
    {"title": "The \u201cFarmers\u201d Agitation", "sources": [12], "mode": "single", "date": "March 1981"},
    {"title": "More on the Three World Theory", "sources": [13], "mode": "single", "date": "March 1981"},
    {"title": "A Comment on the Programme of Pulla Reddy Group", "sources": [14], "mode": "single", "date": "March 1981"},
    {"title": "A Comment on the Proletarian Line (DV Group)", "sources": [15], "mode": "single", "date": "March 1981"},
    {"title": "A Comment on UCCRI (Harbhajan Group)\u2019s \u201cPath of the Indian Revolution\u201d (Draft)", "sources": [16], "mode": "single", "date": "March 1981"},
    {"title": "More on Imperialism and the Doctrine of \u201cSocialism in One Country\u201d", "sources": [17], "mode": "single", "date": "March 1981"},
    {"title": "Proletarian Revolution, Transition from Feudalism to Capitalism, Commodity Production in India and the Basic Economic Contradiction of Capitalism", "sources": [18], "mode": "single", "date": "March 1981"},

    # 15-16: June 1981
    {"title": "Statement by the Proletarian Group of A Revolutionary Viewpoint", "sources": [19], "mode": "single", "date": "June 1981"},
    {"title": "Communique of 13-Parties International Meeting", "sources": [20], "mode": "single", "date": "June 1981"},

    # 17: duplicate
    {"title": "Teng Clique in the Valley of Turmoil", "sources": [21, 22], "mode": "keep_largest", "date": "June 1981"},

    # 18-29: June 1981
    {"title": "26th CPSU Congress\u2014a Congress of Bureaucratic Monopoly Capitalism", "sources": [23], "mode": "single", "date": "June 1981"},
    {"title": "Reagan Clique\u2019s Imperialist Bluff", "sources": [24], "mode": "single", "date": "June 1981"},
    {"title": "Imperialist War Clouds Spread Further", "sources": [25], "mode": "single", "date": "June 1981"},
    {"title": "Sino-Vietnam Clash\u2014Product of Bourgeois Degeneration", "sources": [26], "mode": "single", "date": "June 1981"},
    {"title": "Deaths of IRA Hunger-Strikers Again Show the Aggressive Nature of British Imperialism", "sources": [27], "mode": "single", "date": "June 1981"},
    {"title": "Indira Comprador Clique Bullies the Neighbours", "sources": [28], "mode": "single", "date": "June 1981"},
    {"title": "Indira Comprador Clique\u2019s Latest Stunt", "sources": [29], "mode": "single", "date": "June 1981"},
    {"title": "CPM\u2019s Latest About-turn", "sources": [30], "mode": "single", "date": "June 1981"},
    {"title": "CPM\u2019s Double Standard", "sources": [31], "mode": "single", "date": "June 1981"},
    {"title": "New Division of Labour among Russian Stooges", "sources": [32], "mode": "single", "date": "June 1981"},
    {"title": "The Three Worldists\u2019 Divergence in Word and Deed", "sources": [33], "mode": "single", "date": "June 1981"},
    {"title": "Self-delusion of the Pulla Reddy Clique", "sources": [34], "mode": "single", "date": "June 1981"},

    # 30: duplicate
    {"title": "Formation of the \u2018Communist Ghadar Party of India\u2019", "sources": [35, 36], "mode": "keep_largest", "date": "June 1981"},

    # 31-33: June/Sep 1981
    {"title": "Concrete Analysis of the Concrete Situation\u2014the First Historical Initiative We Proletarians Need Today", "sources": [37], "mode": "single", "date": "June 1981"},
    {"title": "By Firmly Upholding Proletarian Orientation, Train the Proletarian Forces for Revolution", "sources": [38], "mode": "single", "date": "September 1981"},
    {"title": "Prepare Working Class for Struggle on Immediate and Ultimate Issues", "sources": [39], "mode": "single", "date": "September 1981"},
    {"title": "Growing Differences among US-led Imperialist Bloc", "sources": [40], "mode": "single", "date": "September 1981"},

    # 35: duplicate
    {"title": "Anti-US Tremors in Central America", "sources": [41, 42], "mode": "keep_largest", "date": "September 1981"},

    # 36-41: Sep 1981
    {"title": "Sharpening US-Russian Contention on Middle East Oil", "sources": [43], "mode": "single", "date": "September 1981"},
    {"title": "Russian Ruling Clique\u2019s Myth and Reality", "sources": [44], "mode": "single", "date": "September 1981"},
    {"title": "Not a \u2018Peace\u2019 Treaty but a War Pact", "sources": [45], "mode": "single", "date": "September 1981"},
    {"title": "Duplicity of China\u2019s Teng Ruling Clique", "sources": [46], "mode": "single", "date": "September 1981"},
    {"title": "\u2018Peace Talks\u2019 Hoax of Sino-Indo-Pak Ruling Cliques", "sources": [47], "mode": "single", "date": "September 1981"},
    {"title": "\u2018Non\u2019-aligned Movement\u2019s Twenty Years of Alignment", "sources": [48], "mode": "single", "date": "September 1981"},

    # 42: duplicate
    {"title": "Iran\u2019s anti-Imperialist Revolution on the Brink", "sources": [49, 50], "mode": "keep_largest", "date": "September 1981"},

    # 43-48: Sep 1981
    {"title": "South East Asia\u2019s pro-China Communist Parties in Dilemma", "sources": [51], "mode": "single", "date": "September 1981"},
    {"title": "Contention between Two Superpowers to Woo India\u2019s Army", "sources": [52], "mode": "single", "date": "September 1981"},
    {"title": "North East India\u2019s Revolutionary Ferment", "sources": [53], "mode": "single", "date": "September 1981"},
    {"title": "Conversions and Khalistan\u2014Disruptive Moves by Ruling Classes", "sources": [54], "mode": "single", "date": "September 1981"},
    {"title": "CPI and CPM\u2019s Servility to Russian Social Imperialism", "sources": [55], "mode": "single", "date": "September 1981"},
    {"title": "Pulla Reddy Group\u2019s May Day \u201cRevolutionary\u201d Call", "sources": [56], "mode": "single", "date": "September 1981"},

    # 49: duplicate
    {"title": "UCCRI Style of \u201cRevolutionary\u201d Unity", "sources": [57, 58], "mode": "keep_largest", "date": "September 1981"},

    # 50-52: Sep 1981
    {"title": "Reorganisation Committee\u2019s \u201cClarity of Vision\u201d", "sources": [59], "mode": "single", "date": "September 1981"},
    {"title": "Capitalist Profit is Worker\u2019s Unpaid Labour", "sources": [60], "mode": "single", "date": "September 1981"},
    {"title": "Theories on Political Economics of Capitalism", "sources": [61], "mode": "single", "date": "September 1981"},

    # 53-67: Dec 1981
    {"title": "Wages, Prices, Unemployment, Civil Liberties and Imperialist War Danger\u2014Five Current Major Issues of Class Struggle", "sources": [62], "mode": "single", "date": "December 1981"},
    {"title": "World Imperialist Crisis will Aggravate, Forecasts OECD", "sources": [63], "mode": "single", "date": "December 1981"},
    {"title": "Cancun Summit Reflects Different Imperialist Approaches on Overcoming the World Imperialist Crisis", "sources": [64], "mode": "single", "date": "December 1981"},
    {"title": "Melbourne Commonwealth Conference Declaration Serves Imperialism", "sources": [65], "mode": "single", "date": "December 1981"},
    {"title": "Slave and Serf Relations Form Part of World Capitalist Order", "sources": [66], "mode": "single", "date": "December 1981"},
    {"title": "Russian Economy in Trouble", "sources": [67], "mode": "single", "date": "December 1981"},
    {"title": "Crisis in Poland\u2014a Structural Crisis", "sources": [68], "mode": "single", "date": "December 1981"},
    {"title": "Comecon Economy in Doldrums", "sources": [69], "mode": "single", "date": "December 1981"},

    # 61: duplicate
    {"title": "China\u2019s Teng Group\u2019s \u201cSocialism\u201d in Action", "sources": [70, 71], "mode": "keep_largest", "date": "December 1981"},

    # 62-67: Dec 1981
    {"title": "Reagonomics and Reagonodiplomacy in a Mess", "sources": [72], "mode": "single", "date": "December 1981"},
    {"title": "US and China Play Tricks in UN Secretary\u2019s Election", "sources": [73], "mode": "single", "date": "December 1981"},
    {"title": "Vietnamese and Chinese Ruling Cliques Supply Workers\u2019 Labour Power to Imperialism", "sources": [74], "mode": "single", "date": "December 1981"},
    {"title": "Sadat\u2019s Assassination Rooted in His Servility to Imperialism", "sources": [75], "mode": "single", "date": "December 1981"},
    {"title": "Latest IMF Loan to Strengthen Western-type Imperialism", "sources": [76], "mode": "single", "date": "December 1981"},
    {"title": "Indira Gandhi\u2019s Fraud of Independence again Unmasked", "sources": [77], "mode": "single", "date": "December 1981"},
    {"title": "No War Pact Fraud by Pakistan as well as India", "sources": [78], "mode": "single", "date": "December 1981"},
    {"title": "Greater \u201cState Autonomy\u201d, a Mass Diversionary Slogan", "sources": [79], "mode": "single", "date": "December 1981"},
    {"title": "Condemn and Sum-up Patna Killings of Revolutionaries by Landlords and Semicolonial-Semifeudal State", "sources": [80], "mode": "single", "date": "December 1981"},
    {"title": "Vinod Misra and Pulla Reddy Groups of Three Worldists to Merge", "sources": [81], "mode": "single", "date": "December 1981"},
    {"title": "Rising anti-Super-Imperialist Power Wave in Europe", "sources": [82], "mode": "single", "date": "December 1981"},

    # 73: duplicate (large theoretical article)
    {"title": "Historical Character of Imperialism and Proletarian Revolution", "sources": [83, 84], "mode": "keep_largest", "date": "December 1981"},

    # 74: duplicate
    {"title": "Our Urgent Tasks and Practical Activities", "sources": [85, 86], "mode": "keep_largest", "date": "March 1982"},

    # 75-82: March 1982
    {"title": "Statement by the Provisional Central Committee of Proletari Group", "sources": [87], "mode": "single", "date": "March 1982"},
    {"title": "Draft Programme of the Proletari Party", "sources": [88], "mode": "single", "date": "March 1982"},
    {"title": "Draft Rules of the Proletari Party", "sources": [89], "mode": "single", "date": "March 1982"},
    {"title": "Concerning Party\u2019s Name", "sources": [90], "mode": "single", "date": "March 1982"},
    {"title": "Concerning Inclusion of Partial Demands in Programme", "sources": [91], "mode": "single", "date": "March 1982"},
    {"title": "A Brief Note on the Draft Programme", "sources": [92], "mode": "single", "date": "March 1982"},
    {"title": "A Comrade\u2019s Draft Programme with Our Comments", "sources": [93], "mode": "single", "date": "March 1982"},
    {"title": "Historical Process of the Development of Capitalism", "sources": [94], "mode": "single", "date": "March 1982"},

    # 83-91: June 1982
    {"title": "Relationship between Illegal and Legal Work", "sources": [95], "mode": "single", "date": "June 1982"},
    {"title": "Our Conception, Strategy, Task and Methods concerning Trade Union Work", "sources": [96], "mode": "single", "date": "June 1982"},
    {"title": "A Comment on APL\u2019s 8th Congress Report", "sources": [97], "mode": "single", "date": "June 1982"},
    {"title": "A Comment on CPM\u2019s 11th Congress Resolution", "sources": [98], "mode": "single", "date": "June 1982"},
    {"title": "A Comment on CPI\u2019s 12th Congress Resolution", "sources": [99], "mode": "single", "date": "June 1982"},
    {"title": "A Comment on Documents of the Revolutionary Proletarian Platform", "sources": [100], "mode": "single", "date": "June 1982"},
    {"title": "On Two Documents of the Two CPI-ML Groups\u2014One Led by Pulla Reddy and the Other by CRC", "sources": [101], "mode": "single", "date": "June 1982"},
    {"title": "Contemporary Society, Classes and Revolution", "sources": [102], "mode": "single", "date": "June 1982"},
    {"title": "Criticism of PCC\u2019s Draft Programme and Party Rules", "sources": [103], "mode": "single", "date": "June 1982"},

    # 92-102: Sep-Dec 1982
    {"title": "Consistently Acquire and Spread Communist Consciousness through Words and Deeds", "sources": [104], "mode": "single", "date": "September 1982"},
    {"title": "A Comment on the Programme of Bolshevik Leninist Group (Trotskyist)", "sources": [105], "mode": "single", "date": "September 1982"},
    {"title": "A Comment on the Programme of Communist League (Trotskyist)", "sources": [106], "mode": "single", "date": "September 1982"},
    {"title": "A Comment on The Voice of Naxalbari", "sources": [107], "mode": "single", "date": "September 1982"},
    {"title": "Super \u201cRevolutionary\u201d Ravings of Peoples Voice \u2013 I", "sources": [108], "mode": "single", "date": "September 1982"},
    {"title": "On the Document Titled \u201cDoctrine of Socialism in One Country\u201d", "sources": [109], "mode": "single", "date": "September 1982"},
    {"title": "The Epoch of Imperialism and Proletarian Revolution", "sources": [110], "mode": "single", "date": "September 1982"},
    {"title": "Question of Enhancing Proletarian Consciousness", "sources": [111], "mode": "single", "date": "December 1982"},
    {"title": "Super \u201cRevolutionary\u201d Ravings of Peoples Voice \u2013 II", "sources": [112], "mode": "single", "date": "December 1982"},
    {"title": "On the Two Documents of the Mass Line", "sources": [113], "mode": "single", "date": "December 1982"},
    {"title": "\u201cRevolutionary\u201d Logic of Revolutionary Proletarian Platform", "sources": [114], "mode": "single", "date": "December 1982"},

    # Annexures
    {"title": "Annexure 1: Communique to the Marxist-Leninists, the Workers and the Oppressed of All Countries", "sources": [116], "mode": "single", "date": ""},
    {"title": "Annexure 2: Unite to Oppose the Autocratic Indira Government and to March Forward to Build a New Democratic India", "sources": [117], "mode": "single", "date": ""},

    # Annexure 3: duplicate
    {"title": "Annexure 3: Facts Speak for Themselves", "sources": [118, 119], "mode": "keep_largest", "date": ""},
]


# ──────────────────────────────────────────────────────────────────────────────
# Helper functions (same as vol-07/08 scripts)
# ──────────────────────────────────────────────────────────────────────────────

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
    print("REORGANIZING VOLUME 9 RESTRUCTURED CHAPTERS")
    print("=" * 70)

    meta_path = RESTRUCTURED_DIR / "metadata.json"
    with open(meta_path) as f:
        old_meta = json.load(f)
    print(f"\nCurrent state: {len(old_meta['chapters'])} chapters")

    all_sources = set()
    for art in ARTICLE_MAP:
        all_sources.update(art["sources"])
    all_chapter_nums = {ch["chapter_number"] for ch in old_meta["chapters"]}
    skipped = {1, 3, 115}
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
        "volume_number": 9,
        "total_pages": old_meta.get("total_pages", 0),
        "total_words": sum(ch["word_count"] for ch in new_chapters),
        "total_articles": len(new_chapters),
        "chapters": new_chapters,
        "reorganized": True,
        "reorganized_date": datetime.now().isoformat(),
        "reorganization_note": (
            "Restructured to match PDF Table of Contents "
            "(102 articles + Foreword + 3 Annexures = 106 entries). "
            "Duplicates removed, split sections merged."
        )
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
    print(f"    Skipped:           {skipped_words:,}")
    print(f"    New total:         {new_total:,}")
    print(f"    Net difference:    {actual_loss:,} words")
    if actual_loss > old_total * 0.15:
        print(f"    \u26a0 WARNING: Loss exceeds 15%! Verify manually.")
    else:
        print(f"    \u2713 Difference within expected range (< 15%)")

    print("\n" + "=" * 70)
    print("INDEX TABLE \u2014 Volume 9")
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
