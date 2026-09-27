% clause: QCVN 41:2024 Điều 26.3 (tr. 22) - P.117 has no scope and no end sign
regulation(r1). reg_sign(r1,"P.117"). start_s(r1,1000).
event(e1,"intersection",2000). event_conf(e1,95). chosen_open(r1).
% expect: zone_open(r1,1000)
% expect_not: abstain(r1,open_but_valid_end_observed)
