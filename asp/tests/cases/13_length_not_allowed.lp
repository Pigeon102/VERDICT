% "length" for a sign that takes no S.501 (no supp_allowed fact).
regulation(r1). reg_sign(r1,"P.102"). start_s(r1,1000). extent_len(r1,3000). chosen_length(r1).
% expect: abstain(r1,length_not_allowed)
% expect_not: zone(r1,1000,4000)
