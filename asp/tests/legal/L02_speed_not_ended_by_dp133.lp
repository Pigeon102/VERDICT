% clause: QCVN 41:2024 Phụ lục B.33 (tr. 95) - DP.133 only ends P.125 and P.126
regulation(r1). reg_sign(r1,"P.127"). start_s(r1,1000).
event(e1,"DP.133",4000). event_conf(e1,95). chosen_end(r1,e1).
% expect: abstain(r1,end_type_not_allowed)
% expect_not: zone(r1,1000,4000)
