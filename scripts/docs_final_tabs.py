"""Regenerate docs/final/03_tong_the/*.md from docs/final/VERDICT_tong_the.html (one Markdown file per tab).

The HTML page is the source; edit it, then run:  python scripts/docs_final_tabs.py   (needs pandoc and beautifulsoup4)
"""
import re
import subprocess
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "docs" / "final"
OUT = FINAL / "03_tong_the"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    soup = BeautifulSoup((FINAL / "VERDICT_tong_the.html").read_text(encoding="utf-8"), "html.parser")
    for i, sec in enumerate(soup.select("section.tab"), 1):
        for inp in sec.select("input[type=checkbox]"):
            inp.replace_with("[ ] ")
        for pre in sec.select("pre.mermaid"):
            new = soup.new_tag("pre")
            code = soup.new_tag("code", attrs={"class": "language-mermaid"})
            code.string = pre.get_text()
            new.append(code)
            pre.replace_with(new)
        md = subprocess.run(["pandoc", "-f", "html", "-t", "gfm", "--wrap=none"], input=str(sec), capture_output=True,
                            text=True, encoding="utf-8", check=True).stdout
        md = md.replace("\\[ \\]", "[ ]").replace("``` mermaid", "```mermaid")
        md = re.sub(r"^<section[^>]*>\s*|\s*</section>\s*$", "", md.strip()) + "\n"
        header = (f"<!-- Sinh tự động từ docs/final/VERDICT_tong_the.html (tab {i}). "
                  "Sửa ở file HTML rồi chạy lại scripts/docs_final_tabs.py. -->\n\n")
        (OUT / f"{i:02d}_{sec['id']}.md").write_bytes((header + md).encode("utf-8"))
        print(f"{i:02d}_{sec['id']}.md")


if __name__ == "__main__":
    main()
