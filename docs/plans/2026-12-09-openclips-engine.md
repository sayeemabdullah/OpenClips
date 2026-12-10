# OpenClips Engine + Free Fire Pack Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Python engine, usable today as `openclips scan match.mp4`, that finds the moments in a Free Fire video where the player on camera kills or is killed and exports them as ~10 s clips at source quality.

**Architecture:** Plan 1 of 3 (2: Tauri + React app window on top of this engine's JSON output; 3: installers and release). The engine owns video I/O, confirmation of readings, moment rules and export; the Free Fire pack turns a video into events in two passes: pass 1 reads the HUD numbers at 2 fps to find eliminations, pass 2 reads the kill message and the Spectating name around each elimination to decide whether it happened on camera.

**Tech Stack:** Python ≥ 3.11, numpy, opencv-python-headless, rapidocr-onnxruntime (OCR that ships as a pip wheel, no system install), imageio-ffmpeg (bundled FFmpeg binary), pytest, ruff.

**Spec:** `docs/design/2026-12-09-openclips-v1-design.md`

## Global Constraints

- Offline only: no network calls, no accounts, no paid APIs.
- No hand-installed tools: FFmpeg comes from `imageio_ffmpeg.get_ffmpeg_exe()`, OCR from `rapidocr_onnxruntime`. Never call `tesseract` or a system `ffmpeg`.
- Clip window: 6.0 s before the event, 3.0 s after; events ≤ 10.0 s apart join into one clip; a clip is never longer than 20.0 s (keep the end).
- Precision over recall: when the on-camera check is unsure, drop the elimination. A missed kill is fine, a boring clip is not.
- Loudness only ranks; it never creates a moment.
- Export: H.264 `-crf 16 -preset slow`, AAC 192 kbit/s, cut from the file the user gave (never a downscaled copy).
- Screen positions are defined in a 1280-wide reference frame with the origin at the game's top-right corner and scaled by `frame_width / 1280`; the game is assumed to fill the frame's width from the top (ComCom layout and raw phone recordings). Other layouts are out of scope for v1 and must fail with a clear message.
- Code lives in `engine/`; package name `openclips`; console script `openclips`.
- MIT; no AI attribution in commits.

## Review Focus

- A video that is not Free Fire, or a layout where the HUD is never found → message `No Free Fire HUD found in this video.` on stderr, exit code 2, no files written. (Task 7)
- The same match at another resolution (1080p, 4K) → the same numbers are read. (Task 4: upscaled fixture test)
- A video with no on-camera kills, or with no audio track → `0 moments found.`, exit 0, no crash. (Tasks 1, 7)
- A kill in the first 6 s or last 3 s → clip clamped to `[0, duration]`, never a negative start. (Task 3)
- Output folder missing, or two moments starting in the same second → folder created, file names unique. (Task 3, Task 7)

---

## File Structure

```
engine/
  pyproject.toml
  src/openclips/
    __init__.py
    video.py            # probe, frames, loudness, cut  (FFmpeg only lives here)
    events.py           # Event, Reading dataclasses
    confirm.py          # confirmed_series, alive_drops
    moments.py          # Moment, build_moments, clip_filename
    cli.py              # `openclips scan`
    packs/
      __init__.py       # PACKS registry
      base.py           # Pack protocol
      freefire/
        __init__.py
        regions.py      # reference boxes + crop(), hud_visible()
        ocr.py          # OcrReader: read_number, read_text
        names.py        # normalize, similar, parse_kill_message
        pack.py         # FreeFirePack (two passes)
  tests/
    conftest.py         # synthetic video fixture, fixture-frame loader
    fixtures/frames/    # real HUD frames (jpg)
    golden/rookie_rumble.json
    test_video.py test_confirm.py test_moments.py test_regions_ocr.py
    test_names.py test_pack.py test_cli.py test_golden.py
```

---

### Task 1: Package skeleton and video I/O

**Files:**
- Create: `engine/pyproject.toml`, `engine/src/openclips/__init__.py`, `engine/src/openclips/video.py`, `engine/tests/conftest.py`, `engine/tests/test_video.py`
- Modify: `.gitignore` (add `engine/.venv/`, `__pycache__/`, `*.egg-info/`, `.pytest_cache/`)

**Interfaces:**
- Produces:
  - `VideoInfo(duration: float, width: int, height: int, has_audio: bool)` (frozen dataclass)
  - `probe(path: str) -> VideoInfo`
  - `frames(path: str, fps: float, start: float = 0.0, end: float | None = None) -> Iterator[tuple[float, np.ndarray]]` — RGB `uint8` frames at the video's own size, time in seconds from the start of the video
  - `loudness(path: str) -> np.ndarray` — one z-score per second; all zeros when there is no audio
  - `cut(src: str, start: float, end: float, out: str) -> None`
  - conftest fixture `synthetic_video(tmp_path) -> str`: 12 s, 640×360, `testsrc` picture + 440 Hz sine, made with the bundled FFmpeg; and `silent_video(tmp_path) -> str`, same without audio

- [ ] **Step 1: Write `pyproject.toml`** — `[project] name="openclips" version="0.1.0" requires-python=">=3.11"`, dependencies `numpy`, `opencv-python-headless`, `rapidocr-onnxruntime`, `imageio-ffmpeg`; optional `dev = ["pytest", "ruff"]`; `[project.scripts] openclips = "openclips.cli:main"`; src layout. Then `cd engine && python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'`.
- [ ] **Step 2: Write the failing tests** in `test_video.py`:

```python
def test_probe_reads_length_size_and_audio(synthetic_video, silent_video):
    info = probe(synthetic_video)
    assert abs(info.duration - 12.0) < 0.2
    assert (info.width, info.height) == (640, 360)
    assert info.has_audio and not probe(silent_video).has_audio

def test_frames_yields_rgb_at_requested_rate(synthetic_video):
    got = list(frames(synthetic_video, fps=2))
    assert len(got) in (23, 24, 25)
    assert got[0][1].shape == (360, 640, 3) and got[0][1].dtype == np.uint8
    assert got[3][0] == 1.5

def test_frames_window_reports_video_time(synthetic_video):
    ts = [t for t, _ in frames(synthetic_video, fps=4, start=5.0, end=6.0)]
    assert ts[0] == 5.0 and ts[-1] < 6.0

def test_loudness_one_value_per_second_and_zero_without_audio(synthetic_video, silent_video):
    assert len(loudness(synthetic_video)) == 12
    assert not loudness(silent_video).any()

def test_cut_makes_a_clip_of_the_right_length(synthetic_video, tmp_path):
    out = tmp_path / "c.mp4"
    cut(synthetic_video, 2.0, 7.0, str(out))
    assert abs(probe(str(out)).duration - 5.0) < 0.2
```

- [ ] **Step 3: Run** `cd engine && .venv/bin/pytest tests/test_video.py -v` — Expected: FAIL (`ModuleNotFoundError: openclips.video`).
- [ ] **Step 4: Implement `video.py`.** `probe` parses `ffmpeg -i` stderr (`Duration:`, the `Video:` line's `WxH`, presence of an `Audio:` stream). `frames` pipes `-ss start -to end -i path -vf fps=… -f rawvideo -pix_fmt rgb24 -`, yields `start + i / fps`, and kills the process if the caller stops early. `loudness`: mono 8 kHz s16le, RMS per 8000 samples, `(rms - median) / (std + 1e-9)`; returns `np.zeros(int(duration))` when `has_audio` is false. `cut` uses the Global Constraints export settings.
- [ ] **Step 5: Run** the tests — Expected: 5 passed. `ruff check engine` clean.
- [ ] **Step 6: Commit** `feat(engine): add video probe, frames, loudness and cut`

---

### Task 2: Confirming readings

**Files:**
- Create: `engine/src/openclips/events.py`, `engine/src/openclips/confirm.py`, `engine/tests/test_confirm.py`

**Interfaces:**
- Produces:
  - `Reading(t: float, alive: int | None, kills: int | None)` (frozen dataclass)
  - `Event(t: float, kind: str, alive_after: int, detail: str = "")` — `kind` is `"kill"` or `"death"`
  - `confirmed_series(values: list[tuple[float, int | None]], confirm: int, lo: int, hi: int) -> list[tuple[float, int]]` — first reading becomes the starting value; a new value counts once read `confirm` times in a row; its time is the first of those reads; `None` and out-of-range values are skipped
  - `alive_drops(series: list[tuple[float, int]]) -> list[tuple[float, int]]` — one `(t, alive_after)` per eliminated player (6→4 gives two); a later confirmed *increase* to `n` removes trailing drops whose `alive_after < n` (misread undo)

- [ ] **Step 1: Write the failing tests:**

```python
def test_new_value_needs_confirm_reads_in_a_row():
    v = [(0,6),(1,6),(2,5),(3,5),(4,6),(5,5),(6,5),(7,5)]
    assert confirmed_series(v, confirm=3, lo=1, hi=60) == [(0,6),(5,5)]

def test_none_and_out_of_range_are_skipped():
    v = [(0,6),(1,None),(2,99),(3,5),(4,5)]
    assert confirmed_series(v, confirm=2, lo=1, hi=60) == [(0,6),(3,5)]

def test_double_drop_counts_two_eliminations():
    assert alive_drops([(0,6),(10,4)]) == [(10,4),(10,4)]

def test_going_back_up_undoes_the_misread_drop():
    assert alive_drops([(0,6),(42,5),(59,6),(475,5)]) == [(475,5)]
```

- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_confirm.py -v` — Expected: FAIL (import error).
- [ ] **Step 3: Implement** `events.py` and `confirm.py` with the signatures above.
- [ ] **Step 4: Run** — Expected: 4 passed.
- [ ] **Step 5: Commit** `feat(engine): confirm HUD readings and count eliminations`

---

### Task 3: Moments, ranking and file names

**Files:**
- Create: `engine/src/openclips/moments.py`, `engine/tests/test_moments.py`

**Interfaces:**
- Consumes: `Event` (Task 2)
- Produces:
  - `Moment(start: float, end: float, events: list[Event], score: float)` with property `label -> str`: `"kill"`, `"double-kill"`, `"triple-kill"`, `"multi-kill"` (4+), `"death"` (only deaths), or `"kill-and-death"`
  - `build_moments(events: list[Event], loud: np.ndarray, duration: float) -> list[Moment]` — sorted by score, highest first
  - `clip_filename(stem: str, m: Moment, taken: set[str]) -> str` — `f"{stem}_{mm:02d}m{ss:02d}s_{label}.mp4"`, adds `-2`, `-3`… when the name is in `taken`, and adds it to `taken`
- Score: `5 × kills + 2 × deaths + (2 if min(alive_after) ≤ 3 else 0) + mean(max(loud[s:e+1], 0))`.

- [ ] **Step 1: Write the failing tests:**

```python
K = lambda t, a=10: Event(t, "kill", a)
D = lambda t, a=10: Event(t, "death", a)
quiet = np.zeros(800)

def test_single_kill_is_six_before_three_after():
    (m,) = build_moments([K(100)], quiet, 800)
    assert (m.start, m.end, m.label) == (94, 103, "kill")

def test_kills_within_ten_seconds_join():
    (m,) = build_moments([K(100), K(105), K(110)], quiet, 800)
    assert m.label == "triple-kill" and (m.start, m.end) == (94, 113)

def test_join_is_capped_at_twenty_seconds_keeping_the_end():
    (m,) = build_moments([K(100), K(109), K(118), K(127)], quiet, 800)
    assert m.end == 130 and m.end - m.start == 20

def test_clips_are_clamped_to_the_video():
    a, b = sorted(build_moments([K(2), K(799)], quiet, 800), key=lambda m: m.start)
    assert a.start == 0 and b.end == 800

def test_kills_rank_above_deaths_and_late_game_gets_a_bonus():
    ms = build_moments([D(100, 8), K(300, 8), K(500, 2)], quiet, 800)
    assert [m.events[0].t for m in ms] == [500, 300, 100]

def test_loudness_only_ranks():
    loud = np.zeros(800); loud[300:303] = 5
    ms = build_moments([K(100), K(300)], loud, 800)
    assert ms[0].events[0].t == 300 and len(build_moments([], loud, 800)) == 0

def test_file_names_are_unique():
    taken = set()
    m = Moment(94, 103, [K(100)], 5)
    assert clip_filename("rr1", m, taken) == "rr1_01m34s_kill.mp4"
    assert clip_filename("rr1", m, taken) == "rr1_01m34s_kill-2.mp4"
```

- [ ] **Step 2: Run** — Expected: FAIL (import error).
- [ ] **Step 3: Implement** `moments.py`. Join on the gap between consecutive events (sorted by `t`); cap after joining by `start = end - 20`; clamp with `max(0, …)` / `min(duration, …)`.
- [ ] **Step 4: Run** — Expected: 7 passed.
- [ ] **Step 5: Commit** `feat(engine): turn events into ranked, capped clip moments`

---

### Task 4: Free Fire screen regions and OCR

**Files:**
- Create: `engine/src/openclips/packs/__init__.py`, `packs/base.py`, `packs/freefire/__init__.py`, `packs/freefire/regions.py`, `packs/freefire/ocr.py`, `engine/tests/fixtures/frames/*.jpg`, `engine/tests/test_regions_ocr.py`
- Modify: `engine/tests/conftest.py` (add `frame(name) -> np.ndarray` loader, RGB)

**Interfaces:**
- Produces:
  - `REF_WIDTH = 1280`; boxes as `(x1, y1, x2, y2)` in reference pixels, x measured from the game's **right** edge (negative), y from the top:
    `ALIVE = (-222, 2, -180, 24)`, `KILLS = (-130, 2, -102, 24)`, `TEAL_PATCH = (-232, 4, -196, 20)`, `RED_PATCH = (-182, 4, -172, 20)`, `NAME = (-285, 465, -155, 487)`, `KILL_MSG = (-880, 393, -420, 422)`
  - `crop(frame: np.ndarray, box) -> np.ndarray` — scales by `frame.shape[1] / REF_WIDTH`
  - `hud_visible(frame) -> bool` — teal patch mean `B > 140, G > 110, R < 110` and red patch mean `R > 120, G < 90, B < 90` (values from the spike)
  - `OcrReader()` with `read_number(img: np.ndarray) -> int | None` (digits only, cached on the thresholded crop's bytes) and `read_text(img: np.ndarray) -> str` (all text boxes joined left to right with spaces)
  - `Pack` protocol in `base.py`: `name: str`; `find_events(path: str, progress: Callable[[float], None] | None = None) -> list[Event]`; `PACKS: dict[str, type[Pack]]` in `packs/__init__.py`

- [ ] **Step 1: Extract fixture frames** from the 720p spike copies (`spike/videos/`, ComCom's own recordings):

```bash
V=../spike/videos; F=tests/fixtures/frames; mkdir -p $F
ffmpeg -v error -ss 600 -i $V/ro65ofaCyi4.mp4 -frames:v 1 -q:v 2 $F/hud_alive5_kills1.jpg
ffmpeg -v error -ss 50  -i $V/ro65ofaCyi4.mp4 -frames:v 1 -q:v 2 $F/scoreboard_covers_hud.jpg
ffmpeg -v error -ss 427 -i $V/y8Z3x-4qNiA.mp4 -frames:v 1 -q:v 2 $F/offcamera_kill_msg.jpg
```

  (Use the bundled FFmpeg: `$(.venv/bin/python -c 'import imageio_ffmpeg as f;print(f.get_ffmpeg_exe())')`.) Open each and confirm: frame 1 shows `5` and `1` top right; frame 2 shows the ALL/NEARBY scoreboard over the top right; frame 3 shows `サディップ Eliminated Sr siyam (Grenade)` and Spectating `Www`.
- [ ] **Step 2: Write the failing tests:**

```python
def test_hud_numbers_are_read(frame):
    f = frame("hud_alive5_kills1"); r = OcrReader()
    assert hud_visible(f)
    assert r.read_number(crop(f, ALIVE)) == 5 and r.read_number(crop(f, KILLS)) == 1

def test_scoreboard_frame_is_not_hud_visible(frame):
    assert not hud_visible(frame("scoreboard_covers_hud"))

def test_same_numbers_at_1080p(frame):
    big = cv2.resize(frame("hud_alive5_kills1"), (1920, 1080), interpolation=cv2.INTER_CUBIC)
    r = OcrReader()
    assert hud_visible(big) and r.read_number(crop(big, ALIVE)) == 5

def test_kill_message_and_spectating_name_are_read(frame):
    f = frame("offcamera_kill_msg"); r = OcrReader()
    msg = r.read_text(crop(f, KILL_MSG))
    assert "Eliminated" in msg and "siyam" in msg
    assert r.read_text(crop(f, NAME)).strip().casefold() == "www"
```

- [ ] **Step 3: Run** `.venv/bin/pytest tests/test_regions_ocr.py -v` — Expected: FAIL (import error).
- [ ] **Step 4: Implement** `regions.py`, `ocr.py`, `base.py`, registry. `read_number`: min over RGB channels, upscale ×4, threshold at 140, RapidOCR on the result, keep the text if it is all digits. If a fixture test fails on a box position, adjust the box in `regions.py` (the boxes above come from the spike and one 720p screenshot) and say so in the commit body.
- [ ] **Step 5: Run** — Expected: 4 passed.
- [ ] **Step 6: Commit** `feat(freefire): read the HUD, kill message and Spectating name`

---

### Task 5: Player names and kill messages

**Files:**
- Create: `engine/src/openclips/packs/freefire/names.py`, `engine/tests/test_names.py`

**Interfaces:**
- Produces:
  - `normalize(name: str) -> str` — NFKC, casefold, keep only `str.isalnum()` characters (any script)
  - `similar(a: str, b: str) -> float` — `difflib.SequenceMatcher` ratio of the normalized names; `0.0` if either is empty
  - `parse_kill_message(text: str) -> tuple[str, str] | None` — split on the word `Eliminated` (case-insensitive); killer = text before it with a leading weapon/icon token dropped; victim = text after it with a trailing `(…)` removed; `None` when the word is missing or a side is empty
  - `MATCH = 0.6` — similarity at which a name counts as the same player

- [ ] **Step 1: Write the failing tests:**

```python
def test_parse_kill_message():
    assert parse_kill_message("サディップ Eliminated Sr siyam (Grenade)") == ("サディップ", "Sr siyam")
    assert parse_kill_message("Mirac eliminated Tawsif") == ("Mirac", "Tawsif")
    assert parse_kill_message("Safe Zone will shrink in 00:28") is None
    assert parse_kill_message("Eliminated Tawsif") is None

def test_similar_survives_ocr_noise_and_scripts():
    assert similar("Joshoretop01", "Joshoretopo1") >= MATCH
    assert similar("**RUCK*FF**", "RUCKFF") >= MATCH
    assert similar("Www", "サディップ") < MATCH
    assert similar("", "Www") == 0.0
```

- [ ] **Step 2: Run** — Expected: FAIL (import error).
- [ ] **Step 3: Implement** `names.py`.
- [ ] **Step 4: Run** — Expected: 2 passed.
- [ ] **Step 5: Commit** `feat(freefire): parse kill messages and match player names`

---

### Task 6: FreeFirePack — on-camera kills and deaths

**Files:**
- Create: `engine/src/openclips/packs/freefire/pack.py`, `engine/tests/test_pack.py`, `engine/tests/fixtures/frames/oncamera_kill_msg.jpg`
- Modify: `engine/src/openclips/packs/__init__.py` (register `"freefire": FreeFirePack`)

**Interfaces:**
- Consumes: `frames`, `probe` (Task 1); `Reading`, `Event`, `confirmed_series`, `alive_drops` (Task 2); regions, `OcrReader` (Task 4); `parse_kill_message`, `similar`, `MATCH` (Task 5)
- Produces:
  - `FreeFirePack.find_events(path, progress=None) -> list[Event]`
  - `FreeFirePack.readings(path, progress=None) -> list[Reading]` (pass 1, public for tests and the golden check)
  - `FreeFirePack.judge(path: str, t: float, alive_after: int) -> Event | None` (pass 2 for one elimination)
  - `class NoHudFound(Exception)` raised by `find_events` when fewer than 5 % of pass-1 frames are `hud_visible`

Pass 1: `frames(path, fps=2)`, skip frames that are not `hud_visible`, read ALIVE and KILLS; call `progress(t / duration)`. Eliminations: `alive_drops(confirmed_series([(r.t, r.alive) …], confirm=6, lo=1, hi=60))`.
Pass 2 (`judge`): read `frames(path, fps=4, start=t-5, end=t+2)`; Spectating name = most common non-empty `read_text(crop(f, NAME))` among frames before `t`; for each frame, `parse_kill_message(read_text(crop(f, KILL_MSG)))`. First message whose killer is `similar(…, name) ≥ MATCH` → `Event(t, "kill", alive_after, detail=message)`; else first whose victim matches → `"death"`; else `None` (dropped: off camera or unreadable). OCR the message band only when it contains bright text (more than 1 % of pixels with min channel > 180), to keep pass 2 cheap.

- [ ] **Step 1: Find the on-camera fixture frame.** Oa 9:15–9:24 is a triple kill by the player on camera (owner: good). Dump `frames(spike/videos/OaHaOdCxDXw.mp4, fps=4, start=555, end=566)`, print `read_text(crop(f, KILL_MSG))` and `read_text(crop(f, NAME))` for each, and save the first frame whose message killer matches the name as `oncamera_kill_msg.jpg`. If none matches in that window, try gA 1:38–1:46 (`gAsmnfydlno`, owner: good). Record the time used in the commit body.
- [ ] **Step 2: Write the failing tests** (`judge` gets the frames from a monkeypatched `frames` that yields the fixture image at the requested times; `readings` is tested on `synthetic_video`):

```python
def test_judge_keeps_a_kill_by_the_player_on_camera(monkeypatch, frame):
    _serve(monkeypatch, frame("oncamera_kill_msg"))
    ev = FreeFirePack().judge("x.mp4", 100.0, 9)
    assert ev is not None and ev.kind == "kill" and ev.alive_after == 9

def test_judge_drops_a_kill_somewhere_else(monkeypatch, frame):
    _serve(monkeypatch, frame("offcamera_kill_msg"))
    assert FreeFirePack().judge("x.mp4", 100.0, 4) is None

def test_judge_drops_when_no_message_is_on_screen(monkeypatch, frame):
    _serve(monkeypatch, frame("hud_alive5_kills1"))
    assert FreeFirePack().judge("x.mp4", 100.0, 4) is None

def test_not_free_fire_raises(synthetic_video):
    with pytest.raises(NoHudFound):
        FreeFirePack().find_events(synthetic_video)
```

  `_serve` is a small helper in the test file that patches `openclips.packs.freefire.pack.frames` to yield `(t, img)` for `t` from `start` to `end` in steps of `1/fps`.
- [ ] **Step 3: Run** `.venv/bin/pytest tests/test_pack.py -v` — Expected: FAIL (import error).
- [ ] **Step 4: Implement** `pack.py` as described.
- [ ] **Step 5: Run** — Expected: 4 passed; whole suite green.
- [ ] **Step 6: Commit** `feat(freefire): keep only kills and deaths that happen on camera`

---

### Task 7: `openclips scan` command

**Files:**
- Create: `engine/src/openclips/cli.py`, `engine/tests/test_cli.py`

**Interfaces:**
- Consumes: `probe`, `loudness`, `cut` (Task 1); `build_moments`, `clip_filename` (Task 3); `PACKS`, `NoHudFound` (Tasks 4, 6)
- Produces: `main(argv: list[str] | None = None) -> int`
  `openclips scan VIDEO [--pack freefire] [--out DIR] [--export] [--json]`
  - default: prints a table (rank, `m:ss–m:ss`, length, label, score) and `N moments found.`; `0 moments found.` when empty
  - `--export`: cuts every moment into `--out` (default `./openclips-<stem>/`, created if missing) with `clip_filename`
  - `--json`: one JSON object per line on stdout instead of the table — `{"type":"progress","value":0.42}` during pass 1 (at most every 1 %), `{"type":"moment","start":…,"end":…,"label":…,"score":…,"file":…|null}` per moment (`file` is the clip's name inside `--out`, `null` without `--export`), then `{"type":"done","count":N}`. This is the contract the app window (plan 2) reads.
  - exit codes: 0 ok (including no moments); 1 file missing or unreadable (`Can't read <path>.`); 2 `No Free Fire HUD found in this video.`

- [ ] **Step 1: Write the failing tests:**

```python
def test_missing_file_exits_1(capsys):
    assert main(["scan", "nope.mp4"]) == 1
    assert "Can't read nope.mp4." in capsys.readouterr().err

def test_not_free_fire_exits_2_and_writes_nothing(synthetic_video, tmp_path, capsys):
    assert main(["scan", synthetic_video, "--export", "--out", str(tmp_path / "o")]) == 2
    assert "No Free Fire HUD found in this video." in capsys.readouterr().err
    assert not (tmp_path / "o").exists()

def test_export_and_json(monkeypatch, synthetic_video, tmp_path, capsys):
    monkeypatch.setattr(FreeFirePack, "find_events",
                        lambda self, p, progress=None: [Event(5.0, "kill", 3), Event(5.0, "kill", 3)])
    out = tmp_path / "new" / "dir"
    assert main(["scan", synthetic_video, "--export", "--json", "--out", str(out)]) == 0
    lines = [json.loads(l) for l in capsys.readouterr().out.splitlines()]
    moments = [l for l in lines if l["type"] == "moment"]
    assert lines[-1] == {"type": "done", "count": 1}
    assert moments[0]["label"] == "double-kill" and (out / moments[0]["file"]).exists()

def test_no_moments_is_not_an_error(monkeypatch, silent_video, capsys):
    monkeypatch.setattr(FreeFirePack, "find_events", lambda self, p, progress=None: [])
    assert main(["scan", silent_video]) == 0
    assert "0 moments found." in capsys.readouterr().out
```

- [ ] **Step 2: Run** — Expected: FAIL (import error).
- [ ] **Step 3: Implement** `cli.py` with `argparse`. Create the out folder only after `find_events` succeeds.
- [ ] **Step 4: Run** the whole suite — Expected: all pass. `ruff check engine` clean.
- [ ] **Step 5: Commit** `feat(engine): add the openclips scan command`

---

### Task 8: Golden check on the Rookie Rumble matches, speed, README

**Files:**
- Create: `engine/tests/golden/rookie_rumble.json`, `engine/tests/test_golden.py`
- Modify: `README.md` (what it is, install from source, `openclips scan`, how packs work, MIT)

**Interfaces:**
- Consumes: `FreeFirePack`, `build_moments`, `probe`, `loudness`

The golden file holds the owner's review (times are when the alive number dropped):

```json
{
  "videos": {
    "ro65ofaCyi4": {"good": [691, 699], "bad": []},
    "gAsmnfydlno": {"good": [102], "bad": [672, 689, 182]},
    "y8Z3x-4qNiA": {"good": [530, 646], "bad": [428, 317]},
    "OaHaOdCxDXw": {"good": [561, 495, 676], "bad": [244]}
  },
  "min_good_found": 6
}
```

- [ ] **Step 1: Write the test.** Skips unless `OPENCLIPS_GOLDEN_DIR` points at a folder with `<id>.mp4` files. For every video: run `find_events`, build moments; assert **no moment overlaps a `bad` time ± 2 s**; count `good` times covered by some moment; assert the total over all videos ≥ `min_good_found` (8 good in the set). Print per-video found/missed and the scan time.
- [ ] **Step 2: Run** `OPENCLIPS_GOLDEN_DIR=../spike/videos .venv/bin/pytest tests/test_golden.py -v -s` — Expected: PASS. If a bad time is hit or fewer than 6 good are found, tune `MATCH`, the confirm counts or the message-brightness gate, rerun the whole suite, and note the change in the commit.
- [ ] **Step 3: Check speed:** `time .venv/bin/openclips scan ../spike/videos/OaHaOdCxDXw.mp4` — Expected: under 3 minutes for the 13:39 match (spec goal 5 is 15 min of 1080p in under 3 min on a recent laptop; record the actual time in the README).
- [ ] **Step 4: Write the README** sections listed above, with the real command output pasted in.
- [ ] **Step 5: Commit** `test(engine): check moments against the reviewed Rookie Rumble matches`
