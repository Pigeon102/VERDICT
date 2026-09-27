% clause: QCVN 41:2024 Điều 26.7 (tr. 23) - P.124 acts at the junction
regulation(r1). reg_sign(r1,"P.124a"). start_s(r1,1000).
event(e1,"intersection",1300). event_conf(e1,90). chosen_end(r1,e1).
% expect: zone(r1,1000,1300)
