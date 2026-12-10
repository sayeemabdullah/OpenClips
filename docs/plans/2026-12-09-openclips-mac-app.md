# OpenClips Mac App Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Mac app (Apple Silicon `.app` + `.dmg`) where you drop a Free Fire video, see the on-camera kill moments with thumbnails and previews, tick the ones you want and export them.

**Architecture:** Plan 2 of 3. A Tauri 2 app in `app/` (Rust shell, React + TypeScript UI built with Vite). The plan-1 engine is packaged with PyInstaller into one executable and shipped as a Tauri sidecar; the UI runs it with `scan … --json --thumbs DIR` and `cut … --json` and reads its JSON lines. UI logic lives in plain TypeScript modules (protocol parsing, a state reducer, an engine runner) so it is tested with Vitest without Tauri.

**Tech Stack:** Tauri 2 (`@tauri-apps/api`, `@tauri-apps/plugin-shell`, `plugin-dialog`, `plugin-opener`), React 19 + TypeScript + Vite, Vitest + @testing-library/react + jsdom, Rust stable (rustup), PyInstaller, the plan-1 engine.

**Spec:** `docs/design/2026-12-09-openclips-mac-app-design.md` (and `docs/design/2026-12-09-openclips-v1-design.md` for the engine rules)

## Global Constraints

- Apple Silicon (`aarch64-apple-darwin`) only; no Windows/Intel work in this plan.
- Users install nothing: the sidecar carries Python, FFmpeg and the OCR model.
- No code signing or notarization (plan 3).
- English only. Copy, exactly:
  - empty: `Drop a Free Fire video here` / button `Choose file`
  - scanning: `Scanning… {n}%` / button `Cancel`
  - results header: `{video name} · {n} found` ; button `Export {n} →` (`Export 1 →` singular form unchanged) ; button `New video`
  - nothing found: `No on-camera kills found in this video.`
  - errors: exit 2 → `This doesn't look like a Free Fire video.`; exit 1 → `Can't read this file.`; anything else → `Something went wrong. Try again.` with the engine's stderr under a `Details` toggle
  - labels: kill → `Kill`, double-kill → `Double kill`, triple-kill → `Triple kill`, multi-kill → `Multi kill`, death → `Eliminated`, kill-and-death → `Kill + eliminated`
- Default export folder `~/Movies/OpenClips/<video name>/`; after export, reveal it in Finder.
- Accepted files: `mp4`, `mov`, `mkv`.
- Look: dark, game-tool feel, not a generic template; build screens with the frontend-design skill.
- Bundle identifier `app.openclips.desktop`, product name `OpenClips`.
- No AI attribution in commits.

## Review Focus

- A video path with spaces, Bangla or emoji → passed to the sidecar as one argument, unchanged. (Task 4)
- Cancel mid-scan → engine process killed, screen back to empty, late lines from the killed scan ignored. (Tasks 3, 4)
- Export into a folder that already holds clips with the same names → new files get `-2`, `-3`, nothing is overwritten. (Task 1)
- The engine prints a line that isn't JSON (a library warning) → ignored, scan continues. (Task 2)
- The engine exits non-zero with no moments → the matching plain-words error, never a stuck progress bar. (Task 3)

---

## File Structure

```
engine/src/openclips/cli.py          # + scan --thumbs, + cut subcommand
engine/src/openclips/video.py        # + thumbnail()
engine/packaging/openclips.spec      # PyInstaller recipe
scripts/build-engine.sh              # builds the sidecar into app/src-tauri/binaries/
app/                                 # Tauri + React (scaffolded)
  src/engine/protocol.ts             # EngineMessage types, parseLine, labelText, formatTime
  src/engine/runner.ts               # runScan, runCut (wraps plugin-shell sidecar)
  src/state.ts                       # AppState, reducer
  src/App.tsx, src/screens/*.tsx     # Empty, Scanning, Moments, ErrorView
  src/App.css
  src/**/*.test.ts(x)
  src-tauri/tauri.conf.json, src-tauri/capabilities/default.json, src-tauri/src/lib.rs
```

---

### Task 1: Engine: thumbnails and a `cut` command

**Files:**
- Modify: `engine/src/openclips/video.py`, `engine/src/openclips/cli.py`
- Test: `engine/tests/test_video.py`, `engine/tests/test_cli.py`

**Interfaces:**
- Produces:
  - `thumbnail(src: str, t: float, out: str, width: int = 320) -> None` in `video.py` (one JPEG of the frame at `t`, scaled to `width`)
  - `openclips scan VIDEO --json --thumbs DIR`: each `moment` line gains `"thumb": "<absolute path>"` (frame at the moment's first event); `null` without `--thumbs`
  - `openclips cut VIDEO --out DIR --clip START END LABEL [--clip …] [--json]`: cuts each clip into DIR with `clip_filename` (stem from VIDEO), never overwriting an existing file in DIR; `--json` prints `{"type":"clip","index":i,"file":"<name>"}` per clip and `{"type":"done","count":N}`; exit codes as `scan` (1 unreadable)
  - `clip_filename` callers seed `taken` with the names already in the folder

- [ ] **Step 1: Write the failing tests**

```python
def test_thumbnail_writes_a_small_jpeg(synthetic_video, tmp_path):
    out = tmp_path / "t.jpg"
    thumbnail(synthetic_video, 3.0, str(out))
    img = cv2.imread(str(out))
    assert img is not None and img.shape[1] == 320

def test_scan_writes_thumbnails(monkeypatch, synthetic_video, tmp_path, capsys):
    monkeypatch.setattr(FreeFirePack, "find_events", lambda self, p, progress=None: [Event(5.0, "kill", 3)])
    assert main(["scan", synthetic_video, "--json", "--thumbs", str(tmp_path / "th")]) == 0
    (m,) = [json.loads(l) for l in capsys.readouterr().out.splitlines() if '"moment"' in l]
    assert Path(m["thumb"]).is_absolute() and Path(m["thumb"]).exists()

def test_cut_exports_only_the_given_clips_without_overwriting(synthetic_video, tmp_path, capsys):
    out = tmp_path / "clips"; out.mkdir()
    (out / "synthetic_00m01s_kill.mp4").write_text("keep me")
    assert main(["cut", synthetic_video, "--out", str(out), "--json",
                 "--clip", "1", "4", "kill", "--clip", "6", "9", "double-kill"]) == 0
    lines = [json.loads(l) for l in capsys.readouterr().out.splitlines()]
    assert [l["file"] for l in lines if l["type"] == "clip"] == [
        "synthetic_00m01s_kill-2.mp4", "synthetic_00m06s_double-kill.mp4"]
    assert (out / "synthetic_00m01s_kill.mp4").read_text() == "keep me"
    assert lines[-1] == {"type": "done", "count": 2}
```

  Plus one in `test_cli.py`: `main(["cut", "nope.mp4", "--out", str(tmp_path), "--clip", "1", "2", "kill"]) == 1`.
- [ ] **Step 2: Run** `cd engine && .venv/bin/pytest tests/test_video.py tests/test_cli.py -q` — Expected: the new tests FAIL (`thumbnail` missing, unknown arguments).
- [ ] **Step 3: Implement.** `clip_filename` needs a `Moment`; for `cut`, build `Moment(start, end, events=[], score=0)` and give the label explicitly: change `clip_filename(stem, m, taken, label: str | None = None)` to use `label or m.label`. Seed `taken` with `{p.name for p in out.iterdir()}` in both `scan --export` and `cut`.
- [ ] **Step 4: Run** the whole engine suite — Expected: all pass, 1 skipped; `ruff check engine` clean.
- [ ] **Step 5: Commit** `feat(engine): add thumbnails and a cut command for the app`

---

### Task 2: Scaffold the Tauri app and the engine protocol

**Files:**
- Create: `app/` (scaffold), `app/src/engine/protocol.ts`, `app/src/engine/protocol.test.ts`
- Modify: `.gitignore` (`app/node_modules/`, `app/dist/`, `app/src-tauri/target/`, `app/src-tauri/binaries/`)

**Interfaces:**
- Produces (`protocol.ts`):
  - `type EngineMessage = {type:"progress"; value:number} | {type:"moment"; start:number; end:number; label:string; score:number; file:string|null; thumb:string|null} | {type:"clip"; index:number; file:string} | {type:"done"; count:number}`
  - `parseLine(line: string): EngineMessage | null` — `null` for blank, non-JSON, or unknown `type`
  - `labelText(label: string): string` — the Global Constraints label map; unknown labels title-cased
  - `formatTime(seconds: number): string` — `m:ss`

- [ ] **Step 1: Install Rust** (one time): `brew install rustup && rustup-init -y --profile minimal && source ~/.cargo/env && rustup target add aarch64-apple-darwin`. Verify `cargo --version`.
- [ ] **Step 2: Scaffold** `app/` with `npm create tauri-app@latest` (template **react-ts**, package manager **npm**, identifier `app.openclips.desktop`, name `OpenClips`); then `cd app && npm install && npm install -D vitest jsdom @testing-library/react @testing-library/jest-dom` and add `"test": "vitest run"` plus a `test: { environment: "jsdom" }` block in `vite.config.ts`. Verify `npm run build` and `cd src-tauri && cargo check` both succeed.
- [ ] **Step 3: Write the failing tests**

```ts
test("parses each engine line", () => {
  expect(parseLine('{"type":"progress","value":0.42}')).toEqual({ type: "progress", value: 0.42 });
  expect(parseLine('{"type":"done","count":3}')).toEqual({ type: "done", count: 3 });
});
test("ignores blank, non-JSON and unknown lines", () => {
  for (const l of ["", "   ", "WARNING: onnxruntime", '{"type":"mystery"}', "[1,2]"]) expect(parseLine(l)).toBeNull();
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
```

- [ ] **Step 4: Run** `cd app && npm test` — Expected: FAIL (module not found).
- [ ] **Step 5: Implement** `protocol.ts`.
- [ ] **Step 6: Run** — Expected: 4 passed.
- [ ] **Step 7: Commit** `feat(app): scaffold the Tauri app and read the engine's messages`

---

### Task 3: App state

**Files:**
- Create: `app/src/state.ts`, `app/src/state.test.ts`

**Interfaces:**
- Consumes: `EngineMessage` (Task 2)
- Produces:
  - `type Moment = {start:number; end:number; label:string; score:number; thumb:string|null; selected:boolean}`
  - `type AppState = {screen:"empty"} | {screen:"scanning"; scanId:number; video:string; progress:number} | {screen:"moments"; video:string; moments:Moment[]; exporting:null|{done:number; total:number}} | {screen:"error"; message:string; details:string}`
  - `type Action = {type:"start"; scanId:number; video:string} | {type:"engine"; scanId:number; msg:EngineMessage} | {type:"exit"; scanId:number; code:number; stderr:string} | {type:"cancel"} | {type:"toggle"; index:number} | {type:"exportStart"; total:number} | {type:"exportProgress"; done:number} | {type:"exportDone"} | {type:"reset"}`
  - `reducer(state: AppState, action: Action): AppState`; `initialState: AppState`
  - `errorMessage(code: number): string` — the Global Constraints error copy

Rules: `engine` and `exit` actions whose `scanId` differs from the current scan are ignored (late lines after cancel). Moments arrive during scanning and are kept, `selected: true`. `exit` with code 0 → `moments` screen (empty list allowed); non-zero → `error` with `errorMessage(code)` and `details = stderr`. `cancel` → `empty`.

- [ ] **Step 1: Write the failing tests**

```ts
const start = (s = initialState) => reducer(s, { type: "start", scanId: 1, video: "/v/rr4.mp4" });
const m = { type: "moment", start: 680, end: 689, label: "triple-kill", score: 15.6, file: null, thumb: "/t/1.jpg" } as const;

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
  expect(s).toEqual({ screen: "error", message: "This doesn't look like a Free Fire video.", details: "No Free Fire HUD" });
  expect(errorMessage(1)).toBe("Can't read this file.");
  expect(errorMessage(137)).toBe("Something went wrong. Try again.");
});
test("ticking and export progress", () => {
  let s = reducer(reducer(start(), { type: "engine", scanId: 1, msg: m }), { type: "exit", scanId: 1, code: 0, stderr: "" });
  s = reducer(s, { type: "toggle", index: 0 });
  expect(s).toMatchObject({ moments: [{ selected: false }] });
  s = reducer(s, { type: "exportStart", total: 2 });
  s = reducer(s, { type: "exportProgress", done: 1 });
  expect(s).toMatchObject({ exporting: { done: 1, total: 2 } });
  expect(reducer(s, { type: "exportDone" })).toMatchObject({ exporting: null });
});
```

- [ ] **Step 2: Run** `npm test` — Expected: FAIL (module not found).
- [ ] **Step 3: Implement** `state.ts`.
- [ ] **Step 4: Run** — Expected: all pass.
- [ ] **Step 5: Commit** `feat(app): keep the scan, moments and export state in one reducer`

---

### Task 4: Running the engine from the app

**Files:**
- Create: `app/src/engine/runner.ts`, `app/src/engine/runner.test.ts`
- Modify: `app/src-tauri/tauri.conf.json` (`bundle.externalBin: ["binaries/openclips"]`, asset protocol enabled with scope `["**"]`), `app/src-tauri/capabilities/default.json` (shell: allow executing sidecar `binaries/openclips` with any args; dialog: open; opener: reveal-item-in-dir / open-path), `app/src-tauri/Cargo.toml` + `src/lib.rs` (register shell, dialog, opener plugins), `app/package.json` (the three plugin JS packages)

**Interfaces:**
- Consumes: `parseLine`, `EngineMessage` (Task 2)
- Produces:
  - `type Running = { cancel(): Promise<void>; exit: Promise<{ code: number; stderr: string }> }`
  - `runScan(video: string, thumbsDir: string, onMessage: (m: EngineMessage) => void): Promise<Running>` — args exactly `["scan", video, "--json", "--thumbs", thumbsDir]`
  - `runCut(video: string, outDir: string, clips: {start:number; end:number; label:string}[], onMessage): Promise<Running>` — args `["cut", video, "--out", outDir, "--json", ...clips.flatMap(c => ["--clip", String(c.start), String(c.end), c.label])]`
  - Both use `Command.sidecar("binaries/openclips", args)`, feed each stdout line to `parseLine` and forward non-null messages, collect stderr, resolve `exit` on the `close` event with its code (`-1` if null).

- [ ] **Step 1: Write the failing tests** (`vi.mock("@tauri-apps/plugin-shell")` with a fake `Command.sidecar` that records `args` and lets the test emit `stdout` data, `stderr` data and `close`):

```ts
test("a path with spaces, Bangla and emoji is one argument", async () => {
  await runScan("/Users/me/ভিডিও 🎮/match 1.mp4", "/tmp/th", () => {});
  expect(lastArgs()).toEqual(["scan", "/Users/me/ভিডিও 🎮/match 1.mp4", "--json", "--thumbs", "/tmp/th"]);
});
test("engine lines become messages and noise is dropped", async () => {
  const got: EngineMessage[] = [];
  const r = await runScan("/v.mp4", "/t", (m) => got.push(m));
  emitStdout('{"type":"progress","value":0.1}'); emitStdout("onnxruntime warning"); emitStderr("boom");
  emitClose(2);
  expect(got).toEqual([{ type: "progress", value: 0.1 }]);
  await expect(r.exit).resolves.toEqual({ code: 2, stderr: "boom" });
});
test("cut passes every ticked clip", async () => {
  await runCut("/v.mp4", "/out", [{ start: 94, end: 103, label: "kill" }], () => {});
  expect(lastArgs()).toEqual(["cut", "/v.mp4", "--out", "/out", "--json", "--clip", "94", "103", "kill"]);
});
test("cancel kills the engine", async () => {
  const r = await runScan("/v.mp4", "/t", () => {});
  await r.cancel();
  expect(killed()).toBe(true);
});
```

- [ ] **Step 2: Run** `npm test` — Expected: FAIL (module not found).
- [ ] **Step 3: Implement** `runner.ts` and the Tauri config/capability/plugin registration. `cargo check` must pass.
- [ ] **Step 4: Run** `npm test` — Expected: all pass.
- [ ] **Step 5: Commit** `feat(app): run the engine as a sidecar and stream its messages`

---

### Task 5: Package the engine as the sidecar

**Files:**
- Create: `engine/packaging/openclips.spec`, `scripts/build-engine.sh`
- Modify: `engine/pyproject.toml` (dev extra: `pyinstaller`)

**Interfaces:**
- Produces: `app/src-tauri/binaries/openclips-aarch64-apple-darwin` (single executable; Tauri's sidecar naming), built by `scripts/build-engine.sh`

- [ ] **Step 1: Write the spec and script.** One-file build of `openclips.cli:main` that collects `rapidocr_onnxruntime` (models + config), `onnxruntime`, `imageio_ffmpeg` (its FFmpeg binary), `cv2`. The script runs PyInstaller from `engine/.venv`, then copies `dist/openclips` to `app/src-tauri/binaries/openclips-aarch64-apple-darwin`.
- [ ] **Step 2: Build and check** `scripts/build-engine.sh && app/src-tauri/binaries/openclips-aarch64-apple-darwin scan /nonexistent.mp4; echo $?` — Expected: `Can't read /nonexistent.mp4.` and `1`.
- [ ] **Step 3: Check on a real match:** `app/src-tauri/binaries/openclips-aarch64-apple-darwin scan spike/videos/OaHaOdCxDXw.mp4` — Expected: the same 3 moments as `engine/.venv/bin/openclips scan` (11:20 triple-kill, 9:18 double-kill, 8:09 kill). Note the start-up delay in the commit body.
- [ ] **Step 4: Commit** `build(engine): package the engine as one executable for the app`

---

### Task 6: The screens

**Files:**
- Create: `app/src/screens/Empty.tsx`, `Scanning.tsx`, `Moments.tsx`, `ErrorView.tsx`, `app/src/App.test.tsx`
- Modify: `app/src/App.tsx`, `app/src/App.css`, `app/index.html` (title `OpenClips`)

**Interfaces:**
- Consumes: `reducer`, `initialState`, `AppState`, `Moment` (Task 3); `runScan`, `runCut` (Task 4); `labelText`, `formatTime` (Task 2); Tauri `open` (dialog, filters mp4/mov/mkv), `getCurrentWebview().onDragDropEvent`, `convertFileSrc`, `appCacheDir`/`videoDir` + `join` (path), `revealItemInDir` (opener)
- Produces: `App` (default export). Scan ids increase per scan; thumbnails go to `<appCacheDir>/thumbs/<scanId>/`; export folder defaults to `<videoDir>/OpenClips/<video stem>/` (videoDir is `~/Movies` on macOS) and the dialog lets the user pick another.

- [ ] **Step 1: Load the frontend-design skill** and settle the look within the Global Constraints (dark, game-tool feel).
- [ ] **Step 2: Write the failing tests** (`App.test.tsx`, Tauri modules mocked; `runScan` mocked to emit messages):

```tsx
test("empty screen offers drop and choose", () => {
  render(<App />);
  expect(screen.getByText("Drop a Free Fire video here")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Choose file" })).toBeInTheDocument();
});
test("a finished scan lists moments and counts ticked ones on Export", async () => {
  mockScan([prog(0.5), moment(680, "triple-kill"), moment(558, "kill")], 0);
  render(<App />); await chooseFile("/v/rookie-rumble-4.mp4");
  expect(await screen.findByText("rookie-rumble-4 · 2 found")).toBeInTheDocument();
  expect(screen.getByText("Triple kill")).toBeInTheDocument();
  await userEvent.click(screen.getAllByRole("checkbox")[1]);
  expect(screen.getByRole("button", { name: "Export 1 →" })).toBeInTheDocument();
});
test("nothing found says so", async () => {
  mockScan([], 0); render(<App />); await chooseFile("/v/x.mp4");
  expect(await screen.findByText("No on-camera kills found in this video.")).toBeInTheDocument();
});
test("not Free Fire shows plain words with details", async () => {
  mockScan([], 2, "No Free Fire HUD found in this video."); render(<App />); await chooseFile("/v/x.mp4");
  expect(await screen.findByText("This doesn't look like a Free Fire video.")).toBeInTheDocument();
});
```

  (`mockScan`, `prog`, `moment`, `chooseFile` are helpers in the test file; add `@testing-library/user-event`.)
- [ ] **Step 3: Run** `npm test` — Expected: the App tests FAIL.
- [ ] **Step 4: Implement** the screens and wiring. Scanning shows `Scanning… {n}%` and `Cancel`; Moments shows thumbnail (`convertFileSrc(thumb)`), `formatTime(start)`, `labelText(label)`, length in seconds, checkbox, ▶ that plays `convertFileSrc(video)` from `start` and pauses at `end` in one shared `<video>`; `New video` → reset; `Export {n} →` → folder dialog (default as above) → `runCut` with progress → `revealItemInDir(first exported file)`.
- [ ] **Step 5: Run** `npm test` — Expected: all pass. `npm run build` succeeds.
- [ ] **Step 6: Commit** `feat(app): add the drop, scanning, moments and error screens`

---

### Task 7: Build the Mac app and check it by hand

**Files:**
- Modify: `README.md` (Mac app section: download/build, right-click → Open on first launch), `app/src-tauri/icons/` (generate from a simple OpenClips mark with `npm run tauri icon`)

- [ ] **Step 1: Build** `scripts/build-engine.sh && cd app && npm run tauri build -- --target aarch64-apple-darwin` — Expected: `OpenClips.app` and a `.dmg` under `app/src-tauri/target/aarch64-apple-darwin/release/bundle/`.
- [ ] **Step 2: Check by hand** in the built app and note each result in the commit body: drop `OaHaOdCxDXw.mp4` → the 3 moments of the command line; ▶ plays only that moment; untick one, Export → 2 files in `~/Movies/OpenClips/OaHaOdCxDXw/`, Finder opens; export again → `-2` names, nothing overwritten; Cancel mid-scan → back to empty; drop a non-Free-Fire video → `This doesn't look like a Free Fire video.`; a path with a space works.
- [ ] **Step 3: Write the README section.**
- [ ] **Step 4: Commit** `build(app): package OpenClips as a Mac app`
