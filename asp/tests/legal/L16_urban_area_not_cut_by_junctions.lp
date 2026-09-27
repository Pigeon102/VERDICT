% clause: QCVN 41:2024 Điều 34.3, Phụ lục D.17 (tr. 28, 127) - junctions do not end R.420
regulation(r1). reg_sign(r1,"R.420"). start_s(r1,0).
regulation(r2). reg_sign(r2,"R.420"). start_s(r2,0).
event(e1,"intersection",3000). event_conf(e1,95).
event(e2,"R.421",9000). event_conf(e2,95).
chosen_end(r1,e1). chosen_end(r2,e2).
% expect: abstain(r1,end_type_not_allowed)
% expect: zone(r2,0,9000)
% expect_not: abstain(r2,earlier_valid_event_skipped)
