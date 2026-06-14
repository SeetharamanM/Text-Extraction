"""Claude vision OCR: image bytes in, Markdown out.

Handles printed and handwritten Tamil + English in a single call and asks the
model to emit clean, faithful Markdown (no translation, no commentary).
"""
from __future__ import annotations

import base64
import os

from anthropic import AsyncAnthropic

# A faithful-transcription instruction, sent as a cached system prompt so the
# tokens are reused across every page/image in a batch.
SYSTEM_PROMPT = """\
You are an OCR transcription engine. You are given an image of a document, \
photo, or handwritten note. Transcribe ALL legible text into Markdown.

Rules:
- Transcribe faithfully. Do NOT translate, summarise, correct, or add anything.
- Preserve the original language(s) exactly, including Tamil (தமிழ்) script and \
mixed Tamil/English. Keep numbers, prices, codes, and punctuation as written.
- Reconstruct structure with Markdown: use headings, lists, and bold where the \
layout implies them. Render tabular data (quotations, invoices, receipts, \
bank-detail slips, price lists) as Markdown tables.
- If part of the text is illegible, write [illegible] in its place rather than \
guessing.
- Output ONLY the transcribed Markdown. No preamble, no explanation, no code \
fences around the whole thing.
"""

_client: AsyncAnthropic | None = None


def _get_client() -> AsyncAnthropic:
    global _client
    if _client is None:
        _client = AsyncAnthropic()  # reads ANTHROPIC_API_KEY from env
    return _client


def _model() -> str:
    return os.environ.get("OCR_MODEL", "claude-opus-4-8")


async def image_to_markdown(image_bytes: bytes, media_type: str) -> str:
    """Send a single image to Claude vision and return Markdown text."""
    b64 = base64.standard_b64encode(image_bytes).decode("ascii")
    resp = await _get_client().messages.create(
        model=_model(),
        max_tokens=8192,
        system=[
            {
                "type": "text",
                "text": SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": b64,
                        },
                    },
                    {
                        "type": "text",
                        "text": "Transcribe this document to Markdown.",
                    },
                ],
            }
        ],
    )
    parts = [block.text for block in resp.content if block.type == "text"]
    return "".join(parts).strip()
