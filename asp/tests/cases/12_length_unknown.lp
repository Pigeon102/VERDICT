% "length" chosen but the IR gives no length.
supp_allowed("P.128","S.501").
regulation(r1). reg_sign(r1,"P.128"). start_s(r1,1000). chosen_length(r1).
% expect: abstain(r1,length_unknown)
