# R.P. Saraf Collected Works — Digital Platform

## Project Vision

Transform the 13-volume collected works of philosopher R.P. Saraf into a fully searchable, multilingual, AI-powered digital platform that makes his philosophical contributions accessible to a global audience through reading, listening, interactive Q&A, and curated thematic collections.

---

## Source Material Inventory

| # | Volume | File |
|---|--------|------|
| 1 | Vol. 1 | `1. R.P. Saraf Collected Works, Vol. 1, English.pdf` |
| 2 | Vol. 2 | `2. R.P. Saraf Collected Works, Vol. 2, English.pdf` |
| 3 | Vol. 3 | `3. R.P. Saraf Collected Works, Vol. 3, English.pdf` |
| 4 | Vol. 4 | `4. R.P. Saraf Collected Works, Vol. 4, English.pdf` |
| 5 | Vol. 5 | `5. R.P. Saraf Collected Works, Vol. 5, English.pdf` |
| 6 | Vol. 6 | `R.P. Saraf Collected Works, Vol. 6.pdf` |
| 7 | Vol. 7 | `R.P. Saraf Collected Works, Vol. 7.pdf` |
| 8 | Vol. 8 | `R.P. Saraf Collected Works_ Vol. 8.pdf` |
| 9 | Vol. 9 | `R.P. Saraf Collected Works_ Vol. 9.pdf` |
| 10 | Vol. 10 | `R.P. Saraf Collected Works_ Vol. 10_Full&Final.pdf` |
| 11 | Vol. 11 | `R.P. Saraf Collected Works_ Vol. 11_Full&Final.pdf` |
| 12 | Vol. 12 (Cover) | `1. Cover_R.P. Saraf Collected Works_ Vol. 12.pdf` |
| 13 | Vol. 13 | `R.P. Saraf Collected Works_ Vol. 13_withCover.pdf` |

**Total:** ~57 MB across 13 files

---

## Progress Summary (as of March 3, 2026)

| Area | Status | Details |
|------|--------|--------|
| PDF Text Extraction | **COMPLETE** | All 13 volumes extracted (vol-12 is cover-only) |
| Content Structuring | **COMPLETE** | ~1,547 chapters across all volumes, metadata.json + pages.json per volume |
| Master Index | **COMPLETE** | 6,409 pages, 2,309,517 words indexed |
| Paragraph Index | **COMPLETE** | 44,753 paragraphs indexed with unique IDs |
| Topic Index | **COMPLETE** | Keyword-based topic mapping (e.g. humanism: 503 paragraphs) |
| Vector Embeddings | **COMPLETE** | ChromaDB with 136 MB database, 2 collections |
| Unified Backend (app.py) | **FUNCTIONAL** | ~1,930-line FastAPI app with Gemini LLM, search, RAG Q&A, audio, translations, presentations, restructuring, tunnel |
| Frontend (Static SPA) | **FUNCTIONAL** | 2,680-line single-page app with mobile-optimized UX, restructured volume badges, enhanced stats |
| Text Restructuring | **7/13 COMPLETE** | Vol-01 (145 ch), Vol-03 (93 ch), Vol-04 (104 ch), Vol-05 (73 ch), Vol-06 (105 ch), Vol-11 (76 ch), Vol-12 (1 ch). Vol-02 actively restructuring (38+ chunks cached). Vols 07–10,13 have partial chunks |
| Translations | **IN PROGRESS** | 3,208 translated chapter files across 12 languages. Vol-01+03 fully translated (12 langs × 145+93 chapters). Hindi vol-04/05/06 in progress. Auto-translating restructured volumes only |
| Saved Indexes | **IN PROGRESS** | Vol-01 (71K) + Vol-02 (57K) generated |
| Summaries | **MINIMAL** | Vol-01 only (8.3K) |
| Presentations | **WORKING** | 2 AI-generated presentations saved |
| Audio Generation | **WORKING** | 12+ MP3 files via edge-tts (on-demand per chapter, supports 20 languages) |
| Cloudflare Tunnel | **CONFIGURED** | Cloudflared binary with start/stop/status API endpoints and UI toggle |

### Changes Since Feb 23
- **Text Restructuring:** Went from 1 complete volume → 7 complete volumes (01, 03, 04, 05, 06, 11, 12). Vol-02 actively processing (38+ chunks cached)
- **Translations:** Went from 654 files → 3,208 files. Vol-01 + Vol-03 fully translated to all 12 tier-1 languages. Hindi vol-04/05/06, Nepali vol-05/06 translated
- **UI Enhancements:** Volume cards now show RESTRUCTURED/ORIGINAL badges. Stats display restructured count + audio files. Restructured volumes show article counts and restructured word counts
- **Backend Fixes:** Translation reader now correctly uses restructured filenames. Audio generation endpoint fixed for restructured volumes. Volume list API returns restructured metadata
- **Code Quality:** Priority queue for restructuring, `_process_one_volume()` extracted, improved retry logic

---

## Technical Architecture

### LLM Model Strategy

All AI tasks now use a single model: **`gemini-3-flash-preview`** (Google Gemini).

| Task | Model | Rationale |
|------|-------|-----------|
| Q&A (RAG) | gemini-3-flash-preview | Fast, good quality, free tier |
| Text Restructuring | gemini-3-flash-preview | Reliable, 97-99% word retention |
| Translations | gemini-3-flash-preview | Works well, ~30s per chapter |
| Summaries | gemini-3-flash-preview | Consistent quality |
| Presentations | gemini-3-flash-preview | Good formatting |

**Models evaluated and rejected:**
- `gemini-2.5-flash` — Deprecated from project per user requirement. All output rolled back.
- `gemini-3.1-pro-preview` — Returns 500 Internal errors intermittently
- `gemini-3-pro-preview` — 429 quota exhausted on free tier
- `gemini-3-flash` — Does not exist (404)

### API Key Configuration

```env
GOOGLE_API_KEY=<key>       # Google AI Studio API key
AI_MODEL=gemini-3-flash-preview  # Can be overridden via env
```

The `RESTRUCTURE_MODEL` and `TRANSLATE_MODEL` are hardcoded to `gemini-3-flash-preview` in `app.py`.

### Resilience & Reliability

| Feature | Implementation | Details |
|---------|---------------|---------|
| HTTP Timeout | 90 seconds | Fail fast on hung API calls |
| Retry Strategy | Linear backoff: 5s, 10s, 15s, 20s, 25s, 30s | Max 6 retries per call |
| Chunk Caching | `.chunks/` directory per volume | Survives server restarts |
| Word Retention Check | `_word_retention_score()` | Measures % of original unique words preserved, min 80% threshold |
| Cached Chunk Validation | Retention >= 75% required | Reprocesses low-quality cached chunks |
| Translation Skip Logic | Compares file count vs metadata.json | Only translates missing chapters |
| Auto-restart Translation | Continuous loop with 120s re-check | Picks up new restructured volumes automatically |
| Server Mode | `--no-reload` | Prevents file changes from killing background threads |

### Common API Errors Encountered

| Error | Cause | Mitigation |
|-------|-------|------------|
| 504 DEADLINE_EXCEEDED | Gemini server overload | 90s timeout + 6 retries with linear backoff |
| 500 INTERNAL | Model instability (gemini-3.1-pro-preview) | Switched to gemini-3-flash-preview |
| 429 RESOURCE_EXHAUSTED | Quota limit (gemini-3-pro-preview) | Use flash model instead |
| 400 API_KEY_INVALID | Expired or propagating key | Retry or use backup key |
| Read operation timed out | Network/server timeout | httpx timeout at 90s triggers retry |

---

## Phase 1: Content Extraction & Indexing — COMPLETE

### 1.1 PDF Text Extraction Pipeline — DONE
- **Tool:** PyMuPDF (fitz) — used via `scripts/extract_pdfs.py` (349 lines)
- Extract text preserving chapter/article boundaries, headings, page numbers
- **Output:** Structured JSON/Markdown per volume, per chapter
- **Result:** All 13 volumes extracted. ~1,547 chapters total. Vol-12 is cover-only.

| Volume | Chapters | full-text.md Size |
|--------|----------|-------------------|
| vol-01 | 181 | 1.4 MB |
| vol-02 | 286 | 1.2 MB |
| vol-03 | 445 | 1.5 MB |
| vol-04 | 23 | 1.3 MB |
| vol-05 | 87 | 1.4 MB |
| vol-06 | 57 | 1.3 MB |
| vol-07 | 98 | 1.1 MB |
| vol-08 | 30 | 986 KB |
| vol-09 | 67 | 1.3 MB |
| vol-10 | 76 | 1.4 MB |
| vol-11 | 94 | 1.1 MB |
| vol-12 | 2 | 1.7 KB (cover only) |
| vol-13 | 101 | 962 KB |

### 1.2 Content Structuring & Metadata — DONE
- Master index: `index/master-index.json` — 6,409 pages, 2,309,517 words
- Topic index: `index/topics.json` — keyword groups with paragraph IDs
- Paragraph index: `index/paragraphs.json` — 44,753 paragraphs

### 1.3 Vector Embeddings — DONE
- ChromaDB (local) at `data/chromadb/` — 153 MB, 2 collections
- Indexed at paragraph level with unique IDs (`p-000000` through `p-011000+`)

---

## Phase 2: Text Restructuring (LLM-Powered) — IN PROGRESS

### Problem
PDF extraction produces text with hard line breaks at ~65 characters, broken sentences across page boundaries, stray page headers/footers, and no heading markup. This makes reading and translation poor quality.

### Solution: Gemini-Powered Restructuring
Each volume's full text is split into ~3,000-word chunks and sent to `gemini-3-flash-preview` with instructions to:
1. Join lines within paragraphs into flowing text
2. Remove page headers/footers and stray page numbers
3. Fix broken sentences at page boundaries
4. Mark essay/article titles with `## (h2)` and section headings with `### (h3)`
5. **Keep EVERY word of actual content** — no summarization

### Word Retention Quality Assurance
A custom `_word_retention_score()` function compares unique words (>2 chars) between original and output:
- **Minimum threshold:** 80% retention required to pass
- **Up to 3 attempts** with progressively lower temperature if retention is low
- **Cached chunks validated:** Old cached chunks below 75% retention are automatically re-processed
- **Actual results:** 97-99% retention consistently across all processed chunks

### Current Progress

| Volume | Words | Chapters | Status |
|--------|-------|----------|--------|
| Vol 1 | 233,238 | 145 | **COMPLETE** |
| Vol 2 | 190,141 | — | IN PROGRESS (38+ chunks cached, actively processing) |
| Vol 3 | 246,369 | 93 | **COMPLETE** |
| Vol 4 | 215,566 | 104 | **COMPLETE** |
| Vol 5 | 235,744 | 73 | **COMPLETE** |
| Vol 6 | 222,379 | 105 | **COMPLETE** |
| Vol 7 | ~170K | — | PARTIAL (7 chunks cached) |
| Vol 8 | ~156K | — | PARTIAL (4 chunks cached) |
| Vol 9 | ~198K | — | PARTIAL (1 chunk cached) |
| Vol 10 | ~212K | — | PARTIAL (9 chunks cached) |
| Vol 11 | 177,113 | 76 | **COMPLETE** |
| Vol 12 | 235 | 1 | **COMPLETE** (cover only) |
| Vol 13 | ~142K | — | PARTIAL (24 chunks cached) |

### Output Structure
After restructuring completes for a volume:
```
restructured/vol-XX/
  full-text.md          # Complete restructured text
  metadata.json         # Chapter list with word counts
  chapters/             # Individual chapter files
    001-title-slug.md
    002-title-slug.md
    ...
  .chunks/              # Temporary checkpoints (deleted after completion)
```

**Estimated time:** ~30-90s per chunk (depending on API load), ~45 min per volume. All 13 volumes: ~10 hours.

---

## Phase 3: Translation Pipeline — IN PROGRESS (Waiting for Restructuring)

### Strategy
Translations operate on **restructured text only** (not raw extracted text) for much higher quality output.

### Translation Engine
- **Model:** `gemini-3-flash-preview` via `translate_chapter_text()` function
- **Chunking:** Chapters >20,000 chars are split at paragraph boundaries
- **Rate:** ~30 seconds per chapter translation
- **Retry:** 3 chapter-level retries with 30s/60s cooldown
- **Skip logic:** Existing translations are preserved (checks file existence)
- **Auto-start:** Background thread continuously loops, checking for new restructured volumes

### Tier 1 Languages (12 Indian Languages — Auto-Translated)

| Language | Code | Native | Priority |
|----------|------|--------|----------|
| Hindi | hi | हिन्दी | Highest |
| Nepali | ne | नेपाली | High |
| Urdu | ur | اردو | High |
| Bengali | bn | বাংলা | High |
| Telugu | te | తెలుగు | High |
| Marathi | mr | मराठी | High |
| Tamil | ta | தமிழ் | High |
| Gujarati | gu | ગુજરાતી | Medium |
| Kannada | kn | ಕನ್ನಡ | Medium |
| Malayalam | ml | മലയാളം | Medium |
| Punjabi | pa | ਪੰਜਾਬੀ | Medium |
| Sinhala | si | සිංහල | Medium |

### Translation Status
All translations use `gemini-3-flash-preview` and operate on **restructured volumes only**.

**Completed:** Vol-01 (145 chapters) and Vol-03 (93 chapters) are fully translated into all 12 tier-1 languages.

**In Progress (as of March 3, 2026):**
- Hindi: Vol-04 actively translating (3/104 chapters)
- Auto-translate continues for all restructured volumes (vols 01, 03, 04, 05, 06, 11, 12)

**Translation file count by language-volume:**
- 12 languages × Vol-01 (145 each) = 1,740 files
- 12 languages × Vol-03 (93 each) = 1,116 files  
- Hindi Vol-04 (104), Vol-05 (73), Vol-06 (105) + Nepali Vol-05 (73), Vol-06 (100) = partial
- **Total: 3,208 translated chapter files**

**Estimated time per volume per language:** ~30s per chapter
**Total to fully translate all 7 restructured volumes × 12 languages:** ~60 hours

### Additional Supported Languages (On-Demand via UI)
The platform supports 28 total languages (17 Indian + 11 world) for on-demand translation via the UI. Additional languages include: Kashmiri, Dogri, Spanish, French, German, Portuguese, Arabic, Chinese, Japanese, Korean, Russian, Turkish, Persian.

### Output Structure
```
translations/
  {lang_code}/vol-XX/   # e.g. hi/vol-01/
    001-title.md
    002-title.md
    ...
```

---

## Phase 4: Core Application Backend — FUNCTIONAL

### 4.1 Unified Backend: `app.py` (1,856 lines)

The primary backend is a single FastAPI application that handles everything:

| Component | Lines | Description |
|-----------|-------|-------------|
| Configuration & Models | ~120 | Env vars, paths, language definitions, Pydantic models |
| Gemini Client & Retry | ~80 | `get_gemini_client()`, `gemini_generate()` with 6-retry logic |
| Restructuring Engine | ~320 | Chunk splitting, Gemini restructuring, merge, save, word retention check |
| Translation Engine | ~200 | `translate_chapter_text()`, `run_translation_job()`, auto-translate loop |
| Search & Q&A (RAG) | ~150 | Full-text + semantic search, Gemini-powered Q&A with citations |
| Saved Content | ~200 | Summaries, presentations, Q&A history, indexes |
| Audio (Edge TTS) | ~150 | On-demand TTS in 22 languages with voice selection |
| Volume/Chapter APIs | ~200 | REST endpoints for browsing, reading, chapter navigation |
| Tunnel Management | ~60 | Cloudflared start/stop/status with process management |
| Translation APIs | ~80 | Status, stop/resume, on-demand translation |
| Lifespan & Startup | ~80 | Auto-start restructuring + translation threads |
| Static Files | ~20 | Serve SPA from `static/` |

### 4.2 Key API Endpoints

```
# Browsing & Reading
GET  /api/volumes                        — List all volumes with metadata
GET  /api/volumes/{vol_num}              — Volume detail + table of contents
GET  /api/volumes/{vol_num}/chapters/{n} — Read a specific chapter
GET  /api/chapter/{vol}/{filename}       — Read chapter by filename

# Search & Q&A
GET  /api/search?q=...&mode=...          — Full-text + semantic search
POST /api/qa/ask                         — Ask a question (RAG with citations)
POST /api/qa/followup                    — Follow-up in conversation context
POST /api/qa/fact-check                  — Fact-check a claim against texts

# Translations
GET  /api/translations/status            — All translation job statuses
GET  /api/translations/{lang}/{vol}      — List translated chapters
GET  /api/translations/{lang}/{vol}/{ch} — Read translated chapter
POST /api/translate                      — On-demand text translation
POST /api/translations/stop              — Stop auto-translation
POST /api/translations/resume            — Resume auto-translation

# Audio
POST /api/audio/generate                 — Generate TTS for a chapter
GET  /api/audio/stream/{path}            — Stream audio file
GET  /api/languages                      — List supported languages + voices

# Saved Content
POST /api/summary/generate               — Generate chapter/volume summary
POST /api/presentation/generate          — Generate AI presentation
GET  /api/saved/summaries                — List saved summaries
GET  /api/saved/presentations            — List saved presentations

# Restructuring
GET  /api/restructure/status             — Current restructuring progress

# Tunnel (Public Access)
POST /api/tunnel/start                   — Start cloudflared tunnel
POST /api/tunnel/stop                    — Stop tunnel
GET  /api/tunnel/status                  — Tunnel URL and status

# System
GET  /api/status                         — System health + statistics
```

### 4.3 RAG Pipeline (Implemented)
1. User query → parallel full-text search (paragraphs.json) + ChromaDB semantic search
2. Retrieve top-k relevant paragraphs (default k=8)
3. Construct prompt with retrieved context + system instructions
4. Generate answer via Gemini LLM
5. Return answer + source citations (volume, page, chapter)

### 4.4 Modular Backend (Scaffolded — Secondary)
A separate `backend/` directory exists with 8 routers scaffolded but no service implementations. The unified `app.py` is the primary backend.

---

## Phase 5: Frontend Application — FUNCTIONAL

### 5.1 Static SPA: `static/index.html` (2,680 lines)

A full single-page application with inline CSS and JavaScript, featuring a polished design system.

### 5.2 Pages & Features

| Page | Features |
|------|----------|
| **Home** | Horizontal scrollable volume cards (mobile), search bar, translation progress banner, tunnel toggle banner, quick stats |
| **Library** | Volume grid with word counts, chapter lists |
| **Reader** | Clean typography, chapter content (English + translations), collapsible chapter list, language selector |
| **Search** | Full-text + semantic toggle, highlighted results with context |
| **Q&A** | Chat interface with Gemini, source citations, follow-up questions |
| **Presentations** | AI-generated slide decks on any topic |
| **Audio** | On-demand TTS generation in 22 languages, playback controls |
| **Saved** | Summaries, presentations, Q&A history |

### 5.3 Mobile UX (Comprehensive Redesign)

The mobile experience was completely redesigned for app-like feel:

| Feature | Implementation |
|---------|---------------|
| Horizontal volume scroll | Swipeable cards on home page, no vertical scrolling |
| Compact volume cards | Smaller cards with essential info only |
| Collapsible chapter list | Accordion-style, only one open at a time |
| Mobile back bar | Hides volume grid when reader is active |
| Book-style navigation | Previous/Next chapter bar at bottom |
| Swipe gestures | Left/right swipe to navigate chapters |
| Bottom navigation | Fixed bottom nav bar for mobile |
| Auto-start translations | Tier-1 languages translate automatically on startup |

### 5.4 Design System
- **Fonts:** Inter (UI), Merriweather (reading), JetBrains Mono (code)
- **Theme:** Light mode with warm accents
- **Responsive:** Mobile-first, works on all screen sizes
- **No build step:** Pure HTML/CSS/JS, served as static files

---

## Phase 6: Audio Generation — PROOF OF CONCEPT

### 6.1 Technology: Edge TTS (Free)
- Using **edge-tts** (Microsoft Edge Neural voices) — free, good quality
- 22 languages supported with optimized voice selection per language
- On-demand generation via API endpoint

### 6.2 Current Audio Files
~12 MP3 files generated for Vol 1 in 5 languages (en, hi, ur, bn, te).

### 6.3 Voice Configuration

| Language | Voice |
|----------|-------|
| English | en-IN-PrabhatNeural |
| Hindi | hi-IN-MadhurNeural |
| Urdu | ur-IN-SalmanNeural |
| Bengali | bn-IN-BashkarNeural |
| Telugu | te-IN-MohanNeural |
| Tamil | ta-IN-ValluvarNeural |
| Marathi | mr-IN-ManoharNeural |
| Gujarati | gu-IN-NiranjanNeural |
| Kannada | kn-IN-GaganNeural |
| Malayalam | ml-IN-MidhunNeural |

---

## Phase 7: Deployment & Public Access

### 7.1 Current Setup
- **Server:** FastAPI + Uvicorn on port 8000
- **Mode:** Single process, no `--reload` (preserves background thread state)
- **Tunnel:** Cloudflared binary for public HTTPS access
- **Log:** `server.log` for monitoring

### 7.2 Startup Command
```bash
source venv/bin/activate
nohup uvicorn app:app --host 0.0.0.0 --port 8000 > server.log 2>&1 &
```

### 7.3 Tunnel (Public Access)
- Toggle via UI or API: `POST /api/tunnel/start`
- Provides random `*.trycloudflare.com` HTTPS URL
- Status shown in UI banner with copy button

### 7.4 GitHub Repository
- **URL:** https://github.com/naturecentric-glitch/rpsaraf-collection.git
- **Last push:** Commit 96862bf (Feb 22, 2026)

### 7.5 Docker (Scaffolded)
- `docker-compose.yml` with 4 services: backend, frontend, redis, meilisearch
- Frontend container not buildable (no Next.js app)
- Not the primary deployment method

---

## Development History & Key Decisions

### Session Timeline

| Session | Work Done |
|---------|-----------|
| **Sessions 1-5** | PDF extraction (13 vols, 6,409 pages, 2.3M words), paragraph indexing, ChromaDB embeddings, Gemini integration, UI design |
| **Session 6** | Gemini migration to google-genai SDK, Edge TTS audio in 20+ languages, responsive UI overhaul, saved content system |
| **Session 7** | LLM-only text restructuring with gemini-2.5-flash, mobile bottom nav, auto-start translations |
| **Session 8** | Translation filtering for restructured-only, cloudflared tunnel with UI toggle, translation progress banner |
| **Session 9** | Comprehensive mobile UX redesign — horizontal scrollable cards, collapsible chapters, book-style prev/next navigation, swipe gestures |
| **Session 10** | GitHub push to naturecentric-glitch/rpsaraf-collection.git |
| **Session 11** | Internet drop recovery — diagnosed stuck API calls, added 120s timeout, 8-retry logic, chunk caching for restructuring |
| **Session 12** | Translation completeness bug fix — `_auto_translate()` was skipping languages with even 1 file |
| **Session 13** | Model evaluation — tested gemini-3-pro-preview (quota exhausted), gemini-3-flash-preview (works), gemini-3-flash (not found). Switched translations to gemini-3-flash-preview |
| **Session 14** | Eliminated gemini-2.5-flash entirely per user requirement. Added word retention checking. Rolled back ALL gemini-2.5-flash output. Restarting everything with gemini-3-flash-preview |
| **Session 15** | Speed diagnosis — found 504 DEADLINE_EXCEEDED errors causing 500s+ retry waits. Fixed: linear backoff (max 30s), 90s timeout, 3000-word chunks. API key update |

### Key Technical Decisions

1. **Single model (gemini-3-flash-preview)** — Rather than using different models for different tasks, standardized on one for simplicity and consistency
2. **No gemini-2.5-flash** — User requirement. All output rolled back and regenerated
3. **Word retention validation** — Custom metric ensures restructuring preserves content
4. **Chunk caching** — Survives server restarts, validates quality on reload
5. **Linear retry backoff** — Exponential backoff (up to 120s) was too slow; linear (5-30s) keeps throughput
6. **90s HTTP timeout** — Fail fast instead of waiting 120s for dead requests
7. **3000-word chunks** — Reduced from 4000 to decrease timeout probability
8. **No --reload** — `uvicorn --reload` kills background threads on file changes
9. **Restructured-only translations** — Translations use cleaned text, not raw PDF extract
10. **Continuous translation loop** — Auto-discovers new restructured volumes

---

## Project Structure (Current)

```
rpsaraf-collection/
  app.py                         # Main unified FastAPI app (1,856 lines)
  .env                           # API key + model config
  README.md
  PROJECT_PLAN.md                # This file
  docker-compose.yml             # 4 services (scaffolded)
  Makefile                       # Build commands
  cloudflared                    # Cloudflare tunnel binary
  server.log                     # Runtime log output

  pdfs/                          # Original PDF volumes (13 files, ~58 MB)
    *.pdf
    selected-topics/

  extracted/                     # Raw extracted text — all 13 volumes
    vol-01/ ... vol-13/
      metadata.json
      pages.json
      chapters/                  # ~1,547 chapter files total
      full-text.md

  restructured/                  # LLM-restructured text (in progress)
    vol-01/
      .chunks/                   # 16 cached chunks (97-99% retention)
    # After completion:
    # vol-XX/
    #   full-text.md
    #   metadata.json
    #   chapters/*.md

  translations/                  # Will populate after restructuring
    # {lang_code}/vol-XX/*.md

  index/                         # Search indices — fully built
    master-index.json            # 6,409 pages, 2.3M words
    paragraphs.json              # 44,753 paragraphs
    topics.json                  # Keyword-based topic mapping

  data/
    chromadb/                    # Vector embeddings (153 MB)

  audio/                         # Proof of concept — vol-01 only
    vol-01/{lang}/{voice}/

  saved/                         # Persistent artifacts
    indexes/
    summaries/
    presentations/               # 2 AI-generated presentations
    qa/

  static/
    index.html                   # Frontend SPA (2,680 lines)

  backend/                       # Modular backend (scaffolded, secondary)
    Dockerfile
    requirements.txt
    app/
      main.py
      routers/
      services/                  # Empty — not implemented

  scripts/                       # Utility scripts
    extract_pdfs.py              # 349 lines — PDF extraction
    build_index.py               # 201 lines — paragraph index + embeddings
    generate_audio.py            # 233 lines — TTS generation
    restructure_text.py          # 567 lines — standalone restructuring
    translate.py                 # 223 lines — standalone translation

  venv/                          # Python 3.12.3 virtual environment
```

---

## Getting Started

```bash
# 1. Clone
git clone https://github.com/naturecentric-glitch/rpsaraf-collection.git
cd rpsaraf-collection

# 2. Setup
python3 -m venv venv && source venv/bin/activate
pip install -r backend/requirements.txt

# 3. Configure
echo "GOOGLE_API_KEY=your-key-here" > .env

# 4. Start the app (restructuring + translations auto-start)
nohup uvicorn app:app --host 0.0.0.0 --port 8000 > server.log 2>&1 &

# 5. Open browser
open http://localhost:8000

# 6. Monitor progress
tail -f server.log | grep -E 'restructure|translate|retention'

# 7. Public access (optional)
curl -X POST http://localhost:8000/api/tunnel/start
```

---

## Estimated Timelines (Remaining Work)

### Restructuring (All 13 Volumes)
- ~3,000 words per chunk, ~30-90s per chunk
- ~63 chunks per volume (Vol 1), varying for others
- **Total:** ~800+ chunks across 13 volumes
- **Estimated:** 10-20 hours (dependent on API stability)

### Translations (12 Languages x 13 Volumes)
- Must wait for each volume's restructuring to complete
- ~30s per chapter, ~143 chapters per volume (Vol 1)
- Per language per volume: ~72 minutes
- **Total for all languages and volumes:** ~180+ hours
- Runs automatically in background

### Audio Generation
- On-demand via UI (not batch-generated)
- Can be batch-generated later using `scripts/generate_audio.py`

---

## Success Metrics

| Metric | Target | Current |
|--------|--------|---------|
| Content Coverage | 100% extracted and indexed | 100% |
| Restructuring Quality | >95% word retention | 97-99% |
| Search Quality | >90% relevant in top-5 | Working |
| Q&A Accuracy | >85% factually correct | Working (Gemini + RAG) |
| Translation Coverage | 12 languages x 13 volumes | 0% (restarting) |
| Audio Coverage | All volumes in 5+ languages | Vol 1 only |
| Uptime | >99.5% | Running |
| Mobile UX | App-like experience | Complete |

---

## Future Work (Not Yet Started)

### High Priority
- [ ] Complete restructuring for all 13 volumes
- [ ] Complete tier-1 translations for all restructured volumes
- [ ] Batch audio generation for all volumes
- [ ] Generate summaries for all volumes (only vol-01 done)

### Medium Priority
- [ ] Knowledge graph / concept mapping
- [ ] Timeline of ideas visualization
- [ ] Cross-reference system
- [ ] Citation manager (APA, MLA, Chicago, BibTeX)
- [ ] Professional audio narration for key volumes

### Low Priority
- [ ] Next.js frontend (replace static SPA)
- [ ] PostgreSQL + pgvector (replace JSON + ChromaDB)
- [ ] User authentication (JWT + OAuth2)
- [ ] Community features (discussions, reading groups)
- [ ] Mobile apps (React Native / Flutter)
- [ ] CI/CD pipeline
- [ ] Docker production deployment
- [ ] Analytics dashboard
