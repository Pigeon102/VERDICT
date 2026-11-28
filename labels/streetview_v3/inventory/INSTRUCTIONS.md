# Full sign inventory: streetview drive (VERDICT)

## Why
The existing labels (`C:/HK261/DATH/labels/streetview_v3/annotations/<clip>.json`) cover only four codes: P.102, P.127, P.130 and P.131a.

The human reviewer checked those labels. The code was right, but the label was flagged "thiếu biển" (missing signs). A pole or intersection often carries several regulatory signs, and only one of them was labelled.

For example, at MOVI1569 f2300–2470:
- a P.123b (no right turn) stands at an intersection;
- a pole carries two red-ring parking disks, each with a time plate, plus a blue vehicle/lane sign;
- only the two disks are labelled.

Your job is to inventory **every regulatory sign** in your clips that faces the dashcam car (ego). Check the code of each one carefully against the image.

## Inputs
**Repo:** `C:/HK261/DATH`. Run commands from there. Do **not** edit anything in the repo.

**Python with OpenCV:** `C:/Users/PHUONG~1/AppData/Local/Temp/claude/e50abb2c6d95cd77/5b4b6d3a-ccb0-472d-882d-c6c8fc4c8557/scratchpad/kvenv/Scripts/python.exe`. Below this is `$PY`, and `$FS` means `.../scratchpad/fullsign`.

**Worklist:** `$FS/worklist/<clip>.json` holds:
- `existing`: the current labels, with frame numbers;
- `detector_candidates`: the detector's sign tracks, with score ≥ 0.25 and at least 2 hits. For each track:
  - `detector_code`: the detector's guess. It is **often wrong**. P.102, P.130 and P.131a are confused with each other, and so are P.123a and P.123b.
  - `first`, `last`, `best_frame` and `best_box`: `[x1,y1,x2,y2]` in a 1280×720 frame.
  - `sheet`: an image, `$FS/<sheet>`. The left half is the full frame with a yellow box; the right half is a zoom of the box area and the pole below it.
  - Traffic-light tracks have no sheet. Ignore them.

**Frame grabber:**
```
$PY ../grab.py OUT.jpg CLIP f1 f2 ... [--crop x0,y0,x1,y1]
```
- Run it from the repo root and give the full path of `grab.py` in the scratchpad.
- `--crop` takes fractions of the frame, e.g. `0.6,0,1,0.5` is the top-right quarter.
- With 3 frames or fewer it makes a horizontal strip; with more, a 3-column grid.
- Write output images only into your own folder, `$FS/<agent>/`, and look at them with the Read tool.

**Ontology:** `C:/HK261/DATH/ontology/entries/<code>.yaml`. It gives each code's name and its legal `extent.kind`:
- `segment`: P.125, P.127*, P.130, P.131*, R.411, R.412a–h, R.415a;
- `at_junction`: P.103c, P.123a/b, P.124a–e, P.137, P.139;
- `road_entry`: P.101, P.102, P.103a, P.104, P.106a, P.107, P.107a, P.117;
- `marker`: DP.*, R.412i–p, R.415b, R.421;
- `distance`: P.128;
- `area`: R.420.

**Chain order** is in `configs/datasets/streetview.yaml`. A zone may run on into the next clip of the chain.

**Frame rate:** about 24.9 fps; MOVI1561–1563 run at about 20.4 fps.

## What to record
For each regulatory sign whose face is visible to ego, one entry. Count only codes in the ontology (P.\*, R.41x/R.42x, DP.\*).

Do **not** record:
- warning signs (W.\*), guide or information signs, or traffic lights;
- mandatory-direction signs (round blue arrows, "Turn Right Only"). For these, add one line to `other_signs_seen` instead.

| Field | Meaning |
| --- | --- |
| `code` | Ontology code, verified on a zoomed crop. If you are unsure between two codes, give the best one with `code_confidence: "low"` and `code_alt`. |
| `existing_id` | The id of the existing label for the same physical sign, or null if the sign is new. |
| `pole` | A short id shared by the signs on one pole or gantry (e.g. `"p1"`), and `position` on it (`top` / `2nd` / `3rd` ...). |
| `side` | `right` / `left` / `overhead` / `median`. |
| `sign_frame` | The frame where the sign is clearest. |
| `pass_frame` | The frame where the **base of the pole reaches the bottom edge of the image or goes under the hood** (the human reviewer's definition). This is about 1 s after the sign leaves the top or right edge. For an overhead gantry, use the frame where it leaves the top edge. |
| `supplements` | Plates under this sign: their text if readable (e.g. `"6:00-24:00"`, `"thứ 2,4,6"`), else `"plate, unreadable"`. |
| `applies_to_ego_road` | `{value: yes/no/unsure, reason, evidence}`. Use `no` when the sign governs a side road, a service road, the opposite direction, or a lane ego is not in. These `no` cases matter: they are the negatives for one of our tests. |
| `extent` | Depends on the code's `extent.kind`; see below. |
| `confidence` | `high` / `medium` / `low` overall. |
| `note` | Short, in Vietnamese or English. |

What goes in `extent`:
- **segment:** `end: {clip, frame, reason, evidence}`.
  - The end is the first intersection on ego's road after the pass. A side road joining or branching counts, and so does a slip-road fork. A lane (ngõ/hẻm) does not.
  - The end can also be an explicit end sign, or a new sign of the same type.
  - At a red light, the end is when ego crosses the stop line.
  - If the zone runs to the end of your last clip, follow it into the next clip of the chain. Use `end: null` only if it is censored at the chain end.
- **at_junction:** `junction: {clip, frame, evidence}`, the frame where ego crosses the governed junction (stop line or the entrance of the cross street). Add `ego_maneuver: straight/left/right/u_turn/unknown`.
- **road_entry:** `faces: "<which road / entrance it forbids>"`. There is no zone.
- **marker / distance / area:** a frame and a note.

Matching rules:
- If an `existing` label is wrong (code, frame or end), put a correction in `corrections_to_existing`, with the id, the field, the new value and the evidence.
- Do not repeat existing labels that you agree with, except as entries with an `existing_id`. Those entries are what tie the pole together.

## How to work, per clip
1. Look at every candidate sheet. Group candidates that are the same physical sign; one sign often gives several tracks.
2. For each pole or gantry, grab 2–3 frames around `sign_frame`, cropped on the pole, to read every sign and plate on it, including ones the detector missed. Grab the frames before and after as well to find the pass frame.
3. At every intersection where you saw a turn or U-turn prohibition, also look for its twin on the other side or on the median.
4. Mark the detector candidates you looked at that are **not** regulatory signs, as `false_candidates: [cand ids]`. Examples: lights, other sign families, reflections, billboards.
5. Ignore signs inside lanes (ngõ/hẻm) and signs that face away from ego.
6. Be careful and honest. Use `low` confidence rather than guess. Do not invent frames you did not look at.

Speed matters less than correctness. Keep images small (crops) so you stay within your context. Write each clip's file as soon as it is done (`$FS/<agent>/<clip>.json`) so that progress is saved:
```json
{"clip": "MOVI1569", "signs": [ ... ], "corrections_to_existing": [ ... ],
 "false_candidates": ["t2", ...], "other_signs_seen": ["f2316 blue round right arrow, right side"], "notes": "..."}
```
A clip with nothing to add still gets a file, with an empty `signs` list.

When all your clips are done, write `$FS/<agent>/DONE.md`. Give counts per code, a list of low-confidence items, and anything the lead should decide.
