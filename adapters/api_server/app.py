"""Multi-platform FastAPI microservice for RapidAPI Hub, Alibaba/Tencent Cloud API Market, Coze, and Dify."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from pydantic import BaseModel, Field

_HERE = Path(__file__).resolve().parent
_CORE_PARENT = _HERE.parent.parent / "core"
for p in (_HERE, _CORE_PARENT):
    if p.exists() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

from docmd_core import FREE_MAX_PAGES, extract_document, verify_license_key  # noqa: E402

app = FastAPI(
    title="DocMD Pro Multi-Platform API",
    version="1.0.0",
    description=(
        "Convert PDF (multi-column + tables), DOCX, XLSX, CSV, and Web URLs into clean LLM-ready Markdown "
        "with structured table JSON, RAG citation chunks, and scanned-page detection."
    ),
)


class UrlExtractRequest(BaseModel):
    url: str = Field(..., description="Public HTTP(S) URL of a PDF, DOCX, XLSX, CSV, or HTML page.")
    include_tables: bool = True
    include_page_markers: bool = True
    extract_frontmatter: bool = True
    chunk_size: int = Field(0, ge=0, le=12000)
    chunk_overlap: int = Field(120, ge=0, le=1000)
    max_pages: int = Field(0, ge=0)


class HtmlExtractRequest(BaseModel):
    html: str = Field(..., description="Raw HTML string to convert into clean Markdown + structured tables.")
    source_name: str = "inline.html"
    include_tables: bool = True
    extract_frontmatter: bool = True
    chunk_size: int = Field(0, ge=0, le=12000)
    chunk_overlap: int = Field(120, ge=0, le=1000)


def _resolve_quota(
    x_rapidapi_proxy_secret: str | None,
    x_apigw_secret: str | None,
    x_docmd_license: str | None,
    requested_max_pages: int,
) -> tuple[int | None, str]:
    """Enforce gateway auth when configured, and apply Free vs Pro page limits."""
    expected_rapid = os.environ.get("RAPIDAPI_PROXY_SECRET", "").strip()
    expected_cloud = os.environ.get("CLOUD_MARKET_SECRET", "").strip()

    if expected_rapid and x_rapidapi_proxy_secret == expected_rapid:
        return (requested_max_pages if requested_max_pages > 0 else None), "rapidapi_paid"
    if expected_cloud and x_apigw_secret == expected_cloud:
        return (requested_max_pages if requested_max_pages > 0 else None), "cloud_market_paid"

    lic = verify_license_key(x_docmd_license)
    if lic.valid:
        return (requested_max_pages if requested_max_pages > 0 else None), lic.tier

    # If strict gateway mode is enabled without valid proxy secret or Pro license, reject unauthorized direct calls.
    if os.environ.get("DOCMD_REQUIRE_GATEWAY_AUTH", "").strip().lower() in {"1", "true", "yes"}:
        raise HTTPException(status_code=401, detail="Valid RapidAPI/Cloud gateway secret or X-DocMD-License required.")

    capped = min(requested_max_pages, FREE_MAX_PAGES) if requested_max_pages > 0 else FREE_MAX_PAGES
    return capped, "free"


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "service": "docmd-pro-api", "version": "1.0.0"}


@app.get("/v1/license/verify")
def license_check(x_docmd_license: str | None = Header(default=None)) -> dict[str, Any]:
    st = verify_license_key(x_docmd_license)
    return {
        "valid": st.valid,
        "tier": st.tier,
        "holder_id": st.holder_id,
        "max_pages": st.max_pages,
        "max_batch_files": st.max_batch_files,
        "message": st.message,
    }


@app.post("/v1/extract/url")
def extract_url(
    req: UrlExtractRequest,
    x_rapidapi_proxy_secret: str | None = Header(default=None),
    x_apigw_secret: str | None = Header(default=None),
    x_docmd_license: str | None = Header(default=None),
) -> dict[str, Any]:
    max_pages, tier = _resolve_quota(x_rapidapi_proxy_secret, x_apigw_secret, x_docmd_license, req.max_pages)
    try:
        res = extract_document(
            url=req.url,
            include_tables=req.include_tables,
            include_page_markers=req.include_page_markers,
            extract_frontmatter=req.extract_frontmatter,
            chunk_size=req.chunk_size,
            chunk_overlap=req.chunk_overlap,
            max_pages=max_pages,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Extraction failed: {exc}") from None
    out = res.to_dict()
    out["plan_tier"] = tier
    return out


@app.post("/v1/extract/html")
def extract_html(
    req: HtmlExtractRequest,
    x_rapidapi_proxy_secret: str | None = Header(default=None),
    x_apigw_secret: str | None = Header(default=None),
    x_docmd_license: str | None = Header(default=None),
) -> dict[str, Any]:
    _, tier = _resolve_quota(x_rapidapi_proxy_secret, x_apigw_secret, x_docmd_license, 0)
    res = extract_document(
        html_text=req.html,
        filename=req.source_name,
        include_tables=req.include_tables,
        extract_frontmatter=req.extract_frontmatter,
        chunk_size=req.chunk_size,
        chunk_overlap=req.chunk_overlap,
    )
    out = res.to_dict()
    out["plan_tier"] = tier
    return out


@app.post("/v1/extract/upload")
async def extract_upload(
    file: UploadFile = File(...),
    include_tables: bool = Form(True),
    include_page_markers: bool = Form(True),
    extract_frontmatter: bool = Form(True),
    chunk_size: int = Form(0),
    chunk_overlap: int = Form(120),
    max_pages: int = Form(0),
    x_rapidapi_proxy_secret: str | None = Header(default=None),
    x_apigw_secret: str | None = Header(default=None),
    x_docmd_license: str | None = Header(default=None),
) -> dict[str, Any]:
    effective_max, tier = _resolve_quota(x_rapidapi_proxy_secret, x_apigw_secret, x_docmd_license, max_pages)
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(raw) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File exceeds 25 MB limit")
    try:
        res = extract_document(
            data=raw,
            filename=file.filename or "upload.bin",
            include_tables=include_tables,
            include_page_markers=include_page_markers,
            extract_frontmatter=extract_frontmatter,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            max_pages=effective_max,
        )
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Parse error: {exc}") from None
    out = res.to_dict()
    out["plan_tier"] = tier
    return out
