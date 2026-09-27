% clause: QCVN 41:2024 Điều 26.5 (tr. 22) - S.501 length or DP.135, whichever comes first, ends P.128
regulation(r1). reg_sign(r1,"P.128"). start_s(r1,1000). extent_len(r1,3000). chosen_length(r1).
regulation(r2). reg_sign(r2,"P.128"). start_s(r2,1000). extent_len(r2,3000).
event(e1,"DP.135",2000). event_conf(e1,95). chosen_end(r2,e1).
% expect: abstain(r1,earlier_valid_event_skipped)
% expect: zone(r2,1000,2000)
