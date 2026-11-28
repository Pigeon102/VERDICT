% P.127 80 then P.127 60 before the intersection: override; the 80 zone ends at the 60 sign.
% expect: relation(r1,r2,override)
% expect: zone(r1,100,200)
% expect: zone(r2,200,400)
regulation(r1). reg_sign(r1,"P.127"). param(r1,80). start_s(r1,100). chosen_end(r1,ov(r2)).
regulation(r2). reg_sign(r2,"P.127"). param(r2,60). start_s(r2,200). chosen_end(r2,e1).
event(e1,"intersection",400). event_conf(e1,90).
