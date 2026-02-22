"""
R.P. Saraf Collected Works — Audio Generation Script
Generates audiobooks from extracted text using TTS services.
"""

import json
import os
import sys
from pathlib import Path
from typing import Optional

WORKSPACE = Path(__file__).resolve().parent.parent
EXTRACTED_DIR = WORKSPACE / "extracted"
AUDIO_DIR = WORKSPACE / "audio"


def generate_with_openai_tts(
    text: str,
    output_path: Path,
    voice: str = "onyx",
    model: str = "tts-1-hd",
):
    """Generate audio using OpenAI TTS API."""
    try:
        from openai import OpenAI
    except ImportError:
        print("OpenAI not installed. Install with: pip install openai")
        return False

    client = OpenAI()  # Uses OPENAI_API_KEY env var

    # OpenAI TTS has a 4096 character limit per request
    # Split long texts into chunks
    max_chars = 4000
    chunks = []
    while text:
        if len(text) <= max_chars:
            chunks.append(text)
            break
        # Find a sentence boundary near the limit
        split_pos = text.rfind(". ", 0, max_chars)
        if split_pos == -1:
            split_pos = max_chars
        chunks.append(text[:split_pos + 1])
        text = text[split_pos + 1:].strip()

    # Generate audio for each chunk
    temp_files = []
    for i, chunk in enumerate(chunks):
        print(f"    Generating chunk {i + 1}/{len(chunks)} ({len(chunk)} chars)")
        response = client.audio.speech.create(
            model=model,
            voice=voice,
            input=chunk,
            response_format="mp3",
        )

        if len(chunks) == 1:
            response.write_to_file(str(output_path))
        else:
            temp_path = output_path.parent / f"_temp_{i:04d}.mp3"
            response.write_to_file(str(temp_path))
            temp_files.append(temp_path)

    # Concatenate chunks if multiple
    if temp_files:
        _concatenate_mp3(temp_files, output_path)
        for f in temp_files:
            f.unlink()

    return True


def generate_with_edge_tts(
    text: str,
    output_path: Path,
    voice: str = "en-US-GuyNeural",
):
    """Generate audio using Microsoft Edge TTS (free)."""
    try:
        import edge_tts
        import asyncio
    except ImportError:
        print("edge-tts not installed. Install with: pip install edge-tts")
        return False

    async def _generate():
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(output_path))

    asyncio.run(_generate())
    return True


def _concatenate_mp3(input_files: list[Path], output_path: Path):
    """Concatenate MP3 files using ffmpeg or simple binary concat."""
    import subprocess
    
    # Try ffmpeg first
    try:
        list_file = output_path.parent / "_concat_list.txt"
        with open(list_file, "w") as f:
            for fp in input_files:
                f.write(f"file '{fp}'\n")
        
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0",
             "-i", str(list_file), "-c", "copy", str(output_path)],
            capture_output=True, check=True
        )
        list_file.unlink()
    except (subprocess.CalledProcessError, FileNotFoundError):
        # Fallback: simple binary concatenation (works for MP3)
        with open(output_path, "wb") as out:
            for fp in input_files:
                out.write(fp.read_bytes())


def generate_volume_audio(
    vol_num: int,
    engine: str = "edge",  # "openai" or "edge"
    voice: str = None,
):
    """Generate audiobook for an entire volume."""
    vol_dir = EXTRACTED_DIR / f"vol-{vol_num:02d}"
    metadata_path = vol_dir / "metadata.json"

    if not metadata_path.exists():
        print(f"Volume {vol_num} not extracted yet. Run extract_pdfs.py first.")
        return

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    chapters_dir = vol_dir / "chapters"

    # Create audio output directory
    audio_vol_dir = AUDIO_DIR / f"vol-{vol_num:02d}"
    audio_vol_dir.mkdir(parents=True, exist_ok=True)

    print(f"\nGenerating audio for Volume {vol_num}")
    print(f"Engine: {engine}")
    print(f"Chapters: {len(metadata.get('chapters', []))}")

    for ch_info in metadata.get("chapters", []):
        ch_file = chapters_dir / ch_info["filename"]
        if not ch_file.exists():
            continue

        text = ch_file.read_text(encoding="utf-8")
        # Remove markdown formatting for TTS
        text = _clean_for_tts(text)

        output_path = audio_vol_dir / f"{ch_info['filename'].replace('.md', '.mp3')}"
        print(f"\n  Chapter {ch_info['chapter_number']}: {ch_info['title'][:60]}")
        print(f"  Words: {ch_info['word_count']:,}")
        print(f"  Output: {output_path.name}")

        if engine == "openai":
            success = generate_with_openai_tts(text, output_path, voice=voice or "onyx")
        else:
            success = generate_with_edge_tts(text, output_path, voice=voice or "en-US-GuyNeural")

        if success:
            print(f"  ✓ Generated: {output_path.name}")
        else:
            print(f"  ✗ Failed: {output_path.name}")

    # Generate playlist
    _generate_playlist(audio_vol_dir, metadata, vol_num)


def _clean_for_tts(text: str) -> str:
    """Clean markdown/formatting artifacts for TTS."""
    import re
    # Remove markdown headers
    text = re.sub(r'^#+\s+', '', text, flags=re.MULTILINE)
    # Remove emphasis markers
    text = re.sub(r'[*_]{1,3}', '', text)
    # Remove page references
    text = re.sub(r'\[PAGE \d+\]', '', text)
    # Remove URLs
    text = re.sub(r'https?://\S+', '', text)
    # Normalize whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r' {2,}', ' ', text)
    return text.strip()


def _generate_playlist(audio_dir: Path, metadata: dict, vol_num: int):
    """Generate M3U playlist for the volume."""
    playlist_path = audio_dir / f"volume-{vol_num:02d}.m3u"
    lines = [
        "#EXTM3U",
        f"#PLAYLIST:R.P. Saraf Collected Works - Volume {vol_num}",
    ]
    for ch in metadata.get("chapters", []):
        mp3_name = ch["filename"].replace(".md", ".mp3")
        if (audio_dir / mp3_name).exists():
            # Estimate duration: ~150 words per minute
            est_duration = (ch["word_count"] / 150) * 60
            lines.append(f"#EXTINF:{int(est_duration)},{ch['title']}")
            lines.append(mp3_name)

    playlist_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n  Playlist: {playlist_path.name}")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Generate audiobooks for R.P. Saraf works")
    parser.add_argument("--volume", "-v", type=int, help="Volume number (1-13)")
    parser.add_argument("--engine", "-e", choices=["openai", "edge"], default="edge",
                       help="TTS engine (default: edge)")
    parser.add_argument("--voice", help="Voice name (engine-specific)")
    parser.add_argument("--all", action="store_true", help="Generate for all volumes")
    args = parser.parse_args()

    print("=" * 60)
    print("R.P. SARAF — AUDIOBOOK GENERATOR")
    print("=" * 60)

    if args.all:
        for vol_num in range(1, 14):
            generate_volume_audio(vol_num, engine=args.engine, voice=args.voice)
    elif args.volume:
        generate_volume_audio(args.volume, engine=args.engine, voice=args.voice)
    else:
        print("Usage: python generate_audio.py --volume 1 --engine edge")
        print("       python generate_audio.py --all --engine openai")


if __name__ == "__main__":
    main()
