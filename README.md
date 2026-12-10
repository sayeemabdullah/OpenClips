<div align="center">

# OpenClips

**Turn long videos into viral shorts. Free and open source.**

![Status: alpha](https://img.shields.io/badge/status-alpha-f5a524)
![License: MIT](https://img.shields.io/badge/license-MIT-3a3a3a)
![macOS Apple Silicon](https://img.shields.io/badge/macOS-Apple%20Silicon-3a3a3a)
![First game: Free Fire](https://img.shields.io/badge/first%20game-Free%20Fire-3a3a3a)

<img src="docs/images/app-moments.png" alt="OpenClips showing four moments found in a Free Fire match, with a timeline of the match and thumbnail cards" width="860">

</div>

> [!WARNING]
> **OpenClips is in alpha.** It works on our test matches, but it is early:
> expect rough edges, missed kills and breaking changes. There is no download
> yet; you build it from source (below). Bug reports and sample videos are very
> welcome.

## What it does

Drop in a long gameplay recording. OpenClips finds the moments worth posting
and cuts them into short clips, on your own computer.

- **No account, no upload, no watermark, no limits.** Your video never leaves
  your Mac.
- **It watches the game, not the volume.** The first version knows **Free Fire**:
  it keeps the moments where the player on camera gets a kill or gets
  eliminated, and skips running around, looting, kills somewhere else on the
  map, and shooting where nobody dies.
- **You stay in charge.** Preview every moment, untick the ones you don't want,
  and export the rest at full quality.

Paid "AI clipping" tools charge a monthly fee for this. OpenClips is free.

## Screens

| Drop a video | Scanning | Pick and export |
|:---:|:---:|:---:|
| <img src="docs/images/app-empty.png" alt="Start screen: drop a Free Fire video here" width="280"> | <img src="docs/images/app-scanning.png" alt="Scanning at 62 percent, with pictures of the first moments found" width="280"> | <img src="docs/images/app-moments.png" alt="Moments with a match timeline and tick boxes" width="280"> |

- The **timeline** is the whole match: amber marks are kills, red marks are the
  player being eliminated. Click a mark to play that moment.
- Each **card** is one clip. Untick it to leave it out.
- **Export** saves the ticked clips to `~/Movies/OpenClips/<video name>/` and
  opens the folder in Finder.

## How it decides

Free Fire's own screen says what happened, so OpenClips reads it:

1. **Players alive** (top right). When it drops and stays dropped, someone was
   eliminated.
2. **The kill message** ("Mirac **Eliminated** Tawsif", or "**Headshot**").
   The elimination only counts if the killer or the victim is the player in the
   **Spectating** card, so the fight was on screen.
3. Each moment becomes a clip from 6 seconds before to 3 seconds after. Kills
   less than 10 seconds apart become one clip (a double or triple kill), and no
   clip is longer than 20 seconds.
4. Clips are ranked: multi-kills first, then late-game moments, then how loud
   they were. Loudness never makes a clip on its own.

A missed kill is fine; a boring clip is not. On four reviewed tournament
matches it found 6 of the 8 moments people liked, and none of the ones they
rejected.

## Get it

There is no download yet (alpha), so build the Mac app from source. You need an
Apple Silicon Mac, [Python 3.11+](https://www.python.org/),
[Node 20+](https://nodejs.org/) and [Rust](https://rustup.rs/).

```sh
git clone https://github.com/sayeemabdullah/OpenClips.git && cd OpenClips

# 1. The engine
cd engine && python3 -m venv .venv && .venv/bin/pip install -e '.[dev]' && cd ..

# 2. Pack the engine into one program for the app
scripts/build-engine.sh

# 3. The app
cd app && npm install
npm run tauri build -- --target aarch64-apple-darwin
open src-tauri/target/aarch64-apple-darwin/release/bundle/macos/OpenClips.app
```

For a `.dmg`, run step 3 as
`CI=true npm run tauri build -- --target aarch64-apple-darwin --bundles dmg`.

The app isn't signed by Apple yet, so the first time you open a copy someone
sent you, **right-click OpenClips → Open → Open**.

## Command line

The engine also works on its own, without the app:

```sh
cd engine
.venv/bin/openclips scan match.mp4            # list the moments
.venv/bin/openclips scan match.mp4 --export   # and cut them into ./openclips-match/
```

On a 13-minute, 20-player ComCom Games tournament match:

```
$ openclips scan rookie-rumble-4.mp4 --export
3 moments found.
  #1   11:20-11:29     9s  triple-kill     score 15.6  -> openclips-rookie-rumble-4/..._11m20s_triple-kill.mp4
  #2   9:18-9:27       9s  double-kill     score 10.4  -> openclips-rookie-rumble-4/..._09m18s_double-kill.mp4
  #3   8:09-8:18       9s  kill            score 5.5   -> openclips-rookie-rumble-4/..._08m09s_kill.mp4
```

| Command | What it does |
|---|---|
| `openclips scan VIDEO` | Find the moments and list them |
| `openclips scan VIDEO --export [--out DIR]` | Also cut them into clips |
| `openclips scan VIDEO --json [--thumbs DIR]` | One JSON line per event, plus a picture per moment (what the app uses) |
| `openclips cut VIDEO --out DIR --clip START END LABEL` | Cut chosen clips (repeat `--clip`); never overwrites a file |
| `openclips --version` | Show the version |

Speed: on an Apple Silicon Mac a 12–14 minute 720p match takes 1 to 2.5
minutes.

## How it's built

```
OpenClips.app      Tauri: a React + TypeScript window in a small Rust shell
 └─ openclips      the engine, in Python, packed into one program with PyInstaller
     ├─ FFmpeg           reads and cuts the video
     ├─ RapidOCR         reads the numbers, names and kill messages on screen
     └─ packs/freefire   knows where Free Fire puts them
```

Everything ships inside the app, so people install nothing else.

## Games are "packs"

The engine (reading video, deciding clip lengths, ranking, exporting) knows
nothing about any game. A pack turns a video into events: "the player on camera
got a kill at 9:21". Free Fire is the first pack, in
`engine/src/openclips/packs/freefire/`. A pack for another game reads that
game's screen the same way. **Adding one is the best way to contribute.**

## Roadmap

- [x] Free Fire engine: on-camera kills and eliminations *(alpha)*
- [x] Mac app: drop, scan, preview, pick, export *(alpha)*
- [ ] A signed Mac download, then a Windows app
- [ ] Vertical 9:16 clips with captions, ready for TikTok, Reels and Shorts
- [ ] Packs for more games, then sports and podcasts

## Tests

```sh
cd engine && .venv/bin/pytest      # engine
cd app && npm test                 # app
```

`engine/tests/test_golden.py` checks the engine against a human review of four
real matches (which clips were good and which were not). It needs the videos,
so it runs only when `OPENCLIPS_GOLDEN_DIR` points at a folder that holds them.

To work on the app's look without building it, `cd app && npm run preview:design`
shows every screen in the browser with sample data.

## License

[MIT](LICENSE). Free to use, change and share.
