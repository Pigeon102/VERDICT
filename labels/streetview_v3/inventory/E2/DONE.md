# E2 DONE: MOVI1558-1576 (17 clips; files in fullsign/E2/<clip>.json)

Note: MOVI1558-1572 were saved before the rate limit and merged. In this resumed run I wrote MOVI1573-1576 and also patched MOVI1573.json s19 (see below). MOVI1572.json was not reopened.

## Counts
Signs per clip: 1558:13, 1559/1561/1562/1563:0 (garage/private grounds, no signs), 1565:3, 1566:12, 1567:3, 1568:11, 1569:5, 1570:4, 1571:13, 1572:21, 1573:19, 1574:5, 1575:2, 1576:15. Total 126 (36 tied to an existing_id, 90 new).

Per code: P.131a 30, P.130 28, P.102 15, P.106a 15, P.123a 11, P.104 9, R.415a 7, P.123b 4, P.124a 3, P.124c 3, P.137 1.

- P.106a (no trucks, ring with truck pictogram) and P.104 (ring with motorbike pictogram, always paired with a red time plate "Cam ...") are the main new families; the existing labels had neither. Several poles stack 3-4 signs: disc(s) + P.106a + P.104/P.123x + R.415a lane panel.
- MOVI1569 (reviewer example) fully inventoried: s1 P.123b at the intersection (f2314-2336), pole with P.130 (X, 2-line time plate) + P.131a (slash, 2nd time plate) + R.415a panel (f2420-2490), plus a far left pole disc (low). See MOVI1569.json.

## Corrections to existing labels (corrections_to_existing)
- 1558 r2 sign_frame ->1552; r3 sign_frame ->2448 (pole not visible at 2364) and ego turns right at f2440, so applies=no / end=f2440.
- 1569 r1 sign_frame ->~2430, pass_frame ->~2490 (existing 2518 looks late; low confidence).
- 1570 r1 sign_frame ->3346.
- 1571: r4 pass_frame ->~2290.
- 1572 r3 sign_frame ->730.
- 1573 m3 code P.131a -> P.130 (low confidence).
- 1576 r3 note: a second P.130 pole at f450 (new s2).

## Low-confidence items (39 entries with confidence=low or code_confidence=low; listed by clip/id)
Disc code P.130 vs P.131a unresolved (the slash vs X cannot be read at distance; both are same extent kind so zones are unaffected): 1558 s1,s5,s11; 1566 s3,s5; 1567 s1; 1568 s7,s8,s10,s11; 1569 s5; 1571 s8,s9,s10; 1572 s5,s7,s12,s19; 1573 s6,s12,s16,s18; 1574 s3; 1575 s2; 1576 s8,s12.
Turn-ban glyph unresolved (123a/123b/124a/124c/137): 1558 s3 (P.124a vs P.123b), 1566 s8, 1567 s3 (median far ring), 1568 s6, 1571 s1,s5 (T-shaped ring, P.137?), 1572 s15, 1576 s11.
Others: 1571 s2,s3 (P.106a/R.415a far), 1572 s2 (P.104 vs other ring), 1573 s13 R.415a, 1573 s19 P.104 (pole at the MOVI1573/1574 boundary), 1576 s8.
R.415a entries (7) are blue vehicle-allocation panels whose icons/lane numbers I could not read; could be R.412x or R.411.

## For the lead to decide
1. Detector P.130/P.131a split: whether to trust the existing code or the detector votes for each disc (list above). In my reading the X vs single slash is sometimes visible (e.g. 1569 s2/s3, 1576 s2 X), mostly not.
2. 1570 r1 end (MOVI1571 f2150): a wide open area on the left at MOVI1570 f3700-3830 might be a side road; if it is a junction the end would be earlier. Not verified.
3. 1574 m3 end of 1573 (MOVI1574 f760): I saw bollards f740-780 and a crosswalk at ~f900, so end 760 may be early; not verified.
4. 1575 m1 end f2830: bus blocks the view; junction at f2830 not checked.
5. 1576 s15 (new P.130 with 2-minute plate at the airport curb, f4515): end is null here, zone runs into MOVI1577 (E3/other agent).
6. Signs outside the ontology that appear on the same poles and were not recorded: round weight-limit ring "10t" (1576 f2826), pedestrian-prohibition rings P.112 (1558, 1572, 1576 f2838, f3960), mandatory blue arrows. Decide whether weight-limit (P.106b/c) and P.112 should be added to the ontology.
7. 1576 s1-s8: the same disc repeats on almost every block along that street (about every 100-150 frames) with a street-name plate; treated as separate poles with end = the existing junction ends. If reminders should be merged into one zone, merge s3-s8.
8. Pass frames for median-head P.102 (the 'no' applies cases) and for poles hidden by traffic are approximate (end of detector track).
