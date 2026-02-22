"""Presentations API — generate slide decks from content."""

import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.config import settings

router = APIRouter()


class PresentationRequest(BaseModel):
    topic: str
    num_slides: int = 10
    style: str = "academic"  # "academic", "overview", "detailed"
    volume: Optional[int] = None


@router.post("/generate")
async def generate_presentation(req: PresentationRequest):
    """
    Generate a presentation on a topic from R.P. Saraf's works.
    Returns structured slide data that can be rendered or exported.
    """
    # Step 1: Find relevant content
    passages = await _find_relevant_passages(req.topic, req.volume)

    if not passages:
        raise HTTPException(
            status_code=404,
            detail="Not enough content found on this topic"
        )

    # Step 2: Generate presentation structure using LLM
    slides = await _generate_slides(req.topic, passages, req.num_slides, req.style)

    return {
        "title": f"R.P. Saraf on {req.topic}",
        "subtitle": f"Based on the Collected Works of R.P. Saraf",
        "style": req.style,
        "slides": slides,
        "total_slides": len(slides),
        "sources_used": len(passages),
    }


@router.get("/{presentation_id}")
async def get_presentation(presentation_id: str):
    """Retrieve a previously generated presentation."""
    # In production, this would fetch from database
    raise HTTPException(status_code=404, detail="Presentation not found")


async def _find_relevant_passages(topic: str, volume: Optional[int]) -> list[dict]:
    """Find passages relevant to the topic."""
    paras_path = settings.INDEX_DIR / "paragraphs.json"
    if not paras_path.exists():
        return []

    paragraphs = json.loads(paras_path.read_text(encoding="utf-8"))
    topic_terms = topic.lower().split()

    scored = []
    for para in paragraphs:
        if volume and para["volume"] != volume:
            continue
        text_lower = para["text"].lower()
        score = sum(1 for term in topic_terms if term in text_lower)
        if score > 0:
            scored.append({
                "text": para["text"],
                "volume": para["volume"],
                "score": score,
            })

    scored.sort(key=lambda x: -x["score"])
    return scored[:20]


async def _generate_slides(
    topic: str,
    passages: list[dict],
    num_slides: int,
    style: str,
) -> list[dict]:
    """Generate slide content using LLM."""
    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.OPENAI_API_KEY)

        context = "\n\n".join(p["text"][:500] for p in passages[:10])

        style_instructions = {
            "academic": "Use formal academic language with proper citations. Include key arguments and counter-arguments.",
            "overview": "Provide a high-level overview accessible to general audiences. Use clear, simple language.",
            "detailed": "Go deep into the topic with extensive quotes and analysis. Each slide should cover one key point.",
        }

        response = client.chat.completions.create(
            model=settings.DEFAULT_LLM_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        f"You create scholarly presentations based on R.P. Saraf's philosophical works. "
                        f"Style: {style_instructions.get(style, style_instructions['academic'])} "
                        f"Return a JSON array of slides. Each slide has: "
                        f"'title' (string), 'content' (string, main text), "
                        f"'bullet_points' (array of strings), 'speaker_notes' (string), "
                        f"'source_volume' (int or null)."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Create a {num_slides}-slide presentation on '{topic}' "
                        f"using these source passages:\n\n{context}"
                    ),
                },
            ],
            temperature=0.5,
            response_format={"type": "json_object"},
        )

        result = json.loads(response.choices[0].message.content)
        return result.get("slides", [])

    except Exception as e:
        # Fallback: generate basic slides from passages
        slides = [
            {
                "title": f"R.P. Saraf on {topic}",
                "content": "An exploration of key ideas from the Collected Works",
                "bullet_points": [],
                "speaker_notes": "Title slide",
                "source_volume": None,
            }
        ]

        for i, passage in enumerate(passages[:num_slides - 1]):
            text = passage["text"][:300]
            slides.append({
                "title": f"Key Point {i + 1}",
                "content": text,
                "bullet_points": [],
                "speaker_notes": f"From Volume {passage.get('volume', '?')}",
                "source_volume": passage.get("volume"),
            })

        return slides
