% clause: QCVN 41:2024 Phụ lục B.30 b (tr. 93) - P.130 ends at DP.135
regulation(r1). reg_sign(r1,"P.130"). start_s(r1,1000).
event(e1,"DP.135",2600). event_conf(e1,95). chosen_end(r1,e1).
% expect: zone(r1,1000,2600)
