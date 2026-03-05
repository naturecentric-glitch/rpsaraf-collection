#!/usr/bin/env python3
"""
Build article index using LLM (Gemini) for classification, date extraction,
and summarization. Outputs a CSV file plus JSON index.

Uses Gemini Flash to analyze each article's title and opening text to produce:
  - Topic classification (from predefined taxonomy)
  - Publication date extraction
  - Executive summary (~100 words)
  - Key themes

Processes articles in batches for efficiency, with resume support.
"""

import csv
import json
import os
import sys
import time
import traceback
from pathlib import Path
from google import genai

# ── Configuration ──────────────────────────────────────────────────

BASE = Path("/home/pawan/Documents/rpsaraf-collection")
RESTRUCTURED = BASE / "restructured"
INDEX_DIR = BASE / "index"
PROGRESS_FILE = INDEX_DIR / "_llm_progress.json"

# Load API key from .env
def load_api_key():
    env_path = BASE / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if line.startswith("GOOGLE_API_KEY="):
                return line.split("=", 1)[1].strip()
    return os.environ.get("GOOGLE_API_KEY", "")

API_KEY = load_api_key()
MODEL = "gemini-3-flash-preview"
BATCH_SIZE = 10  # articles per LLM call
MAX_TEXT_CHARS = 2000  # chars of article text sent to LLM

# ── Topic Taxonomy ─────────────────────────────────────────────────

TOPIC_TAXONOMY = {
    "jammu-kashmir": "Jammu & Kashmir — conflict, peace process, elections, autonomy, trilateral resolution, APHC",
    "indian-political-economy": "Indian Political Economy — budgets, fiscal policy, economic reforms, industrial policy, GDP, IMF",
    "agriculture": "Agriculture & Farming — farm crisis, Green Revolution, land reform, rural development, food security",
    "labour-workers": "Labour & Workers — trade unions, wages, working class, unemployment, surplus value, class struggle",
    "us-imperialism": "US Imperialism — American foreign policy, NATO, military interventionism, economic domination",
    "soviet-russian-imperialism": "Soviet/Russian Imperialism — USSR as social-imperialist, CPSU, KGB, Brezhnev, post-Soviet Russia",
    "china": "China — Mao, Deng, CPC policies, Sino-Soviet relations, Chinese revisionism, Three Worlds Theory",
    "indo-pak-relations": "India-Pakistan Relations — peace process, SAARC, nuclear rivalry, Kargil, confederation proposals",
    "communist-movement-india": "Indian Communist Movement — CPI, CPM, CPI(ML), Naxalbari, inter-party debates, revolutionary unity",
    "party-organization": "Party Organization — IDP/Proletari constitution, congress proceedings, democratic centralism",
    "marxism-leninism-theory": "Marxism-Leninism & Theory — dialectics, materialism, political economy, class analysis, philosophy",
    "nature-human-centric": "Nature-Human Centric — R.P. Saraf's NHC philosophy, pro-nature pro-human agenda, sustainability",
    "environment-climate": "Environment & Climate — global warming, pollution, ecology, Earth/Bali/Kyoto summits",
    "world-affairs": "World Affairs — international events, Middle East, Europe, Africa, wars, Non-Aligned Movement, UN",
    "indian-democracy-politics": "Indian Democracy & Politics — elections, BJP, Congress, Janata, coalition politics, federalism",
    "social-issues": "Social Issues — caste, minorities, gender equality, human rights, corruption, education, communalism",
    "punjab": "Punjab — state politics, agriculture, Akali Dal, Khalistan, power sector, state elections",
    "northeast-india": "Northeast India — Assam, Tripura, Manipur, insurgency, national oppression",
    "terrorism-security": "Terrorism & Security — terrorism analysis, state terrorism, fascist laws, 9/11, military critique",
    "indian-society-analysis": "Indian Society Analysis — semi-colonial semi-feudal, comprador capitalism, class structure",
    "energy-infrastructure": "Energy & Infrastructure — electric power, telecom, water, energy policy, development model",
}

TOPICS_LIST = "\n".join(f"  - {tid}: {desc}" for tid, desc in TOPIC_TAXONOMY.items())

# ── Volume Metadata ────────────────────────────────────────────────

VOLUME_INFO = {
    1:  {"period": "2000-2010", "phase": "Nature-Human Centric Phase"},
    2:  {"period": "1998-2000", "phase": "Internationalist Democratic Phase"},
    3:  {"period": "1994-1998", "phase": "Internationalist Democratic Phase"},
    4:  {"period": "1991-1994", "phase": "Post-Soviet Transition Phase"},
    5:  {"period": "1988-1990", "phase": "Transition Phase"},
    6:  {"period": "1986-1987", "phase": "Late Proletarian Phase"},
    7:  {"period": "1984-1985", "phase": "Proletarian Phase"},
    8:  {"period": "1983", "phase": "Proletarian Phase"},
    9:  {"period": "1981-1982", "phase": "Revolutionary Phase"},
    10: {"period": "1979-1980", "phase": "Revolutionary Phase"},
    11: {"period": "1978", "phase": "Revolutionary Phase"},
    12: {"period": "Unknown", "phase": "Unknown"},
    13: {"period": "1975-1978", "phase": "Revolutionary Phase (Theoretical Works)"},
}


# ── LLM Prompt ─────────────────────────────────────────────────────

SYSTEM_PROMPT = f"""You are an expert librarian and political historian specializing in Indian political writings,
Marxist-Leninist literature, and South Asian geopolitics. You are indexing the Collected Works of
R.P. Saraf, a political thinker from Jammu & Kashmir who wrote from the 1970s to 2010.

Your task is to analyze article metadata and opening text, then produce structured classification.

TOPIC TAXONOMY (assign 1-4 most relevant topics from these IDs):
{TOPICS_LIST}

RULES:
1. Assign 1-4 topic IDs that best match the article content. Use the exact topic ID strings.
2. For publication date: extract explicit dates from text (e.g., "Published: March 1997").
   If no explicit date, estimate from contextual clues and the volume's time period.
   Return empty string if truly uncertain.
3. Summary: Write a concise 2-3 sentence summary capturing the article's main argument/thesis.
4. Key themes: List 3-6 specific theme phrases (not just topic names).
5. Return ONLY valid JSON, no markdown fences or extra text."""


def build_batch_prompt(batch):
    """Build a prompt for a batch of articles."""
    articles_text = []
    for i, art in enumerate(batch):
        articles_text.append(
            f"--- ARTICLE {i+1} ---\n"
            f"Article ID: {art['id']}\n"
            f"Volume: {art['volume']} (Period: {art['vol_period']})\n"
            f"Title: {art['title']}\n"
            f"Word count: {art['word_count']}\n"
            f"Opening text:\n{art['text_snippet']}\n"
        )

    return (
        f"Analyze the following {len(batch)} articles and return a JSON array with one object per article.\n"
        f"Each object must have these exact keys:\n"
        f'  "article_id": string (copy from input),\n'
        f'  "topics": array of 1-4 topic ID strings from the taxonomy,\n'
        f'  "date": string like "March 1997" or "1983" or "" if unknown,\n'
        f'  "summary": string (2-3 sentences, ~80 words),\n'
        f'  "key_themes": array of 3-6 theme phrase strings\n\n'
        + "\n".join(articles_text)
        + "\n\nReturn ONLY the JSON array. No markdown, no explanations."
    )


# ── Article Collection ─────────────────────────────────────────────

def collect_articles():
    """Collect all articles from restructured volumes."""
    articles = []
    for vol_num in range(1, 14):
        vol_id = f"vol-{vol_num:02d}"
        meta_path = RESTRUCTURED / vol_id / "metadata.json"
        if not meta_path.exists():
            continue

        with open(meta_path) as f:
            meta = json.load(f)

        chapters_dir = RESTRUCTURED / vol_id / "chapters"
        vol_info = VOLUME_INFO.get(vol_num, {})

        for ch in meta.get("chapters", []):
            wc = ch.get("word_count", 0)
            if wc < 50:
                continue

            ch_path = chapters_dir / ch["filename"]
            text = ch_path.read_text(encoding="utf-8") if ch_path.exists() else ""

            article_id = f"v{vol_num:02d}-c{ch['chapter_number']:03d}"

            # Get existing date from metadata if available
            existing_date = ch.get("date", "")

            articles.append({
                "id": article_id,
                "volume": vol_num,
                "vol_id": vol_id,
                "vol_period": vol_info.get("period", "Unknown"),
                "vol_phase": vol_info.get("phase", "Unknown"),
                "chapter": ch["chapter_number"],
                "title": ch["title"],
                "filename": ch["filename"],
                "word_count": wc,
                "existing_date": existing_date,
                "text_snippet": text[:MAX_TEXT_CHARS],
                "file_path": f"restructured/{vol_id}/chapters/{ch['filename']}",
            })

    return articles


# ── LLM Processing ─────────────────────────────────────────────────

def call_llm(client, prompt, retries=3):
    """Call Gemini with retries and rate limiting."""
    for attempt in range(retries):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config={
                    "system_instruction": SYSTEM_PROMPT,
                    "temperature": 0.1,
                    "response_mime_type": "application/json",
                },
            )
            text = response.text.strip()
            # Parse JSON
            result = json.loads(text)
            return result
        except json.JSONDecodeError as e:
            print(f"    JSON parse error (attempt {attempt+1}): {e}")
            # Try to extract JSON from response
            if attempt < retries - 1:
                time.sleep(2)
        except Exception as e:
            print(f"    API error (attempt {attempt+1}): {e}")
            if "429" in str(e) or "quota" in str(e).lower():
                wait = 30 * (attempt + 1)
                print(f"    Rate limited. Waiting {wait}s...")
                time.sleep(wait)
            elif attempt < retries - 1:
                time.sleep(5)
    return None


def load_progress():
    """Load previously processed results for resume support."""
    if PROGRESS_FILE.exists():
        with open(PROGRESS_FILE) as f:
            return json.load(f)
    return {}


def save_progress(results):
    """Save intermediate results for resume support."""
    with open(PROGRESS_FILE, "w") as f:
        json.dump(results, f)


def process_articles(articles):
    """Process all articles through LLM in batches."""
    client = genai.Client(api_key=API_KEY)

    # Load existing progress
    results = load_progress()
    already_done = set(results.keys())

    # Filter articles that need processing
    remaining = [a for a in articles if a["id"] not in already_done]

    if already_done:
        print(f"  Resuming: {len(already_done)} already done, {len(remaining)} remaining")

    total_batches = (len(remaining) + BATCH_SIZE - 1) // BATCH_SIZE

    for batch_idx in range(0, len(remaining), BATCH_SIZE):
        batch = remaining[batch_idx:batch_idx + BATCH_SIZE]
        batch_num = batch_idx // BATCH_SIZE + 1

        print(f"  Batch {batch_num}/{total_batches} "
              f"({len(batch)} articles: {batch[0]['id']}..{batch[-1]['id']})", end="", flush=True)

        prompt = build_batch_prompt(batch)
        llm_results = call_llm(client, prompt)

        if llm_results and isinstance(llm_results, list):
            for item in llm_results:
                aid = item.get("article_id", "")
                if aid:
                    results[aid] = {
                        "topics": item.get("topics", []),
                        "date": item.get("date", ""),
                        "summary": item.get("summary", ""),
                        "key_themes": item.get("key_themes", []),
                    }
            print(f" ✓ ({len(llm_results)} classified)")
        else:
            # Fallback: process one by one
            print(f" ✗ batch failed, trying individually...")
            for art in batch:
                single_prompt = build_batch_prompt([art])
                single_result = call_llm(client, single_prompt)
                if single_result and isinstance(single_result, list) and len(single_result) > 0:
                    item = single_result[0]
                    results[art["id"]] = {
                        "topics": item.get("topics", []),
                        "date": item.get("date", ""),
                        "summary": item.get("summary", ""),
                        "key_themes": item.get("key_themes", []),
                    }
                    print(f"    {art['id']} ✓")
                else:
                    print(f"    {art['id']} ✗ (skipped)")
                time.sleep(1)

        # Save progress after each batch
        save_progress(results)

        # Rate limiting between batches
        time.sleep(1)

    return results


# ── CSV & JSON Output ──────────────────────────────────────────────

def write_csv(articles, llm_results, output_path):
    """Write all articles to CSV with LLM-derived metadata."""
    fieldnames = [
        "article_id", "volume", "chapter", "title", "date",
        "word_count", "topics", "key_themes", "summary",
        "volume_period", "volume_phase", "file_path",
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for art in articles:
            llm = llm_results.get(art["id"], {})
            # Prefer metadata date, then LLM date
            date = art.get("existing_date", "") or llm.get("date", "")

            # Validate topics against taxonomy
            topics = [t for t in llm.get("topics", []) if t in TOPIC_TAXONOMY]

            writer.writerow({
                "article_id": art["id"],
                "volume": art["volume"],
                "chapter": art["chapter"],
                "title": art["title"],
                "date": date,
                "word_count": art["word_count"],
                "topics": "; ".join(topics),
                "key_themes": "; ".join(llm.get("key_themes", [])),
                "summary": llm.get("summary", ""),
                "volume_period": art["vol_period"],
                "volume_phase": art["vol_phase"],
                "file_path": art["file_path"],
            })

    return output_path


def write_json_index(articles, llm_results, output_path):
    """Write comprehensive JSON index."""
    index = {
        "title": "R.P. Saraf Collected Works — LLM-Classified Index",
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "model": MODEL,
        "statistics": {
            "total_articles": len(articles),
            "total_words": sum(a["word_count"] for a in articles),
            "articles_with_dates": sum(1 for a in articles
                                       if (a.get("existing_date") or
                                           llm_results.get(a["id"], {}).get("date", ""))),
            "articles_with_topics": sum(1 for a in articles
                                        if llm_results.get(a["id"], {}).get("topics")),
        },
        "topic_taxonomy": {tid: desc for tid, desc in TOPIC_TAXONOMY.items()},
        "articles": [],
    }

    for art in articles:
        llm = llm_results.get(art["id"], {})
        date = art.get("existing_date", "") or llm.get("date", "")
        topics = [t for t in llm.get("topics", []) if t in TOPIC_TAXONOMY]

        index["articles"].append({
            "id": art["id"],
            "volume": art["volume"],
            "chapter": art["chapter"],
            "title": art["title"],
            "date": date,
            "word_count": art["word_count"],
            "topics": topics,
            "key_themes": llm.get("key_themes", []),
            "summary": llm.get("summary", ""),
            "volume_period": art["vol_period"],
            "volume_phase": art["vol_phase"],
            "file_path": art["file_path"],
        })

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)

    return output_path


# ── Main ───────────────────────────────────────────────────────────

def main():
    print("=" * 70)
    print("BUILDING LLM-CLASSIFIED INDEX OF R.P. SARAF COLLECTED WORKS")
    print(f"Model: {MODEL}  |  Batch size: {BATCH_SIZE}")
    print("=" * 70)

    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    # Phase 1: Collect articles
    print("\n[Phase 1] Collecting articles from all volumes...")
    articles = collect_articles()
    total_words = sum(a["word_count"] for a in articles)
    print(f"  Found {len(articles)} articles ({total_words:,} words) across 13 volumes")

    # Phase 2: LLM classification
    print(f"\n[Phase 2] Classifying articles via {MODEL}...")
    print(f"  Estimated API calls: ~{(len(articles) + BATCH_SIZE - 1) // BATCH_SIZE} batches")
    llm_results = process_articles(articles)
    print(f"  Classified: {len(llm_results)}/{len(articles)} articles")

    # Phase 3: Write CSV
    print("\n[Phase 3] Writing CSV index...")
    csv_path = write_csv(articles, llm_results, INDEX_DIR / "articles-index.csv")
    print(f"  Written: {csv_path} ({csv_path.stat().st_size / 1024:.1f} KB)")

    # Phase 4: Write JSON
    print("\n[Phase 4] Writing JSON index...")
    json_path = write_json_index(articles, llm_results, INDEX_DIR / "articles-index.json")
    print(f"  Written: {json_path} ({json_path.stat().st_size / 1024:.1f} KB)")

    # Phase 5: Summary statistics
    print("\n[Phase 5] Summary statistics...")
    dated = sum(1 for a in articles
                if (a.get("existing_date") or llm_results.get(a["id"], {}).get("date", "")))
    topics_count = {}
    for a in articles:
        llm = llm_results.get(a["id"], {})
        for t in llm.get("topics", []):
            if t in TOPIC_TAXONOMY:
                topics_count[t] = topics_count.get(t, 0) + 1

    uncategorized = sum(1 for a in articles
                        if not llm_results.get(a["id"], {}).get("topics"))

    print(f"  Articles with dates: {dated}/{len(articles)}")
    print(f"  Uncategorized: {uncategorized}/{len(articles)}")
    print(f"\n  Top topics:")
    for tid, count in sorted(topics_count.items(), key=lambda x: -x[1])[:15]:
        label = TOPIC_TAXONOMY[tid].split("—")[0].strip()
        print(f"    {label}: {count}")

    # Cleanup progress file
    if PROGRESS_FILE.exists():
        PROGRESS_FILE.unlink()
        print("\n  Cleaned up progress file")

    print("\n" + "=" * 70)
    print("DONE!")
    print(f"  CSV:  {csv_path}")
    print(f"  JSON: {json_path}")
    print("=" * 70)


if __name__ == "__main__":
    main()
