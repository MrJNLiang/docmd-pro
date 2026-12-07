# Coze（扣子）与 Dify 插件上架指南

## 1. 部署后端（5 分钟）
将 `../api_server/` 部署到阿里云函数计算 FC / 腾讯云 SCF / Railway / Fly.io，配置环境变量：
- `CLOUD_MARKET_SECRET=<自定义高强度密钥>`（或使用 `DOCMD_LICENSE_SECRET` 发放 Pro 密钥）

## 2. 扣子（Coze）插件商店导入
1. 进入扣子开发者后台 → **插件 → 创建插件 → 基于已有服务（JSON/YAML 导入）**；
2. 上传 `coze_dify_openapi.json`，将 `servers[0].url` 改为你的实际 HTTPS 域名；
3. 鉴权方式选择 **Header**，填入 `X-APIGW-Secret`；
4. 调试 `docmd_extract_url` 工具并通过真实 PDF 链接验收后，发布至扣子插件商店，并可配套上架「论文/财报/合同自动入库知识库」付费工作流。

## 3. Dify 自定义工具导入
1. 进入 Dify → **工具 → 自定义 → 创建自定义工具**；
2. 粘贴 `coze_dify_openapi.json` 并替换域名与鉴权 Header；
3. 在 RAG / 知识库工作流节点中直接引用 `chunks[]` 与 `tables[]` 输出，实现可追溯页码引用的问答流水线。
