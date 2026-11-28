% Same P.131a repeated before the intersection: overlap, both zones run to the intersection.
% expect: relation(r1,r2,overlap)
% expect: zone(r1,100,300)
% expect: zone(r2,150,300)
regulation(r1). reg_sign(r1,"P.131a"). start_s(r1,100). chosen_end(r1,e1).
regulation(r2). reg_sign(r2,"P.131a"). start_s(r2,150). chosen_end(r2,e1).
event(e1,"intersection",300). event_conf(e1,90).
