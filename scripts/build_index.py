"""
R.P. Saraf Collected Works — Search Index Builder
Builds full-text search and vector embeddings for semantic search.
"""

import json
import os
import sys
from pathlib import Path
from typing import Optional

WORKSPACE = Path(__file__).resolve().parent.parent
EXTRACTED_DIR = WORKSPACE / "extracted"
INDEX_DIR = WORKSPACE / "index"


def load_master_index() -> dict:
    """Load the master index."""
    index_path = INDEX_DIR / "master-index.json"
    if not index_path.exists():
        print("ERROR: Master index not found. Run extract_pdfs.py first.")
        sys.exit(1)
    return json.loads(index_path.read_text(encoding="utf-8"))


def split_into_paragraphs(text: str, min_words: int = 20) -> list[dict]:
    """Split text into paragraphs for indexing."""
    paragraphs = []
    for i, para in enumerate(text.split("\n\n")):
        para = para.strip()
        if len(para.split()) >= min_words:
            paragraphs.append({
                "paragraph_index": i,
                "text": para,
                "word_count": len(para.split()),
            })
    return paragraphs


def build_paragraph_index():
    """Build a paragraph-level index for all volumes."""
    master = load_master_index()
    all_paragraphs = []
    para_id = 0

    for vol_info in master["volumes"]:
        vol_num = vol_info["volume_number"]
        if vol_info["extraction_status"] != "success":
            continue

        vol_dir = EXTRACTED_DIR / f"vol-{vol_num:02d}"
        full_text_path = vol_dir / "full-text.md"
        if not full_text_path.exists():
            continue

        text = full_text_path.read_text(encoding="utf-8")
        paragraphs = split_into_paragraphs(text)

        for para in paragraphs:
            all_paragraphs.append({
                "id": f"p-{para_id:06d}",
                "volume": vol_num,
                "paragraph_index": para["paragraph_index"],
                "text": para["text"],
                "word_count": para["word_count"],
            })
            para_id += 1

    # Save paragraph index
    INDEX_DIR.mkdir(exist_ok=True)
    output_path = INDEX_DIR / "paragraphs.json"
    output_path.write_text(
        json.dumps(all_paragraphs, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"Paragraph index built: {len(all_paragraphs)} paragraphs")
    print(f"Output: {output_path}")
    return all_paragraphs


def generate_embeddings_chromadb(paragraphs: list[dict]):
    """Generate vector embeddings using ChromaDB with sentence-transformers."""
    try:
        import chromadb
        from chromadb.utils import embedding_functions
    except ImportError:
        print("ChromaDB not installed. Install with: pip install chromadb")
        print("Skipping embedding generation.")
        return

    # Use the default sentence-transformers model
    ef = embedding_functions.DefaultEmbeddingFunction()

    # Create/connect to ChromaDB
    db_path = str(WORKSPACE / "data" / "chromadb")
    os.makedirs(db_path, exist_ok=True)
    client = chromadb.PersistentClient(path=db_path)

    # Create or recreate collection
    try:
        client.delete_collection("saraf_paragraphs")
    except Exception:
        pass

    collection = client.create_collection(
        name="saraf_paragraphs",
        embedding_function=ef,
        metadata={"description": "R.P. Saraf Collected Works paragraphs"}
    )

    # Add paragraphs in batches
    batch_size = 100
    for i in range(0, len(paragraphs), batch_size):
        batch = paragraphs[i:i + batch_size]
        collection.add(
            ids=[p["id"] for p in batch],
            documents=[p["text"] for p in batch],
            metadatas=[{
                "volume": p["volume"],
                "paragraph_index": p["paragraph_index"],
                "word_count": p["word_count"],
            } for p in batch],
        )
        print(f"  Embedded batch {i // batch_size + 1}/{(len(paragraphs) + batch_size - 1) // batch_size}")

    print(f"ChromaDB collection created: {collection.count()} documents")
    print(f"Database: {db_path}")


def build_topics_index(paragraphs: list[dict]):
    """Build a basic topic index using keyword matching."""
    # Define topic keywords (will be enhanced with AI later)
    topic_keywords = {
        "humanism": ["humanism", "humanist", "human values", "human dignity", "human rights"],
        "kashmir": ["kashmir", "kashmiri", "j&k", "jammu", "srinagar", "self-determination"],
        "democracy": ["democracy", "democratic", "elections", "parliament", "voting", "constitution"],
        "secularism": ["secular", "secularism", "religion", "communal", "communalism"],
        "economics": ["economy", "economic", "capitalism", "socialism", "poverty", "wealth", "market"],
        "education": ["education", "school", "university", "learning", "knowledge", "science"],
        "social_justice": ["justice", "equality", "caste", "discrimination", "oppression", "rights"],
        "international": ["international", "global", "united nations", "world", "foreign policy"],
        "philosophy": ["philosophy", "philosophical", "dialectic", "materialism", "idealism", "rationalism"],
        "culture": ["culture", "cultural", "tradition", "art", "literature", "language"],
        "politics": ["politics", "political", "party", "government", "state", "power"],
        "history": ["history", "historical", "independence", "colonial", "british", "freedom"],
    }

    topics = {}
    for topic, keywords in topic_keywords.items():
        matching_paras = []
        for para in paragraphs:
            text_lower = para["text"].lower()
            if any(kw in text_lower for kw in keywords):
                matching_paras.append(para["id"])
        topics[topic] = {
            "keywords": keywords,
            "paragraph_count": len(matching_paras),
            "paragraph_ids": matching_paras[:100],  # Store top 100 refs
        }

    INDEX_DIR.mkdir(exist_ok=True)
    (INDEX_DIR / "topics.json").write_text(
        json.dumps(topics, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"\nTopics index built:")
    for topic, data in sorted(topics.items(), key=lambda x: -x[1]["paragraph_count"]):
        print(f"  {topic}: {data['paragraph_count']} paragraphs")


def main():
    print("=" * 60)
    print("R.P. SARAF — SEARCH INDEX BUILDER")
    print("=" * 60)

    # Step 1: Build paragraph index
    print("\n--- Building paragraph index ---")
    paragraphs = build_paragraph_index()

    if not paragraphs:
        print("No paragraphs found. Run extract_pdfs.py first.")
        return

    # Step 2: Build topics index
    print("\n--- Building topics index ---")
    build_topics_index(paragraphs)

    # Step 3: Generate vector embeddings
    print("\n--- Generating vector embeddings ---")
    generate_embeddings_chromadb(paragraphs)

    print(f"\n{'='*60}")
    print("INDEX BUILDING COMPLETE")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
