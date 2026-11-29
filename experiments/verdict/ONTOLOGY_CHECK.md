# Kiểm chứng ontology (sinh tự động bởi `scripts/ontology_check.py`)

Chương trình kiểm: `asp/zone.lp` + `asp/relations.lp` + ontology đã biên dịch (`ontology/build/facts.lp`), đúng bộ mà pipeline streetview dùng.

## Tóm tắt

| Bước | Kết quả | Đạt |
| --- | --- | --- |
| O1. Nhất quán tĩnh | 0 lỗi, 4 ghi chú (53 mã chính / 60 mục) | đạt |
| O2a. Mỗi path có tình huống | 642 tình huống, 0 sai; 53/53 mã đạt hết | đạt |
| O2a. Mệnh đề quan hệ đi tới được | 4/4 mệnh đề có ca (3315 cặp mã; 0 cặp ASP ≠ tham chiếu) | đạt |
| O3b. So sánh ngẫu nhiên với bản Python độc lập | 0/5000 khác biệt | đạt |
| O3a. Mutation | 27/27 mutants killed; survivors: []; unexpected: [] | đạt |
| O3c. Đối chiếu văn bản luật (người) | chưa: cần Nhân ghi `verified: true` cho P.130, P.131a, P.127, P.102, DP.135 | — |

## O1. Nhất quán tĩnh

- Ghi chú: DP.133.terminates lists P.126, which has no entry (sign outside the modelled catalogue)
- Ghi chú: DP.135.terminates lists P.121, which has no entry (sign outside the modelled catalogue)
- Ghi chú: DP.135.terminates lists P.126, which has no entry (sign outside the modelled catalogue)
- Ghi chú: family night_speed_limit has one member ['P.127a'] and no same_family_sign end: it only matters through param_differs between two signs of the same code

## O2a. Tình huống theo path

| Loại path | Số tình huống |
| --- | --- |
| S.501 length not allowed (pass) | 21 |
| end after S.501 length (pass) | 10 |
| ends at an allowed event (pass) | 61 |
| marker: no zone (pass) | 14 |
| not ended by a disallowed event (abstain) (pass) | 497 |
| open (nothing ends it in the clip) (pass) | 31 |
| road_entry: no zone (pass) | 8 |

Mệnh đề quan hệ (quy tắc 28/11) đi tới được khi duyệt mọi cặp mã chính:

| Mệnh đề | Số cặp kích hoạt | Ví dụ |
| --- | --- | --- |
| override: same family, other parameter | 10 | P.127 → P.127 |
| overlap: same code and parameter | 34 | P.125 → P.125 |
| overlap: action included | 1 | P.130 → P.131a |
| supplement | 482 | P.125 → P.125 |

Mệnh đề đã bỏ (29/11): "override khi biển sau là biển hết cấm của biển trước". Biển DP.* là `marker`, không có vùng (`no_zone`), nên không bao giờ là biển sau đang có hiệu lực: mutant xoá mệnh đề này sống sót, và duyệt mọi cặp mã cho 0 ca kích hoạt. Biển hết cấm vẫn kết thúc vùng qua `ends_at` (sự kiện), có test luật L06, L20.

## O2b. Path xuất hiện trong dữ liệu

Nhãn vàng (train + val + test), mã | lý do kết thúc:

| Mã \| lý do | Số |
| --- | --- |
| P.102 | no zone | 82 |
| P.127 | intersection | 7 |
| P.127 | intersection (assumed, speed zone end not seen) | 1 |
| P.127 | no zone | 1 |
| P.130 | intersection | 40 |
| P.130 | no zone | 2 |
| P.130 | same_family_sign | 1 |
| P.131a | intersection | 77 |
| P.131a | no zone | 3 |
| P.131a | same_family_sign | 3 |
| P.131a | unsure | 1 |

**Nhãn vàng trái ontology:** lý do kết thúc không có trong `ends_at` của mã: {'P.130 | same_family_sign': 1, 'P.131a | same_family_sign': 3}; quan hệ vàng khác quy tắc 28/11: không có.

Quan hệ vàng:

| Quan hệ: trước → sau | Số |
| --- | --- |
| overlap: P.127 → P.127 | 3 |
| overlap: P.130 → P.130 | 11 |
| overlap: P.130 → P.131a | 5 |
| overlap: P.131a → P.131a | 26 |
| supplement: P.127 → P.130 | 6 |
| supplement: P.127 → P.131a | 2 |
| supplement: P.130 → P.127 | 2 |
| supplement: P.131a → P.130 | 4 |

Atom ASP trong các run test cuối (vlm_perc_text_q4b_test_v3, hub_text_rb2_test, hub_serial2_rb2_test, hub_enc_rb2_test, hub_mlp_rb2_test, hub_v3b_rb2_test, perc_rules_cls_test):

| Atom | Số |
| --- | --- |
| abstain: earlier_valid_event_skipped | 15 |
| abstain: sign_has_no_zone | 228 |
| no_zone_reason: not_ego_road | 46 |
| no_zone_reason: road_entry | 182 |
| relation: overlap | 1252 |
| relation: supplement | 279 |
| zone_end_event | 686 |
| zone_open | 86 |

## O2c. Perception đi tới được

- Mã trong phạm vi có lớp detector: {'P.130': True, 'P.131a': True, 'P.127': True, 'P.102': True}
- 25 mã chính không có lớp detector (perception không đề xuất được, chỉ kiểm bằng tình huống): DP.127, DP.133, P.101, P.127a, P.127b, P.127c, R.411, R.412a, R.412b, R.412c, R.412d, R.412e, R.412f, R.412g, R.412h, R.412i, R.412j, R.412k, R.412l, R.412m, R.412n, R.412o, R.412p, R.415a, R.415b

| Sự kiện kết thúc của mã trong phạm vi | Pipeline quan sát được? |
| --- | --- |
| DP.134 | pipeline chưa sinh sự kiện này: chỉ kiểm bằng tình huống |
| DP.135 | pipeline chưa sinh sự kiện này: chỉ kiểm bằng tình huống |
| designated_stop_area | pipeline chưa sinh sự kiện này: chỉ kiểm bằng tình huống |
| intersection | P4 ứng viên + VLM xác nhận (pipeline đang dùng) |
| same_family_sign | pipeline chưa sinh sự kiện này: chỉ kiểm bằng tình huống |

## O3b. Atom được phủ bởi các tình huống ngẫu nhiên

| Atom | Số lần |
| --- | --- |
| abstain:applies_unknown | 1559 |
| abstain:earlier_valid_event_skipped | 17 |
| abstain:end_type_not_allowed | 3321 |
| abstain:end_unknown | 863 |
| abstain:length_not_allowed | 467 |
| abstain:length_unknown | 605 |
| abstain:open_but_length_ends_in_clip | 10 |
| abstain:open_but_valid_end_observed | 85 |
| abstain:sign_has_no_zone | 6441 |
| no_zone_reason | 6955 |
| relation:overlap | 121 |
| relation:override | 19 |
| relation:supplement | 1363 |
| zone | 242 |
| zone_end_event | 145 |
| zone_open | 590 |

## O3a. Mutation

```
KILLED   drop 'not skipped' for event ends                tests/test_asp_zone.py::test_case[02_skipped_earlier_event] - Assertio...
KILLED   blocked (applies unsure) still gets a zone       tests/test_asp_zone.py::test_relation_case[08_no_zone_and_applies] - A...
KILLED   drop the length-skip rule                        tests/test_asp_zone.py::test_case[11_length_skipped_by_earlier_end] - ...
KILLED   length without the S.501 check                   tests/test_asp_zone.py::test_case[13_length_not_allowed] - AssertionEr...
KILLED   markers create zones                             tests/test_asp_zone.py::test_case[14_marker_is_not_a_regulation] - Ass...
KILLED   events before the start count                    tests/test_asp_zone.py::test_legal_case_against_ontology[L27_offset_start_ignores_e
KILLED   low-confidence events force an end               tests/test_asp_zone.py::test_case[03_low_conf_alley_ignored] - Asserti...
KILLED   open ok although the length ended in the clip    tests/test_asp_zone.py::test_case[15_open_but_length_ends_in_clip] - A...
KILLED   open ok although a valid end was seen            tests/test_asp_zone.py::test_case[06_open_but_end_observed] - Assertio...
KILLED   authority order reversed                         tests/test_asp_zone.py::test_case[07_priority_officer_over_sign] - Ass...
KILLED   temporary beats temporary                        tests/test_asp_zone.py::test_case[17_priority_two_temporary_no_winner]
KILLED   P.127 suppresses R.420 as a whole                tests/test_asp_zone.py::test_case[18_priority_speed_inside_urban_area_scoped]
KILLED   open/open overlap missing                        tests/test_asp_zone.py::test_case[19_priority_open_zones_overlap] - As...
KILLED   road-entry signs get a zone                      tests/test_ontology_check.py::test_every_path_scenario - AssertionErro...
KILLED   not-ego-road signs get a zone                    tests/test_asp_zone.py::test_relation_case[08_no_zone_and_applies] - A...
KILLED   applies=unsure is not blocked                    tests/test_asp_zone.py::test_relation_case[08_no_zone_and_applies] - A...
KILLED   low-confidence events end a zone before a later sign tests/test_ontology_check.py::test_differential_random - AssertionErro...
KILLED   relations across an ended zone                   tests/test_asp_zone.py::test_relation_case[07_no_relation_after_intersection]
KILLED   a sign relates to an earlier one                 tests/test_asp_zone.py::test_relation_case[04_new_speed_overrides] - A...
KILLED   equal parameters count as different              tests/test_asp_zone.py::test_relation_case[06_same_speed_is_overlap]
KILLED   same family always overrides                     tests/test_asp_zone.py::test_relation_case[06_same_speed_is_overlap]
KILLED   same code overlaps whatever the parameter        tests/test_asp_zone.py::test_relation_case[10_reserved_lane_other_lane_is_supplemen
KILLED   action inclusion reversed                        tests/test_asp_zone.py::test_relation_case[02_p131a_inside_p130_is_overlap]
KILLED   supplement with a no-zone sign                   tests/test_ontology_check.py::test_every_code_pair_matches_reference
KILLED   override does not end the earlier zone           tests/test_asp_zone.py::test_relation_case[04_new_speed_overrides] - A...
KILLED   non-segment signs open relations                 tests/test_ontology_check.py::test_every_code_pair_matches_reference
KILLED   override only within one code                    tests/test_asp_zone.py::test_relation_case[06_same_speed_is_overlap]

27/27 mutants killed; survivors: []; unexpected: []
```
