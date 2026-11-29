"""Render docs/ABSTRACT.md and docs/ARCHITECTURE.md to PDFs in submission/ (needs `pip install markdown` + Playwright)."""
import subprocess
import sys
from pathlib import Path
import markdown

ROOT = Path(__file__).resolve().parents[1]
CSS = """body{font:9.6pt/1.36 'DejaVu Sans',Arial,sans-serif;margin:0;color:#111} h1{font-size:17pt;margin:0 0 6px}
h2{font-size:13pt} code,pre{font:7.8pt 'DejaVu Sans Mono',monospace} pre{background:#f4f5f7;padding:8px;white-space:pre-wrap}
table{border-collapse:collapse;font-size:9.5pt} td,th{border:1px solid #ccc;padding:3px 6px} p,li{margin:4px 0}"""
for name in ("ABSTRACT", "ARCHITECTURE", "AGENT_CARD", "CODE_REPOSITORY", "OUTPUTS", "RESULTS"):
    html = markdown.markdown((ROOT / "docs" / f"{name}.md").read_text(), extensions=["tables", "fenced_code"])
    out = ROOT / "submission" / f"{name.title().replace('_', '')}.html"
    out.write_text(f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{html}</body></html>")
js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();
for (const f of process.argv.slice(1)){await p.goto('file://'+f);await p.pdf({path:f.replace(/\\.html$/,'.pdf'),format:'A4',
margin:{top:'10mm',bottom:'10mm',left:'12mm',right:'12mm'}});}await b.close();})();"""
files = [str(p) for p in (ROOT / "submission").glob("*.html")]
subprocess.run(["node", "-e", js, *files], check=True)
for f in files:
    Path(f).unlink()
print("PDFs in", ROOT / "submission")
