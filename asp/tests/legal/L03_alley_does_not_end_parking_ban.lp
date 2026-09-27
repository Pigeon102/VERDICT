% clause: QCVN 41:2024 Điều 26.9 (tr. 23) - junctions with alleys/driveways do not end a prohibition
regulation(r1). reg_sign(r1,"P.130"). start_s(r1,1000).
regulation(r2). reg_sign(r2,"P.130"). start_s(r2,1000).
event(e1,"minor_access",1500). event_conf(e1,90).
event(e2,"intersection",3000). event_conf(e2,90).
chosen_end(r1,e1). chosen_end(r2,e2).
% expect: abstain(r1,end_type_not_allowed)
% expect: zone(r2,1000,3000)
% expect_not: abstain(r2,earlier_valid_event_skipped)
