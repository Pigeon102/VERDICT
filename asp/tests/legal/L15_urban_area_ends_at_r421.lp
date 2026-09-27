% clause: QCVN 41:2024 Phụ lục D.17 c (tr. 127) - the urban area runs from R.420 to R.421
regulation(r1). reg_sign(r1,"R.420"). start_s(r1,0).
event(e1,"R.421",9000). event_conf(e1,95). chosen_end(r1,e1).
% expect: zone(r1,0,9000)
