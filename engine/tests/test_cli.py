import json

from openclips.cli import main
from openclips.events import Event
from openclips.packs.freefire.pack import FreeFirePack


def test_missing_file_exits_1(capsys):
    assert main(["scan", "nope.mp4"]) == 1
    assert "Can't read nope.mp4." in capsys.readouterr().err


def test_not_free_fire_exits_2_and_writes_nothing(synthetic_video, tmp_path, capsys):
    assert main(["scan", synthetic_video, "--export", "--out", str(tmp_path / "o")]) == 2
    assert "No Free Fire HUD found in this video." in capsys.readouterr().err
    assert not (tmp_path / "o").exists()


def test_export_and_json(monkeypatch, synthetic_video, tmp_path, capsys):
    monkeypatch.setattr(FreeFirePack, "find_events",
                        lambda self, p, progress=None: [Event(5.0, "kill", 3),
                                                        Event(5.0, "kill", 3)])
    out = tmp_path / "new" / "dir"
    assert main(["scan", synthetic_video, "--export", "--json", "--out", str(out)]) == 0
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    moments = [line for line in lines if line["type"] == "moment"]
    assert lines[-1] == {"type": "done", "count": 1}
    assert moments[0]["label"] == "double-kill" and (out / moments[0]["file"]).exists()


def test_no_moments_is_not_an_error(monkeypatch, silent_video, capsys):
    monkeypatch.setattr(FreeFirePack, "find_events", lambda self, p, progress=None: [])
    assert main(["scan", silent_video]) == 0
    assert "0 moments found." in capsys.readouterr().out
