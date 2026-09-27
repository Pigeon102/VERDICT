% A confident DP.135 at 200 m comes before the S.501 end (400 m): choosing "length" skips it.
supp_allowed("P.128","S.501"). ends_at("P.128","DP.135").
regulation(r1). reg_sign(r1,"P.128"). start_s(r1,1000). extent_len(r1,3000). chosen_length(r1).
event(e1,"DP.135",2000). event_conf(e1,95).
% expect: abstain(r1,earlier_valid_event_skipped)
% expect_not: zone(r1,1000,4000)
