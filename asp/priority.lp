% =====================================================================
% priority.lp - precedence and exceptions between regulations.
% STATUS: placeholder. Filled by Person A in steps O4-O5 (weeks 3-4).
%
% Planned content (see docs/05_thiet_ke_ontology.md, tier 6):
%   - a supplementary sign overrides the matching field of its main sign
%   - a more specific regulation overrides a more general one
%   - a newer sign of the same family replaces the older one
%     (already modelled in zone.lp as the event type "same_family_sign")
%   - hierarchy: traffic officer > traffic light > sign > road marking
%   - default limits apply when no sign is active (needs road-type facts)
%
% Every rule added here must come with at least one test case in asp/tests/cases/.
% =====================================================================
