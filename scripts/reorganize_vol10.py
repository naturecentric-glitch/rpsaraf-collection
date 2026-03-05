#!/usr/bin/env python3
"""
Reorganize Volume 10 restructured chapters to match the PDF's Table of Contents.
PDF has 103 articles + Foreword + 11 Annexures. Current restructured: 132 chapters.

Skipped chapters:
  Ch 1   – Title page (46w)
  Ch 3   – Contents page (1532w)
  Ch 117 – "Annexures" header (13w)
  Ch 119 – "Annexure 2" header (18w)
  Ch 122 – "Annexure 4" header (11w)
  Ch 124 – "Annexure 5" header (11w)

Key merges:
  Art 16:  Ch 19+20 (Prepare the Subjective Situation – keep_largest)
  Art 26:  Ch 30+31 (Albanian Deviationism – keep_largest)
  Art 33:  Ch 38+39 (Pot Calling the Kettle Black – keep_largest)
  Art 37:  Ch 43+44 (Building Political Party + Our Proletarian Tactical Line – concatenate)
  Art 57:  Ch 64+65 (Comment on Joint Communique by Vinod Misra – keep_largest)
  Art 62:  Ch 70+71 (Comment on Central Team CT – keep_largest)
  Art 63:  Ch 72+73 (Imperialism and Doctrine of Socialism + sub-section – concatenate)
  Art 68:  Ch 78+79 (CPM's Pension Scheme – keep_largest)
  Art 94:  Ch 105+106 (US Imperialism Tries to Organise – keep_largest)
  Art 98:  Ch 110+111 (Comment on Peoples War Group – keep_largest)
  Annex5:  Ch 125+126 (Opportunism of Comprador-Revisionist Bosses + CPM's Acrobatics – concatenate)
"""

import json
import re
import shutil
from pathlib import Path
from datetime import datetime

BASE = Path("/home/pawan/Documents/rpsaraf-collection")
RESTRUCTURED_DIR = BASE / "restructured" / "vol-10"
CHAPTERS_DIR = RESTRUCTURED_DIR / "chapters"
BACKUP_DIR = BASE / "restructured" / ("vol-10-backup-" + datetime.now().strftime("%Y%m%d_%H%M%S"))

ARTICLE_MAP = [
    # Foreword
    {"title": "Foreword", "sources": [2], "mode": "single", "date": ""},

    # Arts 1-15: March 1979
    {"title": "The Need to Transform Our Proletarian Group into a Proletarian Party", "sources": [4], "mode": "single", "date": "March 1979"},
    {"title": "On the Character of Our Party", "sources": [5], "mode": "single", "date": "March 1979"},
    {"title": "On the Guiding Thought of Our Party", "sources": [6], "mode": "single", "date": "March 1979"},
    {"title": "On the Ideological-Political Uplift of Our Party", "sources": [7], "mode": "single", "date": "March 1979"},
    {"title": "The Immediate and Ultimate Objective of Our Party", "sources": [8], "mode": "single", "date": "March 1979"},
    {"title": "Proletarian Internationalism\u2014the Fundamental Principle of Our Party", "sources": [9], "mode": "single", "date": "March 1979"},
    {"title": "Democratic Centralism\u2014the Basic Principle of Our Party Life", "sources": [10], "mode": "single", "date": "March 1979"},
    {"title": "The Linking of Theory and Practice\u2014the Only Scientific Method of Work", "sources": [11], "mode": "single", "date": "March 1979"},
    {"title": "Violent Revolution\u2014the Natural Culmination of Class Struggle", "sources": [12], "mode": "single", "date": "March 1979"},
    {"title": "Stalin\u2019s Work will Live through the Ages", "sources": [13], "mode": "single", "date": "March 1979"},
    {"title": "Chinese Social Imperialism and Vietnamese Revisionism at War", "sources": [14], "mode": "single", "date": "March 1979"},
    {"title": "Russian Social Imperialism\u2019s Savage Loot of India", "sources": [15], "mode": "single", "date": "March 1979"},
    {"title": "The Most Intricate Question Facing Us Today", "sources": [16], "mode": "single", "date": "March 1979"},
    {"title": "A Brief Comment on APL\u2019s Thesis \u201cMao Tse-tung Thought\u2014an anti-Marxist Theory\u201d", "sources": [17], "mode": "single", "date": "March 1979"},
    {"title": "India in the Grip of an all-Sided Crisis", "sources": [18], "mode": "single", "date": "March 1979"},

    # Art 16: duplicate
    {"title": "Prepare the Subjective Situation by Utilising the Favourable Objective Situation", "sources": [19, 20], "mode": "keep_largest", "date": "June 1979"},

    # Arts 17-25: June 1979
    {"title": "Russian Social Imperialism\u2014a Savage Enemy of the World People", "sources": [21], "mode": "single", "date": "June 1979"},
    {"title": "Russian Economy Sinks Deeper into Crisis", "sources": [22], "mode": "single", "date": "June 1979"},
    {"title": "KGB Funds, like CIA Money, Manipulate India\u2019s Parliamentary Election", "sources": [23], "mode": "single", "date": "June 1979"},
    {"title": "US Imperialism\u2014another Brutal Enemy of the World People", "sources": [24], "mode": "single", "date": "June 1979"},
    {"title": "Salt II Treaty\u2014an Imperialist \u201cPeace\u201d Fraud to Cover up War Preparations", "sources": [25], "mode": "single", "date": "June 1979"},
    {"title": "Egypt-Israel \u201cPeace Treaty\u201d\u2014in Fact a Treaty of War", "sources": [26], "mode": "single", "date": "June 1979"},
    {"title": "Russian Social Imperialism Supplies Manpower to Zionism", "sources": [27], "mode": "single", "date": "June 1979"},
    {"title": "\u201cNon\u201d-Aligned Signboard\u2014a Cover up of pro-Imperialist Regimes", "sources": [28], "mode": "single", "date": "June 1979"},
    {"title": "Teng-Hua Revisionist Clique Taking Long Strides on the Counter-Revolutionary Road", "sources": [29], "mode": "single", "date": "June 1979"},

    # Art 26: duplicate
    {"title": "Albanian Deviationism Takes Right Turn", "sources": [30, 31], "mode": "keep_largest", "date": "June 1979"},

    # Arts 27-32: June 1979
    {"title": "A Historical Fact Needs No Comment", "sources": [32], "mode": "single", "date": "June 1979"},
    {"title": "SNS Clique\u2019s Exposure Going Deeper and Deeper", "sources": [33], "mode": "single", "date": "June 1979"},
    {"title": "A Comment on the Politics of pro-CM Bhojpur Group", "sources": [34], "mode": "single", "date": "June 1979"},
    {"title": "A Comment on the Politics of COC", "sources": [35], "mode": "single", "date": "June 1979"},
    {"title": "A Comment on the Politics of UCCRI (DV Group)", "sources": [36], "mode": "single", "date": "June 1979"},
    {"title": "A Comment on the Politics of UCCRI (anti-DV Group)", "sources": [37], "mode": "single", "date": "June 1979"},

    # Art 33: duplicate
    {"title": "The Pot Calling the Kettle Black\u2014CPI\u2019s Kerala Brand and CPM\u2019s Bengal Model", "sources": [38, 39], "mode": "keep_largest", "date": "June 1979"},

    # Arts 34-36: June 1979
    {"title": "It is the Reactionary Indian State which Organises Savage Attacks on Muslim Community", "sources": [40], "mode": "single", "date": "June 1979"},
    {"title": "Policemen\u2019s Agitation\u2014One More Expression of India\u2019s all-Sided Crisis", "sources": [41], "mode": "single", "date": "June 1979"},
    {"title": "Hail the Glorious Struggle of the CRPF-CISF", "sources": [42], "mode": "single", "date": "June 1979"},

    # Art 37: concatenate (Ch 43 + Ch 44 sub-section)
    {"title": "Building of the Political Party of the Proletariat\u2014the Decisive Revolutionary Task of Our Times", "sources": [43, 44], "mode": "concatenate", "date": "September 1979"},

    # Arts 38-42: Sep-Dec 1979
    {"title": "We Appeal to Our Countrymen: Boycott the Coming Parliamentary Election", "sources": [45], "mode": "single", "date": "September 1979"},
    {"title": "India\u2019s Governmental Crisis\u2014Solution Lies only in Armed Proletarian Revolution", "sources": [46], "mode": "single", "date": "September 1979"},
    {"title": "Our Revolutionary Task in the Coming Parliamentary Election", "sources": [47], "mode": "single", "date": "September 1979"},
    {"title": "Parliamentary Democracy\u2014Biggest Fraud of India\u2019s Ruling Classes to Hoodwink the People", "sources": [48], "mode": "single", "date": "December 1979"},
    {"title": "The Issue Facing the Indian People: What is Withholding Our Social Progress", "sources": [49], "mode": "single", "date": "December 1979"},

    # Arts 43-45: Dec 1979
    {"title": "Imperialism Goes on Sucking the Blood of Our People", "sources": [50], "mode": "single", "date": "December 1979"},
    {"title": "Compradorism Continues to Extract the Blood of Our People", "sources": [51], "mode": "single", "date": "December 1979"},
    {"title": "Feudalism Persists in Drinking the Blood of Our People", "sources": [52], "mode": "single", "date": "December 1979"},

    # Arts 46-53: March 1980
    {"title": "The Possibility of World Imperialist War Goes up: Be Ready for Revolution", "sources": [53], "mode": "single", "date": "March 1980"},
    {"title": "Parliamentary Election Farce is Over: One Gang of Compradors Replaces the Other", "sources": [54], "mode": "single", "date": "March 1980"},
    {"title": "A Comment on the Joint Statement of the Kerala State Committee and Andhra Pradesh Reorganisation Committee of CPI (ML)", "sources": [55], "mode": "single", "date": "March 1980"},
    {"title": "A Comment on the Line of UCCRI (DV Group)", "sources": [56], "mode": "single", "date": "March 1980"},
    {"title": "A Reply to Our \u2018Revolutionary\u2019 Critic\u2014the Bhojpur Clique", "sources": [57], "mode": "single", "date": "March 1980"},
    {"title": "A Comment on the Line of the Peoples Voice", "sources": [58], "mode": "single", "date": "March 1980"},
    {"title": "A Question of Fundamental Orientation", "sources": [59], "mode": "single", "date": "March 1980"},
    {"title": "Our Immediate Revolutionary Task in the Developing International and National Situation", "sources": [60], "mode": "single", "date": "March 1980"},

    # Arts 54-56: June 1980
    {"title": "Organise the Proletariat and Labouring Masses for Struggle against the Rise in Prices and Unemployment", "sources": [61], "mode": "single", "date": "June 1980"},
    {"title": "Hundred Days Balance-sheet of Indira Clique\u2019s Rule Once Again Proves Its anti-Proletarian and anti-People Nature", "sources": [62], "mode": "single", "date": "June 1980"},
    {"title": "Mass Upsurge in Assam", "sources": [63], "mode": "single", "date": "June 1980"},

    # Art 57: duplicate
    {"title": "A Comment on the Joint Communique by the Vinod Misra and Pulla Reddy Cliques", "sources": [64, 65], "mode": "keep_largest", "date": "June 1980"},

    # Arts 58-61: June 1980
    {"title": "A Comment on the Political Resolution of the UCCRI (DV Group)", "sources": [66], "mode": "single", "date": "June 1980"},
    {"title": "A Comment on Arch-Revisionist M. Basavapunnaiah\u2019s Article: \u201cWill the CPC\u2019s Corrections Help Naxalites to Rethink\u201d", "sources": [67], "mode": "single", "date": "June 1980"},
    {"title": "SNS-Pulla Reddy Clique Blasts into Two", "sources": [68], "mode": "single", "date": "June 1980"},
    {"title": "A Comment on the \u201cTactical Line\u201d (Draft) of the Reorganisation Committee of the CPI (ML)", "sources": [69], "mode": "single", "date": "June 1980"},

    # Art 62: duplicate
    {"title": "A Comment on the Central Team (CT)", "sources": [70, 71], "mode": "keep_largest", "date": "June 1980"},

    # Art 63: concatenate (main article + sub-section)
    {"title": "Imperialism and the Doctrine of \u2018Socialism in One Country\u2019", "sources": [72, 73], "mode": "concatenate", "date": "June 1980"},

    # Arts 64-67: Sep 1980
    {"title": "August 15\u2014a Black Day Symbolising Imperialist Deception of the Proletariat and Labouring Masses", "sources": [74], "mode": "single", "date": "September 1980"},
    {"title": "Rising Crimes against Harijans and Muslims by the Reactionary State", "sources": [75], "mode": "single", "date": "September 1980"},
    {"title": "North Eastern People\u2019s Rebellion against National Oppression by India\u2019s Ruling Classes", "sources": [76], "mode": "single", "date": "September 1980"},
    {"title": "CPM Leading Clique\u2019s \u2018Progressive\u2019 Rule in Tripura", "sources": [77], "mode": "single", "date": "September 1980"},

    # Art 68: duplicate
    {"title": "CPM\u2019s Much-trumpeted Pension Scheme for Agricultural Workers in Kerala\u2014a Parliamentary Gimmick", "sources": [78, 79], "mode": "keep_largest", "date": "September 1980"},

    # Arts 69-78: Sep 1980
    {"title": "May 1980 Assembly Poll Shows Growing Indifference of the Electorate", "sources": [80], "mode": "single", "date": "September 1980"},
    {"title": "The pro-Russian Indira Comprador Clique in a Tight Corner", "sources": [81], "mode": "single", "date": "September 1980"},
    {"title": "Indira Comprador Clique\u2019s Bonus Ordinance\u2014the Same Old Stuff", "sources": [82], "mode": "single", "date": "September 1980"},
    {"title": "Indira Clique Plans to Disrupt the Workers\u2019 Struggle by Hook or by Crook", "sources": [83], "mode": "single", "date": "September 1980"},
    {"title": "Characteristic Features of the Three Worldists in India", "sources": [84], "mode": "single", "date": "September 1980"},
    {"title": "Russian Social Imperialism Aligns and Divides Its Comprador-Revisionist Leading Cliques in a New Order", "sources": [85], "mode": "single", "date": "September 1980"},
    {"title": "Setback to Teng-Hua Revisionist Clique\u2019s Revisionist Attempt to Woo India\u2019s Comprador-Revisionist Leading Cliques", "sources": [86], "mode": "single", "date": "September 1980"},
    {"title": "US Imperialism Twists the Arm of Indira Comprador Clique", "sources": [87], "mode": "single", "date": "September 1980"},
    {"title": "Arch-Revisionist Teng Gains Full Control of China\u2019s Revisionist Hierarchy", "sources": [88], "mode": "single", "date": "September 1980"},
    {"title": "Workers in Poland Revolt against Russian Social Imperialism and Its Local Stooges", "sources": [89], "mode": "single", "date": "September 1980"},

    # Arts 79-81: Sep 1980
    {"title": "A Comment on the Central Team (CT)", "sources": [90], "mode": "single", "date": "September 1980"},
    {"title": "A Comment on the Political Resolution of the UCCRI (ML) (Harbhajan Group)", "sources": [91], "mode": "single", "date": "September 1980"},
    {"title": "Imperialism and the Proletarian Revolution", "sources": [92], "mode": "single", "date": "September 1980"},

    # Arts 82-91: Dec 1980
    {"title": "Our Mistakes and Shortcomings: Statement by the Proletarian Group of \u2018Revolutionary Viewpoint\u2019", "sources": [93], "mode": "single", "date": "December 1980"},
    {"title": "Conscientiously Study and Organise the Mass Struggles Bursting out against India\u2019s Reactionary State", "sources": [94], "mode": "single", "date": "December 1980"},
    {"title": "Condemn Police Killings of Revolutionaries in Tamil Nadu and Andhra and Sum Them up", "sources": [95], "mode": "single", "date": "December 1980"},
    {"title": "Expose and Oppose the \u2018National Security Ordinance\u2019 and Such Other Fascist Laws", "sources": [96], "mode": "single", "date": "December 1980"},
    {"title": "Oppose the US Imperialist instigated Saddam Clique\u2019s Attack on Iran", "sources": [97], "mode": "single", "date": "December 1980"},
    {"title": "Zimbabwe Confirms: Whosoever Compromises with Imperialism Degenerates into an Imperialist Agent", "sources": [98], "mode": "single", "date": "December 1980"},
    {"title": "Chinese Revisionist Congress Ratifies Teng Revisionist General Line", "sources": [99], "mode": "single", "date": "December 1980"},
    {"title": "Teng Revisionist Clique\u2019s Court Room Drama", "sources": [100], "mode": "single", "date": "December 1980"},
    {"title": "Crisis in Poland\u2014a Crisis of International Revisionism", "sources": [101], "mode": "single", "date": "December 1980"},
    {"title": "Severe Shocks Shake the Kremlin Social Imperialist Clique", "sources": [102], "mode": "single", "date": "December 1980"},

    # Arts 92-103: Dec 1980
    {"title": "Brezhnev Comes to Recruit Indira Clique as Its Fulltime Storm-trooper in South Asia", "sources": [103], "mode": "single", "date": "December 1980"},
    {"title": "In Commemoration of the Great October Socialist Revolution", "sources": [104], "mode": "single", "date": "December 1980"},

    # Art 94: duplicate
    {"title": "US Imperialism Tries to Organise Its Parliamentary Compradors as well as Puppet Army Commanders for Takeover", "sources": [105, 106], "mode": "keep_largest", "date": "December 1980"},

    # Arts 95-97: Dec 1980
    {"title": "Sino-Vietnam and Sino-Russian Armed Border Clashes\u2014Outcome of the Class Policy of Their Respective Ruling Classes", "sources": [107], "mode": "single", "date": "December 1980"},
    {"title": "Under CPM\u2019s \u2018Progressive\u2019 Rule Singing of Internationale Becomes a Crime", "sources": [108], "mode": "single", "date": "December 1980"},
    {"title": "A Comment on the Political Resolution of the Communist League (Trotskyite Group in India)", "sources": [109], "mode": "single", "date": "December 1980"},

    # Art 98: duplicate
    {"title": "A Comment on the Resolution of \u2018Peoples War\u2019 Group (or Seetharamiah Group)", "sources": [110, 111], "mode": "keep_largest", "date": "December 1980"},

    # Arts 99-103: Dec 1980
    {"title": "A Comment on the \u201cUnity\u201d Statement of Vinod Misra Clique", "sources": [112], "mode": "single", "date": "December 1980"},
    {"title": "Renegade Pulla Reddy Clique\u2019s New Bluff", "sources": [113], "mode": "single", "date": "December 1980"},
    {"title": "A Comment on the Draft Programme of the UCCRI (ML) (Harbhajan Group)", "sources": [114], "mode": "single", "date": "December 1980"},
    {"title": "Wages, Surplus Value in Colonies and Machinery", "sources": [115], "mode": "single", "date": "December 1980"},
    {"title": "The Marxist-Leninist Theory of Imperialism", "sources": [116], "mode": "single", "date": "December 1980"},

    # Annexures
    {"title": "Annexure 1: On the Organisation and Structure of Communist Parties", "sources": [118], "mode": "single", "date": ""},
    {"title": "Annexure 2: Mao Tse-tung Thought\u2014an anti-Marxist Theory", "sources": [120], "mode": "single", "date": ""},
    {"title": "Annexure 3: Facts Speak for Themselves", "sources": [121], "mode": "single", "date": ""},
    {"title": "Annexure 4: A Few More Facts about Russian Social Imperialism\u2019s Loot of India", "sources": [123], "mode": "single", "date": ""},
    {"title": "Annexure 5: Opportunism of Comprador-Revisionist Bosses", "sources": [125, 126], "mode": "concatenate", "date": ""},
    {"title": "Annexure 6: Joint Statement", "sources": [127], "mode": "single", "date": ""},
    {"title": "Annexure 7: Facts Speak for Themselves", "sources": [128], "mode": "single", "date": ""},
    {"title": "Annexure 8: Extract from the \u201cReview of the Past\u201d", "sources": [129], "mode": "single", "date": ""},
    {"title": "Annexure 9: Joint Statement", "sources": [130], "mode": "single", "date": ""},
    {"title": "Annexure 10: The Political Situation in India and Our Tasks", "sources": [131], "mode": "single", "date": ""},
    {"title": "Annexure 11: Unite We Shall", "sources": [132], "mode": "single", "date": ""},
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
    print("REORGANIZING VOLUME 10 RESTRUCTURED CHAPTERS")
    print("=" * 70)

    meta_path = RESTRUCTURED_DIR / "metadata.json"
    with open(meta_path) as f:
        old_meta = json.load(f)
    print(f"\nCurrent state: {len(old_meta['chapters'])} chapters")

    all_sources = set()
    for art in ARTICLE_MAP:
        all_sources.update(art["sources"])
    all_chapter_nums = {ch["chapter_number"] for ch in old_meta["chapters"]}
    skipped = {1, 3, 117, 119, 122, 124}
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
        "volume_number": 10,
        "total_pages": old_meta.get("total_pages", 0),
        "total_words": sum(ch["word_count"] for ch in new_chapters),
        "total_articles": len(new_chapters),
        "chapters": new_chapters,
        "reorganized": True,
        "reorganized_date": datetime.now().isoformat(),
        "reorganization_note": "Restructured to match PDF Table of Contents (103 articles + Foreword + 11 Annexures = 115 entries). Duplicates removed, split sections merged."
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
