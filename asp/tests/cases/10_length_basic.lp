% End by the S.501 length: sign at 100 m, S.501 "300 m" -> zone [100, 400].
supp_allowed("P.128","S.501"). ends_at("P.128","DP.135").
regulation(r1). reg_sign(r1,"P.128"). start_s(r1,1000). extent_len(r1,3000). chosen_length(r1).
% expect: zone(r1,1000,4000)
% expect_not: zone_end_event(r1,_)
