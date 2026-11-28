% P.102 has no zone (Điều 26.3); a sign that does not govern ego's road has no zone; unsure -> abstain.
% expect: no_zone_reason(r1,road_entry)
% expect: no_zone_reason(r2,not_ego_road)
% expect: abstain(r3,applies_unknown)
% expect_not: zone(r2,150,300)
% expect_not: zone(r3,160,300)
% expect: zone(r4,170,300)
regulation(r1). reg_sign(r1,"P.102").  start_s(r1,100).
regulation(r2). reg_sign(r2,"P.131a"). start_s(r2,150). applies(r2,no).     chosen_end(r2,e1).
regulation(r3). reg_sign(r3,"P.131a"). start_s(r3,160). applies(r3,unsure). chosen_end(r3,e1).
regulation(r4). reg_sign(r4,"P.131a"). start_s(r4,170). applies(r4,yes).    chosen_end(r4,e1).
event(e1,"intersection",300). event_conf(e1,90).
