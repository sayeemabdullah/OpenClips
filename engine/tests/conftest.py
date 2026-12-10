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


FRAMES = Path(__file__).parent / "fixtures" / "frames"


@pytest.fixture
def frame():
    """Load a fixture frame as RGB."""
    import cv2

    def load(name: str):
        img = cv2.imread(str(FRAMES / f"{name}.jpg"))
        assert img is not None, name
        return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    return load
