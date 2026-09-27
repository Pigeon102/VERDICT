"""Which detector classes are not yet mapped to a QCVN code in the ontology? (Person A, ontology v0.1)

    python scripts/ontology_class_coverage.py            # print the table
    python scripts/ontology_class_coverage.py --todo     # only unmapped classes

Detector classes come from the E1 dataset config (82 classes). A class is mapped
when some entry lists it in `detector_classes`. Also lists entries that have no
detector class (the detector can never propose them) and entries still unverified.
Writes ontology/build/class_coverage.md.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verdict.ontology.loader import load_ontology  # noqa: E402
from verdict.utils.config import load_yaml, project_paths  # noqa: E402

E1_NAMES = ROOT / "traffic-sign-dath-backup" / "configs" / "vn_bbox_data.yaml"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--todo", action="store_true", help="only show unmapped classes")
    ap.add_argument("--names", default=str(E1_NAMES), help="YOLO data.yaml with the detector class names")
    args = ap.parse_args()

    paths = project_paths()
    onto = load_ontology(paths["ontology"])
    names = load_yaml(args.names)["names"]
    cmap = onto.class_map()
    rows = [(i, n, cmap.get(n, "")) for i, n in sorted(names.items())]
    mapped = sum(1 for r in rows if r[2])
    lines = [f"# Detector class coverage: {mapped}/{len(rows)} classes mapped", "",
             "| id | detector class | QCVN code |", "| --- | --- | --- |"]
    lines += [f"| {i} | {n} | {c or '**TODO**'} |" for i, n, c in rows if not (args.todo and c)]
    no_cls = [c for c in onto.main_codes() if not onto.entries[c].get("detector_classes")]
    unknown = sorted(set(cmap) - set(names.values()))
    lines += ["", f"Entries without detector_classes: {', '.join(no_cls) or 'none'}",
              f"detector_classes not in the dataset (typo?): {', '.join(unknown) or 'none'}",
              f"Unverified entries: {', '.join(onto.unverified()) or 'none'}"]
    text = "\n".join(lines) + "\n"
    out = paths["ontology_build"] / "class_coverage.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(text)
    print(f"-> {out}")


if __name__ == "__main__":
    main()
