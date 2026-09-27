% No valid end event before the video ends: the zone stays open.
ends_at("P.123a","intersection").
regulation(r1). reg_sign(r1,"P.123a"). start_s(r1,1000).
event(e9,"video_end",4000). event_conf(e9,100).
chosen_open(r1).
% expect: zone_open(r1,1000)
