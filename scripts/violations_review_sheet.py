"""Human review of the vehicle-violation labels (PLAN §13.2). One row per zone, the agent's proposal next to empty
columns for the reviewer; re-running `make` keeps what was already filled in.

    python scripts/violations_review_sheet.py make     # -> labels/violations/review_sheet.csv
    python scripts/violations_review_sheet.py apply    # -> labels/violations/final.json (only reviewed zones)

Columns to fill (leave empty = agree with the agent):
  human_verdict   yes | no | unsure        does the zone contain at least one violation on the sign's side
  human_side      left | right             only if the sign's side in the zone record is wrong
  human_vehicles  e.g. "motorbike 3 parked 1404-1420; car 1 stopped 1450-1452"   (type count state t_first-t_last)
  human_note      free text
  reviewed        x                        mark when the row is done (also when agreeing with the agent)
Sheets: labels/violations/sheets/<sheet>.jpg (copy of results/verdict/violations/sheets/) (6 frames, 3 s apart, time printed on each frame).
"""
import csv
import json
import os
import sys

P = "labels/violations/proposals.json"
OUT = "labels/violations/review_sheet.csv"
FINAL = "labels/violations/final.json"
ZONES = "results/verdict/violations/zones.json"
FIELDS = ["priority", "zone", "split", "sign", "side", "t0", "t1", "sheets", "agent_verdict", "agent_vehicles", "agent_note",
          "human_verdict", "human_side", "human_vehicles", "human_note", "reviewed"]
# zones where the agent saw the parked vehicles on the other kerb than the recorded sign side (its report, 30/11)
SIDE_FLAGS = {"MOVI1584|r1", "MOVI1584|r2", "MOVI1584|m1", "MOVI1584|s4", "MOVI1589|r1"}
HUMAN = ["human_verdict", "human_side", "human_vehicles", "human_note", "reviewed"]


def summarize(vs):
    return "; ".join(f"{v['type']} {v.get('count', 1)} {v.get('state')} {v.get('t_first')}-{v.get('t_last')}" for v in vs)


def make():
    prop = {z["zone"]: z for z in json.load(open(P, encoding="utf-8"))["zones"]}
    zones = {z["zone"]: z for z in json.load(open(ZONES, encoding="utf-8"))} if os.path.exists(ZONES) else {}
    old = {r["zone"]: r for r in csv.DictReader(open(OUT, encoding="utf-8-sig"))} if os.path.exists(OUT) else {}
    rows = []
    for k, z in prop.items():
        zr = zones.get(k, {})
        note = z.get("note", "")
        pr = "1 unsure" if z["zone_has_violation"] == "unsure" else ""
        if k in SIDE_FLAGS or z.get("side") in (None, "None", ""):
            pr = "1 side?"
        if not pr and z.get("visibility") in ("partial", "poor"):
            pr = "2 visibility"
        r = {"priority": pr or "3", "zone": k, "split": zr.get("split", ""), "sign": z.get("sign"), "side": z.get("side"),
             "t0": zr.get("t0", ""), "t1": zr.get("t1", ""), "sheets": " ".join(zr.get("sheets", [])),
             "agent_verdict": z["zone_has_violation"], "agent_vehicles": summarize(z.get("vehicles", [])), "agent_note": note}
        r.update({h: old.get(k, {}).get(h, "") for h in HUMAN})
        rows.append(r)
    rows.sort(key=lambda r: (r["priority"], r["split"] != "test", r["zone"]))
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print(len(rows), "zones ->", OUT, dict(Counter(r["priority"] for r in rows)), "reviewed:", sum(bool(r["reviewed"]) for r in rows))


def apply():
    prop = {z["zone"]: z for z in json.load(open(P, encoding="utf-8"))["zones"]}
    out = []
    for r in csv.DictReader(open(OUT, encoding="utf-8-sig")):
        if not r["reviewed"]:
            continue
        z = dict(prop[r["zone"]])
        z["zone_has_violation"] = r["human_verdict"] or z["zone_has_violation"]
        if r["human_side"]:
            z["side_corrected"] = r["human_side"]
        if r["human_vehicles"]:
            z["vehicles_human"] = r["human_vehicles"]
        z["human_note"] = r["human_note"]
        z["labeller"] = "claude-sonnet proposal + human review"
        out.append(z)
    json.dump({"zones": out}, open(FINAL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(out), "reviewed zones ->", FINAL)


if __name__ == "__main__":
    {"make": make, "apply": apply}[sys.argv[1]]()
