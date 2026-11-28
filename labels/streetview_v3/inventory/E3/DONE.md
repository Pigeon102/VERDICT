# E3 DONE (MOVI1577-MOVI1588)

Files: `$FS/E3/MOVI1577.json` ... `MOVI1588.json` (12 clips, all written). Frames were checked on zoomed crops around each pole; stretches without detector tracks were only stride-scanned (every ~150-300 frames), not densely.

## Counts per code (entries, including existing_id ones)
P.131a 34, P.130 10, P.102 9, P.123b 6, P.124a 3, P.106a 2, P.124c 2, P.103a 1, P.123a 1, P.127 1, DP.133 1, R.411 10, R.415a 7. Total 87 entries.
The R.411 / R.415a entries are blue lane-by-vehicle or lane-arrow panels under no-parking disks. They are recorded as low-confidence code (the two are interchangeable), and each carries the end of its paired P.131a.

## Main findings
- Under-labelling is the rule: most no-parking poles carry a second disk and/or a blue lane panel. Missing from the existing labels:
  - MOVI1580: second disk on all 3 poles (p1, p2, p3), plus the whole pole p2 (f3190).
  - MOVI1581: second disk on r2's pole, a P.123b (f1186), and panels under m1/m2.
  - MOVI1582: four whole P.131a poles (f2080, f2366, f2968, f3290), each with a lane panel, plus a P.102 at the side street (f3300).
  - MOVI1583: P.127 (low), a second P.131a pole (f3800), a P.102 (f4185) and lane panels.
  - MOVI1584: P.123b (f3048) and a new pole after the junction (f4352).
  - MOVI1585: P.123b x2 (f445, f1234), several left-side P.131a poles, panels.
  - MOVI1586: P.124c (f3166), P.106a (f3438), 2nd median P.102 (f3480).
  - MOVI1587: P.123a (f1630), P.123b (f3406).
  - MOVI1588: P.123b (f588), P.124c, P.103a.
- Median-head P.102 with blue keep-right arrow (negatives, applies=no): MOVI1579 f600 (new) and f4452 (existing), MOVI1581 f1164, MOVI1586 f2424-3122 and f3480, plus side-street no-entry signs in MOVI1582 and MOVI1583.
- MOVI1577 m1 end: the existing end was `open_chain_end`, but MOVI1578 is in the chain. I corrected it to MOVI1578 f~1660 (toll-plaza exit merging onto public road, low confidence). MOVI1577 r1 is airport (excluded); the first 1578 clip region is airport toll plaza (P.102 at f1000 recorded, note "airport toll plaza").
- MOVI1585 m4 end (existing null): correction to MOVI1585 f~3965 (crosswalk/cross street).
- No corrections found to existing sign codes.

## Low-confidence items (39 entries; main ones)
- P.124a vs P.124b U-turn signs: MOVI1578 f1850 / f2480, MOVI1580 f1040. Glyph resolution is poor.
- Second disks on poles, P.130 vs P.131a, unresolved (detector says P.130 or P.131a): MOVI1580 p1/p2/p3 2nd disks, MOVI1581 p1 2nd, MOVI1585 p9/p12, MOVI1587 p1 2nd, MOVI1588 p3 2nd.
- MOVI1584 f4352 p5 2nd: P.106a vs P.125 (red ring with vehicle silhouette(s)); linked to MOVI1585 f1384 p5 DP.133 (slashed disc), which would end it if P.125. Neither confirmed.
- MOVI1586 f3438: truck silhouette with slash, P.106a vs P.107 (or an end-of-ban sign).
- MOVI1588 f1960: red ring with car silhouette, P.103a vs P.106a (detector says P.106a). Lower disk on that pole could be P.130 (X-like) instead of existing P.131a.
- MOVI1588 f2736: P.124c vs P.123a.
- MOVI1583 f3476: P.127 speed value unreadable.
- MOVI1587 m1 (f650): pole at the junction corner. The existing label says applies=no; I kept "unsure".
- MOVI1585 f3250-3260: m4 pole (right) and a left-side pole, low resolution.
- All R.411/R.415a panels: lane-arrow vs vehicle-icon class not resolved.

## For the lead to decide
1. Do the blue lane panels (R.411/R.415a) count as in-scope regulatory signs? I recorded them as low-confidence entries; drop them if they should not be in the inventory.
2. When consecutive same-type signs repeat on one segment (MOVI1582 p1-p4, MOVI1585 p2-p12), should an earlier zone end at the next sign of the same type ("new sign of the same type") or at the first intersection? I used the first intersection for all and noted it.
3. MOVI1588 m2 (f3130): ego turns right at this junction, so applies=unsure, end unresolved; the next clip (MOVI1589) is not in my set.
4. Pass frames are estimates for signs that sit behind other vehicles (MOVI1580 p3, MOVI1585 p1, MOVI1588 p0, p2).
5. MOVI1583 f3400-4100, MOVI1584 f0-2500 and MOVI1586/1585 mid-clips were only stride-scanned; a few signs hidden behind buses may remain.
