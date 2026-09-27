% A low-confidence "intersection" at 180m (e.g. a small alley) does not block
% the MLLM's choice of the real intersection at 250m.
ends_at("P.123a","intersection").
regulation(r1). reg_sign(r1,"P.123a"). start_s(r1,1000).
event(e1,"intersection",1800). event_conf(e1,40).
event(e2,"intersection",2500). event_conf(e2,90).
chosen_end(r1,e2).
% expect: zone(r1,1000,2500)
% expect_not: abstain(r1,earlier_valid_event_skipped)
