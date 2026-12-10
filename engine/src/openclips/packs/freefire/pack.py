"""Free Fire: find the moments where the player on camera kills or is killed.

Pass 1 reads the HUD numbers twice a second to find eliminations. Pass 2 looks
at the few seconds around each one and reads the kill message: it only counts
if the killer or the victim is the player named in the "Spectating" card.
"""

from collections import Counter
from collections.abc import Callable

from openclips.confirm import alive_drops, confirmed_series
from openclips.events import Event, Reading
from openclips.packs.freefire.names import MATCH, normalize, parse_kill_message, similar
from openclips.packs.freefire.ocr import OcrReader
from openclips.packs.freefire.regions import ALIVE, KILL_MSG, KILLS, NAME, crop, hud_visible
from openclips.video import frames, probe

MIN_HUD_SHARE = 0.05  # below this share of frames with a HUD, it isn't Free Fire


class NoHudFound(Exception):
    pass


class FreeFirePack:
    name = "freefire"

    def __init__(self) -> None:
        self.ocr = OcrReader()
        self.frames_seen = 0

    def readings(self, path: str,
                 progress: Callable[[float], None] | None = None) -> list[Reading]:
        """Pass 1: the HUD numbers in every frame where the HUD is visible."""
        duration = probe(path).duration or 1.0
        out: list[Reading] = []
        self.frames_seen = 0
        for t, f in frames(path, fps=2):
            self.frames_seen += 1
            if progress:
                progress(min(t / duration, 1.0))
            if hud_visible(f):
                out.append(Reading(t, self.ocr.read_number(crop(f, ALIVE)),
                                   self.ocr.read_number(crop(f, KILLS))))
        return out

    def judge(self, path: str, t: float, alive_after: int) -> Event | None:
        """Pass 2 for one elimination: a kill by, or death of, the player on camera, else None."""
        names: list[str] = []
        messages: list[tuple[str, str, str]] = []
        for ft, f in frames(path, fps=4, start=max(0.0, t - 5), end=t + 2):
            if ft < t:
                name = self.ocr.read_text(crop(f, NAME)).strip()
                if normalize(name):
                    names.append(name)
            for line in self.ocr.read_lines(crop(f, KILL_MSG)):
                parsed = parse_kill_message(line)
                if parsed:
                    messages.append((*parsed, line))
        if not names:
            return None
        common = Counter(normalize(n) for n in names).most_common(1)[0][0]
        on_camera = next(n for n in names if normalize(n) == common)
        for killer, _victim, line in messages:
            if similar(killer, on_camera) >= MATCH:
                return Event(t, "kill", alive_after, detail=line)
        for _killer, victim, line in messages:
            if similar(victim, on_camera) >= MATCH:
                return Event(t, "death", alive_after, detail=line)
        return None

    def find_events(self, path: str,
                    progress: Callable[[float], None] | None = None) -> list[Event]:
        recs = self.readings(path, progress)
        if len(recs) < MIN_HUD_SHARE * max(self.frames_seen, 1) or not recs:
            raise NoHudFound(path)
        alive = confirmed_series([(r.t, r.alive) for r in recs], confirm=6, lo=1, hi=60)
        drops = Counter(alive_drops(alive))  # (t, alive_after) -> players eliminated then
        events: list[Event] = []
        for (t, after), n in sorted(drops.items()):
            ev = self.judge(path, t, after)
            if ev is None:
                continue
            # Several players out at once and the player on camera got a kill: count them all.
            events += [ev] * (n if ev.kind == "kill" else 1)
        return events
