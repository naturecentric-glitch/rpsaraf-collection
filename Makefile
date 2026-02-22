.PHONY: help setup extract index audio translate serve dev clean

help: ## Show available commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

setup: ## Initial setup — create venv and install dependencies
	python3 -m venv venv
	. venv/bin/activate && pip install -r backend/requirements.txt
	@echo "\n✓ Setup complete. Activate with: source venv/bin/activate"

extract: ## Extract text from all PDF volumes
	. venv/bin/activate && python scripts/extract_pdfs.py

index: ## Build search index and embeddings
	. venv/bin/activate && python scripts/build_index.py

audio-vol1: ## Generate audiobook for Volume 1 (proof of concept)
	. venv/bin/activate && python scripts/generate_audio.py --volume 1 --engine edge

audio-all: ## Generate audiobooks for all volumes
	. venv/bin/activate && python scripts/generate_audio.py --all --engine edge

translate-hi: ## Translate Volume 1 to Hindi
	. venv/bin/activate && python scripts/translate.py --volume 1 --lang hi

serve: ## Start the backend API server
	. venv/bin/activate && cd backend && uvicorn app.main:app --reload --port 8000

dev: ## Start all services with Docker Compose
	docker compose up -d

clean: ## Remove extracted data, audio, and translations
	rm -rf extracted/ index/ audio/ translations/ data/
	@echo "✓ Cleaned all generated data"

status: ## Show project status
	@echo "=== R.P. Saraf Collected Works ==="
	@echo "PDFs:         $$(ls pdfs/*.pdf 2>/dev/null | wc -l) files"
	@echo "Extracted:    $$(ls extracted/*/metadata.json 2>/dev/null | wc -l) volumes"
	@echo "Index:        $$([ -f index/master-index.json ] && echo 'built' || echo 'not built')"
	@echo "Audio:        $$(find audio -name '*.mp3' 2>/dev/null | wc -l) files"
	@echo "Translations: $$(find translations -name '*.md' 2>/dev/null | wc -l) files"
