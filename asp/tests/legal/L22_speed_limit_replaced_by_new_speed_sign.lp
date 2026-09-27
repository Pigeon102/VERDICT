% clause: QCVN 41:2024 Phụ lục B.27 e (tr. 89) - a new speed sign replaces the old value (inferred, docs/07)
regulation(r1). reg_sign(r1,"P.127"). start_s(r1,1000).
event(e1,"same_family_sign",2500). event_conf(e1,90). chosen_end(r1,e1).
% expect: zone(r1,1000,2500)
