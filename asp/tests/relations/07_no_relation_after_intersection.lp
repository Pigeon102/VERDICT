% The first zone already ended at an intersection before the second sign: no relation.
% expect_not: relation(r1,r2,overlap)
% expect: zone(r1,100,300)
% expect: zone(r2,400,600)
regulation(r1). reg_sign(r1,"P.131a"). start_s(r1,100). chosen_end(r1,e1).
regulation(r2). reg_sign(r2,"P.131a"). start_s(r2,400). chosen_end(r2,e2).
event(e1,"intersection",300). event_conf(e1,90).
event(e2,"intersection",600). event_conf(e2,90).
