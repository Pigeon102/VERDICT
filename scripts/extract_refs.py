"""Extract the text of docs/refs/51-bgtvt-kem.pdf (QCVN 41:2024) into docs/refs/QCVN_41_2024_BGTVT.txt.

Needs `pip install pypdf`. Some pages encode spaces as NUL; they are replaced and the text is NFC-normalised
so that grep on Vietnamese words works.
"""
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    from pypdf import PdfReader

    reader = PdfReader(str(ROOT / "docs" / "refs" / "51-bgtvt-kem.pdf"))
    parts = [f"\n===== [trang {i}] =====\n" + (p.extract_text() or "") for i, p in enumerate(reader.pages, 1)]
    text = unicodedata.normalize("NFC", "".join(parts).replace("\x00", " "))
    out = ROOT / "docs" / "refs" / "QCVN_41_2024_BGTVT.txt"
    out.write_text(text, encoding="utf-8")
    print(f"{len(reader.pages)} pages -> {out}")


if __name__ == "__main__":
    main()
