% clause: QCVN 41:2024 Điều 26.8 (tr. 23) - a confident junction before DP.135 ends P.130 first
regulation(r1). reg_sign(r1,"P.130"). start_s(r1,1000).
event(e1,"intersection",1800). event_conf(e1,90).
event(e2,"DP.135",2600). event_conf(e2,95). chosen_end(r1,e2).
% expect: abstain(r1,earlier_valid_event_skipped)
