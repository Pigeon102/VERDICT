% clause: QCVN 41:2024 Phụ lục B.25 c, B.35 b (tr. 88, 95) - DP.135 ends P.125
regulation(r1). reg_sign(r1,"P.125"). start_s(r1,1000).
event(e1,"DP.135",2500). event_conf(e1,95). chosen_end(r1,e1).
% expect: zone(r1,1000,2500)
