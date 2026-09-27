% Phụ lục B.27a b: inside the range of P.127a, a P.127 sign governs.
ends_at("P.127a","R.421"). ends_at("P.127","DP.134").
regulation(night). reg_sign(night,"P.127a"). start_s(night,0).
event(e9,"R.421",5000). event_conf(e9,95). chosen_end(night,e9).
regulation(day). reg_sign(day,"P.127"). start_s(day,1000).
event(e8,"DP.134",2000). event_conf(e8,95). chosen_end(day,e8).
% expect: prevails(day,night)
% expect: effective(day)
% expect_not: effective(night)
