#!/usr/bin/env python3
"""WorkBuddy Skill entrypoint for DocMD Pro."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
for p in (_HERE, _HERE.parent.parent / "core"):
    if (p / "docmd_core").is_dir() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

from docmd_core import extract_document  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="DocMD Pro WorkBuddy Skill")
    ap.add_argument("--file", help="Local PDF/DOCX/XLSX/CSV/HTML file path")
    ap.add_argument("--url", help="Public HTTP(S) URL")
    ap.add_argument("--chunk-size", type=int, default=0)
    ap.add_argument("--no-tables", action="store_true")
    ap.add_argument("--out-md", help="Write Markdown to path")
    ap.add_argument("--out-json", help="Write full structured JSON to path")
    args = ap.parse_args(argv)

    if not args.file and not args.url:
        ap.error("Provide --file or --url")

    data = Path(args.file).read_bytes() if args.file else None
    fname = Path(args.file).name if args.file else ""
    res = extract_document(
        data=data,
        filename=fname,
        url=args.url or "",
        include_tables=not args.no_tables,
        include_page_markers=True,
        extract_frontmatter=True,
        chunk_size=args.chunk_size,
    )
    if args.out_md:
        Path(args.out_md).write_text(res.markdown, encoding="utf-8")
    if args.out_json:
        Path(args.out_json).write_text(json.dumps(res.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    if not args.out_md and not args.out_json:
        print(res.markdown)
    else:
        print(json.dumps({"status": "ok", "metadata": res.metadata}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
