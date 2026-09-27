% Điều 4.2: a temporary sign prevails over a fixed sign with a different meaning.
signal(tmp, sign). signal(fix, sign). temporary(tmp). conflicts(fix, tmp).
% expect: prevails(tmp,fix)
% expect_not: prevails(fix,tmp)
