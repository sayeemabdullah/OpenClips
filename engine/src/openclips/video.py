"""Everything that touches FFmpeg: probing, decoding frames, loudness and cutting."""

import re
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass

import imageio_ffmpeg
import numpy as np

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


@dataclass(frozen=True)
class VideoInfo:
    duration: float
    width: int
    height: int
    has_audio: bool


def probe(path: str) -> VideoInfo:
    """Length, size and whether there is sound, from FFmpeg's description of the file."""
    err = subprocess.run([FFMPEG, "-hide_banner", "-i", path],
                         check=False, stderr=subprocess.PIPE, text=True).stderr  # ffmpeg -i always exits 1
    dur = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", err)
    size = re.search(r"Stream #.*Video:.*?(\d{2,5})x(\d{2,5})", err)
    if not dur or not size:
        raise ValueError(f"Can't read {path}.")
    h, m, s = dur.groups()
    return VideoInfo(
        duration=int(h) * 3600 + int(m) * 60 + float(s),
        width=int(size.group(1)),
        height=int(size.group(2)),
        has_audio=bool(re.search(r"Stream #.*Audio:", err)),
    )


def frames(path: str, fps: float, start: float = 0.0,
           end: float | None = None) -> Iterator[tuple[float, np.ndarray]]:
    """RGB frames at `fps` per second, with their time from the start of the video."""
    info = probe(path)
    w, h = info.width, info.height
    cmd = [FFMPEG, "-v", "error", "-ss", f"{max(start, 0.0):.3f}"]
    if end is not None:
        cmd += ["-t", f"{end - start:.3f}"]
    cmd += ["-i", path, "-vf", f"fps={fps}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    size = w * h * 3
    i = 0
    try:
        while True:
            buf = proc.stdout.read(size)
            if len(buf) < size:
                break
            yield start + i / fps, np.frombuffer(buf, np.uint8).reshape(h, w, 3)
            i += 1
    finally:
        proc.stdout.close()
        proc.kill()
        proc.wait()


def loudness(path: str) -> np.ndarray:
    """How much louder than usual each second is (z-score). All zeros without sound."""
    info = probe(path)
    if not info.has_audio:
        return np.zeros(int(info.duration))
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", path, "-ac", "1", "-ar", "8000",
                          "-f", "s16le", "-"], stdout=subprocess.PIPE, check=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32)
    n = len(a) // 8000
    rms = np.sqrt((a[: n * 8000].reshape(n, 8000) ** 2).mean(axis=1) + 1e-9)
    return (rms - np.median(rms)) / (rms.std() + 1e-9)


def cut(src: str, start: float, end: float, out: str) -> None:
    """Cut [start, end] from `src` at visually lossless quality."""
    subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", f"{start:.3f}", "-i", src,
                    "-t", f"{end - start:.3f}", "-c:v", "libx264", "-preset", "slow",
                    "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", out],
                   check=True)


def thumbnail(src: str, t: float, out: str, width: int = 320) -> None:
    """One JPEG of the frame at `t`, `width` pixels wide."""
    subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", f"{max(t, 0.0):.3f}", "-i", src,
                    "-frames:v", "1", "-vf", f"scale={width}:-2", "-q:v", "3", out], check=True)
