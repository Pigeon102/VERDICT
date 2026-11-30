"""Ontology verification (experiments/verdict/PLAN.md §9): consistent, every path useful and reachable, every rule tested,
ASP equal to an independent reference.

    python scripts/ontology_check.py [--n 5000] [--mutation]   # -> experiments/verdict/ONTOLOGY_CHECK.md + .json

O1   static consistency: loader cross-checks + dangling references, unused vocabulary, families, class map
O2a  one ASP scenario per path (code x end type, not-allowed end types, S.501 length, open, no-zone), expectation written
     from the specification; relation clauses reached by enumerating every ordered pair of main codes
O2b  which paths occur in the data: gold zone end reasons, gold relations, and the ASP models of the final test runs
O2c  which codes perception can propose (detector classes) and which end events the pipeline can observe
O3a  mutation check of zone.lp + relations.lp (scripts/asp_mutation_check.py; --mutation runs it)
O3b  differential test: N random scenarios, ASP vs verdict.ontology.reference (independent Python implementation)
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "experiments" / "verdict"))

from verdict.ontology import reference as RF  # noqa: E402
from verdict.ontology.compiler import build  # noqa: E402
from verdict.ontology.loader import load_ontology  # noqa: E402
from verdict.reasoning.asp_runner import solve  # noqa: E402

FINAL_TEST_RUNS = ["vlm_perc_text_q4b_test_v3", "hub_text_rb2_test", "hub_serial2_rb2_test", "hub_enc_rb2_test",
                   "hub_mlp_rb2_test", "hub_v3b_rb2_test", "perc_rules_cls_test"]


def o1(onto, o):
    issues, notes = [], []
    codes = set(onto.entries)
    for c in o.codes:
        for t in o.term[c]:
            if t not in codes:
                notes.append(f"{c}.terminates lists {t}, which has no entry (sign outside the modelled catalogue)")
    acts = {a for a in o.action.values() if a}
    for a, inner in o.includes.items():
        for x in [a, *inner]:
            if x not in acts:
                issues.append(f"action_includes uses action {x!r} that no entry has")
    used = set().union(*o.ends.values())
    for t, spec in (onto.schema.get("event_types") or {}).items():
        if t not in used and spec.get("terminates") is not False and t != "video_end":
            issues.append(f"event type {t!r} ends no sign (unused vocabulary)")
    fams = collections.defaultdict(list)
    for c in o.codes:
        if o.family[c]:
            fams[o.family[c]].append(c)
    for f, members in fams.items():
        if len(members) < 2 and not any("same_family_sign" in o.ends[c] for c in members):
            notes.append(f"family {f} has one member {members} and no same_family_sign end: it only matters through "
                         "param_differs between two signs of the same code")
    seen = {}
    for c in o.codes:
        for cl in onto.entries[c].get("detector_classes") or []:
            if cl in seen:
                issues.append(f"detector class {cl!r} maps to {seen[cl]} and {c}")
            seen[cl] = c
    for c in RF.IN_SCOPE:
        if c not in codes:
            issues.append(f"in-scope code {c} has no entry")
    return {"issues": issues, "notes": notes, "n_entries": len(codes), "n_main": len(o.codes)}


def o2a(o, P):
    rows, fails = collections.Counter(), []
    per_code = collections.defaultdict(lambda: [0, 0])
    for s in RF.path_scenarios(o):
        model = RF.normalise(solve(P, RF.to_facts(s["scenario"])))
        ok = all(e in model for e in s["expect"]) and not any(e in model for e in s["expect_not"])
        ref_ok = RF.evaluate(s["scenario"], o) == model
        key = ("ends at an allowed event" if s["path"].startswith("end at") else
               "not ended by a disallowed event (abstain)" if s["path"].startswith("not ended by") else s["path"])
        rows[(key, ok and ref_ok)] += 1
        per_code[s["code"]][0] += 1
        per_code[s["code"]][1] += ok and ref_ok
        if not (ok and ref_ok):
            fails.append({"code": s["code"], "path": s["path"], "model": sorted(model), "expect": s["expect"]})
    rel_rules = collections.Counter()
    rel_examples = {}
    pair_fail = 0
    for sc in RF.pair_scenarios(o):
        model = RF.normalise(solve(P, RF.to_facts(sc)))
        pair_fail += model != RF.evaluate(sc, o)
        for a in model:
            if a.startswith("relation(r1,r2,"):
                rule = RF.relation_rule(sc, o, a[len("relation(r1,r2,"):-1])
                rel_rules[rule] += 1
                rel_examples.setdefault(rule, f"{sc['regs'][0]['code']} → {sc['regs'][1]['code']}")
    clauses = ["override: same family, other parameter", "overlap: same code and parameter",
               "overlap: action included", "supplement"]
    return {"paths": {f"{k} ({'pass' if ok else 'FAIL'})": n for (k, ok), n in sorted(rows.items())},
            "n_paths": sum(rows.values()), "n_fail": len(fails), "fails": fails[:20],
            "codes_all_pass": sum(1 for c, (n, k) in per_code.items() if n == k), "n_codes": len(per_code),
            "relation_clauses": {c: rel_rules.get(c, 0) for c in clauses}, "relation_examples": rel_examples,
            "pair_scenarios": len(RF.pair_scenarios(o)), "pair_mismatch": pair_fail}


def o2b(o):
    import score as SC
    gold_end = collections.Counter()
    for sp in ("train", "val", "test"):
        zone, nozone, *_ = SC.golds_for(sp)
        for g in zone:
            gold_end[(g["sign"], g.get("end_reason") or "unknown")] += 1
        for g in nozone:
            gold_end[(g["sign"], "no zone")] += 1
    rels = json.load(open(ROOT / "experiments/verdict/gold_relations.json", encoding="utf-8"))
    gold_rel = collections.Counter((r["relation"], r["first_sign"], r["second_sign"]) for r in rels)
    pred = collections.Counter()
    for run in FINAL_TEST_RUNS:
        for f in glob.glob(str(ROOT / "results/verdict" / run / "asp_model_*.txt")):
            for a in open(f).read().split():
                name = a.split("(")[0]
                if name in ("abstain", "no_zone_reason"):
                    pred[f"{name}: {a.rstrip(')').split(',')[-1]}"] += 1
                elif name == "relation":
                    pred[f"relation: {a.rstrip(')').split(',')[-1]}"] += 1
                elif name in ("zone_end_event", "zone_open"):
                    pred[name] += 1
    # gold vs ontology: every gold end reason must be an allowed end of the code, every gold relation the one the
    # 28/11 rule gives for that code pair (params unknown: same code -> overlap, i.e. same parameter assumed)
    bad_end = {f"{s} | {r}": n for (s, r), n in gold_end.items()
               if r not in ("no zone", "unknown", "unsure") and r.split(" (")[0] not in o.ends.get(s, set())}
    bad_rel = {}
    for (rel, a, b), n in gold_rel.items():
        sc = {"regs": [{"id": "r1", "code": a, "start": 100, "choice": ("end", "e1")},
                       {"id": "r2", "code": b, "start": 200, "choice": ("end", "e1")}],
              "events": [{"id": "e1", "type": "intersection", "s": 400, "conf": 90}]}
        exp = [x.rstrip(")").split(",")[-1] for x in RF.evaluate(sc, o) if x.startswith("relation(r1,r2,")]
        if [rel] != exp:
            bad_rel[f"{rel}: {a} → {b}"] = {"n": n, "ontology_says": exp}
    return {"gold_end": {f"{s} | {r}": n for (s, r), n in sorted(gold_end.items())},
            "gold_end_not_allowed": bad_end, "gold_relation_mismatch": bad_rel,
            "gold_relations": {f"{r}: {a} → {b}": n for (r, a, b), n in sorted(gold_rel.items())},
            "pred_atoms": dict(sorted(pred.items())), "runs": FINAL_TEST_RUNS}


def o2c(onto, o):
    no_cls = [c for c in o.codes if not onto.entries[c].get("detector_classes")]
    observable = {"intersection": "P4 ứng viên + VLM xác nhận (pipeline đang dùng)", "video_end": "hết clip",
                  "minor_access": "VLM có thể nói 'alley' (không kết thúc vùng)"}
    ends = sorted(set().union(*(o.ends[c] for c in RF.IN_SCOPE if c in o.ends)))
    return {"codes_without_detector_class": no_cls,
            "in_scope_detectable": {c: bool(onto.entries[c].get("detector_classes")) for c in RF.IN_SCOPE},
            "in_scope_end_events": {t: observable.get(t, "pipeline chưa sinh sự kiện này: chỉ kiểm bằng tình huống")
                                    for t in ends}}


def o3b(o, P, n, seed=0):
    rng = random.Random(seed)
    bad, atoms = [], collections.Counter()
    for _ in range(n):
        sc = RF.random_scenario(rng, o)
        model = RF.normalise(solve(P, RF.to_facts(sc)))
        for a in model:
            atoms[a.split("(")[0] + (":" + a.rstrip(")").split(",")[-1] if a.startswith(("abstain", "relation")) else "")] += 1
        d = RF.diff(model, RF.evaluate(sc, o))
        if d:
            bad.append({"scenario": sc, **d})
    return {"n": n, "seed": seed, "mismatches": len(bad), "examples": bad[:5], "atoms_seen": dict(sorted(atoms.items()))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=5000)
    ap.add_argument("--mutation", action="store_true", help="also run scripts/asp_mutation_check.py (slow)")
    a = ap.parse_args()
    onto = load_ontology(ROOT / "ontology")
    o = RF.Onto(onto)
    facts = build(ROOT / "ontology", Path(tempfile.mkdtemp()))["facts"]
    P = [ROOT / "asp/zone.lp", ROOT / "asp/relations.lp", facts]
    res = {"O1": o1(onto, o), "O2a": o2a(o, P), "O2b": o2b(o), "O2c": o2c(onto, o), "O3b": o3b(o, P, a.n)}
    if a.mutation:
        r = subprocess.run([sys.executable, str(ROOT / "scripts/asp_mutation_check.py")], cwd=ROOT,
                           capture_output=True, text=True)
        res["O3a"] = {"rc": r.returncode, "output": r.stdout.strip().splitlines()}
    json.dump(res, open(ROOT / "experiments/verdict/ontology_check.json", "w", encoding="utf-8"), indent=1,
              ensure_ascii=False, default=str)
    write_md(res)
    print(json.dumps({k: (v.get("issues") if k == "O1" else v.get("n_fail", v.get("mismatches", v.get("rc"))))
                      for k, v in res.items() if isinstance(v, dict)}, ensure_ascii=False))


def write_md(res):
    r1, r2, r2b, r2c, r3 = res["O1"], res["O2a"], res["O2b"], res["O2c"], res["O3b"]
    md = ["# Kiểm chứng ontology (sinh tự động bởi `scripts/ontology_check.py`)", "",
          "Chương trình kiểm: `asp/zone.lp` + `asp/relations.lp` + ontology đã biên dịch (`ontology/build/facts.lp`), "
          "đúng bộ mà pipeline streetview dùng.", "",
          "## Tóm tắt", "", "| Bước | Kết quả | Đạt |", "| --- | --- | --- |",
          f"| O1. Nhất quán tĩnh | {len(r1['issues'])} lỗi, {len(r1['notes'])} ghi chú ({r1['n_main']} mã chính / {r1['n_entries']} mục) | {'đạt' if not r1['issues'] else '**không**'} |",
          f"| O2a. Mỗi path có tình huống | {r2['n_paths']} tình huống, {r2['n_fail']} sai; {r2['codes_all_pass']}/{r2['n_codes']} mã đạt hết | {'đạt' if not r2['n_fail'] else '**không**'} |",
          f"| O2a. Mệnh đề quan hệ đi tới được | {sum(1 for v in r2['relation_clauses'].values() if v)}/{len(r2['relation_clauses'])} mệnh đề có ca ({r2['pair_scenarios']} cặp mã; {r2['pair_mismatch']} cặp ASP ≠ tham chiếu) | {'đạt' if all(r2['relation_clauses'].values()) else '**không** (xem dưới)'} |",
          f"| O3b. So sánh ngẫu nhiên với bản Python độc lập | {r3['mismatches']}/{r3['n']} khác biệt | {'đạt' if not r3['mismatches'] else '**không**'} |"]
    if "O3a" in res:
        last = res["O3a"]["output"][-1] if res["O3a"]["output"] else ""
        md.append(f"| O3a. Mutation | {last} | {'đạt' if res['O3a']['rc'] == 0 else '**không**'} |")
    # O3c: read the `verified` flag of the in-scope entries (set by the person who compared them with the legal text)
    import yaml
    o3c = {c: bool((yaml.safe_load(open(os.path.join("ontology", "entries", f"{c}.yaml"), encoding="utf-8")) or {}).get("verified"))
           for c in ("P.130", "P.131a", "P.127", "P.102", "DP.135")}
    done = [c for c, v in o3c.items() if v]
    todo = [c for c, v in o3c.items() if not v]
    md += [f"| O3c. Đối chiếu văn bản luật (người) | {len(done)}/{len(o3c)} mục `verified: true`"
           + (f"; còn: {', '.join(todo)}" if todo else f" ({', '.join(done)})") + f" | {'đạt' if not todo else '—'} |", ""]
    md += ["## O1. Nhất quán tĩnh", ""] + [f"- **Lỗi:** {x}" for x in r1["issues"]] + [f"- Ghi chú: {x}" for x in r1["notes"]]
    md += ["", "## O2a. Tình huống theo path", "", "| Loại path | Số tình huống |", "| --- | --- |"]
    md += [f"| {k} | {n} |" for k, n in r2["paths"].items()]
    md += ["", "Mệnh đề quan hệ (quy tắc 28/11) đi tới được khi duyệt mọi cặp mã chính:", "",
           "| Mệnh đề | Số cặp kích hoạt | Ví dụ |", "| --- | --- | --- |"]
    md += [f"| {c} | {n} | {r2['relation_examples'].get(c, '—')} |" for c, n in r2["relation_clauses"].items()]
    md += ["", "Mệnh đề đã bỏ (29/11): \"override khi biển sau là biển hết cấm của biển trước\". Biển DP.* là `marker`, "
           "không có vùng (`no_zone`), nên không bao giờ là biển sau đang có hiệu lực: mutant xoá mệnh đề này sống sót, và "
           "duyệt mọi cặp mã cho 0 ca kích hoạt. Biển hết cấm vẫn kết thúc vùng qua `ends_at` (sự kiện), có test luật L06, L20."]
    if r2["fails"]:
        md += ["", "Tình huống sai (tối đa 20):", ""] + [f"- {f['code']} / {f['path']}: mong {f['expect']}, ASP {f['model']}" for f in r2["fails"]]
    md += ["", "## O2b. Path xuất hiện trong dữ liệu", "", "Nhãn vàng (train + val + test), mã | lý do kết thúc:", "",
           "| Mã \\| lý do | Số |", "| --- | --- |"] + [f"| {k} | {n} |" for k, n in r2b["gold_end"].items()]
    md += ["", f"**Nhãn vàng trái ontology:** lý do kết thúc không có trong `ends_at` của mã: {r2b['gold_end_not_allowed'] or 'không có'}; "
           f"quan hệ vàng khác quy tắc 28/11: {r2b['gold_relation_mismatch'] or 'không có'}."]
    md += ["", "Quan hệ vàng:", "", "| Quan hệ: trước → sau | Số |", "| --- | --- |"] + [f"| {k} | {n} |" for k, n in r2b["gold_relations"].items()]
    md += ["", f"Atom ASP trong các run test cuối ({', '.join(r2b['runs'])}):", "", "| Atom | Số |", "| --- | --- |"]
    md += [f"| {k} | {n} |" for k, n in r2b["pred_atoms"].items()]
    md += ["", "## O2c. Perception đi tới được", "",
           f"- Mã trong phạm vi có lớp detector: {r2c['in_scope_detectable']}",
           f"- {len(r2c['codes_without_detector_class'])} mã chính không có lớp detector (perception không đề xuất được, chỉ kiểm bằng tình huống): {', '.join(r2c['codes_without_detector_class']) or '—'}",
           "", "| Sự kiện kết thúc của mã trong phạm vi | Pipeline quan sát được? |", "| --- | --- |"]
    md += [f"| {t} | {v} |" for t, v in r2c["in_scope_end_events"].items()]
    md += ["", "## O3b. Atom được phủ bởi các tình huống ngẫu nhiên", "", "| Atom | Số lần |", "| --- | --- |"]
    md += [f"| {k} | {n} |" for k, n in r3["atoms_seen"].items()]
    if "O3a" in res:
        md += ["", "## O3a. Mutation", "", "```"] + res["O3a"]["output"] + ["```"]
    open(ROOT / "experiments/verdict/ONTOLOGY_CHECK.md", "w", encoding="utf-8").write("\n".join(md) + "\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
