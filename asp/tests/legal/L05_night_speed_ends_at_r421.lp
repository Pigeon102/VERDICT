% clause: QCVN 41:2024 Phụ lục B.27a a (tr. 91) - P.127a applies up to R.421
regulation(r1). reg_sign(r1,"P.127a"). start_s(r1,0).
event(e1,"intersection",1500). event_conf(e1,90).
event(e2,"R.421",6000). event_conf(e2,95).
chosen_end(r1,e2).
% expect: zone(r1,0,6000)
% expect_not: abstain(r1,earlier_valid_event_skipped)
