% clause: QCVN 41:2024 Phụ lục B.31 b -> B.30 b (tr. 93-94) - ends at a designated stopping/parking place
regulation(r1). reg_sign(r1,"P.131b"). start_s(r1,1000).
event(e1,"designated_stop_area",2200). event_conf(e1,90). chosen_end(r1,e1).
% expect: zone(r1,1000,2200)
