% An end sign (marker) taken as the regulation: no zone, abstain.
extent_kind("DP.135",marker).
regulation(r1). reg_sign(r1,"DP.135"). start_s(r1,1000). chosen_open(r1).
% expect: abstain(r1,sign_has_no_zone)
% expect_not: zone_open(r1,1000)
