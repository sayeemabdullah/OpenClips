import { Command } from "@tauri-apps/plugin-shell";
import { type EngineMessage, parseLine } from "./protocol";

export type Running = {
  cancel(): Promise<void>;
  exit: Promise<{ code: number; stderr: string }>;
};

type Clip = { start: number; end: number; label: string };

/** Start the bundled engine with `args`; every message it prints goes to `onMessage`. */
async function run(args: string[], onMessage: (m: EngineMessage) => void): Promise<Running> {
  const command = Command.sidecar("binaries/openclips", args);
  let stderr = "";
  const exit = new Promise<{ code: number; stderr: string }>((resolve) => {
    command.on("close", ({ code }) => resolve({ code: code ?? -1, stderr: stderr.trim() }));
    command.on("error", (e) => {
      stderr += `${e}\n`;
      resolve({ code: -1, stderr: stderr.trim() });
    });
  });
  command.stdout.on("data", (line) => {
    const msg = parseLine(line);
    if (msg) onMessage(msg);
  });
  command.stderr.on("data", (line) => {
    stderr += `${line}\n`;
  });
  const child = await command.spawn();
  return { cancel: () => child.kill(), exit };
}

export function runScan(video: string, thumbsDir: string, onMessage: (m: EngineMessage) => void) {
  return run(["scan", video, "--json", "--thumbs", thumbsDir], onMessage);
}

export function runCut(video: string, outDir: string, clips: Clip[], onMessage: (m: EngineMessage) => void) {
  const clipArgs = clips.flatMap((c) => ["--clip", String(c.start), String(c.end), c.label]);
  return run(["cut", video, "--out", outDir, "--json", ...clipArgs], onMessage);
}
