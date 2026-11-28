% P.130 passed inside a P.131a zone adds "no stopping": supplement, both zones hold.
% expect: relation(r1,r2,supplement)
% expect: zone(r1,100,300)
% expect: zone(r2,150,300)
regulation(r1). reg_sign(r1,"P.131a"). start_s(r1,100). chosen_end(r1,e1).
regulation(r2). reg_sign(r2,"P.130").  start_s(r2,150). chosen_end(r2,e1).
event(e1,"intersection",300). event_conf(e1,90).
