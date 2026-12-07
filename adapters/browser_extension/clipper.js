/* Clean zero-dependency DOM -> GFM Markdown & Table Clipper (injected into active tab). */
(function () {
  function cleanText(s) {
    return (s || "").replace(/\s+/g, " ").trim();
  }

  function tableToMarkdown(tbl) {
    const rows = Array.from(tbl.querySelectorAll("tr"))
      .map((tr) => Array.from(tr.querySelectorAll("th,td")).map((c) => cleanText(c.innerText).replace(/\|/g, "\\|")))
      .filter((r) => r.length && r.some(Boolean));
    if (!rows.length) return "";
    const width = Math.max(...rows.map((r) => r.length));
    const norm = rows.map((r) => r.concat(Array(width - r.length).fill("")));
    const head = "| " + norm[0].join(" | ") + " |";
    const sep = "| " + Array(width).fill("---").join(" | ") + " |";
    const body = norm.slice(1).map((r) => "| " + r.join(" | ") + " |");
    return [head, sep, ...body].join("\n");
  }

  function walk(node, opts) {
    if (!node) return "";
    if (node.nodeType === Node.TEXT_NODE) return node.textContent || "";
    if (node.nodeType !== Node.ELEMENT_NODE) return "";
    const tag = node.tagName.toLowerCase();
    if (["script", "style", "noscript", "svg", "nav", "footer", "aside", "iframe"].includes(tag)) return "";
    if (tag === "table") return opts.includeTables ? "\n\n" + tableToMarkdown(node) + "\n\n" : "";
    if (tag === "pre") return "\n\n```\n" + (node.innerText || "").trim() + "\n```\n\n";
    if (tag === "code") return "`" + cleanText(node.innerText) + "`";
    if (tag === "a") {
      const text = cleanText(node.innerText);
      const href = node.getAttribute("href");
      if (!text) return "";
      try {
        const abs = new URL(href, location.href).href;
        return `[${text}](${abs})`;
      } catch {
        return text;
      }
    }
    const inner = Array.from(node.childNodes).map((c) => walk(c, opts)).join("");
    if (/^h[1-6]$/.test(tag)) return `\n\n${"#".repeat(Number(tag[1]))} ${cleanText(inner)}\n\n`;
    if (tag === "li") return `\n- ${cleanText(inner)}`;
    if (tag === "blockquote") return "\n\n> " + cleanText(inner) + "\n\n";
    if (["p", "div", "section", "article", "ul", "ol"].includes(tag)) return `\n\n${inner.trim()}\n\n`;
    return inner;
  }

  window.__docmdProClip = function (opts) {
    const root = document.querySelector("article, main") || document.body;
    const title = cleanText(document.title) || location.hostname;
    const body = walk(root, opts).replace(/\n{3,}/g, "\n\n").trim();
    const tableCount = root.querySelectorAll("table").length;
    const fm = opts.frontmatter
      ? `---\ntitle: "${title.replace(/"/g, '\\"')}"\nsource_url: "${location.href}"\nclipped_at: "${new Date().toISOString()}"\ntable_count: ${tableCount}\n---\n\n`
      : "";
    return { title, url: location.href, tableCount, markdown: fm + body };
  };
})();
