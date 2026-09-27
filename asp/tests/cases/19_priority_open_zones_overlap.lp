% Two open zones overlap: P.127 (open) inside P.127a (open) still prevails (B.27a b).
regulation(night). reg_sign(night,"P.127a"). start_s(night,0). chosen_open(night).
regulation(day). reg_sign(day,"P.127"). start_s(day,1000). chosen_open(day).
% expect: prevails(day,night)
% expect: effective(day)
% expect_not: effective(night)
