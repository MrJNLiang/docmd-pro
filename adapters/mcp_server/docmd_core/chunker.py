"""RAG-friendly Markdown chunker with page provenance and heading retention."""

from __future__ import annotations

import re
from typing import Any

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


def chunk_pages(
    pages: list[dict[str, Any]],
    *,
    chunk_size: int = 1200,
    overlap: int = 120,
) -> list[dict[str, Any]]:
    """Split extracted pages into citation-preserving RAG chunks."""
    if chunk_size <= 0:
        return []
    safe_overlap = max(0, min(overlap, chunk_size // 3))
    paragraphs: list[tuple[int, str, str]] = []  # (page_num, heading, paragraph_text)
    current_heading = ""

    for page in pages:
        pnum = int(page.get("page") or 1)
        text = str(page.get("text") or "").strip()
        if not text:
            continue
        blocks = [b.strip() for b in re.split(r"\n{2,}", text) if b.strip()]
        for block in blocks:
            first_line = block.splitlines()[0].strip()
            m = _HEADING_RE.match(first_line)
            if m:
                current_heading = m.group(2).strip()
            paragraphs.append((pnum, current_heading, block))

    chunks: list[dict[str, Any]] = []
    buf: list[tuple[int, str, str]] = []
    buf_len = 0

    def flush() -> None:
        if not buf:
            return
        text_out = "\n\n".join(b[2] for b in buf).strip()
        if not text_out:
            return
        chunk_idx = len(chunks) + 1
        page_nums = [b[0] for b in buf]
        heading = next((b[1] for b in reversed(buf) if b[1]), "")
        chunks.append(
            {
                "chunk_id": f"c{chunk_idx:04d}",
                "page_start": min(page_nums),
                "page_end": max(page_nums),
                "heading": heading,
                "char_count": len(text_out),
                "text": text_out,
            }
        )

    for pnum, heading, block in paragraphs:
        # Handle oversized single blocks by slicing cleanly
        if len(block) > chunk_size:
            flush()
            buf.clear()
            buf_len = 0
            start = 0
            step = max(1, chunk_size - safe_overlap)
            while start < len(block):
                piece = block[start : start + chunk_size].strip()
                if piece:
                    buf = [(pnum, heading, piece)]
                    flush()
                    buf.clear()
                start += step
            continue

        projected = buf_len + len(block) + (2 if buf else 0)
        if buf and projected > chunk_size:
            flush()
            # Retain trailing overlap context
            tail: list[tuple[int, str, str]] = []
            tail_len = 0
            for item in reversed(buf):
                if tail_len + len(item[2]) > safe_overlap and tail:
                    break
                tail.insert(0, item)
                tail_len += len(item[2]) + 2
            buf = tail
            buf_len = sum(len(x[2]) for x in buf) + max(0, (len(buf) - 1) * 2)

        buf.append((pnum, heading, block))
        buf_len += len(block) + (2 if len(buf) > 1 else 0)

    flush()
    return chunks
