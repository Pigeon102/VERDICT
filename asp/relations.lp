% =====================================================================
% relations.lp - relations between regulations whose zones meet, and the
% "applies to ego road" / no-zone cases. Used together with zone.lp and
% ontology/build/facts.lp (task D3/R1, experiments/verdict/PLAN.md §1.1, §5).
%
% Rule of 28/11: a segment sign ends at the first intersection after its pass point. If another
% in-scope sign is passed before that, the two are related in exactly one way:
%   override   - same family with a different parameter (a new speed limit): the earlier zone ends at
%                the later sign's pass point
%   (End signs DP.* are markers with no zone of their own: they end a zone as an ends_at EVENT, never as
%    a relation. A former clause "override if the later sign terminates the earlier" could never fire for
%    that reason and was removed after the ontology check, experiments/verdict/ONTOLOGY_CHECK.md, 29/11.)
%   overlap    - same code and same parameter (a reminder), or the later sign's action is included in
%                the earlier sign's action (P.131a inside a P.130 zone): nothing changes
%   supplement - anything else (P.130 after P.131a adds "no stopping"; P.127 inside a no-parking zone):
%                both zones hold
%
% Extra input facts (verdict.reasoning.sv_facts):
%   param(R, V).                parameter of R (speed in km/h); absent when the code has none
%   applies(R, yes|no|unsure).  does R govern ego's road (VLM / perception answer)
% Output (besides zone.lp's):
%   relation(R1, R2, Rel).      R2 passed while R1 is active
%   no_zone(R) with no_zone_reason(R, road_entry | not_ego_road | marker)
% =====================================================================

% ---- no zone: road-entry signs (Điều 26.3) and signs that do not govern ego's road
no_zone(R) :- reg_sign(R, C), extent_kind(C, road_entry).
no_zone(R) :- applies(R, no).
no_zone_reason(R, road_entry)   :- reg_sign(R, C), extent_kind(C, road_entry).
no_zone_reason(R, not_ego_road) :- applies(R, no), reg_sign(R, C), not extent_kind(C, road_entry).
no_zone_reason(R, marker)       :- reg_sign(R, C), extent_kind(C, marker).
blocked(R) :- applies(R, unsure), not no_zone(R).
abstain(R, applies_unknown) :- blocked(R).

% ---- relations
zone_sign(R) :- reg_sign(R, C), extent_kind(C, segment), not no_zone(R).

% R1 is already ended (by an observed, confident event of an allowed type) before S2.
% Events only, not other signs: keeps the relation layer stratified (no loop through override ends).
base_ended_before(R1, S2) :- zone_sign(R1), reg_sign(R1, C), ends_at(C, T), event(E, T, S), high_conf(E),
                             start_s(R1, S1), S > S1, start_s(R2, S2), S < S2.
active_at(R1, R2) :- zone_sign(R1), regulation(R2), R1 != R2, not no_zone(R2),
                     start_s(R1, S1), start_s(R2, S2), S1 < S2, not base_ended_before(R1, S2).

param_differs(R1, R2) :- param(R1, V1), param(R2, V2), V1 != V2.

relation(R1, R2, override) :- active_at(R1, R2), reg_sign(R1, C1), reg_sign(R2, C2),
                              family(C1, F), family(C2, F), param_differs(R1, R2).
overlap_ok(R1, R2) :- active_at(R1, R2), reg_sign(R1, C), reg_sign(R2, C), not param_differs(R1, R2).
overlap_ok(R1, R2) :- active_at(R1, R2), reg_sign(R1, C1), reg_sign(R2, C2), C1 != C2,
                      norm_action(C1, A1), norm_action(C2, A2), action_includes(A1, A2).
relation(R1, R2, overlap) :- overlap_ok(R1, R2), not relation(R1, R2, override).
relation(R1, R2, supplement) :- active_at(R1, R2), zone_sign(R2),
                                not relation(R1, R2, override), not overlap_ok(R1, R2).

% ---- an override ends the earlier zone at the later sign's pass point: a valid, confident end.
% Declared directly (not as an event/3 fact) so that base_ended_before, which reads event/3, does not
% depend on relation/3 (keeps the program stratified: one answer set).
valid_end(R1, ov(R2), S2) :- relation(R1, R2, override), start_s(R2, S2).
high_conf(ov(R2))         :- relation(_, R2, override).

#show relation/3.
#show no_zone_reason/2.
