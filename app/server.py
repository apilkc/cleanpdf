#!/usr/bin/env python3
"""
Standalone PDF Clean UI server.

Run:
  python -m pip install -r requirements.txt
  python app/server.py --port 8000
Then open http://localhost:8000
"""

from __future__ import annotations

import argparse
import io
import os
import re
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from starlette.concurrency import run_in_threadpool

from opendataloader_pdf import convert


APP_DIR = Path(__file__).resolve().parent
INDEX_HTML_PATH = APP_DIR / "index.html"


def _sanitize_filename(name: str, fallback: str) -> str:
    base = os.path.basename(name) if name else fallback
    base = base.strip() or fallback
    return re.sub(r"[^A-Za-z0-9._-]+", "_", base)


def _force_pdf_extension(filename: str) -> str:
    return filename if filename.lower().endswith(".pdf") else f"{filename}.pdf"


app = FastAPI(title="PDF Clean UI")


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    if not INDEX_HTML_PATH.exists():
        return "<html><body><h1>UI missing</h1></body></html>"
    return INDEX_HTML_PATH.read_text(encoding="utf-8")


@app.post("/api/clean")
async def clean(
    files: list[UploadFile] = File(...),
    hybrid: bool = Form(False),
    hybrid_mode: str = Form("auto"),
    output_format: str = Form("markdown"),
    sanitize: bool = Form(True),
    keep_line_breaks: bool = Form(False),
    include_header_footer: bool = Form(False),
) -> Any:
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")

    allowed_output_formats = {"markdown", "text"}
    if output_format not in allowed_output_formats:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid output_format. Allowed: {sorted(allowed_output_formats)}",
        )

    hybrid_mode = hybrid_mode.strip().lower()
    if hybrid_mode not in {"auto", "full"}:
        hybrid_mode = "auto"

    max_file_bytes = int(os.environ.get("OPD_PDF_UI_MAX_FILE_MB", "100")) * 1024 * 1024
    max_files = int(os.environ.get("OPD_PDF_UI_MAX_FILES", "25"))
    if len(files) > max_files:
        raise HTTPException(status_code=400, detail=f"Too many files. Max allowed is {max_files}.")

    with tempfile.TemporaryDirectory(prefix="pdf_clean_ui_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        input_dir = tmp_path / "input"
        output_dir = tmp_path / "output"
        input_dir.mkdir(parents=True, exist_ok=True)
        output_dir.mkdir(parents=True, exist_ok=True)

        input_paths: list[str] = []
        for idx, upload in enumerate(files, start=1):
            original_name = _force_pdf_extension(
                _sanitize_filename(upload.filename or f"upload_{idx}.pdf", f"upload_{idx}.pdf")
            )

            data = await upload.read()
            if not data:
                continue
            if len(data) > max_file_bytes:
                raise HTTPException(
                    status_code=413,
                    detail=f"File too large: {original_name}. Max is {max_file_bytes} bytes.",
                )

            pdf_path = input_dir / original_name
            pdf_path.write_bytes(data)
            input_paths.append(str(pdf_path))

        if not input_paths:
            raise HTTPException(status_code=400, detail="Uploaded PDFs were empty.")

        convert_kwargs: dict[str, Any] = {
            "input_path": input_paths,
            "output_dir": str(output_dir),
            "format": output_format,
            "quiet": True,
            "sanitize": bool(sanitize),
            "keep_line_breaks": bool(keep_line_breaks),
            "include_header_footer": bool(include_header_footer),
        }
        if hybrid:
            convert_kwargs["hybrid"] = "docling-fast"
            convert_kwargs["hybrid_mode"] = hybrid_mode

        try:
            await run_in_threadpool(lambda: convert(**convert_kwargs))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Conversion failed: {e}") from e

        def _expected_out_name(pdf_filename: str) -> str:
            ext = "md" if output_format == "markdown" else "txt"
            return (pdf_filename[:-3] + ext) if pdf_filename.lower().endswith("pdf") else f"{Path(pdf_filename).stem}.{ext}"

        buf = io.BytesIO()
        zip_name = f"cleaned_{int(time.time())}.zip"
        with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            for pdf_path in input_paths:
                pdf_filename = Path(pdf_path).name
                out_path = output_dir / _expected_out_name(pdf_filename)
                if out_path.exists():
                    zf.write(out_path, arcname=out_path.name)

        buf.seek(0)
        if buf.getbuffer().nbytes == 0:
            return JSONResponse(status_code=500, content={"error": "No output files were produced."})

        return StreamingResponse(
            buf,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{zip_name}"'},
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run PDF Clean UI")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    import uvicorn

    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()

