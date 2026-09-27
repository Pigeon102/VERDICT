% MLLM picks the end sign at 250m but skips a confident intersection at 180m.
ends_at("P.123a","intersection"). ends_at("P.123a","DP.135").
regulation(r1). reg_sign(r1,"P.123a"). start_s(r1,1000).
event(e1,"intersection",1800). event_conf(e1,90).
event(e2,"DP.135",2500). event_conf(e2,95).
chosen_end(r1,e2).
% expect: abstain(r1,earlier_valid_event_skipped)
% expect_not: zone(r1,1000,2500)
