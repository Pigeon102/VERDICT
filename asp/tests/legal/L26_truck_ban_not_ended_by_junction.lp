% clause: QCVN 41:2024 Điều 26.3 (tr. 22) - P.106a has no end, a junction does not end it
regulation(r1). reg_sign(r1,"P.106a"). start_s(r1,1000).
event(e1,"intersection",2000). event_conf(e1,95). chosen_end(r1,e1).
% expect: abstain(r1,end_type_not_allowed)
