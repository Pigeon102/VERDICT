% R.421 is not an allowed end type for P.123a.
ends_at("P.123a","intersection").
regulation(r1). reg_sign(r1,"P.123a"). start_s(r1,1000).
event(e1,"R.421",2000). event_conf(e1,90).
chosen_end(r1,e1).
% expect: abstain(r1,end_type_not_allowed)
% expect_not: zone(r1,1000,2000)
