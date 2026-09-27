% clause: QCVN 41:2024 Phụ lục B.34 b (tr. 95) - DP.134 only ends P.127
regulation(r1). reg_sign(r1,"P.125"). start_s(r1,1000).
event(e1,"DP.134",2500). event_conf(e1,95). chosen_end(r1,e1).
% expect: abstain(r1,end_type_not_allowed)
