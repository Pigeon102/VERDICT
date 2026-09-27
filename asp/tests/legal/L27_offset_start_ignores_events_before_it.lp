% clause: QCVN 41:2024 Điều 26.1 (tr. 22) - with S.502 the ban starts at the written distance (sign 100 m + 50 m)
regulation(r1). reg_sign(r1,"P.131a"). start_s(r1,1500).
event(e1,"intersection",1200). event_conf(e1,95).
event(e2,"intersection",3000). event_conf(e2,95). chosen_end(r1,e2).
% expect: zone(r1,1500,3000)
% expect_not: abstain(r1,earlier_valid_event_skipped)
