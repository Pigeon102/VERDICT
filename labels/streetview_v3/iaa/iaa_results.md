# Inter-annotator agreement (second annotator: nhut)

Sample: 30 regulations, 30 labelled by the second annotator (status ok). The gold side is the final label in `annotations/`.

| Field | Agreement |
| --- | --- |
| Sign code | 22/30 = 73% (95% CI 56 to 86%) |
| Applies to the ego road (yes / no) | 22/29 = 76% (95% CI 58 to 88%); Cohen's kappa -0.06; 1 items left out (unsure on either side) |
| Pass frame within 1 s | 18/22 = 82% (95% CI 61 to 93%); median absolute difference 0.72 s |
| End kind (intersection) | 11/19 = 58% (95% CI 36 to 77%) |
| End time within 3 s | 8/19 = 42% (95% CI 23 to 64%) |

## Breakdown

| Field | Agreement |
| --- | --- |
| Applies, signs that create a zone (P.130, P.131a, P.127) | 19/20 = 95% (95% CI 76 to 99%) |
| Applies, signs without a zone (P.102 and other entry bans) | 3/9 = 33% (95% CI 12 to 65%) |
| Sign code, P.130 and P.131a counted as one family | 23/30 = 77% (95% CI 59 to 88%); 2 items without a code from the second annotator |
| End time within 3 s, where both gave an end time | 8/15 = 53% (95% CI 30 to 75%) |
| Second annotator chose "still open" where the gold has an end | 5 |
