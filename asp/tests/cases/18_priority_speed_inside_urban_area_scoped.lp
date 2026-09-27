% Phụ lục D.17 d: inside R.420, P.127 governs the speed only; R.420 stays effective.
ends_at("R.420","R.421"). ends_at("P.127","DP.134").
regulation(urban). reg_sign(urban,"R.420"). start_s(urban,0).
event(e1,"R.421",8000). event_conf(e1,95). chosen_end(urban,e1).
regulation(sp). reg_sign(sp,"P.127"). start_s(sp,2000).
event(e2,"DP.134",4000). event_conf(e2,95). chosen_end(sp,e2).
% expect: prevails_on(sp,urban,speed)
% expect: effective(urban)
% expect: effective(sp)
% expect_not: suppressed(urban)
