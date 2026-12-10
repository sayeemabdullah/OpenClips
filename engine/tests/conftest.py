import subprocess
from pathlib import Path

import imageio_ffmpeg
import pytest

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def _make_video(out: Path, audio: bool) -> str:
    cmd = [FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=30:duration=12"]
    if audio:
        cmd += ["-f", "lavfi", "-i", "sine=frequency=440:duration=12", "-c:a", "aac"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-shortest", str(out)]
    subprocess.run(cmd, check=True)
    return str(out)


@pytest.fixture
def synthetic_video(tmp_path):
    return _make_video(tmp_path / "synthetic.mp4", audio=True)


@pytest.fixture
def silent_video(tmp_path):
    return _make_video(tmp_path / "silent.mp4", audio=False)
