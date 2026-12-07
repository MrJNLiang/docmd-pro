"""DocMD Pro Core — MIT/BSD-licensed LLM-ready Document-to-Markdown extraction engine."""

from docmd_core.chunker import chunk_pages
from docmd_core.extractor import ExtractionResult, extract_document, format_markdown_table
from docmd_core.licensing import (
    FREE_MAX_BATCH_FILES,
    FREE_MAX_PAGES,
    LicenseStatus,
    generate_license_key,
    verify_license_key,
)

__all__ = [
    "ExtractionResult",
    "FREE_MAX_BATCH_FILES",
    "FREE_MAX_PAGES",
    "LicenseStatus",
    "chunk_pages",
    "extract_document",
    "format_markdown_table",
    "generate_license_key",
    "verify_license_key",
]
