"""FastAPI app: serves the frontend and exposes /api/extract.

Each uploaded file (image or PDF) is converted to Markdown. One failing file
reports its own error and does not abort the rest of the batch.
"""
from __future__ import annotations

import base64
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from . import ocr, pdf

load_dotenv()

app = FastAPI(title="Text Extraction")

# --- Access control --------------------------------------------------------
# If APP_PASSWORD is set, the whole app requires HTTP Basic auth. Leaving it
# unset (e.g. for local dev) disables auth. /healthz is always open so the
# hosting platform's health check can reach it.
APP_USERNAME = os.environ.get("APP_USERNAME", "admin")
APP_PASSWORD = os.environ.get("APP_PASSWORD")


class BasicAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if not APP_PASSWORD or request.url.path == "/healthz":
            return await call_next(request)
        header = request.headers.get("Authorization", "")
        if header.startswith("Basic "):
            try:
                user, _, pw = (
                    base64.b64decode(header[6:]).decode("utf-8").partition(":")
                )
                if secrets.compare_digest(user, APP_USERNAME) and secrets.compare_digest(
                    pw, APP_PASSWORD
                ):
                    return await call_next(request)
            except Exception:  # noqa: BLE001 - malformed header -> challenge again
                pass
        return Response(
            "Authentication required.",
            status_code=401,
            headers={"WWW-Authenticate": 'Basic realm="Text Extraction"'},
        )


app.add_middleware(BasicAuthMiddleware)

STATIC_DIR = Path(__file__).parent / "static"

IMAGE_TYPES = {
    "image/jpeg": "image/jpeg",
    "image/jpg": "image/jpeg",
    "image/png": "image/png",
    "image/webp": "image/webp",
    "image/gif": "image/gif",
}
# Fallback mapping by extension when the browser omits/garbles the MIME type.
EXT_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
}


def _image_media_type(upload: UploadFile) -> str | None:
    if upload.content_type in IMAGE_TYPES:
        return IMAGE_TYPES[upload.content_type]
    ext = Path(upload.filename or "").suffix.lower()
    return EXT_TYPES.get(ext)


def _is_pdf(upload: UploadFile) -> bool:
    if upload.content_type == "application/pdf":
        return True
    return (upload.filename or "").lower().endswith(".pdf")


async def _extract_pdf(data: bytes) -> str:
    pages = pdf.split_pdf(data)
    rendered: list[str] = []
    for page in pages:
        if page.needs_ocr:
            md = await ocr.image_to_markdown(page.image_png, "image/png")
        else:
            md = page.text or ""
        rendered.append(md.strip())
    # Join pages with a horizontal rule so page boundaries stay visible.
    return "\n\n---\n\n".join(p for p in rendered if p)


def _md_filename(original: str | None) -> str:
    stem = Path(original or "document").stem or "document"
    return f"{stem}.md"


@app.post("/api/extract")
async def extract(files: list[UploadFile]):
    results = []
    for upload in files:
        entry = {"filename": upload.filename, "markdown": "", "error": None}
        try:
            data = await upload.read()
            if not data:
                raise ValueError("Empty file.")

            media_type = _image_media_type(upload)
            if media_type:
                entry["markdown"] = await ocr.image_to_markdown(data, media_type)
            elif _is_pdf(upload):
                entry["markdown"] = await _extract_pdf(data)
            else:
                raise ValueError(
                    f"Unsupported file type: {upload.content_type or 'unknown'}. "
                    "Upload an image (jpg/png/webp/gif) or a PDF."
                )

            if not entry["markdown"].strip():
                raise ValueError("No text could be extracted.")

            entry["download_name"] = _md_filename(upload.filename)
        except Exception as exc:  # noqa: BLE001 - report per-file, keep batch alive
            entry["error"] = str(exc)
        results.append(entry)

    return JSONResponse({"results": results})


@app.get("/healthz")
async def healthz():
    return {"ok": True, "model": os.environ.get("OCR_MODEL", "claude-opus-4-8")}


@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/", StaticFiles(directory=STATIC_DIR), name="static")
