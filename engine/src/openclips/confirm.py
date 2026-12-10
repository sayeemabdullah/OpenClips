"""Turn noisy per-frame readings into numbers we trust."""

from itertools import pairwise


def confirmed_series(values: list[tuple[float, int | None]], confirm: int,
                     lo: int, hi: int) -> list[tuple[float, int]]:
    """Each time the value settles on something new, read `confirm` times in a row.

    The first readable value is the starting point. A change is dated to the first
    of its confirming reads. None and values outside [lo, hi] are skipped.
    """
    out: list[tuple[float, int]] = []
    current = candidate = None
    seen, first = 0, 0.0
    for t, n in values:
        if n is None or not lo <= n <= hi:
            continue
        if current is None:
            current = n
            out.append((t, n))
        elif n == current:
            candidate, seen = None, 0
        else:
            if n == candidate:
                seen += 1
            else:
                candidate, seen, first = n, 1, t
            if seen >= confirm:
                out.append((first, n))
                current, candidate, seen = n, None, 0
    return out


def alive_drops(series: list[tuple[float, int]]) -> list[tuple[float, int]]:
    """One (time, alive_after) per eliminated player.

    A later confirmed increase means an earlier drop was a misread, so drops
    below the new value are undone.
    """
    drops: list[tuple[float, int]] = []
    for (_, before), (t, after) in pairwise(series):
        if after < before:
            drops += [(t, after)] * (before - after)
        else:
            while drops and drops[-1][1] < after:
                drops.pop()
    return drops
