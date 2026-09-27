% "open" chosen, but the S.501 length (300 m from 100 m = 400 m) ends before the clip (600 m).
supp_allowed("P.128","S.501").
regulation(r1). reg_sign(r1,"P.128"). start_s(r1,1000). extent_len(r1,3000). chosen_open(r1).
event(ev,"video_end",6000). event_conf(ev,100).
% expect: abstain(r1,open_but_length_ends_in_clip)
% expect_not: zone_open(r1,1000)
