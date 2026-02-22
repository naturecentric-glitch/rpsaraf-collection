# R.P. Saraf Collected Works — Digital Platform

A comprehensive digital platform for the 13-volume collected works of philosopher **R.P. Saraf**, featuring full-text search, AI-powered Q&A, audiobook generation, multilingual translations, and curated thematic collections.

## Quick Stats

- **13 Volumes** | **6,409 Pages** | **2.3 Million Words**
- Full-text + semantic (vector) search across all content
- 12 auto-classified topic categories
- AI-powered Q&A with citations (RAG)
- Audiobook generation (free Edge TTS or OpenAI)
- Translation to 16+ languages

## Quick Start

```bash
# 1. Setup
make setup                   # Create venv + install deps

# 2. Extract all PDFs (already done — outputs in extracted/)
make extract

# 3. Build search index
make index

# 4. Start API server
make serve                   # → http://localhost:8000/docs

# 5. Check status
make status
```

## Project Structure

```
├── pdfs/                  # Original 13 PDF volumes
├── extracted/             # Extracted text (Markdown + JSON per volume)
├── index/                 # Search indices + master catalog
│   ├── master-index.json
│   ├── paragraphs.json
│   └── topics.json
├── backend/               # FastAPI application
│   └── app/
│       ├── main.py
│       ├── config.py
│       └── routers/       # volumes, articles, search, qa, collections, etc.
├── scripts/               # Pipeline scripts
│   ├── extract_pdfs.py    # PDF → structured text
│   ├── build_index.py     # Full-text + vector index
│   ├── generate_audio.py  # TTS audiobook generation
│   └── translate.py       # Multi-language translation
├── data/                  # ChromaDB vector store
├── audio/                 # Generated audiobooks
├── translations/          # Translated content
├── PROJECT_PLAN.md        # Full detailed plan (8 phases)
├── docker-compose.yml     # Docker setup
├── Makefile               # Common commands
└── .env.example           # Configuration template
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/volumes` | List all volumes |
| `GET /api/volumes/{n}/chapters` | Table of contents |
| `GET /api/search?q=...&type=semantic` | AI semantic search |
| `POST /api/qa/ask` | Ask a question (RAG with citations) |
| `POST /api/qa/fact-check` | Verify a claim |
| `GET /api/collections` | Thematic collections |
| `POST /api/translations/article` | Translate article |
| `POST /api/audio/generate` | Generate audiobook |
| `POST /api/presentations/generate` | Generate slide deck |

## Full Plan

See [PROJECT_PLAN.md](PROJECT_PLAN.md) for the complete 8-phase implementation plan covering:

1. **Content Extraction & Indexing** — PDF → structured text → search index
2. **Core Backend** — FastAPI with all API routes
3. **Frontend (Next.js)** — Reader, search, Q&A, collections UI
4. **AI Layer** — RAG Q&A, summarization, concept mapping
5. **Audiobooks** — TTS pipeline with cost analysis
6. **Translations** — 16+ languages, AI + human review
7. **Deployment** — Docker, CI/CD, monitoring
8. **Additional Features** — Community, research tools, accessibility
