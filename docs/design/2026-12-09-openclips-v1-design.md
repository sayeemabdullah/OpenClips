# OpenClips v1: design

Status: draft for approval · 2026-12-09

## What and why

OpenClips turns a long gameplay video into short highlight clips, for free, on
your own computer. Paid tools (Opus Clip, Eklipse, Medal premium) charge monthly
and cap exports, and the free open source clippers are built for podcasts: they
look for quotable speech, so they miss gameplay moments entirely.

v1 does one thing well: **Free Fire matches in, the real kill moments out.**
Later "packs" teach the same engine other games, sports and podcasts.

Audience: everyone, worldwide. First users: ComCom Games (Free Fire tournament
recordings) and Free Fire creators.

## What the spike proved (2026-12-09)

A throwaway script (`spike/`, not committed) ran on four ComCom Rookie Rumble
recordings (spectator view, 12–14 min each):

- Reading the HUD's **players-alive number** with OCR finds eliminations
  reliably: 30 of 31, no false alarms, once the number must hold ~3 s and the
  frames where the scoreboard covers it are skipped.
- A 13-minute match scans in about a minute on an Apple Silicon Mac at 2 frames
  per second.
- **But an elimination anywhere on the map is not a moment.** In the first round
  of clips, 11 of 20 were bad. The owner's review gave these rules:

| Clip was picked because | Verdict |
|---|---|
| The player on camera got a kill | good |
| The player on camera was eliminated, fight on screen | good |
| Elimination elsewhere on the map | bad |
| Loud only (gunfire, nobody dies) | bad |
| "Final fight" picked by loudness alone | bad |
| Any clip over ~20 s | too long |

- Deciding "was this kill on camera?" from the numbers alone is fragile: the
  caster often switches the camera to the killer right after an off-camera kill,
  and the new player's kill count looks like a kill. Each number-only rule fixed
  one case and broke another.
- **The reliable signal is the kill message** Free Fire prints on screen
  ("サディップ Eliminated Sr siyam (Grenade)"): read the killer and victim names
  and compare them with the name in the **Spectating** card.

## Goals

1. Drop in a Free Fire video file; get a list of the moments where **the player
   on camera kills or is killed**, ranked.
2. Each clip is ~10 s (6 s before the kill, 3 s after); kills less than 10 s
   apart become one clip; never longer than 20 s.
3. Preview each moment, tick the ones you want, export them at the source's
   quality (no extra compression you can see).
4. Runs offline on the user's computer. No account, no upload, no watermark, no
   limits.
5. Scans a 15-minute 1080p match in under 3 minutes on a recent laptop.
6. Free and open source (MIT), with a README, demo GIF and installer on GitHub.

## Non-goals for v1

- Vertical (9:16) export and captions: wanted later, not now (owner's call).
- Other games, sports or podcasts: the pack design allows them; v1 ships only
  Free Fire.
- Downloading from YouTube or Facebook links (YouTube already blocks repeated
  downloads); v1 takes local files.
- Editing tools, music, effects, cloud version, accounts, auto-posting.
- Player-perspective recordings (non-spectator). The spike only saw spectator
  view; first-person recordings are a stretch goal if the same HUD reading works.

## Anti-goals (would make it a failure even if it "works")

- Clips where nothing happens. Precision beats recall: a missed kill is fine, a
  boring clip is not.
- Clips that look worse than the source.
- Anything that needs the internet, an account, or a paid API to work.
- A setup that needs Python, FFmpeg or Tesseract installed by hand.

## Approaches considered

| Approach | Trade-off | |
|---|---|---|
| **A. Desktop app: Tauri + React window, Python engine bundled as a sidecar** | Small, fast app; React is the owner's daily stack; Python has the best video/OCR libraries. Two languages and a bundling step. | **Chosen** |
| B. Electron + Node engine | One language, but Node's OCR and video options are weak and the app is ~150 MB heavier. | |
| C. Web app with server processing | Easiest to try, but servers cost money per video forever, uploads are slow and not private. Breaks "free, offline". | |
| D. Python command-line tool only | Fastest to build, but most gamers will never use a terminal. | Kept as a mode of A: the engine also runs on its own (`openclips scan video.mp4`). |

A was the builder's recommendation; the owner agreed to the plan in conversation
but did not pick it from a list. Treat it as the builder's call.

## How it works

```
video file
  └─ engine (Python, runs locally)
       1. decode  ── FFmpeg, 2 frames/s, scaled to 1280×720
       2. pack    ── Free Fire pack reads each frame:
                       HUD visible?  alive number · kill count · Spectating name
                       kill message (killer, victim)
       3. events  ── confirmed changes → "on-camera kill" / "on-camera death"
       4. moments ── rules: 6s before / 3s after, join within 10s, cap 20s, rank
       5. export  ── FFmpeg cuts from the original file at source quality
  └─ app window (Tauri + React)
       drop file → progress → moment list with thumbnails → preview → export
```

### Engine and packs

- The engine owns decoding, timing, confirmation, moment rules, ranking and
  export. It knows nothing about any game.
- A **pack** turns frames into events. Interface (sketch):
  `pack.detect(frame, t) -> list[Event]`, where an event is
  `{t, kind: "kill"|"death"|..., confidence, detail}`, plus a `matches(video)`
  check so the app can pick or suggest a pack.
- Pack screen positions are stored relative to frame size, not as pixels, so
  720p, 1080p and 4K all work.

### Free Fire pack: signals

| Signal | Where | Used for |
|---|---|---|
| Players alive (teal box, top right) | OCR, must hold ~3 s, misreads that go back up are undone | confirms an elimination happened |
| Kill count (red box, top right) | OCR | supporting evidence only; jumps whenever the camera switches |
| Spectating card (bottom right) | colour fingerprint for camera switches; OCR for the name | who is on camera |
| Kill message (centre, lower third) | OCR killer / victim names | **main signal**: killer or victim fuzzy-matches the Spectating name → on-camera kill or death |
| Scoreboard panel ("ALL / NEARBY") | colour check | skip frames where it covers the HUD |
| Loudness | audio RMS per second | ranking only, never picks a clip |

Player names mix scripts and symbols (Japanese, Bangla, emoji-like glyphs), so
matching must be fuzzy (string similarity on what OCR returns for both the card
and the message, read by the same engine), not exact.

### Ranking

Score = kills in the moment (multi-kills first) + late-game bonus (few players
left) + loudness. On-camera kills rank above on-camera deaths.

### Export

Cut from the original file with FFmpeg: re-encode only the clip, H.264 at
visually lossless settings (CRF ~16), audio AAC 192k. Filenames say the match,
time and type (`match_09m15s_triple-kill.mp4`).

## Testing

- **Golden set:** the four ComCom Rookie Rumble matches, with the owner's
  verdicts above written down as expected moments (time, type, good/bad).
  The test suite runs the Free Fire pack on short cut-downs of them and checks
  every "good" moment is found and no "bad" one is.
- Unit tests for the engine's rules (confirmation, joining, 20 s cap, misread
  undo) on synthetic event lists.
- Owner review on new recordings before each release.
- Needs the **original recordings** (the 720p YouTube copies are fine for
  detection, not for judging export quality).

## Release

GitHub repo `sayeemabdullah/OpenClips`, MIT. v0.1 = Mac (Apple Silicon) and
Windows installers on GitHub Releases, README with a demo GIF made from a
ComCom match, a short "how to add a pack" guide.

## Left to the builder

- OCR engine. The spike used Tesseract, which is fine for digits but weak on
  mixed-script names and awkward to bundle. Recommended: an ONNX OCR model that
  ships inside the app (e.g. RapidOCR / PaddleOCR models). Decide after
  testing name reading on the golden set.
- How the Python engine is bundled (PyInstaller or similar) and how the Tauri
  window talks to it (stdout JSON lines is enough).
- Exact thresholds (switch detection, fuzzy-match cutoff), tuned on the golden
  set.
- Thumbnail and preview mechanics in the window.

## Open questions for the owner

- Where are the original recordings of the Rookie Rumble matches?
- Are first-person (non-spectator) Free Fire recordings in scope for v1, or later?
