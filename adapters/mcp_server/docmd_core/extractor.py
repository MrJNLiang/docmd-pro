"""Unified MIT/BSD document extraction engine: PDF (multi-column + tables), DOCX, XLSX, CSV, HTML/URL -> LLM Markdown."""

from __future__ import annotations

import csv
import io
import ipaddress
import re
import socket
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx
import pdfplumber
from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from markdownify import markdownify as html_to_md
from openpyxl import load_workbook
from pypdf import PdfReader

from docmd_core.chunker import chunk_pages

_MAX_DOWNLOAD_BYTES = 25 * 1024 * 1024
_SCANNED_TEXT_THRESHOLD = 25


@dataclass
class ExtractionResult:
    markdown: str
    metadata: dict[str, Any]
    pages: list[dict[str, Any]] = field(default_factory=list)
    tables: list[dict[str, Any]] = field(default_factory=list)
    chunks: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _clean_cell(val: object) -> str:
    if val is None:
        return ""
    text = str(val).replace("\r\n", " ").replace("\n", " ").replace("|", "\\|").strip()
    return re.sub(r"\s{2,}", " ", text)


def format_markdown_table(rows: list[list[Any]]) -> tuple[list[str], list[list[str]], str]:
    """Normalize a 2D table into headers, cleaned rows, and valid GitHub-flavored Markdown."""
    cleaned = [[_clean_cell(c) for c in row] for row in rows if row and any(_clean_cell(c) for c in row)]
    if not cleaned:
        return [], [], ""
    width = max(len(r) for r in cleaned)
    normalized = [r + [""] * (width - len(r)) for r in cleaned]
    headers = normalized[0]
    body = normalized[1:] if len(normalized) > 1 else []
    sep = ["---"] * width
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(sep) + " |",
    ]
    for row in body:
        lines.append("| " + " | ".join(row) + " |")
    return headers, body, "\n".join(lines)


def _yaml_frontmatter(meta: dict[str, Any]) -> str:
    def q(v: Any) -> str:
        s = str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ").strip()
        return f'"{s}"'

    lines = ["---"]
    for key in ("title", "source_type", "source_name", "page_count", "table_count", "needs_ocr"):
        if key in meta and meta[key] not in (None, ""):
            val = meta[key]
            if isinstance(val, bool):
                lines.append(f"{key}: {'true' if val else 'false'}")
            elif isinstance(val, (int, float)):
                lines.append(f"{key}: {val}")
            else:
                lines.append(f"{key}: {q(val)}")
    lines.append("---\n")
    return "\n".join(lines)


def _extract_pdf_page_multicolumn(page: Any) -> str:
    """Reconstruct clean reading order for single- or two-column PDF pages."""
    words = page.extract_words(keep_blank_chars=False, use_text_flow=False) or []
    if len(words) < 12 or not page.width:
        return (page.extract_text(layout=False) or "").strip()

    mid = float(page.width) / 2.0
    gutter_margin = float(page.width) * 0.04
    left_words = [w for w in words if float(w["x1"]) <= mid + gutter_margin]
    right_words = [w for w in words if float(w["x0"]) >= mid - gutter_margin]
    spanning_words = [w for w in words if float(w["x0"]) < mid - gutter_margin and float(w["x1"]) > mid + gutter_margin]

    # Detect two-column layout: substantial text on both sides and very few center-spanning words
    if (
        len(left_words) >= 8
        and len(right_words) >= 8
        and len(spanning_words) <= max(3, int(len(words) * 0.08))
    ):
        left_crop = page.within_bbox((0, 0, mid, page.height))
        right_crop = page.within_bbox((mid, 0, page.width, page.height))
        left_txt = (left_crop.extract_text() or "").strip()
        right_txt = (right_crop.extract_text() or "").strip()
        if left_txt and right_txt:
            return f"{left_txt}\n\n{right_txt}".strip()

    return (page.extract_text() or "").strip()


def _extract_pdf(
    data: bytes,
    *,
    filename: str,
    include_tables: bool,
    include_page_markers: bool,
    max_pages: int | None,
) -> tuple[str, dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    reader = PdfReader(io.BytesIO(data))
    total_pages = len(reader.pages)
    doc_meta = reader.metadata or {}
    title = str(getattr(doc_meta, "title", None) or "").strip() or Path(filename or "document.pdf").stem

    pages_out: list[dict[str, Any]] = []
    tables_out: list[dict[str, Any]] = []
    scanned_pages: list[int] = []
    md_sections: list[str] = []

    limit = min(total_pages, max_pages) if max_pages else total_pages
    truncated = total_pages > limit

    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for idx, page in enumerate(pdf.pages[:limit], start=1):
            text = _extract_pdf_page_multicolumn(page)
            page_tables: list[dict[str, Any]] = []
            if include_tables:
                raw_tables = page.extract_tables() or []
                for t_idx, raw_tbl in enumerate(raw_tables, start=1):
                    headers, rows, md_tbl = format_markdown_table(raw_tbl)
                    if md_tbl:
                        tbl_rec = {
                            "page": idx,
                            "table_index": t_idx,
                            "headers": headers,
                            "rows": rows,
                            "markdown": md_tbl,
                        }
                        page_tables.append(tbl_rec)
                        tables_out.append(tbl_rec)

            has_images = bool(getattr(page, "images", None))
            is_scanned = len(text.strip()) < _SCANNED_TEXT_THRESHOLD and (has_images or not page_tables)
            if is_scanned:
                scanned_pages.append(idx)

            page_md_parts: list[str] = []
            if include_page_markers:
                page_md_parts.append(f"<!-- page:{idx} -->")
            if text:
                page_md_parts.append(text)
            if page_tables:
                for pt in page_tables:
                    page_md_parts.append(f"\n### Table (Page {idx}.{pt['table_index']})\n\n{pt['markdown']}")
            if is_scanned and not text:
                page_md_parts.append(f"> [Page {idx} appears scanned or image-only; OCR recommended.]")

            page_text = "\n\n".join(page_md_parts).strip()
            pages_out.append(
                {
                    "page": idx,
                    "char_count": len(text),
                    "table_count": len(page_tables),
                    "is_scanned": is_scanned,
                    "text": page_text,
                }
            )
            if page_text:
                md_sections.append(page_text)

    body_md = "\n\n".join(md_sections).strip()
    meta = {
        "source_type": "pdf",
        "source_name": filename or "document.pdf",
        "title": title,
        "page_count": total_pages,
        "processed_pages": limit,
        "truncated": truncated,
        "table_count": len(tables_out),
        "scanned_pages": scanned_pages,
        "needs_ocr": bool(scanned_pages),
    }
    return body_md, meta, pages_out, tables_out


def _extract_docx(
    data: bytes,
    *,
    filename: str,
    include_tables: bool,
) -> tuple[str, dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    doc = DocxDocument(io.BytesIO(data))
    title = (doc.core_properties.title or "").strip() or Path(filename or "document.docx").stem
    md_parts: list[str] = []
    tables_out: list[dict[str, Any]] = []

    # Iterate paragraphs and tables in true XML body order
    body = doc.element.body
    p_map = {p._element: p for p in doc.paragraphs}
    t_map = {t._element: t for t in doc.tables}
    tbl_counter = 0

    for child in body:
        if child in p_map:
            para = p_map[child]
            txt = para.text.strip()
            if not txt:
                continue
            style_name = (para.style.name or "").lower() if para.style else ""
            m = re.match(r"heading\s*([1-6])", style_name)
            if m:
                md_parts.append(f"{'#' * int(m.group(1))} {txt}")
            elif "list bullet" in style_name:
                md_parts.append(f"- {txt}")
            elif "list number" in style_name:
                md_parts.append(f"1. {txt}")
            else:
                md_parts.append(txt)
        elif include_tables and child in t_map:
            tbl = t_map[child]
            raw_rows = [[cell.text for cell in row.cells] for row in tbl.rows]
            headers, rows, md_tbl = format_markdown_table(raw_rows)
            if md_tbl:
                tbl_counter += 1
                tables_out.append(
                    {"page": 1, "table_index": tbl_counter, "headers": headers, "rows": rows, "markdown": md_tbl}
                )
                md_parts.append(md_tbl)

    body_md = "\n\n".join(md_parts).strip()
    pages_out = [{"page": 1, "char_count": len(body_md), "table_count": len(tables_out), "is_scanned": False, "text": body_md}]
    meta = {
        "source_type": "docx",
        "source_name": filename or "document.docx",
        "title": title,
        "page_count": 1,
        "processed_pages": 1,
        "truncated": False,
        "table_count": len(tables_out),
        "scanned_pages": [],
        "needs_ocr": False,
    }
    return body_md, meta, pages_out, tables_out


def _extract_xlsx(
    data: bytes,
    *,
    filename: str,
    max_pages: int | None,
) -> tuple[str, dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    sheet_names = list(wb.sheetnames)
    limit = min(len(sheet_names), max_pages) if max_pages else len(sheet_names)
    pages_out: list[dict[str, Any]] = []
    tables_out: list[dict[str, Any]] = []
    md_parts: list[str] = []

    for idx, name in enumerate(sheet_names[:limit], start=1):
        ws = wb[name]
        raw_rows = [list(row) for row in ws.iter_rows(values_only=True)]
        headers, rows, md_tbl = format_markdown_table(raw_rows)
        section = f"## {name}\n\n{md_tbl}" if md_tbl else f"## {name}\n\n_(empty sheet)_"
        if md_tbl:
            tables_out.append(
                {"page": idx, "sheet": name, "table_index": 1, "headers": headers, "rows": rows, "markdown": md_tbl}
            )
        pages_out.append(
            {"page": idx, "sheet": name, "char_count": len(section), "table_count": int(bool(md_tbl)), "is_scanned": False, "text": section}
        )
        md_parts.append(section)
    wb.close()

    body_md = "\n\n".join(md_parts).strip()
    meta = {
        "source_type": "xlsx",
        "source_name": filename or "workbook.xlsx",
        "title": Path(filename or "workbook.xlsx").stem,
        "page_count": len(sheet_names),
        "processed_pages": limit,
        "truncated": len(sheet_names) > limit,
        "table_count": len(tables_out),
        "scanned_pages": [],
        "needs_ocr": False,
    }
    return body_md, meta, pages_out, tables_out


def _extract_csv(data: bytes, *, filename: str) -> tuple[str, dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    text = ""
    for enc in ("utf-8-sig", "utf-8", "gb18030", "latin-1"):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    delimiter = "\t" if filename.lower().endswith(".tsv") else ","
    raw_rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    headers, rows, md_tbl = format_markdown_table(raw_rows)
    tables_out = (
        [{"page": 1, "table_index": 1, "headers": headers, "rows": rows, "markdown": md_tbl}]
        if md_tbl else []
    )
    pages_out = [{"page": 1, "char_count": len(md_tbl), "table_count": len(tables_out), "is_scanned": False, "text": md_tbl}]
    meta = {
        "source_type": "csv",
        "source_name": filename or "table.csv",
        "title": Path(filename or "table.csv").stem,
        "page_count": 1,
        "processed_pages": 1,
        "truncated": False,
        "table_count": len(tables_out),
        "scanned_pages": [],
        "needs_ocr": False,
    }
    return md_tbl, meta, pages_out, tables_out


def _extract_html(
    html_text: str,
    *,
    source_name: str,
    include_tables: bool,
) -> tuple[str, dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    soup = BeautifulSoup(html_text, "html.parser")
    title = (soup.title.get_text(" ", strip=True) if soup.title else "") or source_name or "Web Document"
    for tag in soup.select("script, style, noscript, iframe, svg, nav, footer, header, aside, form"):
        tag.decompose()
    root = soup.find("article") or soup.find("main") or soup.body or soup

    tables_out: list[dict[str, Any]] = []
    if include_tables:
        for t_idx, tbl in enumerate(root.find_all("table"), start=1):
            raw_rows = []
            for tr in tbl.find_all("tr"):
                cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
                if cells:
                    raw_rows.append(cells)
            headers, rows, md_tbl = format_markdown_table(raw_rows)
            if md_tbl:
                tables_out.append(
                    {"page": 1, "table_index": t_idx, "headers": headers, "rows": rows, "markdown": md_tbl}
                )

    raw_md = html_to_md(str(root), heading_style="ATX", strip=["script", "style"])
    body_md = re.sub(r"\n{3,}", "\n\n", raw_md).strip()
    pages_out = [{"page": 1, "char_count": len(body_md), "table_count": len(tables_out), "is_scanned": False, "text": body_md}]
    meta = {
        "source_type": "html",
        "source_name": source_name or "page.html",
        "title": title,
        "page_count": 1,
        "processed_pages": 1,
        "truncated": False,
        "table_count": len(tables_out),
        "scanned_pages": [],
        "needs_ocr": False,
    }
    return body_md, meta, pages_out, tables_out


def _is_safe_public_url(url: str) -> bool:
    parts = urlsplit(url.strip())
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        return False
    host = parts.hostname.lower()
    if host in {"localhost", "127.0.0.1", "::1"} or host.endswith((".local", ".internal", ".localhost")):
        return False
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_global
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(host, None)
        for info in infos:
            ip = ipaddress.ip_address(info[4][0])
            if not ip.is_global:
                return False
    except OSError:
        return False
    return True


def _download_url(url: str, timeout: float) -> tuple[bytes, str, str]:
    if not _is_safe_public_url(url):
        raise ValueError(f"Blocked non-public or invalid URL: {url}")
    with httpx.Client(follow_redirects=True, timeout=timeout, headers={"User-Agent": "DocMDPro/1.0"}) as client:
        resp = client.get(url)
        resp.raise_for_status()
        if len(resp.content) > _MAX_DOWNLOAD_BYTES:
            raise ValueError("Remote resource exceeds 25 MB limit")
        ct = (resp.headers.get("content-type") or "").lower()
        name = Path(urlsplit(str(resp.url)).path).name or "remote"
        return resp.content, name, ct


def _detect_kind(filename: str, data: bytes | None, content_type: str = "") -> str:
    ext = Path(filename).suffix.lower() if filename else ""
    if ext == ".pdf" or "application/pdf" in content_type or (data and data[:5] == b"%PDF-"):
        return "pdf"
    if ext == ".docx" or "wordprocessingml" in content_type:
        return "docx"
    if ext in {".xlsx", ".xlsm"} or "spreadsheetml" in content_type:
        return "xlsx"
    if ext in {".csv", ".tsv"} or "text/csv" in content_type:
        return "csv"
    if ext in {".html", ".htm"} or "text/html" in content_type:
        return "html"
    if ext in {".md", ".txt"}:
        return "text"
    if data and b"<html" in data[:1024].lower():
        return "html"
    return "text"


def extract_document(
    data: bytes | None = None,
    *,
    filename: str = "",
    url: str = "",
    html_text: str = "",
    include_tables: bool = True,
    include_page_markers: bool = True,
    extract_frontmatter: bool = True,
    chunk_size: int = 0,
    chunk_overlap: int = 120,
    max_pages: int | None = None,
    timeout: float = 20.0,
) -> ExtractionResult:
    """Unified entry point converting PDF/DOCX/XLSX/CSV/HTML/URL into structured LLM-ready Markdown."""
    t0 = time.perf_counter()
    content_type = ""
    source_name = filename or url or "inline"

    if html_text and data is None and not url:
        body_md, meta, pages, tables = _extract_html(html_text, source_name=source_name, include_tables=include_tables)
    else:
        if url and data is None:
            data, dl_name, content_type = _download_url(url, timeout=timeout)
            filename = filename or dl_name
            source_name = url
        if data is None:
            raise ValueError("Provide one of: data (bytes), url, or html_text")
        kind = _detect_kind(filename, data, content_type)
        if kind == "pdf":
            body_md, meta, pages, tables = _extract_pdf(
                data,
                filename=filename or "document.pdf",
                include_tables=include_tables,
                include_page_markers=include_page_markers,
                max_pages=max_pages,
            )
        elif kind == "docx":
            body_md, meta, pages, tables = _extract_docx(
                data, filename=filename or "document.docx", include_tables=include_tables
            )
        elif kind == "xlsx":
            body_md, meta, pages, tables = _extract_xlsx(
                data, filename=filename or "workbook.xlsx", max_pages=max_pages
            )
        elif kind == "csv":
            body_md, meta, pages, tables = _extract_csv(data, filename=filename or "table.csv")
        elif kind == "html":
            decoded = data.decode("utf-8", errors="replace")
            body_md, meta, pages, tables = _extract_html(
                decoded, source_name=source_name, include_tables=include_tables
            )
        else:
            body_md = data.decode("utf-8", errors="replace").strip()
            pages = [{"page": 1, "char_count": len(body_md), "table_count": 0, "is_scanned": False, "text": body_md}]
            tables = []
            meta = {
                "source_type": "text",
                "source_name": source_name,
                "title": Path(filename or "note.txt").stem,
                "page_count": 1,
                "processed_pages": 1,
                "truncated": False,
                "table_count": 0,
                "scanned_pages": [],
                "needs_ocr": False,
            }

    meta["char_count"] = len(body_md)
    meta["word_count"] = len(re.findall(r"[\u4e00-\u9fff]|[A-Za-z0-9_]+", body_md))
    meta["extraction_ms"] = round((time.perf_counter() - t0) * 1000, 1)

    chunks = chunk_pages(pages, chunk_size=chunk_size, overlap=chunk_overlap) if chunk_size > 0 else []
    meta["chunk_count"] = len(chunks)

    final_md = f"{_yaml_frontmatter(meta)}\n{body_md}".strip() if extract_frontmatter else body_md
    return ExtractionResult(markdown=final_md, metadata=meta, pages=pages, tables=tables, chunks=chunks)
