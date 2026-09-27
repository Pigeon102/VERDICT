% Điều 4.1: a traffic officer's instruction prevails over a sign at the same place.
signal(off1, officer). signal(sg1, sign). conflicts(off1, sg1).
% expect: prevails(off1,sg1)
% expect: suppressed(sg1)
% expect_not: suppressed(off1)
