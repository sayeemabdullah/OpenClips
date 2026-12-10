"""Player names: read noisily by OCR, in any script, so matched loosely."""

import re
import unicodedata
from difflib import SequenceMatcher

MATCH = 0.6  # similarity at which two names count as the same player

_ELIMINATED = re.compile(r"eliminated", re.IGNORECASE)


def normalize(name: str) -> str:
    """Casefolded letters and digits only, in any script."""
    return "".join(c for c in unicodedata.normalize("NFKC", name).casefold() if c.isalnum())


def similar(a: str, b: str) -> float:
    a, b = normalize(a), normalize(b)
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def parse_kill_message(text: str) -> tuple[str, str] | None:
    """("killer", "victim") from "<killer> Eliminated <victim> (<weapon>)", else None."""
    parts = _ELIMINATED.split(text, maxsplit=1)
    if len(parts) != 2:
        return None
    before, after = parts
    tokens = before.split()
    while tokens and not normalize(tokens[0]):  # weapon icon read as symbols
        tokens.pop(0)
    killer = " ".join(tokens)
    victim = re.sub(r"\(.*\)\s*$", "", after).strip()
    if not normalize(killer) or not normalize(victim):
        return None
    return killer, victim
