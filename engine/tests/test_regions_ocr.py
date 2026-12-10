import cv2

from openclips.packs.freefire.ocr import OcrReader
from openclips.packs.freefire.regions import ALIVE, KILL_MSG, KILLS, NAME, crop, hud_visible


def test_hud_numbers_are_read(frame):
    f = frame("hud_alive5_kills1")
    r = OcrReader()
    assert hud_visible(f)
    assert r.read_number(crop(f, ALIVE)) == 5 and r.read_number(crop(f, KILLS)) == 1


def test_scoreboard_frame_is_not_hud_visible(frame):
    assert not hud_visible(frame("scoreboard_covers_hud"))


def test_same_numbers_at_1080p(frame):
    big = cv2.resize(frame("hud_alive5_kills1"), (1920, 1080), interpolation=cv2.INTER_CUBIC)
    r = OcrReader()
    assert hud_visible(big) and r.read_number(crop(big, ALIVE)) == 5


def test_kill_message_and_spectating_name_are_read(frame):
    f = frame("offcamera_kill_msg")
    r = OcrReader()
    msg = r.read_text(crop(f, KILL_MSG))
    assert "Eliminated" in msg and "siyam" in msg
    assert r.read_text(crop(f, NAME)).strip().casefold() == "www"


def test_message_split_into_pieces_reads_as_one_line(frame):
    lines = OcrReader().read_lines(crop(frame("oncamera_kill_msg"), KILL_MSG))
    assert any("Headshot" in line and "VSK94" in line and "RUCK" in line for line in lines)
