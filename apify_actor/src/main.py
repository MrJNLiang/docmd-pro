"""Apify Actor + MCP entrypoint for DocMD Pro with Pay-Per-Event (PPE) billing."""

from __future__ import annotations

import base64
import json
import os
import sys
from pathlib import Path
from typing import Any

# Ensure bundled docmd_core is importable both in Apify cloud container and local workspace
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from docmd_core import extract_document  # noqa: E402

PPE_RATES_USD = {
    "apify-actor-start": 0.001,
    "page-extracted": 0.0005,
    "table-extracted": 0.0005,
}


class _LocalBillingTracker:
    def __init__(self) -> None:
        self.events: dict[str, int] = {}

    async def charge(self, event_name: str, count: int = 1, *, actor_cls: Any = None) -> None:
        if count <= 0:
            return
        self.events[event_name] = self.events.get(event_name, 0) + count
        if actor_cls is not None and hasattr(actor_cls, "charge"):
            try:
                await actor_cls.charge(event_name=event_name, count=count)
            except Exception:
                pass

    def summary(self) -> dict[str, Any]:
        total = sum(self.events.get(k, 0) * v for k, v in PPE_RATES_USD.items())
        return {"events": dict(self.events), "total_estimated_usd": round(total, 6)}


async def process_input(actor_input: dict[str, Any], *, actor_cls: Any = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    billing = _LocalBillingTracker()
    await billing.charge("apify-actor-start", 1, actor_cls=actor_cls)

    urls = [str(u).strip() for u in (actor_input.get("urls") or []) if str(u).strip()]
    inline_docs = actor_input.get("inlineDocuments") or []
    include_tables = bool(actor_input.get("includeTables", True))
    include_page_markers = bool(actor_input.get("includePageMarkers", True))
    extract_frontmatter = bool(actor_input.get("extractFrontmatter", True))
    chunk_size = int(actor_input.get("chunkSize") or 0)
    chunk_overlap = int(actor_input.get("chunkOverlap") or 120)
    max_pages_raw = int(actor_input.get("maxPagesPerDoc") or 0)
    max_pages = max_pages_raw if max_pages_raw > 0 else None

    results: list[dict[str, Any]] = []

    for url in urls:
        try:
            res = extract_document(
                url=url,
                include_tables=include_tables,
                include_page_markers=include_page_markers,
                extract_frontmatter=extract_frontmatter,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                max_pages=max_pages,
            )
            item = {"url": url, "status": "ok", **res.to_dict()}
            await billing.charge("page-extracted", int(res.metadata.get("processed_pages") or 1), actor_cls=actor_cls)
            await billing.charge("table-extracted", int(res.metadata.get("table_count") or 0), actor_cls=actor_cls)
        except Exception as exc:
            item = {"url": url, "status": "error", "error": f"{type(exc).__name__}: {exc}"}
        results.append(item)

    for idx, doc in enumerate(inline_docs, start=1):
        if not isinstance(doc, dict):
            continue
        fname = str(doc.get("filename") or f"inline_{idx}")
        try:
            raw_bytes = base64.b64decode(doc["base64"]) if doc.get("base64") else None
            html_text = str(doc.get("html") or "")
            res = extract_document(
                data=raw_bytes,
                filename=fname,
                html_text=html_text,
                include_tables=include_tables,
                include_page_markers=include_page_markers,
                extract_frontmatter=extract_frontmatter,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                max_pages=max_pages,
            )
            item = {"url": f"inline://{fname}", "status": "ok", **res.to_dict()}
            await billing.charge("page-extracted", int(res.metadata.get("processed_pages") or 1), actor_cls=actor_cls)
            await billing.charge("table-extracted", int(res.metadata.get("table_count") or 0), actor_cls=actor_cls)
        except Exception as exc:
            item = {"url": f"inline://{fname}", "status": "error", "error": f"{type(exc).__name__}: {exc}"}
        results.append(item)

    return results, billing.summary()


async def main() -> None:
    local_input = os.environ.get("LOCAL_INPUT_JSON")
    if local_input:
        actor_input = json.loads(local_input)
        results, billing = await process_input(actor_input)
        out_path = os.environ.get("LOCAL_OUTPUT_PATH")
        if out_path:
            Path(out_path).write_text(
                "\n".join(json.dumps(r, ensure_ascii=False) for r in results) + ("\n" if results else ""),
                encoding="utf-8",
            )
        print(json.dumps({"items": len(results), "billing": billing}, ensure_ascii=False))
        return

    from apify import Actor

    async with Actor:
        actor_input = await Actor.get_input() or {}
        results, billing = await process_input(actor_input, actor_cls=Actor)
        for item in results:
            await Actor.push_data(item)
        await Actor.set_value("BILLING_SUMMARY", billing)
