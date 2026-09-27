% =====================================================================
% zone.lp - Regulatory Zone computation and check of the MLLM's choice
% of termination event. Part of the M1 verification chain:
%   Regulatory IR -> ontology validator -> ASP (this file) -> zone / abstain
%
% Input facts (written by verdict.reasoning.facts):
%   regulation(R).
%   reg_sign(R, Code).          main sign code, e.g. reg_sign(r17, "P.123a")
%   start_s(R, S).              zone start, integer = metres x s_scale (incl. S.502 offset)
%   event(E, Type, S).          candidate event from the evidence packet;
%                               Type is "intersection", "same_family_sign",
%                               "video_end" or a sign code such as "DP.135"
%   event_conf(E, C).           detector / event confidence, integer percent
%   chosen_end(R, E).           IR termination.event = E        (exactly one of
%   chosen_open(R).             IR termination.event = "open"    these three
%   chosen_unknown(R).          IR termination.event = "unknown" per R)
% Ontology facts (ontology/build/facts.lp):
%   ends_at(Code, Type).        Type of event that can end a zone of Code
%
% Output:
%   zone(R, S0, S).             zone of R is [S0, S]
%   zone_end_event(R, E).
%   zone_open(R, S0).           video ended before any valid end event
%   abstain(R, Reason).
% =====================================================================

#const conf_min = 70.

high_conf(E) :- event_conf(E, C), C >= conf_min.

% An event can end the zone if its type is allowed for the sign code
% and it lies after the zone start.
valid_end(R, E, S) :- reg_sign(R, Code), ends_at(Code, T), event(E, T, S),
                      start_s(R, S0), S > S0.
has_valid(R, E)   :- valid_end(R, E, _).
any_high_valid(R) :- valid_end(R, E, _), high_conf(E).

chosen_valid(R, E, S) :- chosen_end(R, E), valid_end(R, E, S).

% The MLLM skipped a valid, high-confidence event that comes earlier.
skipped(R) :- chosen_valid(R, E, S), valid_end(R, E2, S2), high_conf(E2), S2 < S.

zone(R, S0, S)      :- chosen_valid(R, E, S), start_s(R, S0), not skipped(R).
zone_end_event(R, E) :- chosen_valid(R, E, _), not skipped(R).
zone_open(R, S0)    :- chosen_open(R), start_s(R, S0), not any_high_valid(R).

abstain(R, end_type_not_allowed)        :- chosen_end(R, E), not has_valid(R, E).
abstain(R, earlier_valid_event_skipped) :- skipped(R).
abstain(R, open_but_valid_end_observed) :- chosen_open(R), any_high_valid(R).
abstain(R, end_unknown)                 :- chosen_unknown(R).

#show zone/3.
#show zone_end_event/2.
#show zone_open/2.
#show abstain/2.
