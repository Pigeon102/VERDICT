# Talk script: Part 2, the ontology (slides 10 to 23)

A speaking script for the ontology part of the progress report. The lines to say are in English, to match the slides. Stage notes in *italics* are in Vietnamese: what to point at, and what to skip if time is short. Slide numbers follow `docs/slides/VERDICT_progress_2026-09-28_v3.pptx`.

Target length: about 9 minutes. The "[short]" marks show what to keep if you only have 4 minutes.

---

## Slide 10. 2a. Ontology: What It Is For (about 1 min) [short]

> Part 2 is the ontology. By ontology we mean the traffic sign regulation, QCVN 41 of 2024, written in a form that programs can use. It says which signs exist, what each one means, what the supplementary plates change, where each sign stops applying, and which sign wins when two apply at once.
>
> We need it for three reasons.
>
> First, it keeps the language model inside the law. The model may only answer with the sign codes, plates and end reasons that the ontology lists for that sign. An answer in that closed vocabulary can be checked. Free text cannot.
>
> Second, it is the single source for every part of the system: the detector's class names, the model's answer form, the form check, the logic rules, and the labeling tool all come from the same files.
>
> Third, it gives a result on its own: a table of what a dashcam can check at all. Of the 27 signs that have a zone or a ban, 9 can be observed directly, 16 can be estimated with some uncertainty, and 2 can never be checked from video: the height limit and the no-horn sign. For those two the system always abstains.

*Nhấn mạnh ý thứ nhất: đây là lý do chính cần ontology.*

## Slide 11. 2b. Where the Knowledge Comes From (about 45 s)

> All of it comes from the original legal text: Circular 51 of 2024 with QCVN 41, 403 pages, downloaded from the government portal. We use six parts of it. Article 26 is the most important: it says where prohibition signs apply and where they end. Article 4 gives the priority between signals, and Appendices B, D and F give the meaning of each sign and plate.
>
> We also use the class list of the public detector dataset, to map each class to a QCVN code.
>
> When the text contradicts itself we go by the drawings in the regulation. For example, Article 22.1 lists P.103b and P.103c in the opposite order to Figure B.3. The drawing shows that P.103c is "no left turn for cars", and that is what we use.

*Nếu thiếu giờ: chỉ nói câu đầu và ví dụ P.103c.*

## Slide 12. 2c. How It Is Built (about 45 s) [short]

> We build it one sign at a time. We read the article, and write one YAML file per sign with a quote from the regulation.
>
> *(chỉ vào khung YAML)* This is the entry for P.130, "no stopping or parking". It says the sign forbids stopping or parking, its zone is a segment, and the zone ends at a junction, at the DP.135 sign, or at a designated stopping area. It lists the six plates it accepts, and the source: Article 26.8 and Appendix B.30 b, pages 23 and 93, with the quote.
>
> A loader program rejects combinations the regulation does not allow. For example, a no-entry sign with an end point is rejected, because Article 26.3 says those signs have no zone.
>
> The last field says `verified: false`. Every entry still has to be reviewed by the member who owns the ontology. I come back to that at the end.

## Slide 13. The Whole Ontology as One Graph (about 1 min) [short]

> This graph is drawn automatically from the YAML files, so it always matches the data. Signs that share every relation are grouped in one box.
>
> The five panels at the top and bottom are the five kinds of zone. The middle row lists every place where a zone can end: the dark boxes are end signs, the green ones are road events. A green arrow means "the zone of this sign can end here". The red dashed arrows are priority rules.
>
> So for example *(chỉ vào P.127)* the speed limit can end at a junction, at DP.134 or DP.135, or when a new speed limit sign appears.

## Slides 14 and 15. The Ontology Browser (about 1 min)

> For daily use we also generate a browser, in the style of the Gene Ontology browsers. It has 143 terms and 481 relations in eight aspects.
>
> *(slide 14)* On the left you search or browse a tree. In the middle, the selected term's parents are above and its children below. The other relations are lanes on the right: where the zone ends, which plates it accepts, which sign ends it, and which clauses of the regulation it comes from. On the right are the details, with the quote from the law and the open review notes.
>
> *(slide 15)* The second tab shows the whole ontology as one map, one colour per aspect.

*Nếu có máy chiếu và mạng: mở link trình duyệt, gõ "P.130" để demo trực tiếp thay cho 2 slide này. Nếu thiếu giờ: bỏ slide 15.*

## Slide 16. Not Every Prohibition Ends at a Junction (about 1 min) [short]

> This is the main thing we learned from reading the regulation. Our first draft assumed that every prohibition ends at the next junction. Article 26 says otherwise. There are six kinds of zone:
>
> - segment signs, like the speed limit or no parking, end at the next junction or at an end sign;
> - turn and U-turn bans apply only at the junction right after the sign;
> - no-entry signs have no zone at all: they ban entering the road;
> - distance signs, like no horn, apply for the length written on plate S.501;
> - the urban area sign R.420 lasts until R.421, and junctions do not end it;
> - and end signs create no zone; they end other signs' zones.
>
> One more detail: an alley, a small lane or a building entrance does not end a prohibition. Article 26.9 says the sign must be repeated after a real junction, except at alleys and entrances. So past an alley the ban still applies. We model the alley as its own event, and the junction finder has to tell the two apart.

*Đây là slide quan trọng nhất của phần ontology, nói chậm.*

## Slides 17 to 22. Layer by Layer (about 2.5 min)

> The ontology has six layers. I go through them quickly.

**Slide 17, layer 1, the sign catalogue.**

> Which signs exist, and which detector classes map to them. 39 of the 82 classes have a QCVN code. Each of the other 43 has a recorded reason: 14 still need a code lookup, 27 are outside this milestone, and 2 are traffic lights, not signs. The 12 speed-limit classes all map to P.127 and also give its value, from 10 to 120 kilometres per hour.

**Slide 18, layer 2, what each sign means.**

> Each main sign has a norm, forbidden, obligatory or informative, and the action it is about. 26 signs forbid something, 4 only inform, like the end signs, and 1 is obligatory: the urban area sign.

**Slide 19, layer 3, supplementary plates, shown for P.130.**

> Using P.130 as the example: it accepts six plates, and each plate sets one part of the regulation. S.501 sets the length of the zone, S.508 the hours when it applies. Plates with text are read by OCR, and the direction and vehicle-type plates need a shape classifier. If the model says a sign has a plate it does not accept, the form check rejects the answer.

**Slide 20, layer 4, how far a sign applies, again for P.130.**

> P.130 is a segment sign. Its zone ends at the first of these the car reaches: a junction, DP.135, a designated stopping area, or the end of the S.501 length if that plate is there. The red panel is the alley: the car passes it and the ban continues.

**Slide 21, layer 5, events.**

> On the left are the road events the system looks for. On the right, which end sign ends which signs: DP.135 ends ten prohibitions, DP.134 ends the speed limit, R.421 ends the urban area and the night speed limit.
>
> One event is marked as an assumption: "new sign of the same family", meaning a new speed limit replaces the old one. Article 26 does not list it as an end rule. We read it from Appendix B.27, and it is marked for review.

**Slide 22, layer 6, priority.**

> Article 4 says which signal wins: a traffic officer over a traffic light, a light over a sign, a sign over a road marking. A temporary signal beats a fixed one of the same kind. Between signs: inside a night speed zone, a normal speed limit sign wins; inside an urban area, a speed limit sign wins on speed only, and the other urban-area rules still apply.

*Nếu thiếu giờ: gộp slide 17 đến 22 thành một câu: "The ontology has six layers: the catalogue, the meaning, the plates, how far each sign applies, the events, and priority. Slides 19 and 20 show one sign, P.130, as an example." rồi sang slide 23.*

## Slide 23. Checks and Status (about 1 min) [short]

> We check the ontology automatically. The loader rejects what the regulation does not allow. We wrote 48 test cases for the logic rules, 29 of them straight from articles of the regulation, and they run with the real ontology. We also broke each of the 12 logic rules on purpose, one at a time, and every broken rule was caught by a test.
>
> The status: 37 entries with article, page and quote, covering 39 of the 82 detector classes. The main open item is the last row: 0 of 37 entries have been reviewed by the ontology owner yet. That review is the first task of weeks 1 and 2, and after it we tag version 0.1.

*Nói thẳng con số 0/37, đừng giấu: đây là bản nháp có trích dẫn, chưa phải bản đã duyệt.*

> That is the ontology. Next is the architecture.

---

## Questions you may get, and short answers

**"Last time you said ASP. Is this an ASP ontology or a QCVN ontology?"**

> Both, in two layers. The ontology is the knowledge from QCVN 41, stored as YAML. A compiler turns it into ASP facts, for example `ends_at("P.130", "intersection")`. The rules that compute zones are general and name no sign: "the zone ends at the first valid end point". Only the priority rules name signs, because Appendix B.27a and D.17 name them. The solver runs the rules on the facts. We keep the ontology in YAML because ASP is only one of its users; the detector mapping, the model's answer form and the labeling tool are generated from it too.

**"What exactly does Article 26.9 say?"**

> If the stretch where a ban applies passes a junction, the sign must be repeated after the junction, except at alleys, small lanes, entrances of agencies, or a shared entrance to a plot of land. Since the sign need not be repeated after an alley, the ban continues past it. That last step is our reading of the article; the text does not say it in those words, so it is in the review list.

**"Why only prohibition signs?"**

> They are the signs whose zone the regulation defines precisely, in Article 26. Warning and information signs have no zone in that sense. Mandatory and information signs are future work.

**"How do you know the entries are right?"**

> Every entry quotes the article and page. The loader and 48 test cases check that the entries are consistent with each other and with Article 26. What is still missing is a person checking each entry against the regulation; that is planned for weeks 1 and 2.

**"What if the detector gives the wrong sign code?"**

> The model sees the detector's top three guesses, not only the first. If its final answer breaks the rules for the chosen sign, the form check or the logic rules reject it and the system abstains. Whether the evidence packet should keep the events that are valid for all guesses is one of our open decisions (slide 29).

**"Why do P.121 and P.126 appear with 'no entry yet'?"**

> The end signs DP.133 and DP.135 name them in the regulation, but they are not in our detector dataset, so we have not written entries for them yet. They are kept as placeholders so the "ends" relation is complete.

**"Is 'new sign of the same family' in the law?"**

> Not as an end rule in Article 26. Appendix B.27 asks for intermediate speed limit signs when the limit drops, which only makes sense if a new sign replaces the old value. We mark it as a modelling assumption for review.
