"""What every game pack provides."""

from collections.abc import Callable
from typing import Protocol

from openclips.events import Event


class Pack(Protocol):
    name: str

    def find_events(self, path: str,
                    progress: Callable[[float], None] | None = None) -> list[Event]:
        """Every on-camera event in the video at `path`."""
        ...
