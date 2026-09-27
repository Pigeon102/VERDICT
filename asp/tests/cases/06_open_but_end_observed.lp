% MLLM says "open" although a confident valid end event exists.
ends_at("P.123a","intersection").
regulation(r1). reg_sign(r1,"P.123a"). start_s(r1,1000).
event(e1,"intersection",2200). event_conf(e1,85).
chosen_open(r1).
% expect: abstain(r1,open_but_valid_end_observed)
% expect_not: zone_open(r1,1000)
