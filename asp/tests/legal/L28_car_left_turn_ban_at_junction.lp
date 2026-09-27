% clause: QCVN 41:2024 Phụ lục B.3 b (tr. 81) - P.103c "Cấm xe ô tô rẽ trái" acts at the junction
regulation(r1). reg_sign(r1,"P.103c"). start_s(r1,1000).
event(e1,"intersection",1250). event_conf(e1,90). chosen_end(r1,e1).
% expect: zone(r1,1000,1250)
