% clause: QCVN 41:2024 Điều 26.8 + Phụ lục B.27a a (tr. 23, 91) - P.127a ends at the EARLIEST of the next junction, R.421, DP.135
% A confident junction lies before R.421: choosing R.421 skips it (docs/07_quyet_dinh_ontology.md, decision 2).
regulation(r1). reg_sign(r1,"P.127a"). start_s(r1,0).
event(e1,"intersection",1500). event_conf(e1,90).
event(e2,"R.421",6000). event_conf(e2,95).
chosen_end(r1,e2).
% expect: abstain(r1,earlier_valid_event_skipped)
% expect_not: zone(r1,0,6000)
