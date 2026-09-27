"""Generate the code graph of the repo: docs/codegraph.generated.md + docs/codegraph.json.

Sources of truth (nothing is written by hand here):
    - import graph   : `import verdict.*` statements in src/verdict and experiments/*/run.py (ast)
    - data flow      : verdict.pipeline.stages.STAGES (inputs / outputs of each stage)
    - module summary : first line of each module docstring
    - definitions    : top-level public classes and functions

Run after changing imports or stages:  make codegraph   (python scripts/gen_codegraph.py)
`--check` exits 1 if the committed files are stale (for CI / pre-commit).
"""
from __future__ import annotations

import argparse
import ast
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PKG = SRC / "verdict"
sys.path.insert(0, str(SRC))

from verdict.pipeline.stages import STAGES  # noqa: E402

OUT_MD = ROOT / "docs" / "codegraph.generated.md"
OUT_JSON = ROOT / "docs" / "codegraph.json"


def module_name(path: Path) -> str:
    rel = path.relative_to(SRC).with_suffix("")
    parts = list(rel.parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def scan(path: Path) -> Dict:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    doc = (ast.get_docstring(tree) or "").strip().splitlines()
    imports: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("verdict"):
            imports.add(node.module)
        elif isinstance(node, ast.Import):
            imports.update(a.name for a in node.names if a.name.startswith("verdict"))
    defs = [n.name for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and not n.name.startswith("_")]
    return {"summary": doc[0] if doc else "", "imports": sorted(imports), "defines": defs}


def collect() -> Dict[str, Dict]:
    mods: Dict[str, Dict] = {}
    for p in sorted(PKG.rglob("*.py")):
        if p.name == "__init__.py":
            continue
        mods[module_name(p)] = {"path": p.relative_to(ROOT).as_posix(), "kind": "module", **scan(p)}
    for p in sorted((ROOT / "experiments").glob("*/run.py")):
        name = f"experiments.{p.parent.name}"
        mods[name] = {"path": p.relative_to(ROOT).as_posix(), "kind": "experiment", **scan(p)}
    for m in mods.values():
        m["imports"] = [i for i in m["imports"] if i in mods]
    rev: Dict[str, List[str]] = defaultdict(list)
    for name, m in mods.items():
        for i in m["imports"]:
            rev[i].append(name)
    for name, m in mods.items():
        m["imported_by"] = sorted(rev.get(name, []))
    return mods


def sub(name: str) -> str:
    parts = name.split(".")
    return parts[1] if parts[0] in ("verdict", "experiments") else parts[0]


def label(s: str) -> str:
    """Mermaid-safe quoted label (no raw < > or quotes)."""
    return '"' + s.replace("<", "{").replace(">", "}").replace('"', "'") + '"'


def mid(s: str) -> str:
    return "n_" + "".join(c if c.isalnum() else "_" for c in s)


def package_graph(mods: Dict[str, Dict]) -> str:
    edges = set()
    for name, m in mods.items():
        if m["kind"] != "module":
            continue
        for i in m["imports"]:
            a, b = sub(name), sub(i)
            if a != b:
                edges.add((a, b))
    subs = sorted({sub(n) for n, m in mods.items() if m["kind"] == "module"})
    lines = ["```mermaid", "flowchart BT"]
    lines += [f"  {mid(s)}[{s}]" for s in subs]
    lines += [f"  {mid(a)} --> {mid(b)}" for a, b in sorted(edges)]
    lines.append("```")
    return "\n".join(lines)


def module_graph(mods: Dict[str, Dict]) -> str:
    lines = ["```mermaid", "flowchart LR"]
    groups: Dict[str, List[str]] = defaultdict(list)
    for name, m in mods.items():
        if m["kind"] == "module":
            groups[sub(name)].append(name)
    for g, names in sorted(groups.items()):
        lines.append(f"  subgraph {mid('pkg_' + g)}[{g}]")
        lines += [f"    {mid(n)}[{n.split('.')[-1]}]" for n in names]
        lines.append("  end")
    for name, m in mods.items():
        if m["kind"] != "module":
            continue
        lines += [f"  {mid(name)} --> {mid(i)}" for i in m["imports"]]
    lines.append("```")
    return "\n".join(lines)


def dataflow_graph() -> str:
    lines = ["```mermaid", "flowchart TD"]
    files: Set[str] = set()
    for st in STAGES:
        files.update(st.inputs)
        files.update(st.outputs)
    for f in sorted(files):
        lines.append(f"  {mid('f_' + f)}[/{label(f)}/]")
    for st in STAGES:
        lines.append(f"  {mid('s_' + st.name)}([\"{st.name}<br/>{st.experiment} · {st.owner} · {st.status}\"])")
        lines += [f"  {mid('f_' + i)} --> {mid('s_' + st.name)}" for i in st.inputs]
        lines += [f"  {mid('s_' + st.name)} --> {mid('f_' + o)}" for o in st.outputs]
    lines.append("```")
    return "\n".join(lines)


def render(mods: Dict[str, Dict]) -> str:
    out = [
        "# Code graph (generated)",
        "",
        "> Sinh tự động bởi `scripts/gen_codegraph.py` (`make codegraph`). **Không sửa tay.** "
        "Giải thích ngữ cảnh và quy tắc: [CODEGRAPH.md](CODEGRAPH.md).",
        "",
        "## 1. Luồng dữ liệu giữa các stage",
        "",
        "Nguồn: `src/verdict/pipeline/stages.py`. Hình thang = file trong thư mục làm việc của clip "
        "hoặc artefact ngoài; hình bo tròn = stage (thí nghiệm · người · trạng thái).",
        "",
        dataflow_graph(),
        "",
        "## 2. Phụ thuộc giữa các subpackage",
        "",
        "Mũi tên A → B nghĩa là A import B. Quy tắc tầng được kiểm bởi `tests/test_layering.py`.",
        "",
        package_graph(mods),
        "",
        "## 3. Phụ thuộc giữa các module",
        "",
        module_graph(mods),
        "",
        "## 4. Bảng module",
        "",
        "| Module | File | Mô tả | Định nghĩa | Import | Được dùng bởi |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for name, m in mods.items():
        if m["kind"] != "module":
            continue
        short = lambda xs: ", ".join(f"`{x.replace('verdict.', '')}`" for x in xs) or "—"  # noqa: E731
        defs = ", ".join(f"`{d}`" for d in m["defines"]) or "—"
        out.append(f"| `{name}` | [{Path(m['path']).name}](../{m['path']}) | {m['summary']} | {defs} "
                   f"| {short(m['imports'])} | {short(m['imported_by'])} |")
    out += ["", "## 5. Thí nghiệm → module", "", "| Thí nghiệm | Script | Dùng module |", "| --- | --- | --- |"]
    for name, m in mods.items():
        if m["kind"] == "experiment":
            used = ", ".join(f"`{x.replace('verdict.', '')}`" for x in m["imports"])
            out.append(f"| {name.split('.')[-1]} | [run.py](../{m['path']}) | {used} |")
    out += ["", "## 6. Stage", "", "| Stage | Module | Input | Output | Config | Người | Thí nghiệm | Trạng thái |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for st in STAGES:
        out.append(f"| `{st.name}` v{st.version} | `{st.module}` | {', '.join(f'`{i}`' for i in st.inputs)} "
                   f"| {', '.join(f'`{o}`' for o in st.outputs)} | `{st.config}` | {st.owner} | {st.experiment} | {st.status} |")
    return "\n".join(out) + "\n"


def as_json(mods: Dict[str, Dict]) -> str:
    data = {
        "modules": mods,
        "import_edges": [[n, i] for n, m in mods.items() for i in m["imports"]],
        "stages": [{**st.__dict__, "inputs": list(st.inputs), "outputs": list(st.outputs)} for st in STAGES],
    }
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="fail if generated files are out of date")
    args = ap.parse_args()
    mods = collect()
    md, js = render(mods), as_json(mods)
    if args.check:
        stale = [p for p, c in ((OUT_MD, md), (OUT_JSON, js))
                 if not p.exists() or p.read_text(encoding="utf-8") != c]
        if stale:
            print("stale:", *[p.relative_to(ROOT).as_posix() for p in stale])
            sys.exit(1)
        print("codegraph up to date")
        return
    for path, content in ((OUT_MD, md), (OUT_JSON, js)):
        with path.open("w", encoding="utf-8", newline="\n") as f:
            f.write(content)
    n_edges = sum(len(m["imports"]) for m in mods.values())
    print(f"{len(mods)} modules, {n_edges} import edges, {len(STAGES)} stages -> "
          f"{OUT_MD.relative_to(ROOT).as_posix()}, {OUT_JSON.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
