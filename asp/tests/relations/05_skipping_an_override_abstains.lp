% The VLM ends the 80 zone at the intersection and ignores the 60 sign passed earlier: rejected.
% expect: abstain(r1,earlier_valid_event_skipped)
% expect_not: zone(r1,100,400)
regulation(r1). reg_sign(r1,"P.127"). param(r1,80). start_s(r1,100). chosen_end(r1,e1).
regulation(r2). reg_sign(r2,"P.127"). param(r2,60). start_s(r2,200). chosen_end(r2,e1).
event(e1,"intersection",400). event_conf(e1,90).
