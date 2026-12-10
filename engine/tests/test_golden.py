"""The owner's verdicts on real matches. Needs the videos, so it only runs when
OPENCLIPS_GOLDEN_DIR points at a folder holding <id>.mp4 for each match."""

import json
import os
import time
from pathlib import Path

import pytest

from openclips.moments import build_moments
from openclips.packs.freefire.pack import FreeFirePack
from openclips.video import loudness, probe

GOLDEN = json.loads((Path(__file__).parent / "golden" / "rookie_rumble.json").read_text())
VIDEOS = os.environ.get("OPENCLIPS_GOLDEN_DIR")


@pytest.mark.skipif(not VIDEOS, reason="set OPENCLIPS_GOLDEN_DIR to run on the real matches")
def test_reviewed_matches():
    found = 0
    for vid, verdict in GOLDEN["videos"].items():
        path = str(Path(VIDEOS) / f"{vid}.mp4")
        started = time.monotonic()
        moments = build_moments(FreeFirePack().find_events(path), loudness(path),
                                probe(path).duration)
        took = time.monotonic() - started

        def covered(t, moments=moments, pad=0.0):
            return any(m.start - pad <= t <= m.end + pad for m in moments)

        hits = [t for t in verdict["good"] if covered(t)]
        bad_hits = [t for t in verdict["bad"] if covered(t, pad=2.0)]
        print(f"\n{vid}: {len(hits)}/{len(verdict['good'])} good found, bad hit: {bad_hits}, "
              f"{len(moments)} moments, {took:.0f}s: "
              + ", ".join(f"{m.start:.0f}-{m.end:.0f} {m.label}" for m in moments))
        assert not bad_hits, f"{vid}: made a clip the owner rejected at {bad_hits}"
        found += len(hits)
    assert found >= GOLDEN["min_good_found"], f"only {found} liked moments found"
