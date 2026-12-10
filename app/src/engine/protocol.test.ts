import { formatTime, labelText, parseLine } from "./protocol";

test("parses each engine line", () => {
  expect(parseLine('{"type":"progress","value":0.42}')).toEqual({ type: "progress", value: 0.42 });
  expect(parseLine('{"type":"done","count":3}')).toEqual({ type: "done", count: 3 });
});

test("ignores blank, non-JSON and unknown lines", () => {
  for (const l of ["", "   ", "WARNING: onnxruntime", '{"type":"mystery"}', "[1,2]"]) {
    expect(parseLine(l)).toBeNull();
  }
});

test("labels read as plain words", () => {
  expect(labelText("triple-kill")).toBe("Triple kill");
  expect(labelText("death")).toBe("Eliminated");
  expect(labelText("kill-and-death")).toBe("Kill + eliminated");
  expect(labelText("quad-wipe")).toBe("Quad wipe");
});

test("times are m:ss", () => {
  expect(formatTime(680)).toBe("11:20");
  expect(formatTime(9.7)).toBe("0:09");
});
