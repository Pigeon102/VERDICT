% clause: QCVN 41:2024 Điều 26.6, Phụ lục B.35 b (tr. 23, 95) - P.123 acts at its junction; DP.135 lists P.121, P.125-P.131 only
regulation(r1). reg_sign(r1,"P.123a"). start_s(r1,1000).
event(e1,"DP.135",1800). event_conf(e1,95). chosen_end(r1,e1).
% expect: abstain(r1,end_type_not_allowed)
