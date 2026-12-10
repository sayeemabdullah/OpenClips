# OpenClips Mac app: design

Status: draft for approval · 2026-12-09 · builds on `2026-12-09-openclips-v1-design.md`

## What and why

The engine works (`openclips scan`), but only people who use a terminal can use
it. The Mac app is the same engine behind a window anyone can use: drop a video
in, see the moments, keep the ones you want, export.

Mac first (owner's call); the same code becomes the Windows app later.

## Approaches

| Approach | Trade-off | |
|---|---|---|
| **Tauri + React, engine bundled as a sidecar program** | React is the owner's daily stack; one codebase for Mac now and Windows later; small app. Not pixel-perfect "Mac native". | **Chosen by the owner** |
| SwiftUI | Most native feel, but Mac only and a new language. | |
| Electron | Easy, but ~150 MB heavier, no advantage over Tauri. | |

## What the user sees

One window, three states:

```
1 · Empty                 2 · Scanning                3 · Moments
┌──────────────────┐      ┌──────────────────┐        ┌───────────────────────────┐
│                  │      │ rookie-rumble-4  │        │ rookie-rumble-4 · 3 found │
│  Drop a Free     │      │ Scanning… 62%    │        │ ▣ 11:20 Triple kill 9s ☑ ▶│
│  Fire video here │      │ ████████░░░░     │        │ ▣  9:18 Double kill 9s ☑ ▶│
│  or Choose file  │      │      [Cancel]    │        │ ▣  8:09 Kill        9s ☐ ▶│
│                  │      │                  │        │ [preview player]          │
└──────────────────┘      └──────────────────┘        │ [New video] [Export 2 →]  │
                                                      └───────────────────────────┘
```

- **Empty:** a drop zone plus a "Choose file" button (mp4, mov, mkv).
- **Scanning:** file name, a progress bar from the engine's progress lines,
  Cancel (stops the engine).
- **Moments:** best first. Each row has a thumbnail, start time, label
  ("Triple kill"), length, a tick box (all ticked by default) and ▶, which plays
  exactly that moment from the original file in a preview player.
- **Export:** asks for a folder the first time (default
  `~/Movies/OpenClips/<video name>/`), cuts the ticked moments with a progress
  bar, then shows the folder in Finder.
- **Nothing found:** "No on-camera kills found in this video." with New video.
- **Errors in plain words:** "This doesn't look like a Free Fire video." (engine
  exit 2), "Can't read this file." (exit 1), anything else: "Something went
  wrong. Try again." with the engine's message under a "Details" toggle.

Look: dark, game-tool feel, not a generic template (use the frontend-design
skill when building the screens). English only in v1.

## How it fits together

```
Tauri app (Rust shell + React UI)
  └─ sidecar: `openclips` (the engine, packaged as one program with PyInstaller)
       openclips scan VIDEO --json --thumbs DIR   → progress, moments (+ thumbnail paths), done
       openclips cut VIDEO START END OUT --json   → one clip; the app calls it per ticked moment
```

- The React side starts the sidecar through Tauri's shell plugin and reads its
  stdout line by line (the JSON contract from plan 1, plus a `thumb` field).
- Engine additions: `scan --thumbs DIR` writes one JPEG per moment (the frame
  at the event); a `cut` subcommand exports a single clip. Both get tests.
- Preview plays the original file through Tauri's asset protocol in a `<video>`
  element, seeking to the moment and stopping at its end.
- The packaged engine includes Python, FFmpeg and the OCR model, so users install
  nothing.

## Goals

1. A `.app` (and `.dmg`) for Apple Silicon Macs that runs with nothing else
   installed.
2. Drop a video → moments on screen; same results as `openclips scan`.
3. Preview, tick, export the ticked clips at source quality.
4. Cancel works; errors are plain words; the app never freezes while scanning.

## Non-goals

- Windows and Intel Macs (later; the code allows it).
- Code signing and notarization (needs a paid Apple Developer account; plan 3).
  Until then the first launch needs right-click → Open.
- Auto-updates, accounts, settings screens, trimming clips by hand, vertical
  export, captions.

## Testing

- Engine: pytest for `--thumbs` and `cut`.
- App logic (parsing engine lines, the screen states, labels like
  "Triple kill"): Vitest, with the engine faked.
- By hand on the built `.app`: drop each Rookie Rumble match and get the same
  moments as the command line; export; preview; cancel mid-scan; drop a
  non-Free-Fire video.

## Left to the builder

- Exact styling within "dark, game-tool feel".
- PyInstaller one-folder vs one-file (one-folder starts faster).
- How the folder choice is remembered between runs.

## Needs on the owner's Mac

- Rust (one-time developer install via rustup), already-present Node and Xcode.
