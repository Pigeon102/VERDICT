% clause: QCVN 41:2024 Phụ lục B.35 (tr. 95) - DP.135 ends other prohibitions, it has no zone itself
regulation(r1). reg_sign(r1,"DP.135"). start_s(r1,1000). chosen_open(r1).
% expect: abstain(r1,sign_has_no_zone)
% expect_not: zone_open(r1,1000)
