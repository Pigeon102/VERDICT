% =====================================================================
% zone.lp - Regulatory Zone computation and check of the MLLM's choice
% of termination. Part of the M1 verification chain:
%   Regulatory IR -> ontology validator -> ASP (this file) -> zone / abstain
% Legal basis: QCVN 41:2024/BGTVT Điều 26 (docs/05_thiet_ke_ontology.md).
%
% Input facts (written by verdict.reasoning.facts):
%   regulation(R).
%   reg_sign(R, Code).          main sign code, e.g. reg_sign(r17, "P.130")
%   start_s(R, S).              zone start, integer = metres x s_scale (incl. S.502 offset)
%   event(E, Type, S).          candidate event from the evidence packet; Type is a generic
%                               event ("intersection", "minor_access", "video_end", ...) or a
%                               sign code such as "DP.135"
%   event_conf(E, C).           detector / event confidence, integer percent
%   extent_len(R, L).           length read from S.501 (IR extent.length_m), x s_scale
%   exactly one of:
%   chosen_end(R, E).           IR termination.event = E
%   chosen_open(R).             IR termination.event = "open" (or the video_end event)
%   chosen_unknown(R).          IR termination.event = "unknown"
%   chosen_length(R).           IR termination.event = "length" (ends after extent_len)
% Ontology facts (ontology/build/facts.lp):
%   ends_at(Code, Type).  extent_kind(Code, Kind).  supp_allowed(Code, Supp).
%
% Output:
%   zone(R, S0, S).             zone of R is [S0, S]
%   zone_end_event(R, E).       the event that ends it (not for a "length" end)
%   zone_open(R, S0).           the clip ended before the zone did
%   abstain(R, Reason).
%
% Principle: a zone ends at the EARLIEST valid end (Điều 26.8 lists alternatives; B.27a, F.1
% give upper bounds). A choice that skips an earlier valid, confident end is rejected.
% =====================================================================

#const conf_min = 70.

% blocked/1, applies/2, param/2: defined by relations.lp when it is loaded (streetview pipeline).
#defined blocked/1.
#defined applies/2.
#defined param/2.
#defined action_includes/2.
#defined norm_action/2.

high_conf(E) :- event_conf(E, C), C >= conf_min.

% End signs / zone markers (DP.13x, R.421) end other regulations; they are not one.
no_zone(R) :- reg_sign(R, Code), extent_kind(Code, marker).

% An event can end the zone if its type is allowed for the sign code and it lies after the start.
valid_end(R, E, S) :- reg_sign(R, Code), ends_at(Code, T), event(E, T, S),
                      start_s(R, S0), S > S0.
has_valid(R, E)   :- valid_end(R, E, _).
any_high_valid(R) :- valid_end(R, E, _), high_conf(E).

chosen_valid(R, E, S) :- chosen_end(R, E), valid_end(R, E, S).

% --- end by the S.501 length (Điều 26.5 for P.121/P.128; Phụ lục F.1 for any sign taking S.501)
has_length(R)     :- extent_len(R, _).
length_allowed(R) :- reg_sign(R, Code), supp_allowed(Code, "S.501").
length_end(R, S0 + L) :- chosen_length(R), start_s(R, S0), extent_len(R, L), length_allowed(R).

% The MLLM skipped a valid, high-confidence end that comes earlier than its choice.
skipped(R) :- chosen_valid(R, E, S), valid_end(R, E2, S2), high_conf(E2), S2 < S.
skipped(R) :- length_end(R, SL), valid_end(R, E2, S2), high_conf(E2), S2 < SL.

zone(R, S0, S)       :- chosen_valid(R, E, S), start_s(R, S0), not skipped(R), not no_zone(R), not blocked(R).
zone(R, S0, SL)      :- length_end(R, SL), start_s(R, S0), not skipped(R), not no_zone(R), not blocked(R).
zone_end_event(R, E) :- chosen_valid(R, E, _), not skipped(R), not no_zone(R), not blocked(R).

% "open": nothing ended the zone inside the clip.
video_end_s(SV) :- event(_, "video_end", SV).
length_ends_in_clip(R) :- start_s(R, S0), extent_len(R, L), length_allowed(R), video_end_s(SV), S0 + L < SV.
zone_open(R, S0) :- chosen_open(R), start_s(R, S0), not any_high_valid(R), not blocked(R),
                    not length_ends_in_clip(R), not no_zone(R).

abstain(R, sign_has_no_zone)             :- regulation(R), no_zone(R).
abstain(R, end_type_not_allowed)         :- chosen_end(R, E), not has_valid(R, E), not no_zone(R).
abstain(R, earlier_valid_event_skipped)  :- skipped(R), not no_zone(R).
abstain(R, open_but_valid_end_observed)  :- chosen_open(R), any_high_valid(R), not no_zone(R).
abstain(R, open_but_length_ends_in_clip) :- chosen_open(R), length_ends_in_clip(R), not no_zone(R).
abstain(R, length_not_allowed)           :- chosen_length(R), not length_allowed(R), not no_zone(R).
abstain(R, length_unknown)               :- chosen_length(R), not has_length(R), not no_zone(R).
abstain(R, end_unknown)                  :- chosen_unknown(R), not no_zone(R).

#show zone/3.
#show zone_end_event/2.
#show zone_open/2.
#show abstain/2.
