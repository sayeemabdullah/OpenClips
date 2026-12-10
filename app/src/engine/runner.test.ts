import { vi } from "vitest";
import type { EngineMessage } from "./protocol";

type Handler = (arg: unknown) => void;
const fake = vi.hoisted(() => ({
  args: [] as string[],
  handlers: {} as Record<string, Handler>,
  killed: false,
}));

vi.mock("@tauri-apps/plugin-shell", () => {
  const emitter = () => ({ on: (ev: string, cb: Handler) => { fake.handlers[`out:${ev}`] = cb; } });
  const stdout = emitter();
  const stderr = { on: (ev: string, cb: Handler) => { fake.handlers[`err:${ev}`] = cb; } };
  return {
    Command: {
      sidecar: (_bin: string, args: string[]) => {
        fake.args = args;
        fake.killed = false;
        return {
          stdout,
          stderr,
          on: (ev: string, cb: Handler) => { fake.handlers[ev] = cb; },
          spawn: async () => ({ kill: async () => { fake.killed = true; } }),
        };
      },
    },
  };
});

import { runCut, runScan } from "./runner";

const emitStdout = (l: string) => fake.handlers["out:data"](l);
const emitStderr = (l: string) => fake.handlers["err:data"](l);
const emitClose = (code: number | null) => fake.handlers["close"]({ code, signal: null });

test("a path with spaces, Bangla and emoji is one argument", async () => {
  await runScan("/Users/me/ভিডিও 🎮/match 1.mp4", "/tmp/th", () => {});
  expect(fake.args).toEqual(["scan", "/Users/me/ভিডিও 🎮/match 1.mp4", "--json", "--thumbs", "/tmp/th"]);
});

test("engine lines become messages and noise is dropped", async () => {
  const got: EngineMessage[] = [];
  const r = await runScan("/v.mp4", "/t", (m) => got.push(m));
  emitStdout('{"type":"progress","value":0.1}');
  emitStdout("onnxruntime warning");
  emitStderr("boom");
  emitClose(2);
  expect(got).toEqual([{ type: "progress", value: 0.1 }]);
  await expect(r.exit).resolves.toEqual({ code: 2, stderr: "boom" });
});

test("cut passes every ticked clip", async () => {
  await runCut("/v.mp4", "/out", [{ start: 94, end: 103, label: "kill" }], () => {});
  expect(fake.args).toEqual(["cut", "/v.mp4", "--out", "/out", "--json", "--clip", "94", "103", "kill"]);
});

test("cancel kills the engine", async () => {
  const r = await runScan("/v.mp4", "/t", () => {});
  await r.cancel();
  expect(fake.killed).toBe(true);
});
