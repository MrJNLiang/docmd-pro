"""DocMD Pro Offline Batch CLI — ready for Gumroad ($15) & Afdian (¥39) auto-delivery with Free/Pro license gate."""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

_CORE_PARENT = Path(__file__).resolve().parent.parent.parent / "core"
if str(_CORE_PARENT) not in sys.path:
    sys.path.insert(0, str(_CORE_PARENT))

from docmd_core import (  # noqa: E402
    extract_document,
    generate_license_key,
    verify_license_key,
)

SUPPORTED_EXTS = {".pdf", ".docx", ".xlsx", ".xlsm", ".csv", ".tsv", ".html", ".htm"}


def run_batch(
    inputs: list[Path],
    out_dir: Path,
    *,
    license_key: str | None = None,
    include_tables: bool = True,
    chunk_size: int = 0,
    make_zip: bool = False,
) -> dict[str, Any]:
    lic = verify_license_key(license_key)
    files: list[Path] = []
    for p in inputs:
        if p.is_dir():
            files.extend(sorted(f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in SUPPORTED_EXTS))
        elif p.is_file():
            files.append(p)
    if not files:
        raise FileNotFoundError("No supported documents found (.pdf, .docx, .xlsx, .csv, .html).")

    skipped_by_free_limit = 0
    if lic.max_batch_files is not None and len(files) > lic.max_batch_files:
        skipped_by_free_limit = len(files) - lic.max_batch_files
        files = files[: lic.max_batch_files]

    out_dir.mkdir(parents=True, exist_ok=True)
    manifest: list[dict[str, Any]] = []
    written: list[Path] = []

    for fpath in files:
        res = extract_document(
            data=fpath.read_bytes(),
            filename=fpath.name,
            include_tables=include_tables,
            include_page_markers=True,
            extract_frontmatter=True,
            chunk_size=chunk_size,
            max_pages=lic.max_pages,
        )
        stem = fpath.stem
        md_file = out_dir / f"{stem}.md"
        md_file.write_text(res.markdown, encoding="utf-8")
        written.append(md_file)

        if lic.valid and res.tables:
            tbl_file = out_dir / f"{stem}.tables.json"
            tbl_file.write_text(json.dumps(res.tables, ensure_ascii=False, indent=2), encoding="utf-8")
            written.append(tbl_file)
        if lic.valid and res.chunks:
            chunk_file = out_dir / f"{stem}.chunks.jsonl"
            chunk_file.write_text(
                "\n".join(json.dumps(c, ensure_ascii=False) for c in res.chunks) + "\n",
                encoding="utf-8",
            )
            written.append(chunk_file)

        manifest.append({"file": str(fpath), "markdown_out": str(md_file), **res.metadata})

    manifest_path = out_dir / "manifest.json"
    summary: dict[str, Any] = {
        "license_tier": lic.tier,
        "license_valid": lic.valid,
        "license_message": lic.message,
        "processed_files": len(manifest),
        "skipped_by_free_limit": skipped_by_free_limit,
        "documents": manifest,
    }
    manifest_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    written.append(manifest_path)

    if make_zip:
        if not lic.valid:
            summary["zip_skipped"] = "ZIP bundle export requires a DocMD Pro license key."
        else:
            zip_path = out_dir / "docmd_pro_bundle.zip"
            with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for wf in written:
                    zf.write(wf, arcname=wf.name)
            summary["zip_path"] = str(zip_path)
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="docmd-pro", description="DocMD Pro Offline Batch Document -> LLM Markdown")
    parser.add_argument("inputs", nargs="*", help="Files or directories to convert")
    parser.add_argument("--out", default="docmd_output", help="Output directory")
    parser.add_argument("--license", default="", help="Pro license key (DOCMD-PRO-...)")
    parser.add_argument("--chunk-size", type=int, default=0, help="RAG chunk size (Pro exports .chunks.jsonl)")
    parser.add_argument("--no-tables", action="store_true")
    parser.add_argument("--zip", action="store_true", help="Bundle outputs into ZIP (Pro)")
    parser.add_argument("--issue-key", help="Seller utility: issue a signed Pro license key for a buyer ID")
    args = parser.parse_args(argv)

    if args.issue_key:
        print(generate_license_key(args.issue_key))
        return 0
    if not args.inputs:
        parser.error("Provide at least one file/directory or --issue-key")
    summary = run_batch(
        [Path(x) for x in args.inputs],
        Path(args.out),
        license_key=args.license,
        include_tables=not args.no_tables,
        chunk_size=args.chunk_size,
        make_zip=args.zip,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
