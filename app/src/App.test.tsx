import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import type { EngineMessage } from "./engine/protocol";

const t = vi.hoisted(() => ({
  scan: { messages: [] as EngineMessage[], code: 0, stderr: "" },
  chosen: "" as string | null,
  cutArgs: null as null | { out: string; clips: unknown[] },
  revealed: "" as string,
}));

vi.mock("./engine/runner", () => ({
  runScan: async (_v: string, _t: string, on: (m: EngineMessage) => void) => {
    t.scan.messages.forEach(on);
    return { cancel: async () => {}, exit: Promise.resolve({ code: t.scan.code, stderr: t.scan.stderr }) };
  },
  runCut: async (_v: string, out: string, clips: unknown[], on: (m: EngineMessage) => void) => {
    t.cutArgs = { out, clips };
    clips.forEach((_, i) => on({ type: "clip", index: i, file: `c${i}.mp4` }));
    return { cancel: async () => {}, exit: Promise.resolve({ code: 0, stderr: "" }) };
  },
}));
vi.mock("@tauri-apps/plugin-dialog", () => ({ open: async () => t.chosen }));
vi.mock("@tauri-apps/plugin-opener", () => ({ revealItemInDir: async (p: string) => { t.revealed = p; } }));
vi.mock("@tauri-apps/api/core", () => ({ convertFileSrc: (p: string) => `asset://${p}` }));
vi.mock("@tauri-apps/api/path", () => ({
  appCacheDir: async () => "/cache",
  videoDir: async () => "/Users/me/Movies",
  join: async (...p: string[]) => p.join("/"),
}));
vi.mock("@tauri-apps/api/webview", () => ({
  getCurrentWebview: () => ({ onDragDropEvent: async () => () => {} }),
}));

import App from "./App";

const prog = (value: number): EngineMessage => ({ type: "progress", value });
const moment = (start: number, label: string): EngineMessage => ({
  type: "moment", start, end: start + 9, label, score: 5, file: null, thumb: `/th/${start}.jpg`,
});
function mockScan(messages: EngineMessage[], code: number, stderr = "") {
  t.scan = { messages, code, stderr };
}
async function chooseFile(path: string) {
  t.chosen = path;
  await userEvent.click(screen.getByRole("button", { name: "Choose file" }));
}

test("empty screen offers drop and choose", () => {
  render(<App />);
  expect(screen.getByText("Drop a Free Fire video here")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Choose file" })).toBeInTheDocument();
  expect(screen.getByText("Alpha")).toBeInTheDocument();
});

test("a finished scan lists moments and counts ticked ones on Export", async () => {
  mockScan([prog(0.5), moment(680, "triple-kill"), moment(558, "kill")], 0);
  render(<App />);
  await chooseFile("/v/rookie-rumble-4.mp4");
  expect(await screen.findByText("2 moments found")).toBeInTheDocument();
  expect(screen.getByText("rookie-rumble-4")).toBeInTheDocument();
  expect(screen.getByText("Triple kill")).toBeInTheDocument();
  expect(screen.getByText("11:20")).toBeInTheDocument();
  await userEvent.click(screen.getAllByRole("checkbox")[1]);
  expect(screen.getByRole("button", { name: "Export 1 clip" })).toBeInTheDocument();
});

test("export cuts only the ticked moments into Movies/OpenClips/<video> and reveals them", async () => {
  mockScan([moment(680, "triple-kill"), moment(558, "kill")], 0);
  t.chosen = "/v/rookie-rumble-4.mp4";
  render(<App />);
  await userEvent.click(screen.getByRole("button", { name: "Choose file" }));
  await screen.findByText("2 moments found");
  await userEvent.click(screen.getAllByRole("checkbox")[0]);
  t.chosen = "/Users/me/Movies/OpenClips/rookie-rumble-4";
  await userEvent.click(screen.getByRole("button", { name: "Export 1 clip" }));
  await vi.waitFor(() => expect(t.revealed).toBe("/Users/me/Movies/OpenClips/rookie-rumble-4/c0.mp4"));
  expect(t.cutArgs).toEqual({
    out: "/Users/me/Movies/OpenClips/rookie-rumble-4",
    clips: [{ start: 558, end: 567, label: "kill" }],
  });
});

test("nothing found says so", async () => {
  mockScan([], 0);
  render(<App />);
  await chooseFile("/v/x.mp4");
  expect(await screen.findByText("No on-camera kills found in this video.")).toBeInTheDocument();
});

test("not Free Fire shows plain words with details", async () => {
  mockScan([], 2, "No Free Fire HUD found in this video.");
  render(<App />);
  await chooseFile("/v/x.mp4");
  expect(await screen.findByText("This doesn't look like a Free Fire video.")).toBeInTheDocument();
  await userEvent.click(screen.getByText("Details"));
  expect(screen.getByText("No Free Fire HUD found in this video.")).toBeVisible();
});
