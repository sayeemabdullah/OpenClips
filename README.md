# OpenClips

**Turn long videos into viral shorts. Free and open source.**

Drop in a long gameplay recording and OpenClips finds the moments worth
posting, then cuts them into short clips. It runs on your own computer: no
account, no upload, no watermark, no limits.

The first version knows **Free Fire**. It finds the moments where the player on
camera gets a kill or gets eliminated, and skips everything else: running
around, looting, kills somewhere else on the map, and shooting where nobody
dies.

> Status: early. The scanning engine works from the command line. The desktop
> app and installers are next.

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

A missed kill is fine; a boring clip is not.

## Try it (from source)

Needs Python 3.11 or newer. FFmpeg and the text reader come with the install.

```sh
cd engine
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/openclips scan match.mp4            # list the moments
.venv/bin/openclips scan match.mp4 --export   # and cut them into ./openclips-match/
```

Example, on a 13-minute, 20-player ComCom Games tournament match:

```
$ openclips scan rookie-rumble-4.mp4 --export
3 moments found.
  #1   11:20-11:29     9s  triple-kill     score 15.6  -> openclips-rookie-rumble-4/..._11m20s_triple-kill.mp4
  #2   9:18-9:27       9s  double-kill     score 10.4  -> openclips-rookie-rumble-4/..._09m18s_double-kill.mp4
  #3   8:09-8:18       9s  kill            score 5.5   -> openclips-rookie-rumble-4/..._08m09s_kill.mp4
```

`--json` prints one JSON object per line (progress, each moment, done), for
programs that drive the engine.

How fast: on an Apple Silicon Mac a 12–14 minute 720p match takes about 1 to
2.5 minutes (2.5 for a 20-player lobby with 17 eliminations to check).

## The Mac app

Drop a Free Fire video in the window (or **Choose file**), wait for the scan,
watch each moment with ▶, untick the ones you don't want, then **Export**. Clips
go to `~/Movies/OpenClips/<video name>/` by default, and Finder opens on them.

Apple Silicon only for now. The app isn't signed by Apple yet, so the first time
you open it, **right-click OpenClips → Open → Open**.

Build it yourself (needs Node, Rust and the engine's `.venv` from above):

```bash
scripts/build-engine.sh                  # the engine as one program, put inside the app
cd app && npm install
npm run tauri build -- --target aarch64-apple-darwin
# → app/src-tauri/target/aarch64-apple-darwin/release/bundle/macos/OpenClips.app
#   (add CI=true and --bundles dmg for a .dmg)
```

App tests: `cd app && npm test`.

## Games are "packs"

The engine (reading video, deciding clip lengths, ranking, exporting) knows
nothing about any game. A pack turns a video into events: "the player on camera
got a kill at 9:21". Free Fire is the first pack, in
`engine/src/openclips/packs/freefire/`. A pack for another game reads that
game's screen the same way. Adding one is the best way to contribute.

## Tests

```sh
cd engine
.venv/bin/pytest
```

`tests/test_golden.py` checks the engine against a human review of four real
matches (which clips were good and which were not). It needs the videos, so it
runs only when `OPENCLIPS_GOLDEN_DIR` points at a folder that holds them.

## License

MIT
