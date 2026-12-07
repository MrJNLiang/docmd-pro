# DocMD Pro — PDF, Office & Web to LLM Markdown + Tables + RAG Chunks

> **MIT / BSD-3-Clause / Apache-2.0 stack (Zero AGPL/GPL dependencies · Offline-capable · 1 Core → 10 Platforms)**
>
> - **Live Zero-Install WebApp**: https://mrjnliang.github.io/docmd-pro/
> - **Live Cloud API (Apify Store)**: https://apify.com/linberingo2233/docmd-pro-pdf-markdown-extractor
> - **Coze AI Agent**: https://www.coze.com/store/agent/7716606928990044213?bot_id=true
> - **Full Multi-Platform Bundle ZIP**: https://github.com/MrJNLiang/docmd-pro/archive/refs/heads/main.zip

Convert multi-column PDFs, Word (`.docx`), Excel (`.xlsx`), CSV, and HTML web pages into clean LLM-ready Markdown with structured JSON tables, `<!-- page:N -->` RAG citation chunks, and scanned-page `needs_ocr` detection. Includes Python CLI, FastAPI + Docker server, standalone MCP Server (Claude Desktop / Cursor), n8n RAG workflow JSON, Chrome/Edge/Firefox MV3 extension, Apify Actor, and offline HTML WebApp.

---

# DocMD Pro —「1 核 10 端」全球 + 国内多平台冷启动交付包

基于 100% 宽松商用许可栈（`MIT` / `BSD-3-Clause` / `Apache-2.0`，零 AGPL/GPL）打造的 **PDF（双栏+表格）/ DOCX / XLSX / CSV / 网页 → LLM Markdown + 结构化表格 JSON + 逐页溯源 RAG 分块** 核心引擎与多平台发布矩阵。

完整商业论证与许可审计见 [specs/docmd-pro.md](./specs/docmd-pro.md)。

## 目录结构与冷启动定价（免费冲量 / 超低价破冰）

| 层级 | 目录 / 交付包 | 目标变现平台 | 冷启动定价策略 |
| :--- | :--- | :--- | :--- |
| **Core 核心** | `core/docmd_core/` | 全平台唯一事实源（抽取 + RAG 分块 + 离线授权校验） | - |
| **Adapter 1** | `apify_actor/ # docmd-pro-actor/` | **Apify Store + Paid MCP** | 超低价 PPE：`$0.001` 起 + `$0.0005/页` + `$0.0005/表` |
| **Adapter 2** | `adapters/workbuddy_skill/` + `dist/docmd-pro-workbuddy-skill.zip` | **WorkBuddy 开放平台（腾讯）** | **Skill #1 免费 (`¥0`)**，过审解锁 Skill #2/#3 付费资格 |
| **Adapter 3** | `adapters/mcp_server/` + `dist/docmd-pro-mcp-server.zip` | **GitHub + Smithery + ClawHub + MCP.so** | 开源免费引流 + 导流 Pro 离线与云端 API |
| **Adapter 4** | `adapters/vibex_webapp/index.html` | **RunningHub / VibeX** | 零后端免费离线网页版，导流 Pro |
| **Adapter 5** | `adapters/api_server/` + `openapi.yaml` | **RapidAPI Hub + 阿里云/腾讯云 API 市场** | 免费 200 次/月 + `$1.99/月` 超低价入门 |
| **Adapter 6** | `adapters/coze_dify/` | **Coze（扣子国际/国内）+ Dify** | 免费插件冲调用量 + 配套工作流 |
| **Adapter 7** | `adapters/gumroad_bundle/` + `dist/docmd-pro-gumroad-bundle.zip` | **Gumroad + 爱发电** | Gumroad `$0+` 随喜 / `$1` 早鸟 · 爱发电 `¥1–¥5` |
| **Adapter 8** | `adapters/miniprogram_wechat/` & `miniprogram_douyin/` | **微信小程序 (`Other`) + 抖音小程序** | 用户免费使用 + 流量主 Banner/激励广告变现 |
| **Adapter 9** | `adapters/browser_extension/` + `dist/docmd-pro-browser-ext.zip` | **Chrome / Edge / Firefox 扩展商店** | 免费核心剪藏 + Pro 激活码 |
| **Launch Kit** | `launch/LAUNCH_COPY.md` | **X / Reddit / Dev.to / GitHub / 知乎 / 掘金 / B站** | 中英文冷启动导流文案 |
