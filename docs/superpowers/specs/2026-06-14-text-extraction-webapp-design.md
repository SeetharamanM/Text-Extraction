# Text Extraction Web App — Design

**Date:** 2026-06-14
**Status:** Approved

## Goal
A web app that extracts text from images and PDFs in **Tamil and English**,
including **handwritten notes**, and converts the result to **Markdown (.md)** files.

## Decisions
- **OCR engine:** Claude vision (Anthropic API). Handles printed/handwritten Tamil +
  English and emits clean Markdown in one step.
- **Stack:** Python + FastAPI backend; single-page vanilla HTML/JS frontend (no build step).
- **PDF handling:** text-layer-first — use embedded text when present (free, instant),
  fall back to rasterizing the page and sending to Claude vision for scanned/handwritten pages.
- **PDF library:** PyMuPDF (`fitz`) — does both text extraction and page rasterization,
  pure-pip, **no Poppler/system install** (important on Windows).
- **API key:** server-side only, via `.env` (`ANTHROPIC_API_KEY`). Never exposed to browser.

## Flow
```
Browser (drag-drop image or PDF)
  → POST /api/extract (multipart)
      ├─ Image (.jpg/.jpeg/.png/.webp): Claude vision → Markdown
      └─ PDF: per page →
             embedded text? ── yes ─→ use directly
                            └─ no  ─→ rasterize → Claude vision → Markdown
  → concatenate pages → return Markdown
Browser: live preview (rendered + raw) → Download .md
```

## Components
- `app/main.py` — FastAPI app; serves frontend + `/api/extract`.
- `app/ocr.py` — Claude vision call + transcription prompt (faithful transcription,
  preserve Tamil/English exactly, structure as clean Markdown incl. tables for
  quotations/invoices).
- `app/pdf.py` — PyMuPDF per-page text-layer check + rasterization fallback.
- `app/static/index.html`, `app/static/app.js`, `app/static/style.css` — drag-drop upload,
  progress, dual preview (rendered + raw), download.
- `.env.example`, `requirements.txt`, `README.md`.

## Defaults
- Language detection: automatic (no selector).
- Output: in-page preview + download `.md`; filename derived from upload.
- Batch: multiple files supported; each yields its own `.md` plus "download all".
- Errors: per-file reporting; one failure does not abort the batch.

## Testing
- Verify against sample images `Plastic Chair.jpg` and the WhatsApp `.jpeg`.
- Verify a text-layer PDF and a scanned PDF.
- Confirm Tamil characters round-trip (UTF-8) correctly.
