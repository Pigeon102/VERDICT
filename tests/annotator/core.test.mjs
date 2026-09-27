// Unit tests for the labeling tool's pure logic (VACore), run on the BUILT file so they test what people open.
// node --test tests/annotator/core.test.mjs      (also run by tests/test_annotator.py)
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const html = readFileSync(new URL("../../tools/annotator/verdict_annotator.html", import.meta.url), "utf8");
const grab = (id) => {
  const m = html.match(new RegExp(`<script id="${id}"[^>]*>([\\s\\S]*?)</script>`));
  assert.ok(m, `script #${id} missing`);
  return m[1];
};
const onto = JSON.parse(grab("va-ontology"));
const ctx = vm.createContext({});
vm.runInContext(grab("va-core"), ctx);
const C = ctx.VACore;
// values created inside the vm context have other prototypes: compare plain JSON copies
const plain = (x) => JSON.parse(JSON.stringify(x));
const same = (a, b) => assert.deepEqual(plain(a), plain(b));

const reg = (o) => ({ sign: "P.130", frame_start: 10, start_before_clip: false, frame_end: 90, end_open: false,
                      end_reason: "intersection", supplements: [], lane_scope: ["ALL"], vehicle_scope: ["all"], ...o });

test("ui script at least compiles", () => { new vm.Script(grab("va-ui")); });

test("markers are not offered as regulations", () => {
  const codes = C.regulationSigns(onto).map((s) => s.code);
  for (const m of ["DP.133", "DP.134", "DP.135", "R.421"]) assert.ok(!codes.includes(m));
  assert.ok(codes.includes("P.130") && codes.includes("R.420"));
});

test("end options come from ends_at, plus length when S.501 is allowed", () => {
  const p130 = C.endOptions(onto, "P.130").map((o) => o.value);
  same(p130, [...C.signByCode(onto, "P.130").ends_at, "length"]);
  same(C.endOptions(onto, "P.102"), []);                       // road_entry: no end (Điều 26.3)
  assert.ok(!C.endOptions(onto, "P.123a").map((o) => o.value).includes("length"));
});

test("a valid regulation passes", () => { same(C.validateRegulation(onto, reg({}), 300), []); });

test("validation rules", () => {
  const v = (o) => C.validateRegulation(onto, reg(o), 300).join(" | ");
  assert.match(v({ sign: "" }), /Chọn mã biển/);
  assert.match(v({ sign: "DP.135" }), /không phải một quy định/);
  assert.match(v({ frame_start: null }), /frame bắt đầu/);
  assert.match(v({ frame_end: 5 }), /nhỏ hơn frame bắt đầu/);
  assert.match(v({ frame_end: 400 }), /vượt quá độ dài/);
  assert.match(v({ end_reason: "" }), /Chọn lý do/);
  assert.match(v({ end_reason: "DP.134" }), /không kết thúc P.130/);             // DP.134 only ends P.127
  assert.match(v({ end_reason: "minor_access" }), /không kết thúc/);             // Điều 26.9
  assert.match(v({ sign: "P.102", end_reason: "intersection" }), /Điều 26.3/);
  assert.equal(v({ sign: "P.102", end_open: true, end_reason: null }), "");
  assert.match(v({ end_reason: "length" }), /S.501/);
  assert.equal(v({ end_reason: "length", supplements: [{ code: "S.501", text: "300 m" }] }), "");
  assert.match(v({ supplements: [{ code: "S.505a", text: "" }] }), /Chép chữ/);
  assert.match(v({ sign: "P.123a", supplements: [{ code: "S.501", text: "300 m" }] }), /không đi được với P.123a/);
  assert.equal(v({ start_before_clip: true, frame_start: null }), "");
});

test("events", () => {
  assert.ok(C.eventTypes(onto).includes("minor_access") && !C.eventTypes(onto).includes("video_end"));
  same(C.validateEvent(onto, { type: "intersection", frame: 12 }, 300), []);
  assert.equal(C.validateEvent(onto, { type: "video_end", frame: 12 }, 300).length, 1);
  assert.equal(C.validateEvent(onto, { type: "intersection", frame: -1 }, 300).length, 1);
});

test("export format and round trip", () => {
  const st = { videoFile: "abc.mp4", fps: 30, duration: 12.3456, numFrames: 370, annotator: "A",
               regulations: [{ id: "r1", ...reg({ end_open: true, end_reason: "intersection", frame_end: 90 }) }],
               events: [{ id: "e1", type: "intersection", frame: 90 }] };
  const out = C.buildExport(onto, st);
  assert.equal(out.format, "verdict-annotations/2");
  assert.equal(out.video.duration_s, 12.346);
  const r = out.regulations[0];
  assert.equal(r.frame_end, null);           // end_open wipes the end frame and reason
  assert.equal(r.end_reason, null);
  const back = C.parseImport(JSON.parse(JSON.stringify(out)));
  assert.equal(back.regulations.length, 1);
  assert.equal(back.events[0].type, "intersection");
  assert.throws(() => C.parseImport({ format: "other" }));
});

test("ids and frames", () => {
  assert.equal(C.nextId([{ id: "r1" }, { id: "r7" }], "r"), "r8");
  assert.equal(C.frameAt(1.0, 30), 30);
  assert.equal(C.frameAt(0.0166, 30), 0);
});
