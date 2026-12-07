# DocMD Pro — PDF, DOCX, XLSX, CSV & Web to LLM-Ready Markdown + Structured Tables API

Convert multi-column **PDFs**, **Word (.docx)**, **Excel (.xlsx)**, **CSV**, and **Web pages** into clean, RAG-ready Markdown with **structured table JSON**, **per-page citation anchors (`<!-- page:N -->`)**, **automatic RAG chunking**, and **scanned-page OCR alerts** — in a single zero-GPU, zero-proxy API call (and native **Apify MCP Server** for Claude, Cursor, and n8n).

---

## Why Choose DocMD Pro?

| Feature | Generic PDF Extractors | Heavy GPU Parsers | **DocMD Pro** |
| :--- | :---: | :---: | :---: |
| Multi-column PDF reading order reconstruction | Often scrambled | Slow / GPU-heavy | **Fast pure-CPU column reflow** |
| Structured Table Extraction (Markdown + 2D JSON) | Text-only | Partial | **Full headers + rows + GFM Markdown** |
| Per-page RAG Citations (`page_start` / `page_end`) | Missing | Manual | **Built-in `<!-- page:N -->` & chunker** |
| Scanned / Image-Only Page Detection (`needs_ocr`) | Silent empty output | N/A | **Explicit `scanned_pages[]` alert** |
| Multi-format (PDF + DOCX + XLSX + CSV + HTML) | PDF only | PDF only | **All 5 formats in 1 unified schema** |
| Transparent Pay-Per-Event Pricing | `$0.005+` start + high per-page | High compute cost | **`$0.001` start + `$0.0005/page` + `$0.0005/table` (Launch Promo)** |

---

## Input Example

```json
{
  "urls": ["https://arxiv.org/pdf/1706.03762.pdf"],
  "includeTables": true,
  "includePageMarkers": true,
  "extractFrontmatter": true,
  "chunkSize": 1200,
  "chunkOverlap": 120
}
```

## Output Example

```json
{
  "url": "https://arxiv.org/pdf/1706.03762.pdf",
  "status": "ok",
  "metadata": {
    "source_type": "pdf",
    "title": "Attention Is All You Need",
    "page_count": 15,
    "processed_pages": 15,
    "table_count": 4,
    "scanned_pages": [],
    "needs_ocr": false,
    "chunk_count": 32,
    "extraction_ms": 420.5
  },
  "markdown": "---\ntitle: \"Attention Is All You Need\"\nsource_type: \"pdf\"\n...\n---\n\n<!-- page:1 -->\n...",
  "tables": [
    {
      "page": 6,
      "table_index": 1,
      "headers": ["Layer Type", "Complexity per Layer", "Sequential Operations"],
      "rows": [["Self-Attention", "O(n^2 d)", "O(1)"]],
      "markdown": "| Layer Type | Complexity per Layer | Sequential Operations |\n| --- | --- | --- |\n| Self-Attention | O(n^2 d) | O(1) |"
    }
  ],
  "chunks": [
    {
      "chunk_id": "c0001",
      "page_start": 1,
      "page_end": 1,
      "heading": "Abstract",
      "char_count": 1140,
      "text": "..."
    }
  ]
}
```

## Use with n8n, Make, Zapier & MCP (Claude / Cursor)

- **Apify MCP**: Add this Actor in your Apify MCP Server URL to give Claude Desktop, Cursor, or LangGraph instant document-to-Markdown parsing.
- **n8n / Make**: Call the Apify Run Sync endpoint and feed `chunks[]` directly into Pinecone, Qdrant, Supabase Vector, or Notion.
- **Local Dry Run**:
  ```bash
  LOCAL_INPUT_JSON='{"inlineDocuments":[{"filename":"demo.html","html":"<h1>Hi</h1><table><tr><th>A</th><th>B</th></tr><tr><td>1</td><td>2</td></tr></table>"}]}' \
  python -m src
  ```
