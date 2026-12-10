"""Where things are on the Free Fire screen.

Boxes are (x1, y1, x2, y2) in a 1280-pixel-wide reference frame. x is measured
from the game's right edge (so it is negative), y from the top. The game is
assumed to fill the frame's width from the top, which holds for raw phone
recordings and for ComCom's stream layout (game on top, banner below).
"""

import numpy as np

REF_WIDTH = 1280

ALIVE = (-222, 2, -180, 24)  # players-alive number (teal box)
KILLS = (-130, 2, -102, 24)  # watched player's kills (red box)
TEAL_PATCH = (-232, 4, -196, 20)
RED_PATCH = (-182, 4, -172, 20)
NAME = (-285, 465, -155, 487)  # name in the "Spectating" card
KILL_MSG = (-900, 375, -380, 480)  # "X Eliminated Y" messages (they stack, so it is tall)


def crop(frame: np.ndarray, box: tuple[int, int, int, int]) -> np.ndarray:
    """The part of `frame` inside `box`, scaled to the frame's width."""
    w = frame.shape[1]
    s = w / REF_WIDTH
    x1, y1, x2, y2 = box
    return frame[round(y1 * s): round(y2 * s), round(w + x1 * s): round(w + x2 * s)]


def hud_visible(frame: np.ndarray) -> bool:
    """True when the teal and red counter boxes are on screen (not covered by a panel)."""
    r1, g1, b1 = crop(frame, TEAL_PATCH).reshape(-1, 3).mean(0)
    r2, g2, b2 = crop(frame, RED_PATCH).reshape(-1, 3).mean(0)
    return b1 > 140 and g1 > 110 and r1 < 110 and r2 > 120 and g2 < 90 and b2 < 90
