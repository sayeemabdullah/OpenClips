"""What a pack reads from a video, and what it decides happened."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Reading:
    """The HUD numbers read from one frame (None when unreadable)."""

    t: float
    alive: int | None
    kills: int | None


@dataclass(frozen=True)
class Event:
    """Something worth a clip: a kill by, or a death of, the player on camera."""

    t: float
    kind: str  # "kill" or "death"
    alive_after: int
    detail: str = ""
