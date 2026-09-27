% Điều 4.1: officer > traffic light > sign.
signal(o, officer). signal(l, traffic_light). signal(s, sign).
conflicts(o, l). conflicts(l, s).
% expect: prevails(o,l)
% expect: prevails(l,s)
% expect_not: prevails(l,o)
