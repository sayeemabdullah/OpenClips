"""Reading text off the screen with a bundled OCR model (no system install)."""

import unicodedata

import cv2
import numpy as np
from rapidocr_onnxruntime import RapidOCR

# Letters the model returns for digits in the HUD font.
_LOOKALIKES = str.maketrans({"l": "1", "I": "1", "|": "1", "!": "1", "O": "0", "o": "0",
                             "S": "5", "s": "5", "B": "8", "Z": "2", "z": "2"})


class OcrReader:
    def __init__(self) -> None:
        self._engine = RapidOCR()
        self._numbers: dict[bytes, int | None] = {}

    def read_number(self, img: np.ndarray) -> int | None:
        """The white number in a HUD box, or None if it can't be read."""
        gray = img.min(axis=2)
        key = (gray > 140).tobytes() + bytes(gray.shape)
        if key not in self._numbers:
            self._numbers[key] = self._recognize_number(gray > 140)
        return self._numbers[key]

    def _recognize_number(self, ink: np.ndarray) -> int | None:
        # The general model misreads a lone digit in a big box, so trim the box to
        # the digits, scale them to 32 px high and leave a small white margin.
        ys, xs = np.nonzero(ink)
        if len(ys) < 5:
            return None
        tight = np.where(ink[ys.min(): ys.max() + 1, xs.min(): xs.max() + 1], 0, 255)
        scale = 32 / tight.shape[0]
        tight = cv2.resize(tight.astype(np.uint8), None, fx=scale, fy=scale,
                           interpolation=cv2.INTER_AREA)
        side = max(10, (42 - tight.shape[1]) // 2)  # thin digits like 1 need a wider canvas
        tight = cv2.copyMakeBorder(tight, 6, 6, side, side, cv2.BORDER_CONSTANT, value=255)
        (text, _score), = self._engine.text_recognizer([cv2.cvtColor(tight, cv2.COLOR_GRAY2BGR)])[0]
        text = unicodedata.normalize("NFKC", text).strip().translate(_LOOKALIKES)
        return int(text) if text.isdigit() else None

    def read_lines(self, img: np.ndarray) -> list[str]:
        """Text lines in `img`, top to bottom; pieces on the same line are joined left to right."""
        big = cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        # Text touching the edge loses its first letter, so give it a margin.
        big = cv2.copyMakeBorder(big, 12, 12, 24, 24, cv2.BORDER_REPLICATE)
        result, _ = self._engine(cv2.cvtColor(big, cv2.COLOR_RGB2BGR))
        if not result:
            return []
        pieces = []  # (centre y, left x, height, text)
        for box, text, _score in result:
            ys = [p[1] for p in box]
            pieces.append(((min(ys) + max(ys)) / 2, min(p[0] for p in box), max(ys) - min(ys), text))
        pieces.sort()
        lines: list[list[tuple]] = []
        for piece in pieces:
            if lines and abs(piece[0] - lines[-1][0][0]) <= piece[2] / 2:
                lines[-1].append(piece)
            else:
                lines.append([piece])
        return [" ".join(p[3] for p in sorted(line, key=lambda p: p[1])) for line in lines]

    def read_text(self, img: np.ndarray) -> str:
        """All text in `img` as one string."""
        return " ".join(self.read_lines(img))
