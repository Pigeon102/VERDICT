# VERDICT: progress report, 28 September 2026

Programming Integration Project (HK261), Group 6: Nguyễn Thiện Nhân, Đặng Võ Minh Nhựt.
Instructor: Assoc. Prof. Quản Thành Thơ.

This is the full draft for the report meeting. It covers four topics: how we build the dataset, how we build the ontology, the system architecture (and whether we can freeze it), and what comes next. Every number here can be traced to a file in the repository; the path is given where it helps.

## What the project does, in one paragraph

A traffic sign does not only apply at the spot where it stands. A "No stopping or parking" sign, for example, applies from the sign until the next junction. We call the stretch of road where a sign applies its **zone**. VERDICT takes a video from a car's front camera (a dashcam) and works out, for each sign it sees, where the zone starts and where it ends, and why it ends there. It uses the video only: no GPS and no data from the car. When the video does not show enough to decide, the system says so and gives a reason instead of guessing. We call this **abstaining**.

## Terms used in this report

| Term | Meaning |
| --- | --- |
| Zone | The stretch of road where one sign applies, measured in metres along the road. |
| Abstain | The system declines to give a zone and states why (for example "the end of the zone is outside the video"). |
| QCVN 41:2024 | Vietnam's national technical regulation on road signs and markings, issued with Circular 51/2024/TT-BGTVT, in force since 1 January 2025. |
| Supplementary plate | The small plate under a main sign that changes its meaning: its length, its hours, the vehicles it applies to (codes S.501 to S.510). |
| End sign | A sign that ends earlier signs, for example DP.135 "End of all prohibitions". |
| Ontology | A structured, machine-readable version of the regulation: which signs exist, what they mean, what plates can change, where each one stops applying, and which one wins when two overlap. |
| Language model | An open-weight multimodal large language model (3 to 8 billion parameters) that reads images and text. |
| ASP | Answer Set Programming, a logic programming language. We write the rules of the regulation in it and run them with the solver clingo. |
| Evidence packet | Everything we show the language model about one sign: image crops, what the detector thinks the sign is, the plate text, the events further along the road, and the relevant rules. |
| Distance along the road | How far the car has driven since the start of the video, estimated from the video itself. Zones and events are placed on this line. |

---

## 1. Constructing the dataset

### 1a. What data we use

**Our main source: dashcam videos from YouTube.** A zone often runs for hundreds of metres, which is longer than the 5 to 15 second clips in public dashcam datasets. To see a zone from its start to its end we need long, continuous drives. Vietnamese dashcam channels on YouTube publish drives of 10 to 60 minutes on city streets, suburban roads and highways, by day and by night. We plan to collect 3 to 5 hours of such video. This replaces the earlier plan of recording our own drives, which would have cost us driving time and given us fewer kinds of roads.

**Public datasets** that we download and convert but do not relabel:

| Dataset | Content | Size | What we use it for | Licence |
| --- | --- | --- | --- | --- |
| Traffic-sign-detection-VietNam (Hugging Face, star092304) | Photos of Vietnamese signs with boxes, 82 classes | 8,125 train / 1,016 val / 1,016 test images | Training and comparing sign detectors | CC BY 4.0 |
| VNTS (Roboflow) and a Kaggle Vietnamese sign set | More sign photos with boxes | about 10,900 and 3,200 images | Extra training data | to be checked |
| RoadBuddy (Zalo AI 2025) | Short Vietnamese dashcam clips, 5 to 15 s | 731 clips (549 train, 182 public test) | Trying the pipeline on real video; testing prompts | CC BY-NC 4.0: research only, no redistribution |
| BDD100K, CULane | Traffic lights; lane lines | 80,000 images; 133,235 frames | Later: traffic lights and lanes | original terms |
| QCVN 41:2024 | The regulation itself | 403 pages | Source of the ontology (section 2) | public legal text |

### 1b. Scope

**What the data covers.** Vietnamese roads, seen from a forward-facing dashcam, video only. We cover the signs that are in the ontology: at present 31 main signs and 6 supplementary plates. These are mostly prohibition signs, because they are the ones that have a zone. Warning signs and information signs are outside this milestone.

**What we label ourselves.** Seven labelled sets are built from the YouTube drives. The plan code in the last column matches the project plan.

| Labelled set | What one item is | Used for | Target size | Ready by | Plan code |
| --- | --- | --- | --- | --- | --- |
| Dashcam drives | A continuous stretch of YouTube video with its source ID and timestamps | Source of everything below | 3 to 5 hours | week 3 | D7 |
| Main signs | A box around a sign, with its QCVN code | Training the sign detector | from the public sets | week 3 | D1 |
| Zone-ending events | The frame where the car passes a junction, an alley, an end sign or the start/end of an urban area | Training and testing the junction finder | about 300 events | week 4 | D6 |
| Plate boxes | A box around a supplementary plate | Training the plate detector | 1,500 to 2,000 boxes | week 5 | D2 |
| Plate text | The text written on a plate | Testing the text reader (OCR) | about 300 crops | week 5 | D3 |
| Regulation episodes | One sign with its evidence packet and the correct answer | Developing prompts and giving the language model examples | about 300 | week 7 | D8 |
| Gold zones | The correct start, end and end reason of a sign's zone | Final test set, frozen before evaluation | about 120 | week 9 | D9 |

**Why RoadBuddy is not our test set.** Using our first sign detector (from experiment E1, below) we found that 377 of the 731 RoadBuddy clips contain a sign that is in the ontology. But a clip of 5 to 15 seconds rarely contains a whole zone, so the correct answer is almost always "the zone is still open when the clip ends". That would not test the part of the system we care about.

### 1c. How we build it

![Dataset construction](../assets/report_week1/dataset_flow.png)

1. **Select and cut.** We choose videos that are filmed from a fixed forward camera, at 720p or better, and that show routes with many signs, supplementary plates, end signs, urban-area signs, and both real junctions and alleys. We mix day and night, city and suburb. Many YouTube drives are edited, so we cut them at every edit and keep only continuous stretches. For each stretch we record the video ID, start and end time, resolution and frame rate.
2. **Model pre-labels.** Our sign detector and plate finder label the frames first. This is only done for the training and development sets.
3. **People correct.** A person checks and fixes the labels in our labeling tool (below). The tool is generated from the ontology, so the person picks sign codes and end reasons from the lists the regulation allows instead of typing them.
4. **Import and check.** An import script checks each label against the rules (for example, a no-entry sign cannot have an end reason) and writes one manifest per dataset version, recording source, licence, split and ontology version.

Rules we keep throughout:

- The test set is never labelled by a model. Both of us label 20% of it independently so that we can report how often two people agree.
- We split by video and by route, never by frame. A road that appears in the test set does not appear in training, development or prompt examples.
- A gold zone is labelled as frame numbers plus an end reason. Both the gold frames and the system's predictions are then converted to metres with the same distance estimator, so an error in the estimator affects both sides the same way and the comparison stays fair.
- The gold set is frozen only after the ontology reaches version 1.0.

**The labeling tool** (tools/annotator; interface in Vietnamese). It is built from the ontology: choosing P.127 shows only the end reasons the regulation allows for it and only the plates it accepts. It also enforces rules from Article 26, for example that a no-entry sign has no end point. It has a second tab for zone-ending events.

![Labeling tool](../assets/report_week1/labeling_tool.png)

**What we learned from a trial run on real video.** We ran the pipeline on four RoadBuddy clips. The picture below shows the detector on one of them. Three problems came up, and all three are now handled in the configuration:

1. RoadBuddy frames are 2592 × 1944 pixels. At the detector's default input size of 640 pixels, distant signs shrink to a few pixels: 16 frames gave 3 boxes at 640 and 11 boxes at 1920. We now run at 1920.
2. RoadBuddy's public version keeps one frame every 1.5 seconds, which makes the tracker split one sign into several tracks. We added a step that joins tracks of the same class.
3. At night, supplementary plates show up as grey, not white, so a fixed brightness threshold missed them. We now compare brightness with the surrounding area.

![Detection on a real clip](../assets/report_week1/detection_roadbuddy.jpg)

*RoadBuddy clip (CC BY-NC 4.0), frame 3. Left: full frame. Right: zoomed. The detector reads the class "Speed limit 50 km/h", which the ontology maps to P.127 with speed 50.*

**Points to settle for YouTube video.**

- *Permission.* YouTube's terms do not allow downloading videos without permission. We will prefer videos published under a Creative Commons licence (YouTube has a filter for this), ask channel owners for permission where we can, use the videos only for this research, and never redistribute them. If we later publish our labels, we will publish video IDs and timestamps, not the video.
- *Text burned into the video.* Many dashcams print the time, speed and GPS position onto the picture; the RoadBuddy frame above shows "43km/h E106.7922,N10.7959". We will not give this text to the model, so that the claim "video only" stays true. We will crop or mask that strip before frames reach the language model. On a few stretches, the printed speed can serve as a reference to check our distance estimate.
- *Different cameras.* Every channel has a different camera, lens and mounting height, which makes distance estimation harder than with one fixed camera. We record the source of every stretch so we can report results per camera.
- *Compression and frame rate.* YouTube re-encodes video and some drives are at 60 fps. We keep the original frame rate in the manifest and let the pipeline read it.

**Status.** No labels of our own exist yet. Weeks 1 and 2 are for selecting videos and pre-labelling.

---

## 2. Constructing the ontology

### 2a. What it is for

The ontology is the one place where the regulation is written down in a form the programs can use. It serves three purposes.

**It keeps the language model inside the law.** The model may only answer with sign codes, plates and end reasons that the ontology lists for that sign. An answer in that closed vocabulary can be checked; free text cannot.

**It is the single source for every part of the system.** When an entry changes, all of these change with it:

| Part of the system | What it takes from the ontology | Without the ontology |
| --- | --- | --- |
| Sign detector | Mapping from detector class names to QCVN codes | every dataset names its classes differently |
| Language model | The list of allowed codes and events in its answer form; the rules shown in the evidence packet | free text that nothing can check |
| Form check | Which plates a sign accepts, which end points are valid | no check |
| Logic rules (ASP) | Facts: where each sign ends, its kind of zone, which end sign ends which sign | rules written by hand for each sign |
| Labeling tool | Lists of signs, end reasons and plates | the person guesses |

**It gives a research result of its own:** a table of which regulations a dashcam can check at all. Of the 27 signs that have a zone or a ban, 9 can be observed directly, 16 can be estimated with some uncertainty (for example speed or overtaking), and 2 can never be checked from video: P.117 height limit (needs the vehicle's height) and P.128 no horn (the video has no sound). For those two the system always abstains.

### 2b. Where the knowledge comes from

**The regulation.** Circular 51/2024/TT-BGTVT with QCVN 41:2024/BGTVT, downloaded from the government's legal document portal (docs/refs/). We use these parts:

| Part of QCVN 41:2024 | What it says | Used in layer |
| --- | --- | --- |
| Article 4 | Which signal wins when they disagree: traffic officer, then traffic light, sign, road marking | 6 |
| Article 26 | Where prohibition signs are placed and how far they apply | 4, 5 |
| Article 34 | How far mandatory signs apply; the urban-area signs are not cut by junctions | 4 |
| Article 41, Appendix F | Supplementary plates S.501 to S.510 | 3 |
| Appendix B | The meaning of each prohibition sign, and which end sign ends which sign | 1, 2, 4 |
| Appendix D.17 to D.18 | Urban area begins and ends (R.420, R.421) | 4, 6 |

**The detector dataset.** Its class list (English and Vietnamese names) and sample images per class, used to map each class to a QCVN code.

**The drawings in the regulation.** When the text contradicts itself we go by the drawing. Example: Article 22.1 lists P.103b and P.103c in the opposite order to Figure B.3; the drawing shows that P.103c is "no left turn for cars" (docs/07_quyet_dinh_ontology.md).

**Later.** Default speed limits from the Road Traffic Order and Safety Law, which apply once a speed sign ends.

### 2c. How it is built and what it looks like

**How we build it.** We read the relevant article, write one YAML file per sign with a quote from the regulation, and let a loader program reject combinations the regulation does not allow (for example a no-entry sign with an end point, or an end sign that ends a sign it does not name). We then write test cases for the logic rules straight from the articles. The member responsible for the ontology reviews each entry against the regulation and marks it as verified; after that we tag a version.

**One entry**, for the "No stopping or parking" sign:

```yaml
code: P.130
name: Cấm dừng xe và đỗ xe                # official name: No stopping or parking
norm: {deontic: forbidden, action: stop_or_park}
detector_classes: ["No Stopping & No Parking"]
extent:                                     # how far it applies
  kind: segment                             # until the next junction or an end sign
  ends_at: [intersection, DP.135, designated_stop_area]
supplements_allowed: [S.501, S.502, S.503, S.505a, S.508, S.509]
observability: {action: observable}         # a dashcam can see whether a car stops
source: {doc: QCVN 41:2024/BGTVT, clauses: ["26.8", "B.30 b"], pages: [23, 93], quote: "..."}
verified: false                             # not yet reviewed by the ontology owner
```

**The whole ontology as one graph.** The picture below is drawn automatically from the YAML files (scripts/ontology_graph.py), so it always matches the data. Signs that share every relation are grouped in one box. The five coloured panels at the top and bottom are the five kinds of zone; the middle row lists every place a zone can end. A green arrow from a sign to an end point means "the zone of this sign can end here". The red dashed arrows are priority rules.

![Ontology overview](../assets/ontology_graph/overview.png)

**Browsing the ontology.** For day-to-day use we also generate a browser in the style of the Gene Ontology browsers (tools/ontology_browser/ontology_browser.html, built from the same files). The ontology becomes 143 terms and 481 typed relations in eight aspects: road signs, supplementary plates, kinds of zone, zone-ending events, what a plate changes, norms, signals and priority, and the clauses of QCVN 41:2024 that each entry is derived from. On the left you search by code, English or Vietnamese name, or detector class, and browse a tree per aspect. In the middle, the column shows the taxonomy of the selected term (its parents above, its children below), and the other relations sit in lanes on the right: where its zone ends, which plates it accepts, its kind of zone, its norm, which sign ends it, what it overrides, and which clauses it comes from. On the right are the term's details, including the quote from the regulation and the open review notes.

![Ontology browser, one term](../assets/report_week1/ontology_browser_term.png)

A second tab draws the whole ontology as one map, one colour per aspect.

![Ontology browser, map](../assets/report_week1/ontology_browser_map.png)

**The main thing we learned from the regulation: not every prohibition ends at a junction.** Our first draft assumed they all did. Article 26 in fact defines different kinds of zone:

| Kind of zone | Signs | The zone ends when | Source |
| --- | --- | --- | --- |
| Segment | P.125 no overtaking, P.127 speed limit, P.130, P.131 parking bans | the car reaches the next junction or an end sign | Art. 26.8 |
| At junction | P.123 and P.124 turn and U-turn bans | the car has passed the junction right after the sign | Art. 26.6 to 26.7 |
| Road entry | P.101 to P.120 (road closed, no cars, no trucks, ...) | there is no zone: the sign bans entering the road, and has no end sign | Art. 26.3 |
| Distance | P.128 no horn (and P.121, not yet in the ontology) | the length on plate S.501 runs out, or DP.135 | Art. 26.5 |
| Area | R.420 urban area | the car reaches R.421; junctions do not end it | App. D.17 |
| End sign | DP.133, DP.134, DP.135, R.421 | it creates no zone; it ends the zones of other signs | App. B.33 to B.35 |

A junction with an alley, a small lane or the entrance of a building does **not** end a prohibition (Article 26.9). We model this as its own event, "alley or driveway", so that the junction finder has to tell the two apart.

**Layer by layer.** The ontology has six layers. Each picture below shows one of them, drawn from the same files.

*Layer 1: the sign catalogue.* Which signs exist, their group, and which detector classes map to them. 39 of the 82 detector classes have a code; each of the other 43 has a recorded reason (14 still need a code lookup, 27 are outside this milestone, 2 are traffic lights, not signs). The 12 speed-limit classes all map to P.127 and also give its value.

![Layer 1](../assets/ontology_graph/layer1_catalogue.png)

*Layer 2: what each sign means.* Every main sign has a norm (forbidden, obligatory or informative) and the action it is about, for example `stop_or_park` or `exceed_speed` with a speed parameter.

![Layer 2](../assets/ontology_graph/layer2_meaning.png)

*Layer 3: supplementary plates.* Shown for one sign, P.130 (No stopping or parking): the six plates it accepts, what each one sets, and whether we read it with the text reader (OCR) or with a shape classifier. S.501 sets the zone length, S.508 the hours when the sign applies. Every sign has the same structure with its own list of plates; the form check rejects a plate the sign does not accept. The ontology browser shows the plates of every sign.

![Layer 3](../assets/ontology_graph/layer3_plates.png)

*Layer 4: how far each sign applies.* Again for P.130. It is a segment sign, so its zone ends at the first of these that the car reaches: a junction, a DP.135 sign, a designated stopping area, or the end of the length on plate S.501 if there is one. An alley or driveway does not end it (Article 26.9). Other signs have other kinds of zone and end points (see the table above and the ontology browser).

![Layer 4](../assets/ontology_graph/layer4_extent.png)

*Layer 5: events.* The road events the system looks for, and which end sign ends which signs. "New sign of the same family" (a new speed limit replaces the old one) is not written as an end rule in Article 26; it is our reading of Appendix B.27 and is marked for review. Two codes named by DP.133 and DP.135 (P.121, P.126) have no entry yet.

![Layer 5](../assets/ontology_graph/layer5_events.png)

*Layer 6: priority.* When signals disagree, Article 4.1 gives the order; Article 4.2 says a temporary signal beats a fixed one of the same kind. Between signs: inside a night speed zone (P.127a) a P.127 speed sign wins, and inside an urban area (R.420) a P.127 sign wins on speed only, while R.420's other rules still apply.

![Layer 6](../assets/ontology_graph/layer6_priority.png)

**How we check the ontology automatically.**

- The loader rejects combinations the regulation does not allow, and every detector class must have an entry or a recorded reason.
- 48 test cases run the logic rules on small made-up scenes. 29 of them are written directly from articles of the regulation and run with the real ontology.
- Mutation testing: we broke each of the 12 logic rules on purpose, one at a time, and every broken rule made at least one test fail.
- A report of the ontology (docs/ontology_report.md) and the graphs above are generated from the files, and a check fails if they are out of date.

**Status.**

| Item | Value |
| --- | --- |
| Entries with article, page and quote | 37 (31 main signs, 6 plates) |
| Detector classes with a code | 39 of 82 (reasons recorded for the other 43) |
| Checkable from a dashcam (27 signs with a zone or ban) | 9 observable, 16 with uncertainty, 2 never |
| Entries reviewed by the ontology owner | **0 of 37**. Five hard cases were settled using the drawings and the dataset images, but a person still has to review every entry. |

---

## 3. Architecture

### 3a. How the system works

![Architecture](../assets/report_week1/architecture.png)

1. **Find the signs.** A detector (YOLO26-M) finds signs in each frame and a tracker follows each sign across frames. A second step finds the supplementary plates and reads their text (VietOCR).
2. **Distance along the road.** We estimate how far the car has driven since the start of the video, using the video alone, and place each sign on that line. The planned method combines visual odometry with a monocular depth model. At the moment the pipeline uses a placeholder that assumes constant speed; the real estimator is built in weeks 3 and 4.
3. **Find road events.** Junctions, alleys and driveways, end signs, the start and end of urban areas. Each event gets a position on the same line and a confidence.
4. **Scene graph.** Signs, plates and events, each with an ID and a position.
5. **Evidence packet.** For each sign we prepare what the language model will see: the image crops, the detector's top guesses, the plate text, the list of events further along the road with their distances, and the part of the ontology that applies to this sign.
6. **Language model.** The model fills a fixed answer form (we call it the regulation record): which sign it is, what the plates say, and which event ends the zone, referring to events by their ID. It does not write free text and does not write logic rules.
7. **Form check.** The answer is checked against the ontology: is the code real, is the plate allowed on this sign, is this kind of end point valid for it?
8. **Logic rules.** The rules of the regulation, written in ASP, decide whether the chosen end is legal and return either a zone with its reason or an abstention with its reason.

**An example of the logic rules at work.** A "No stopping or parking" sign stands at 100 m. The junction finder reports a junction at 180 m with confidence 0.9, and there is a DP.135 sign at 250 m. If the model says the zone ends at DP.135, the rules reject the answer: the zone ends at the first valid end point, and the model skipped the junction at 180 m. The system abstains with the reason "skipped an earlier valid end" instead of reporting a wrong zone.

![Logic rules example](../assets/report_week1/asp_example.png)

The logic rules can give eight reasons for abstaining. Examples: the sign has no zone, the chosen end is not valid for this sign, an earlier valid end was skipped, the model said "still open" although a valid end was seen, or the model chose "length" but no length could be read from the plate.

**The main experiment: what does each piece of evidence add?** We will give the language model five versions of the evidence packet and compare the results:

| Version | The model sees |
| --- | --- |
| 1 | the raw frames only |
| 2 | + crops of the sign and its plates |
| 3 | + the detector's guesses and the plate text (about what MapDR gives its model; MapDR is the closest earlier work, which asks which lane a sign applies to) |
| 4 | + the list of events along the road with their distances |
| 5 | + the rules from the ontology |
| 5, with correct inputs | as 5, but built from our hand labels instead of model output, to separate perception errors from reasoning errors |

We expect versions 4 and 5 to beat version 3. If they do not, that is a result we will report as it is.

**Evidence behind the choices so far.**

| Detector | mAP50:95 | F1 | Recall on small signs | Time per image |
| --- | --- | --- | --- | --- |
| **YOLO26-M** (chosen) | **0.865** | **0.977** | **0.815** | **36 ms** |
| RF-DETR-M | 0.839 | 0.972 | 0.760 | 140 ms |
| RT-DETRv4-M | 0.800 | 0.917 | 0.753 | 135 ms |

All three were trained and measured the same way on the 82-class Vietnamese sign set. When we trained one model on both signs and traffic lights, it found only 31% of the traffic lights (lights in BDD100K images are 8 to 10 pixels tall at 640), so traffic lights get their own module. The pipeline already runs on real video from the frames to the evidence packets. The repository has 195 automatic tests (Python, logic rules, JavaScript, and a browser test of the labeling tool).

### 3b. Can we freeze the architecture?

**Our recommendation: freeze the interfaces and the rules now, and keep the perception methods open.**

| Freeze now (built and tested) | Keep open (experiments will decide) |
| --- | --- |
| The file formats between the steps | How to estimate distance along the road (weeks 3 to 4) |
| The answer form and the error codes of the form check | Which model finds junctions and alleys |
| The meaning of the logic rules: first valid end point, eight abstain reasons | Which language model to use (week 2: two or three candidates such as Qwen2.5-VL 3B/7B and InternVL3) |
| The five evidence packet versions and how we score zones | How to detect plates (a simple method for now, a trained detector later) |

**Three places where the architecture document is behind the code** (changed after 26 September):

1. A zone can now end when the length on plate S.501 runs out (Article 26.5, Appendix F.1); the answer form has a field for that length.
2. The logic rules now include priority (Article 4) and handle all six kinds of zone, and there is a separate "alley or driveway" event (Article 26.9). The junction finder therefore has to tell a junction from an alley.
3. The document says the system abstains when the distance estimate near a zone boundary is too uncertain. This is not built yet: the uncertainty does not reach the logic rules.

**Three open decisions, to settle before week 4:**

1. *Which events go into the evidence packet.* Version 5 currently keeps only the events that are valid end points for the detector's top guesses. If the detector guesses the wrong sign, the correct end event may be dropped. The alternative is to keep all events and mark which signs each one is valid for; the logic rules check the answer either way. We will run both on the development episodes and compare.
2. *Zones that cross the edge of a clip.* A YouTube drive lasts 10 to 60 minutes. If we cut it into short clips, many zones will be cut in the middle and reported as "still open". We propose to process each continuous stretch as a whole, and to label gold zones only on stretches long enough to contain the whole zone.
3. *Distance uncertainty in the logic rules* (point 3 above): now, or in milestone 2.

Once decisions 1 and 2 are made (weeks 2 to 3) we tag the architecture as version 1.1.

---

## 4. Future work

### Within this milestone (the 12-week plan)

| Weeks | Milestone | Main work |
| --- | --- | --- |
| 1 to 2 | The pipeline runs from video to zone on 3 clips, with the reasoning trace; ontology version 0.1; the GPU server restarts jobs by itself | Review the ontology; select YouTube drives; set up the RTX 3090 server; pre-label plates; try 2 or 3 language models |
| 3 to 4 | Detector on QCVN codes at least as good as in experiment E1; ontology version 0.5 (at least 40 logic tests; 48 already written); drives and zone-ending events labelled | Detector, distance estimation, label events and plates |
| 5 to 7 | Results for the five evidence packet versions on the development episodes; version 5 better than version 3 | Plate text reading, junction finder, language model experiments, label episodes |
| 8 to 9 | Ontology version 1.0; gold zones frozen; agreement between the two labellers measured | Connect the whole pipeline; simple baselines (zone = frames where the sign is visible; zone = sign to next junction) |
| 10 | Final results on the gold zones, with the comparisons below | Error analysis by sign family and by part of the evidence packet |
| 11 to 12 | Final report | |

The comparisons in week 10: zones in frames versus zones in metres; the model deciding directly versus the model plus logic rules; the model choosing the end alone versus with the logic rules checking it; always answering versus allowed to abstain.

### After this milestone

- **Deciding violations.** Combine the car's own path and speed with the zones, check the hours on plate S.508 and the vehicle types, and apply default speed limits where a speed sign ends.
- **Traffic lights and road markings** in the perception step, with the Article 4 priority between lights, signs and markings.
- **More of the regulation:** mandatory, information and warning signs; a classifier for the pictures on plates S.505a (vehicle types) and S.503 (direction).
- **A learned encoder** that feeds visual features to the language model, once the pipeline has produced enough automatically labelled data and the current approach stops improving.
- **Global position** from OpenStreetMap or kilometre posts, to measure distance in true metres and to know the road type.
- **Publishing the labels** (as YouTube IDs and timestamps), if the instructor agrees.

### Risks

- Estimating distance from video alone, with a different camera on every YouTube channel.
- Whether a 3 to 8 billion parameter language model reads the evidence packet correctly.
- The labelling effort for the gold set (about 120 regulations, 20% labelled twice).
- The GPU server expiring during a run; we already lost one training checkpoint this way.
- Permission to use YouTube videos.

### Questions for the instructor

1. What format and deadline does the final report have?
2. Is it acceptable to use YouTube dashcam videos for this research, under the conditions in section 1c?
3. May we use RoadBuddy (non-commercial licence) for the side experiments?
4. Should we publish our labels (as video IDs and timestamps)?
5. Is the scope of this milestone (zones only, no violation decisions yet) right for the course?

---

## Where things are in the repository

| What | Where |
| --- | --- |
| Ontology entries and schema | ontology/entries/, ontology/schema.yaml |
| Ontology graphs (generated) | docs/assets/ontology_graph/, scripts/ontology_graph.py |
| Logic rules and their tests | asp/zone.lp, asp/priority.lp, asp/tests/ |
| Labeling tool | tools/annotator/ |
| Reports on each piece of work | docs/reports/ |
| Figures in this report | docs/assets/report_week1/ |
