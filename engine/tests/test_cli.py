import json
from pathlib import Path

import pytest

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


def test_scan_writes_thumbnails(monkeypatch, synthetic_video, tmp_path, capsys):
    monkeypatch.setattr(FreeFirePack, "find_events",
                        lambda self, p, progress=None: [Event(5.0, "kill", 3)])
    assert main(["scan", synthetic_video, "--json", "--thumbs", str(tmp_path / "th")]) == 0
    (m,) = [json.loads(line) for line in capsys.readouterr().out.splitlines() if '"moment"' in line]
    assert Path(m["thumb"]).is_absolute() and Path(m["thumb"]).exists()


def test_cut_exports_only_the_given_clips_without_overwriting(synthetic_video, tmp_path, capsys):
    out = tmp_path / "clips"
    out.mkdir()
    (out / "synthetic_00m01s_kill.mp4").write_text("keep me")
    assert main(["cut", synthetic_video, "--out", str(out), "--json",
                 "--clip", "1", "4", "kill", "--clip", "6", "9", "double-kill"]) == 0
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [line["file"] for line in lines if line["type"] == "clip"] == [
        "synthetic_00m01s_kill-2.mp4", "synthetic_00m06s_double-kill.mp4"]
    assert (out / "synthetic_00m01s_kill.mp4").read_text() == "keep me"
    assert lines[-1] == {"type": "done", "count": 2}


def test_cut_unreadable_file_exits_1(tmp_path):
    assert main(["cut", "nope.mp4", "--out", str(tmp_path), "--clip", "1", "2", "kill"]) == 1


def test_version_says_alpha(capsys):
    with pytest.raises(SystemExit):
        main(["--version"])
    assert "(alpha)" in capsys.readouterr().out
