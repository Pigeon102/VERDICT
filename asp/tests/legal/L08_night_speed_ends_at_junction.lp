% clause: QCVN 41:2024 Điều 26.8 (tr. 23) - P.127(a,b,c) ends at the next adjoining junction
regulation(r1). reg_sign(r1,"P.127a"). start_s(r1,0).
regulation(r2). reg_sign(r2,"P.127a"). start_s(r2,0).
event(e1,"intersection",1500). event_conf(e1,90).
event(e2,"R.421",6000). event_conf(e2,95).
event(e3,"minor_access",800). event_conf(e3,90).
chosen_end(r1,e1). chosen_end(r2,e3).
% expect: zone(r1,0,1500)
% expect: abstain(r2,end_type_not_allowed)
