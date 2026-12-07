"use strict";

const KEY_RE = /^DOCMD-(PRO|TEAM)-[A-Z0-9]{6,16}-[A-F0-9]{12}$/;
let lastResult = null;
let isPro = false;

const $ = (id) => document.getElementById(id);

function setStatus(msg) {
  $("status").textContent = msg;
}

function updateBadge(key) {
  isPro = KEY_RE.test((key || "").trim().toUpperCase());
  const badge = $("tier-badge");
  badge.textContent = isPro ? "Pro" : "Free";
  badge.classList.toggle("pro", isPro);
}

chrome.storage?.local?.get(["docmdLicenseKey"], (data) => {
  const key = data?.docmdLicenseKey || "";
  $("license-input").value = key;
  updateBadge(key);
});

$("btn-save-key").addEventListener("click", () => {
  const key = $("license-input").value.trim().toUpperCase();
  chrome.storage?.local?.set({ docmdLicenseKey: key }, () => {
    updateBadge(key);
    setStatus(isPro ? "Pro 已激活！" : "授权码格式无效，保持免费版。");
  });
});

$("btn-clip").addEventListener("click", async () => {
  setStatus("正在提取当前网页…");
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id) return setStatus("未检测到活动标签页。");
  const opts = {
    frontmatter: $("opt-frontmatter").checked,
    includeTables: $("opt-tables").checked,
  };
  await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ["clipper.js"] });
  const [{ result }] = await chrome.scripting.executeScript({
    target: { tabId: tab.id },
    func: (o) => window.__docmdProClip(o),
    args: [opts],
  });
  lastResult = result;
  if ($("opt-chunks").checked && !isPro) {
    setStatus("提取完成（RAG 分块导出需激活 Pro 授权码，当前已输出完整 Markdown）。");
  } else {
    setStatus(`提取完成：${result.markdown.length} 字符，检测到 ${result.tableCount} 张表格。`);
  }
  $("preview").value = result.markdown;
});

$("btn-copy").addEventListener("click", async () => {
  const txt = $("preview").value;
  if (!txt) return setStatus("请先提取页面内容。");
  await navigator.clipboard.writeText(txt);
  setStatus("已复制到剪贴板。");
});

$("btn-download").addEventListener("click", () => {
  const txt = $("preview").value;
  if (!txt) return setStatus("请先提取页面内容。");
  const safe = (lastResult?.title || "clipped").replace(/[^a-zA-Z0-9\u4e00-\u9fff_-]+/g, "_").slice(0, 48);
  const blob = new Blob([txt], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${safe || "docmd"}.md`;
  a.click();
  URL.revokeObjectURL(url);
  setStatus(`已下载 ${a.download}`);
});
