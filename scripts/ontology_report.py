"""Generate the ontology report (docs/ontology_report.md) from ontology/ and asp/tests/.

    python scripts/ontology_report.py                                   # make ontology-report
    python scripts/ontology_report.py --scope-manifest results/scope_filter_roadbuddy/scope_video_manifest.json

Every table comes from the YAML entries, ontology/unmapped.yaml and the ASP scenario files, so the
report stays in sync with the ontology: edit an entry, re-run, commit the new report. With clingo
installed the ASP scenarios are also executed and their pass/fail status is shown.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verdict.ontology.loader import Ontology, load_ontology  # noqa: E402
from verdict.utils.config import load_yaml  # noqa: E402

GROUP_VI = {"prohibition": "Cấm (P)", "end_prohibition": "Hết cấm (DP)", "mandatory": "Hiệu lệnh (R)",
            "warning": "Nguy hiểm (W)", "information": "Chỉ dẫn (I)", "supplement": "Biển phụ (S)"}
OBS_VI = {"observable": "Quan sát được từ camera", "estimable_with_uncertainty": "Ước lượng được, có bất định",
          "not_observable": "Không kiểm chứng được từ camera (luôn abstain)"}
E1_NAMES = ROOT / "traffic-sign-dath-backup" / "configs" / "vn_bbox_data.yaml"


def cite(e: Dict) -> str:
    s = e.get("source")
    if not isinstance(s, dict):
        return "**chưa có**"
    pages = ", ".join(str(p) for p in s.get("pages", []))
    return f"{', '.join(s.get('clauses', []))} (tr. {pages})"


def ok(e: Dict) -> str:
    return "✅" if e.get("verified") else "☐"


def md_table(header: List[str], rows: List[List[str]]) -> List[str]:
    out = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    out += ["| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in rows]
    return out


def asp_cases() -> List[Dict]:
    cases = []
    for folder, kind in ((ROOT / "asp" / "tests" / "legal", "legal"), (ROOT / "asp" / "tests" / "cases", "rule")):
        for f in sorted(folder.glob("*.lp")):
            text = f.read_text(encoding="utf-8")
            first = next((l[1:].strip() for l in text.splitlines() if l.startswith("%")), "")
            clause = re.search(r"% clause:\s*(.+)", text)
            cases.append({"file": f, "kind": kind, "title": clause.group(1) if clause else first,
                          "expect": re.findall(r"% expect:\s*(.+)", text),
                          "expect_not": re.findall(r"% expect_not:\s*(.+)", text)})
    return cases


def run_cases(cases: List[Dict]) -> Optional[Dict[str, bool]]:
    try:
        import clingo  # noqa: F401
    except ImportError:
        return None
    from verdict.ontology.compiler import build
    from verdict.reasoning.asp_runner import solve
    import tempfile

    rules = [ROOT / "asp" / "zone.lp", ROOT / "asp" / "priority.lp"]
    with tempfile.TemporaryDirectory() as tmp:
        facts = build(ROOT / "ontology", tmp)["facts"]
        res = {}
        for c in cases:
            progs = rules + ([facts] if c["kind"] == "legal" else []) + [c["file"]]
            model = set(solve(progs, []))
            res[c["file"].name] = all(e in model for e in c["expect"]) and not any(e in model for e in c["expect_not"])
    return res


def build_report(onto: Ontology, scope_manifest: Optional[Path]) -> str:
    ent = onto.entries
    mains, supps = onto.main_codes(), onto.supplement_codes()
    names = list(load_yaml(E1_NAMES)["names"].values())
    unm = load_yaml(ROOT / "ontology" / "unmapped.yaml")
    cmap = onto.class_map()
    cases = asp_cases()
    results = run_cases(cases)
    n_ver = sum(bool(e.get("verified")) for e in ent.values())
    out: List[str] = [
        "# Báo cáo ontology QCVN 41:2024",
        "",
        f"> Sinh tự động bởi `scripts/ontology_report.py` từ `ontology/` (schema v{onto.schema.get('version')}). "
        "Không sửa tay; sửa entry rồi chạy lại (`make ontology-report`); CI kiểm file này khớp với ontology. "
        "Thiết kế và lý do: [05_thiet_ke_ontology.md](05_thiet_ke_ontology.md).",
        "",
        f"**Trạng thái đối chiếu:** {n_ver}/{len(ent)} mục đã được Người A đối chiếu với văn bản gốc (`verified: true`). "
        "Mục chưa đối chiếu là **bản nháp có trích dẫn**, chưa dùng làm căn cứ cuối.",
        "",
        "## 1. Tóm tắt",
        "",
    ]
    by_group = Counter(ent[c]["group"] for c in ent)
    rows = [[GROUP_VI.get(g, g), n] for g, n in sorted(by_group.items(), key=lambda x: -x[1])]
    out += md_table(["Nhóm", "Số mục"], rows)
    n_legal = sum(c["kind"] == "legal" for c in cases)
    passed = "chưa chạy (thiếu clingo)" if results is None else f"{sum(results.values())}/{len(results)} pass"
    out += ["", *md_table(["Chỉ số", "Giá trị"], [
        ["Biển chính / biển phụ", f"{len(mains)} / {len(supps)}"],
        ["Lớp detector (E1, 82 lớp) có mã QCVN", f"{len(cmap)}/{len(names)}"],
        ["Lớp cần tra mã / ngoài phạm vi M1 / không phải biển",
         f"{len(unm['needs_code'])} / {len(unm['out_of_scope_m1'])} / {len(unm['not_a_sign'])}"],
        ["Tình huống ASP (theo luật / theo rule)", f"{n_legal} / {len(cases) - n_legal}"],
        ["Kết quả chạy tình huống ASP", passed],
        ["Câu hỏi mở cho Người A", sum(len(v) for v in onto.review_notes().values())],
        ["Ánh xạ lớp → mã còn là nháp", sum(e.get("class_mapping") == "draft" for e in ent.values())],
    ])]

    # clauses
    by_clause: Dict[str, List[str]] = defaultdict(list)
    for c, e in ent.items():
        if isinstance(e.get("source"), dict):
            for cl in e["source"]["clauses"]:
                by_clause[cl].append(c)
    out += ["", "## 2. Điều khoản được mã hoá", "",
            "Văn bản gốc: Thông tư 51/2024/TT-BGTVT kèm QCVN 41:2024/BGTVT ([docs/refs/](refs/README.md)).", ""]
    rows = [[cl, ", ".join(sorted(v))] for cl, v in sorted(by_clause.items(), key=lambda x: _clause_key(x[0]))]
    out += md_table(["Điều / mục", "Mục ontology dựa vào"], rows)

    # extent kinds
    out += ["", "## 3. Phạm vi hiệu lực theo loại (tầng 4)", ""]
    kinds: Dict[str, List[str]] = defaultdict(list)
    for c in mains:
        kinds[onto.extent_kind(c)].append(c)
    desc = {k: (v or {}).get("description", "") for k, v in onto.schema.get("extent_kinds", {}).items()}
    out += md_table(["Loại hiệu lực", "Nghĩa (schema.yaml)", "Biển"],
                    [[k, desc.get(k, ""), ", ".join(v)] for k, v in sorted(kinds.items())])

    # main signs
    out += ["", "## 4. Danh mục biển chính", ""]
    rows = []
    for c in mains:
        e = ent[c]
        ends = ", ".join(onto.ends_at(c)) or "—"
        other = e["extent"].get("ends_at_other")
        if other:
            ends += " (+ " + "; ".join(other) + ")"
        rows.append([c, e["name"], GROUP_VI.get(e["group"], e["group"]), onto.extent_kind(c), ends,
                     ", ".join(e.get("detector_classes") or []) or "—", cite(e), ok(e)])
    out += md_table(["Mã", "Tên", "Nhóm", "Hiệu lực", "Kết thúc tại", "Lớp detector", "Căn cứ", "Đã kiểm"], rows)

    # termination matrix
    ev_cols = [t for t in onto.event_types(terminating_only=True) if t != "video_end"]
    zone_signs = [c for c in mains if onto.ends_at(c)]
    out += ["", "## 5. Ma trận kết thúc zone", "",
            "Ô ✓: sự kiện ở cột kết thúc được biển ở hàng. `minor_access` (giao với ngõ, hẻm, lối vào cơ quan) "
            "không bao giờ kết thúc lệnh cấm (Điều 26.9), nên không có cột.", ""]
    rows = [[c] + ["✓" if t in onto.ends_at(c) else "" for t in ev_cols] for c in zone_signs]
    out += md_table(["Biển"] + ev_cols, rows)
    out += ["", *md_table(["Biển kết thúc", "Chấm dứt hiệu lực của", "Căn cứ"],
                          [[c, ", ".join(onto.terminates(c)), cite(ent[c])] for c in mains if onto.terminates(c)])]

    # supplements
    out += ["", "## 6. Biển phụ (tầng 3)", ""]
    allowed: Dict[str, List[str]] = defaultdict(list)
    for c in mains:
        for s in onto.supplements_allowed(c):
            allowed[s].append(c)
    rows = [[s, ent[s]["name"], ent[s]["modifies"], ent[s]["value"]["type"], ent[s]["read_by"],
             len(allowed[s]), cite(ent[s]), ok(ent[s])] for s in supps]
    out += md_table(["Mã", "Tên", "Sửa trường", "Kiểu giá trị", "Đọc bằng", "Số biển chính dùng", "Căn cứ", "Đã kiểm"], rows)

    # observability
    out += ["", "## 7. Khả năng kiểm chứng từ camera hành trình", "",
            "Kết quả riêng của ontology: quy định nào kiểm được bằng video RGB, quy định nào hệ thống luôn phải abstain.", ""]
    obs: Dict[str, List[str]] = defaultdict(list)
    for c in mains:
        if ent[c]["group"] in ("prohibition", "mandatory") and onto.extent_kind(c) != "marker":
            obs[(ent[c].get("observability") or {}).get("action", "?")].append(c)
    out += md_table(["Mức", "Nghĩa", "Số biển", "Biển"],
                    [[k, OBS_VI.get(k, k), len(v), ", ".join(v)] for k, v in obs.items()])

    # detector coverage
    out += ["", "## 8. Phủ lớp detector", ""]
    rows = [[n, cmap.get(n, "")] for n in names if n in cmap]
    out += [f"**{len(rows)}/{len(names)}** lớp có mã QCVN.", "", *md_table(["Lớp detector", "Mã"], rows)]
    out += ["", "Lớp cần tra mã (`ontology/unmapped.yaml`, Người A quyết định):", ""]
    out += md_table(["Lớp", "Nhóm đoán", "Mã ứng viên", "Ghi chú"],
                    [[n, v.get("group_guess", ""), ", ".join(v.get("candidates") or []) or "—", v.get("note", "")]
                     for n, v in unm["needs_code"].items()])
    out += ["", f"Ngoài phạm vi M1 (biển không có zone): {', '.join(unm['out_of_scope_m1'])}.",
            f"Không phải biển QCVN 41 (đèn, xử lý ở module riêng): {', '.join(unm['not_a_sign'])}."]

    # data frequency
    out += ["", "## 9. Tần suất trên dữ liệu thật", ""]
    if scope_manifest and scope_manifest.exists():
        rows_m = json.loads(scope_manifest.read_text(encoding="utf-8"))
        cnt = Counter(code for r in rows_m for code in r.get("matched_codes", []))
        out += [f"Nguồn: `{scope_manifest.as_posix()}` ({len(rows_m)} video có biển trong phạm vi).", "",
                *md_table(["Mã", "Số video"], [[c, n] for c, n in cnt.most_common()])]
    else:
        out += ["Chưa có file kết quả lọc; chạy `scripts/scope_filter_roadbuddy.py` rồi truyền "
                "`--scope-manifest`. Kết quả gần nhất ghi trong "
                "[02_nhat_ky_thi_nghiem.md](02_nhat_ky_thi_nghiem.md#lọc-roadbuddy-theo-scope-ontology-27092026)."]

    # ASP
    out += ["", "## 10. Kiểm chứng bằng ASP", "",
            "`legal/` chạy cùng fact biên dịch từ ontology nên hỏng nếu ontology sai luật; `cases/` kiểm rule "
            "`zone.lp` và `priority.lp` với fact tự khai.", ""]
    rows = []
    for c in cases:
        st = "—" if results is None else ("✅" if results.get(c["file"].name) else "❌")
        rows.append([c["kind"], c["file"].stem, c["title"], "; ".join(c["expect"]), st])
    out += md_table(["Loại", "Tình huống", "Căn cứ / mô tả", "Kỳ vọng", "Kết quả"], rows)

    # open questions
    out += ["", "## 11. Câu hỏi mở cho Người A", "",
            "Lấy từ trường `review_notes` của từng entry. Trả lời xong thì sửa entry, xoá ghi chú, đổi `verified: true`.", ""]
    for c, notes in onto.review_notes().items():
        out.append(f"- **{c}**")
        out += [f"  - {n}" for n in notes]
    drafts = sorted(c for c, e in ent.items() if e.get("class_mapping") == "draft")
    if drafts:
        out += ["", f"- **Ánh xạ lớp detector → mã đang là nháp** (đoán theo tên lớp), cần xem ảnh mẫu của lớp: "
                    f"{', '.join(drafts)}."]

    out += ["", "## 12. Giới hạn hiện tại", "",
            f"- {len(ent) - n_ver} mục chưa được đối chiếu thủ công; trích dẫn do bản nháp tự động soạn từ văn bản.",
            "- Nhóm biển nguy hiểm (W) và chỉ dẫn (I) chưa đưa vào vì không tạo zone trong M1.",
            "- Giới hạn tốc độ mặc định khi hết biển (Luật Trật tự, an toàn giao thông đường bộ) chưa mã hoá.",
            "- `same_family_sign` (biển cùng họ thay biển cũ) là giả định mô hình, chưa có điều khoản trực tiếp.",
            ""]
    return "\n".join(out)


def _clause_key(c: str):
    m = re.match(r"([A-Z]?)\.?(\d+)?(.*)", c)
    letter = m.group(1) or ""
    num = int(m.group(2)) if m.group(2) else 0
    return (letter != "", letter, num, m.group(3))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "docs" / "ontology_report.md"))
    ap.add_argument("--scope-manifest", default=None)
    ap.add_argument("--check", action="store_true", help="fail if --out differs from a fresh report (CI)")
    args = ap.parse_args()
    try:
        import clingo  # noqa: F401
    except ImportError:
        print("WARNING: clingo not installed; ASP scenarios are not run and the report will differ from CI's "
              "(pip install -e '.[dev]')", file=sys.stderr)
    onto = load_ontology(ROOT / "ontology")
    text = build_report(onto, Path(args.scope_manifest) if args.scope_manifest else None)
    out = Path(args.out)
    if args.check:
        if not out.exists() or out.read_text(encoding="utf-8") != text:
            print(f"stale: {out} -> run `make ontology-report` (with clingo installed) and commit it")
            sys.exit(1)
        print("ontology report up to date")
        return
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"-> {out}")


if __name__ == "__main__":
    main()
