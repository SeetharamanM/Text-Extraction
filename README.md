# Text Extraction

Extract text from **images and PDFs** in **Tamil and English** — including
**handwritten notes** — and convert it to clean **Markdown (.md)** files.

Powered by Claude vision: printed text, handwriting, and mixed Tamil/English are
all handled in a single step, with the output structured as Markdown (headings,
lists, and tables for things like quotations, invoices, and receipts).

## How it works

- **Images** (`.jpg`, `.png`, `.webp`, `.gif`) are sent straight to Claude vision.
- **PDFs** are processed page by page: pages with an embedded text layer are read
  directly (free and instant); scanned/handwritten pages are rendered to an image
  and sent to Claude vision.
- Your Anthropic API key stays on the server and is never exposed to the browser.

## Setup

Requires Python 3.10+.

```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Add your API key
copy .env.example .env
#   then edit .env and set ANTHROPIC_API_KEY=sk-ant-...

# 3. Run
uvicorn app.main:app
```

Open http://127.0.0.1:8000 in your browser, drop in images or PDFs, preview the
Markdown, and download `.md` files (one per upload, or "Download all").

> **Note:** Don't add `--reload` when the project lives on a network/mapped drive
> (like `Z:`). The reloader resolves real paths for every file and Windows can't do
> that over a network location, which crashes startup with `WinError 1231`. Run
> without `--reload`, or copy the project to a local drive (e.g. `C:`) first.

## Publishing (Render)

The app needs a Python server and a secret API key, so it deploys to a platform
that runs Python — not a static host. These steps use [Render](https://render.com).

**Before you start:** every extraction spends Anthropic API credits, so the
published app is password-protected. Set a strong `APP_PASSWORD` (below).

1. **Put the code on GitHub.** Create an empty repo, then from this folder:
   ```powershell
   git init
   git add .
   git commit -m "Text extraction web app"
   git branch -M main
   git remote add origin https://github.com/<you>/<repo>.git
   git push -u origin main
   ```
   `.gitignore` keeps your `.env` (API key) out of the repo.

2. **Create the service on Render.** Sign in at render.com → **New +** →
   **Blueprint** → connect the GitHub repo. Render reads `render.yaml` and sets
   everything up automatically.

3. **Enter the secrets** when prompted (or under the service's **Environment** tab):
   - `ANTHROPIC_API_KEY` — your Anthropic key
   - `APP_PASSWORD` — the login password you'll share with users
   (`APP_USERNAME` defaults to `admin`.)

4. **Deploy.** Render builds and gives you a public `https://...onrender.com` URL.
   Opening it prompts for the username/password before anything loads.

Notes:
- The `free` plan sleeps when idle (first request after a nap is slow). `starter`
  stays awake — change `plan:` in `render.yaml`.
- To revoke access later, change `APP_PASSWORD` in the Render dashboard.

## Configuration

`.env` settings:

| Variable            | Default            | Notes                                              |
| ------------------- | ------------------ | -------------------------------------------------- |
| `ANTHROPIC_API_KEY` | —                  | Required.                                          |
| `OCR_MODEL`         | `claude-opus-4-8`  | Use a Sonnet model for faster/cheaper.             |
| `APP_PASSWORD`      | _(unset)_          | Set to require login. Blank = open (local dev only). |
| `APP_USERNAME`      | `admin`            | Login username, used with `APP_PASSWORD`.          |

## Project layout

```
app/
  main.py      FastAPI app + /api/extract endpoint
  ocr.py       Claude vision call + transcription prompt
  pdf.py       PyMuPDF: text-layer detection + page rasterisation
  static/      Frontend (index.html, app.js, style.css)
requirements.txt
.env.example
```
