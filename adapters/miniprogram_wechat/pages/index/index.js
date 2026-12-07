Page({
  data: {
    inputText: "",
    outputText: "",
    sourceType: "-",
    tableCount: 0,
    chunkCount: 0
  },
  onInput(e) {
    this.setData({ inputText: e.detail.value });
  },
  onDemo() {
    this.setData({
      inputText: "姓名,部门,费用(元)\n张三,研发部,320\n李四,设计部,180"
    });
    this.onConvert();
  },
  onConvert() {
    const raw = (this.data.inputText || "").trim();
    if (!raw) return wx.showToast({ title: "请先输入内容", icon: "none" });
    const lines = raw.split(/\r?\n/).filter(Boolean);
    let md = raw;
    let sourceType = "TEXT";
    let tableCount = 0;
    const sep = raw.indexOf("\t") >= 0 ? "\t" : (raw.indexOf(",") >= 0 ? "," : "");
    if (sep && lines.length >= 2 && lines[0].split(sep).length >= 2) {
      sourceType = "CSV";
      tableCount = 1;
      const rows = lines.map(l => l.split(sep).map(c => c.trim().replace(/\|/g, "\\|")));
      const w = Math.max(...rows.map(r => r.length));
      const norm = rows.map(r => r.concat(Array(w - r.length).fill("")));
      md = [
        "| " + norm[0].join(" | ") + " |",
        "| " + Array(w).fill("---").join(" | ") + " |",
        ...norm.slice(1).map(r => "| " + r.join(" | ") + " |")
      ].join("\n");
    }
    const chunkCount = Math.max(1, Math.ceil(md.length / 600));
    const outputText = `---\nsource_type: "${sourceType}"\ntable_count: ${tableCount}\n---\n\n<!-- page:1 -->\n\n${md}`;
    this.setData({ outputText, sourceType, tableCount, chunkCount });
  },
  onCopy() {
    if (!this.data.outputText) return;
    wx.setClipboardData({ data: this.data.outputText });
  }
});
