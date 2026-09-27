% =====================================================================
% verdict.lp - compliance reasoning (Milestone 2).
% STATUS: placeholder, out of M1 scope.
%
% Planned shape:
%   applicable(V, R)  :- vehicle in zone(R, S0, S1) at time t, lane/vehicle scope match,
%                        condition (time window) holds.
%   violation(V, R)   :- applicable(V, R), forbidden_action(V, R), not exception(V, R),
%                        all decisive premises hold.
%   abstain(V, R, W)  :- decisive premise W is unknown (e.g. lane, speed uncertainty).
% =====================================================================
