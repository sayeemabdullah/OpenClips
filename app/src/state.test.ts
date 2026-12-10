import { errorMessage, initialState, reducer } from "./state";

const start = (s = initialState) => reducer(s, { type: "start", scanId: 1, video: "/v/rr4.mp4" });
const m = {
  type: "moment", start: 680, end: 689, label: "triple-kill", score: 15.6, file: null, thumb: "/t/1.jpg",
} as const;

test("a scan collects moments, all ticked", () => {
  let s = start();
  s = reducer(s, { type: "engine", scanId: 1, msg: { type: "progress", value: 0.5 } });
  expect(s).toMatchObject({ screen: "scanning", progress: 0.5 });
  s = reducer(s, { type: "engine", scanId: 1, msg: m });
  s = reducer(s, { type: "exit", scanId: 1, code: 0, stderr: "" });
  expect(s).toMatchObject({ screen: "moments", moments: [{ start: 680, selected: true }] });
});

test("lines from a cancelled scan are ignored", () => {
  let s = reducer(start(), { type: "cancel" });
  s = reducer(s, { type: "engine", scanId: 1, msg: m });
  s = reducer(s, { type: "exit", scanId: 1, code: 0, stderr: "" });
  expect(s).toEqual({ screen: "empty" });
});

test("engine failures become plain words", () => {
  const s = reducer(start(), { type: "exit", scanId: 1, code: 2, stderr: "No Free Fire HUD" });
  expect(s).toEqual({
    screen: "error", message: "This doesn't look like a Free Fire video.", details: "No Free Fire HUD",
  });
  expect(errorMessage(1)).toBe("Can't read this file.");
  expect(errorMessage(137)).toBe("Something went wrong. Try again.");
});

test("ticking and export progress", () => {
  let s = reducer(
    reducer(start(), { type: "engine", scanId: 1, msg: m }),
    { type: "exit", scanId: 1, code: 0, stderr: "" },
  );
  s = reducer(s, { type: "toggle", index: 0 });
  expect(s).toMatchObject({ moments: [{ selected: false }] });
  s = reducer(s, { type: "exportStart", total: 2 });
  s = reducer(s, { type: "exportProgress", done: 1 });
  expect(s).toMatchObject({ exporting: { done: 1, total: 2 } });
  expect(reducer(s, { type: "exportDone" })).toMatchObject({ exporting: null });
});
