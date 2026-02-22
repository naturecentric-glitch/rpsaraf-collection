"""
R.P. Saraf Collected Works — Translation Script
Translates extracted text into multiple languages.
"""

import json
import os
import sys
from pathlib import Path
from typing import Optional

WORKSPACE = Path(__file__).resolve().parent.parent
EXTRACTED_DIR = WORKSPACE / "extracted"
TRANSLATIONS_DIR = WORKSPACE / "translations"

# Supported languages with their codes and names
SUPPORTED_LANGUAGES = {
    # Tier 1 — Priority
    "hi": {"name": "Hindi", "native": "हिन्दी", "tier": 1},
    "ur": {"name": "Urdu", "native": "اردو", "tier": 1},
    "ks": {"name": "Kashmiri", "native": "कॉशुर", "tier": 1},
    "es": {"name": "Spanish", "native": "Español", "tier": 1},
    "ar": {"name": "Arabic", "native": "العربية", "tier": 1},
    "zh": {"name": "Chinese (Simplified)", "native": "中文", "tier": 1},
    # Tier 2
    "fr": {"name": "French", "native": "Français", "tier": 2},
    "de": {"name": "German", "native": "Deutsch", "tier": 2},
    "pt": {"name": "Portuguese", "native": "Português", "tier": 2},
    "ru": {"name": "Russian", "native": "Русский", "tier": 2},
    "ja": {"name": "Japanese", "native": "日本語", "tier": 2},
    "ko": {"name": "Korean", "native": "한국어", "tier": 2},
    "tr": {"name": "Turkish", "native": "Türkçe", "tier": 2},
    "fa": {"name": "Persian", "native": "فارسی", "tier": 2},
    "pa": {"name": "Punjabi", "native": "ਪੰਜਾਬੀ", "tier": 2},
    "doi": {"name": "Dogri", "native": "डोगरी", "tier": 2},
}


def translate_with_openai(
    text: str,
    target_lang: str,
    source_lang: str = "English",
    model: str = "gpt-4o",
) -> str:
    """Translate text using OpenAI API with philosophical context."""
    try:
        from openai import OpenAI
    except ImportError:
        print("OpenAI not installed. Install with: pip install openai")
        return ""

    client = OpenAI()
    lang_info = SUPPORTED_LANGUAGES.get(target_lang, {})
    lang_name = lang_info.get("name", target_lang)

    system_prompt = f"""You are an expert translator specializing in philosophical and political texts.
You are translating the works of R.P. Saraf, an Indian philosopher known for his writings on 
humanism, democracy, secularism, and the Kashmir question.

Translation guidelines:
1. Maintain philosophical precision — key concepts must be translated accurately
2. Preserve the author's argumentative structure and rhetorical style
3. Use standard {lang_name} academic register
4. Keep proper nouns untranslated (names, places) unless they have standard translations
5. Add brief translator's notes [TN: ...] only when a concept has no direct equivalent
6. Maintain paragraph structure from the source text
7. Do not omit or summarize any content — translate everything faithfully"""

    # Process in chunks to handle long texts
    max_chars = 6000  # Conservative limit for quality
    chunks = _split_text(text, max_chars)
    translated_chunks = []

    for i, chunk in enumerate(chunks):
        print(f"    Translating chunk {i + 1}/{len(chunks)} to {lang_name}")
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Translate the following text from {source_lang} to {lang_name}:\n\n{chunk}"}
            ],
            temperature=0.3,  # Low temperature for accuracy
        )
        translated_chunks.append(response.choices[0].message.content)

    return "\n\n".join(translated_chunks)


def translate_with_google(text: str, target_lang: str) -> str:
    """Translate using Google Translate API (requires googletrans or google-cloud-translate)."""
    try:
        from deep_translator import GoogleTranslator
    except ImportError:
        print("deep-translator not installed. Install with: pip install deep-translator")
        return ""

    # deep-translator has a 5000 char limit
    max_chars = 4500
    chunks = _split_text(text, max_chars)
    translated_chunks = []

    for i, chunk in enumerate(chunks):
        translated = GoogleTranslator(source="en", target=target_lang).translate(chunk)
        translated_chunks.append(translated)

    return "\n\n".join(translated_chunks)


def _split_text(text: str, max_chars: int) -> list[str]:
    """Split text at paragraph boundaries."""
    if len(text) <= max_chars:
        return [text]

    chunks = []
    current_chunk = ""

    for para in text.split("\n\n"):
        if len(current_chunk) + len(para) + 2 > max_chars:
            if current_chunk:
                chunks.append(current_chunk.strip())
            current_chunk = para
        else:
            current_chunk += "\n\n" + para

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks


def translate_volume(
    vol_num: int,
    target_lang: str,
    engine: str = "openai",
):
    """Translate an entire volume to the target language."""
    vol_dir = EXTRACTED_DIR / f"vol-{vol_num:02d}"
    metadata_path = vol_dir / "metadata.json"

    if not metadata_path.exists():
        print(f"Volume {vol_num} not extracted yet. Run extract_pdfs.py first.")
        return

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    chapters_dir = vol_dir / "chapters"

    lang_info = SUPPORTED_LANGUAGES.get(target_lang, {"name": target_lang})
    lang_name = lang_info.get("name", target_lang)

    # Create translation output directory
    trans_dir = TRANSLATIONS_DIR / target_lang / f"vol-{vol_num:02d}"
    trans_dir.mkdir(parents=True, exist_ok=True)
    trans_chapters_dir = trans_dir / "chapters"
    trans_chapters_dir.mkdir(exist_ok=True)

    print(f"\nTranslating Volume {vol_num} → {lang_name}")
    print(f"Engine: {engine}")
    print(f"Chapters: {len(metadata.get('chapters', []))}")

    translated_chapters = []
    for ch_info in metadata.get("chapters", []):
        ch_file = chapters_dir / ch_info["filename"]
        if not ch_file.exists():
            continue

        text = ch_file.read_text(encoding="utf-8")
        print(f"\n  Chapter {ch_info['chapter_number']}: {ch_info['title'][:60]}")
        print(f"  Words: {ch_info['word_count']:,}")

        if engine == "openai":
            translated = translate_with_openai(text, target_lang)
        else:
            translated = translate_with_google(text, target_lang)

        if translated:
            output_path = trans_chapters_dir / ch_info["filename"]
            output_path.write_text(translated, encoding="utf-8")
            translated_chapters.append(ch_info["filename"])
            print(f"  ✓ Translated: {output_path.name}")
        else:
            print(f"  ✗ Failed: {ch_info['filename']}")

    # Save translation metadata
    trans_metadata = {
        "source_volume": vol_num,
        "target_language": target_lang,
        "language_name": lang_name,
        "engine": engine,
        "chapters_translated": len(translated_chapters),
        "chapters_total": len(metadata.get("chapters", [])),
        "files": translated_chapters,
    }
    (trans_dir / "metadata.json").write_text(
        json.dumps(trans_metadata, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Translate R.P. Saraf works")
    parser.add_argument("--volume", "-v", type=int, required=True, help="Volume number (1-13)")
    parser.add_argument("--lang", "-l", required=True, help="Target language code (e.g., hi, ur, es)")
    parser.add_argument("--engine", "-e", choices=["openai", "google"], default="openai")
    parser.add_argument("--list-languages", action="store_true", help="List supported languages")
    args = parser.parse_args()

    if args.list_languages:
        print("\nSupported Languages:")
        for code, info in sorted(SUPPORTED_LANGUAGES.items(), key=lambda x: (x[1]["tier"], x[1]["name"])):
            print(f"  {code:5s} {info['name']:25s} {info['native']:15s} (Tier {info['tier']})")
        return

    print("=" * 60)
    print("R.P. SARAF — TRANSLATION PIPELINE")
    print("=" * 60)

    translate_volume(args.volume, args.lang, engine=args.engine)


if __name__ == "__main__":
    main()
