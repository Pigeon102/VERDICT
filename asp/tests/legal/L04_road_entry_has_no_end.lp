% clause: QCVN 41:2024 Điều 26.3 (tr. 22) - P.101..P.120 have no scope and no end sign
regulation(r1). reg_sign(r1,"P.102"). start_s(r1,1000).
regulation(r2). reg_sign(r2,"P.102"). start_s(r2,1000).
event(e1,"intersection",2000). event_conf(e1,90).
chosen_end(r1,e1). chosen_open(r2).
% expect: abstain(r1,end_type_not_allowed)
% expect: zone_open(r2,1000)
