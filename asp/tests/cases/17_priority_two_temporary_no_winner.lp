% Điều 4.2 only ranks temporary over fixed: two temporary signs of the same kind give no winner,
% while each still beats a conflicting fixed sign.
signal(t1, sign). signal(t2, sign). signal(fx, sign). temporary(t1). temporary(t2).
conflicts(t1, t2). conflicts(t1, fx).
% expect: prevails(t1,fx)
% expect_not: prevails(t1,t2)
% expect_not: prevails(t2,t1)
