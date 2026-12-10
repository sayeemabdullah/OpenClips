import pytest

from openclips.packs import PACKS
from openclips.packs.freefire import pack as pack_module
from openclips.packs.freefire.pack import FreeFirePack, NoHudFound


def _serve(monkeypatch, img):
    """Make the pack see `img` at every time it asks for."""
    def fake_frames(path, fps, start=0.0, end=None):
        t = start
        while end is None or t < end:
            yield t, img
            t += 1 / fps
    monkeypatch.setattr(pack_module, "frames", fake_frames)


def test_judge_keeps_a_kill_by_the_player_on_camera(monkeypatch, frame):
    _serve(monkeypatch, frame("oncamera_kill_msg"))
    ev = FreeFirePack().judge("x.mp4", 100.0, 9)
    assert ev is not None and ev.kind == "kill" and ev.alive_after == 9


def test_judge_keeps_the_player_on_camera_being_eliminated(monkeypatch, frame):
    _serve(monkeypatch, frame("oncamera_death_msg"))
    ev = FreeFirePack().judge("x.mp4", 100.0, 5)
    assert ev is not None and ev.kind == "death"


def test_judge_drops_a_kill_somewhere_else(monkeypatch, frame):
    _serve(monkeypatch, frame("offcamera_kill_msg"))
    assert FreeFirePack().judge("x.mp4", 100.0, 4) is None


def test_judge_drops_when_no_message_is_on_screen(monkeypatch, frame):
    _serve(monkeypatch, frame("hud_alive5_kills1"))
    assert FreeFirePack().judge("x.mp4", 100.0, 4) is None


def test_not_free_fire_raises(synthetic_video):
    with pytest.raises(NoHudFound):
        FreeFirePack().find_events(synthetic_video)


def test_pack_is_registered():
    assert PACKS["freefire"] is FreeFirePack
