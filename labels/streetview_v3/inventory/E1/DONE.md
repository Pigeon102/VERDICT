# E1 DONE (MOVI1536-MOVI1557): 22 per-clip JSON files in this folder

Totals: 105 sign entries (34 tied to existing ids, 71 new). Per code (all / new):
P.102 41/29, P.131a 13/6, P.130 12/4, P.127 11/4, P.106a 10/10, P.123a 6/6, P.123b 3/3, P.104 3/3, P.117 3/3, P.124a 2/2, P.124b 1/1.
Empty files (no signs): 1536, 1549, 1550, 1551, 1552, 1553 (1550-1553 have no candidates and were not scanned).
Per clip: 1537:5 1538:4 1539:6 1540:5 1541:7 1542:7 1543:3 1544:11 1545:6 1546:5 1547:3 1548:13 1554:1 1555:15 1556:10 1557:4.

Main finding: most of 1537-1542 is a P.102 + blue keep-right arrow pair on median-head poles. All are applies=no, road_entry. Only 4-5 of the 29 new P.102 were previously labelled (one per clip).
Also new: poles with several signs: 1544 (blue disc + P.123a + P.104 + red plate, three times), 1545 (P.123b/P.106a/P.117 height barrier), 1543 and 1544 overhead gantries with two P.127 boards each (only one labelled), triplet poles in 1555/1556 (P.127 70 + blue disc + slash-disc with red CAM plate).

## Low-confidence items (code or overall)
- 1540 f2232 P.124b (alt P.124a) backlit disc with plate.
- 1547 f3628 P.131a (alt P.130); 1548 f1066, f3478x2, f3712x2, f4300x2: blue disc codes. P.131a vs P.130 not resolvable (blurry). Poles in 1548 carry a disc + bus plate + second disc, probably a P.130/P.131a pair.
- 1548 f3920 P.130 (alt P.131a), left pole above lane board.
- 1555 f106, f1234 P.106a (side streets); f770 P.130 (maybe a duplicate of m1 corner).
- 1555 f1692, f3540 / 1556 f1260, f1860: third disc (slash over two vehicles, red CAM plate) coded P.106a, alt P.104 / P.107. Lead should look at one crop and fix all five.
- 1556 f1708 P.124a overhead disc on a light gantry (alt P.124b).
- P.123 a/b disagreement: 1556 f3764 reads P.123b (with plate 120 m); 1557 f1806, f1790, f2800 read P.123a. 1556 f3764 and 1557 f1806 are probably the same pole, so one of them is wrong.

## Things for the lead to decide
1. 1543 f3380 and 1544 f504: two P.127 boards on one gantry (per-lane). Only one is an existing label. Which lane is ego's is not resolved (applies=unsure on both).
2. 1544 existing r1 pass_frame 629 matches pole p4 (P.130+P.104, new P.130 sign), not the gantry (gantry pass ~f529). Correction noted. 1555 n3 pass 3565 vs gantry ~3515 same pattern.
3. 1554 r1 (existing, excluded): it is a temporary 5 km/h disc on a tripod at a lot exit. Include or not?
4. Ends copied from existing labels were not re-verified (marked in evidence). New segment ends in 1547 f3628 (-> 1548 f155), 1548 f1066 (->1680), 1555 f4075 P.127 50 (-> 1556 f1722, f100-1100 of 1556 not scanned) are approximate.
5. P.104 (no motorbikes) in 1544 on three poles; ego is a car, applies=yes is by position only; may be wanted as a negative for vehicle-class tests.
6. Mandatory signs, guide/lane boards, warning triangles and a no-pedestrian disc are only listed in other_signs_seen (no ontology code for no-pedestrian).
7. Pass frames for creeping/queue clips (1547, 1548 3700+, 1556 1580, 1557) are estimates (last detection + ~20 frames).
