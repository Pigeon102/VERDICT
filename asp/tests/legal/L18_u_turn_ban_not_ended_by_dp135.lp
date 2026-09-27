% clause: QCVN 41:2024 Điều 26.7, Phụ lục B.35 b (tr. 23, 95) - DP.135 does not list P.124
regulation(r1). reg_sign(r1,"P.124a"). start_s(r1,1000).
event(e1,"DP.135",1300). event_conf(e1,95). chosen_end(r1,e1).
% expect: abstain(r1,end_type_not_allowed)
