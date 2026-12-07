# DocMD Pro — 多平台高转化发布文案与首发包（中英文）

## 1. 英文首发文案（Gumroad / Product Hunt / Reddit `r/n8n` & `r/LocalLLaMA` / X）

### Headline
**Stop feeding broken PDF tables and missing citations into your RAG pipeline — DocMD Pro converts multi-column PDF, DOCX, XLSX, CSV & Web pages into LLM-ready Markdown + JSON Tables (100% MIT/BSD, zero GPU).**

### Core Pain → Solution Bullets
- **Multi-column PDF reflow**: Properly reads left column then right column on 2-column academic papers & financial filings.
- **Structured Tables (`tables[]`)**: Outputs BOTH clean GitHub-Flavored Markdown tables AND structured `{headers, rows}` JSON.
- **Zero-hallucination RAG citations**: Inserts `<!-- page:N -->` markers and optional `chunks[]` with `page_start`, `page_end`, and `heading`.
- **Silent-failure guard (`needs_ocr`)**: Explicitly flags scanned/image-only pages (`scanned_pages[]`) before bad chunks pollute your vector DB.
- **Available everywhere you work**: Apify Actor + Paid MCP Server · RapidAPI · n8n Plug-and-Play Workflow (`$19`) · Offline Batch CLI (`$15`) · Chrome/Edge/Firefox Clipper Extension.

---

## 2. 中文首发文案（知乎 / 掘金 / B站 / 小红书 / 扣子 & Dify 社区）

### 标题模板
**避开 AGPL 商业版权坑！纯 MIT/BSD 开源栈打造：双栏 PDF / Word / Excel / 网页一键转 LLM Markdown + 表格 JSON + 逐页引用 RAG 分块**

### 卖点与多渠道闭环
- **解决三大痛点**：双栏论文/财报左右串行、RAG 切块丢失页码无法溯源、扫描件 PDF 静默输出空文本。
- **免费体验 + 多平台付费解锁**：
  - 开发者自动化调用 → Apify Store / RapidAPI / 阿里云与腾讯云 API 市场 / 扣子 & Dify 插件；
  - 个人与团队本地离线批处理 → 免费版支持 5 页内体验，爱发电/面包多 `¥39`（海外 Gumroad `$15`）自动发卡解锁无限页数批处理 + 表格 JSON + RAG 分块 JSONL + ZIP 打包；
  - 浏览器网页与表格剪藏 → Chrome / Edge / Firefox 扩展商店直接安装（替代已停更 4 年的 MarkDownload）。
