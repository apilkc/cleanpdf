# PDF Clean UI (AI-ready)

Upload one or more PDFs and download cleaned output (Markdown or text) as a ZIP.

## Run locally

```bash
python -m pip install -r requirements.txt
python app/server.py --port 8000
```

Open `http://localhost:8000`.

## Notes

- Multiple PDFs are supported in one upload (batch conversion).
- For scanned PDFs, enable **hybrid mode**.
- Env limits:
  - `OPD_PDF_UI_MAX_FILE_MB` (default 100)
  - `OPD_PDF_UI_MAX_FILES` (default 25)

