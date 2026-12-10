"""Game packs: each turns a video into events."""

from openclips.packs.freefire.pack import FreeFirePack

PACKS: dict[str, type] = {"freefire": FreeFirePack}
