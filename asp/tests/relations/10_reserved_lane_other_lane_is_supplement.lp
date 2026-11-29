% Two reserved-lane signs of the same code: another lane adds a rule (supplement), the same lane repeats it (overlap).
% R.412a has a lane parameter and no family, so a different parameter is not an override.
% expect: relation(r1,r2,supplement)
% expect: relation(r1,r3,overlap)
% expect_not: relation(r1,r2,overlap)
regulation(r1). reg_sign(r1,"R.412a"). param(r1,1). start_s(r1,100). chosen_end(r1,e1).
regulation(r2). reg_sign(r2,"R.412a"). param(r2,2). start_s(r2,150). chosen_end(r2,e1).
regulation(r3). reg_sign(r3,"R.412a"). param(r3,1). start_s(r3,200). chosen_end(r3,e1).
event(e1,"intersection",300). event_conf(e1,90).
