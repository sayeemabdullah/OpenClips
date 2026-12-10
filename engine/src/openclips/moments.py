"""Turn events into clips: how long, which belong together, which are best."""

from dataclasses import dataclass

import numpy as np

from openclips.events import Event

BEFORE = 6.0  # seconds kept before the first event
AFTER = 3.0  # seconds kept after the last event
JOIN = 10.0  # events this close become one clip
MAX_LEN = 20.0  # no clip is longer than this

_KILL_LABELS = {1: "kill", 2: "double-kill", 3: "triple-kill"}


@dataclass
class Moment:
    start: float
    end: float
    events: list[Event]
    score: float

    @property
    def label(self) -> str:
        kills = sum(e.kind == "kill" for e in self.events)
        deaths = len(self.events) - kills
        if kills and deaths:
            return "kill-and-death"
        if deaths:
            return "death"
        return _KILL_LABELS.get(kills, "multi-kill")


def _score(events: list[Event], loud: np.ndarray, start: float, end: float) -> float:
    kills = sum(e.kind == "kill" for e in events)
    deaths = len(events) - kills
    late = 2 if min(e.alive_after for e in events) <= 3 else 0
    window = loud[int(start): int(end) + 1]
    noise = float(np.clip(window, 0, None).mean()) if len(window) else 0.0
    return 5 * kills + 2 * deaths + late + noise


def build_moments(events: list[Event], loud: np.ndarray, duration: float) -> list[Moment]:
    """Group events into clips (best first). Loudness only affects the order."""
    groups: list[list[Event]] = []
    for e in sorted(events, key=lambda e: e.t):
        if groups and e.t - groups[-1][-1].t <= JOIN:
            groups[-1].append(e)
        else:
            groups.append([e])
    moments = []
    for g in groups:
        end = min(duration, g[-1].t + AFTER)
        start = max(0.0, g[0].t - BEFORE, end - MAX_LEN)
        moments.append(Moment(start, end, g, _score(g, loud, start, end)))
    return sorted(moments, key=lambda m: m.score, reverse=True)


def clip_filename(stem: str, m: Moment, taken: set[str], label: str | None = None) -> str:
    """`<stem>_<mm>m<ss>s_<label>.mp4`, with -2, -3... if that name is already taken."""
    base = f"{stem}_{int(m.start // 60):02d}m{int(m.start % 60):02d}s_{label or m.label}"
    name, n = f"{base}.mp4", 1
    while name in taken:
        n += 1
        name = f"{base}-{n}.mp4"
    taken.add(name)
    return name
