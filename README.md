# PDF Clean UI (AI-ready)

Upload one or more PDFs and download cleaned output (Markdown or text) as a ZIP.

## Run locally

```bash
python -m pip install -r requirements.txt
python app/server.py --port 8000
```

Open `http://localhost:8000`.

## Deploy online (public link)

### Render (recommended)

1. Push this repo to GitHub (you already did).
2. Go to Render → **New** → **Blueprint** → select this repo.
3. Render will read `render.yaml` and deploy the web service.

After deploy completes, Render gives you a public URL anyone can open.

## Notes

- Multiple PDFs are supported in one upload (batch conversion).
- For scanned PDFs, enable **hybrid mode**.
- Env limits:
  - `OPD_PDF_UI_MAX_FILE_MB` (default 100)
  - `OPD_PDF_UI_MAX_FILES` (default 25)

## Acknowledgements

This project uses:

- **OpenDataLoader PDF** (`opendataloader-pdf`) — Copyright 2025-2026 Hancom, Inc., licensed under **Apache-2.0**.
  - Upstream project: `https://github.com/opendataloader-project/opendataloader-pdf`
  - Third-party notices/licenses are maintained upstream (see their `THIRD_PARTY/` and `NOTICE`).

