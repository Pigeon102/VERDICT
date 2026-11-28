% A sign that does not govern ego's road neither relates to nor ends an active zone.
% expect_not: relation(r1,r2,overlap)
% expect: zone(r1,100,300)
regulation(r1). reg_sign(r1,"P.131a"). start_s(r1,100). chosen_end(r1,e1).
regulation(r2). reg_sign(r2,"P.131a"). start_s(r2,150). applies(r2,no).
event(e1,"intersection",300). event_conf(e1,90).
