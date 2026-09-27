% clause: QCVN 41:2024 Điều 26.8, Phụ lục F.1 (tr. 23, 151) - the S.501 length is an upper bound; an earlier junction ends P.127
regulation(r1). reg_sign(r1,"P.127"). start_s(r1,1000). extent_len(r1,5000). chosen_length(r1).
regulation(r2). reg_sign(r2,"P.127"). start_s(r2,1000). extent_len(r2,5000).
event(e1,"intersection",3000). event_conf(e1,90). chosen_end(r2,e1).
% expect: abstain(r1,earlier_valid_event_skipped)
% expect: zone(r2,1000,3000)
