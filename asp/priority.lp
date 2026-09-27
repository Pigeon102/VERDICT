% =====================================================================
% priority.lp - precedence between regulations (ontology tier 6).
% Source: QCVN 41:2024/BGTVT (docs/refs/QCVN_41_2024_BGTVT.txt). Draft, Person A verifies.
%
% Input facts (besides zone.lp's):
%   signal(X, Kind)      Kind in officer, traffic_light, sign, marking, roadside_device, sound_device
%   conflicts(X, Y)      X and Y give different instructions at the same place (symmetric)
%   temporary(X)         X is a temporary signal (e.g. sign with the "TẠM THỜI" plate, Điều 14.3)
% Output:
%   prevails(X, Y)       X wins over Y as a whole
%   prevails_on(X, Y, A) X wins over Y for aspect A only (Y stays effective otherwise)
%   suppressed(Y)        some X prevails over Y
%   effective(R)         regulation R with a zone that is not suppressed
% =====================================================================

% Điều 4.1: officer > traffic light > sign > marking > roadside devices > sound devices
authority(officer, 1). authority(traffic_light, 2). authority(sign, 3).
authority(marking, 4). authority(roadside_device, 5). authority(sound_device, 6).

conflict(X, Y) :- conflicts(X, Y).
conflict(X, Y) :- conflicts(Y, X).

prevails(X, Y) :- conflict(X, Y), signal(X, KX), signal(Y, KY),
                  authority(KX, AX), authority(KY, AY), AX < AY.

% Điều 4.2 (and 14.3): a temporary signal beats a fixed one of the same kind at the same place
prevails(X, Y) :- conflict(X, Y), temporary(X), not temporary(Y),
                  signal(X, K), signal(Y, K).

% Two zones overlap on the s axis; an open zone runs to the end of the clip (all four combinations).
overlaps(R1, R2) :- zone(R1, A1, B1), zone(R2, A2, B2), R1 != R2, A1 < B2, A2 < B1.
overlaps(R1, R2) :- zone(R1, A1, B1), zone_open(R2, A2), R1 != R2, A2 < B1.
overlaps(R1, R2) :- zone_open(R1, A1), zone(R2, A2, B2), R1 != R2, A1 < B2.
overlaps(R1, R2) :- zone_open(R1, _), zone_open(R2, _), R1 != R2.

% Phụ lục B.27a b: inside the range of P.127a (night speed), a P.127 sign governs.
% Both regulate only the speed, so P.127a is overridden as a whole.
prevails(R1, R2) :- reg_sign(R1, "P.127"), reg_sign(R2, "P.127a"), overlaps(R1, R2).

% Phụ lục D.17 d: inside R.420 (urban area), a P.127 sign governs the SPEED. R.420 also carries the
% other urban-area rules, so it stays effective: the override is scoped to one aspect.
prevails_on(R1, R2, speed) :- reg_sign(R1, "P.127"), reg_sign(R2, "R.420"), overlaps(R1, R2).

suppressed(Y) :- prevails(_, Y).
effective(R) :- zone(R, _, _), not suppressed(R).
effective(R) :- zone_open(R, _), not suppressed(R).

#show prevails/2.
#show prevails_on/3.
#show suppressed/1.
#show effective/1.
