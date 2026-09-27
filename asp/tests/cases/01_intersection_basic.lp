% Sign at s=100m, intersection at s=250m, MLLM picks the intersection.
ends_at("P.123a","intersection"). ends_at("P.123a","DP.135").
regulation(r1). reg_sign(r1,"P.123a"). start_s(r1,1000).
event(e1,"intersection",2500). event_conf(e1,90).
chosen_end(r1,e1).
% expect: zone(r1,1000,2500)
% expect: zone_end_event(r1,e1)
% expect_not: abstain(r1,earlier_valid_event_skipped)
