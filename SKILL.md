---
name: docmd-pro-markdown-extractor
description: >-
  将多栏 PDF、Word (.docx)、Excel (.xlsx)、CSV 与公开网页一键转换为可直接喂给大模型的干净 Markdown、结构化表格 JSON 与逐页引用 RAG 分块，并自动标出扫描页（needs_ocr）。100% MIT/BSD 开源合规，纯本地零隐私上传。
version: 1.0.0
author: AlphaRadar
license: MIT
pricing: free
tags:
  - pdf
  - markdown
  - rag
  - table-extraction
  - office
  - document
---

# DocMD Pro · 智能文档转 LLM Markdown 与表格提取（免费首发版）

面向职场、科研与 AI 工作流用户的本地文档转换技能，支持 **PDF（含双栏论文/财报阅读重排与表格提取）、Word (.docx)、Excel (.xlsx)、CSV/TSV、HTML 与公开网页 URL**。

## 核心能力
1. **双栏 PDF 自动重排**：按左栏→右栏自然阅读顺序输出，解决论文和财报左右串行问题；
2. **表格双重交付**：同时生成规范 GitHub Markdown 表格与结构化 `{headers, rows}` 二维 JSON；
3. **RAG 引用可追溯**：每页自动插入 `<!-- page:N -->` 锚点，可选按字数切分输出带 `page_start` / `page_end` / `heading` 的引用分块；
4. **扫描页防坑预警**：自动识别纯图片/低字数扫描页并在元数据中标注 `scanned_pages` 与 `needs_ocr: true`。

## 使用方式

当用户提供本地文档路径（`.pdf` / `.docx` / `.xlsx` / `.csv` / `.html`）或公开 URL 并要求“转成 Markdown / 提取表格 / 做 RAG 分块”时，运行：

```bash
python run_docmd.py --file "<本地文件路径>" --chunk-size 1200 --out-json result.json
# 或解析公开链接
python run_docmd.py --url "https://example.com/article" --out-md output.md
```

## 输出说明
- `--out-md`：带 YAML Frontmatter 与 `<!-- page:N -->` 锚点的干净 Markdown；
- `--out-json`：包含 `metadata`、`pages`、`tables`、`chunks` 的完整结构化 JSON。
