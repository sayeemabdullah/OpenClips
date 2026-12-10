import cv2
import numpy as np

from openclips.video import cut, frames, loudness, probe, thumbnail


def test_probe_reads_length_size_and_audio(synthetic_video, silent_video):
    info = probe(synthetic_video)
    assert abs(info.duration - 12.0) < 0.2
    assert (info.width, info.height) == (640, 360)
    assert info.has_audio and not probe(silent_video).has_audio


def test_frames_yields_rgb_at_requested_rate(synthetic_video):
    got = list(frames(synthetic_video, fps=2))
    assert len(got) in (23, 24, 25)
    assert got[0][1].shape == (360, 640, 3) and got[0][1].dtype == np.uint8
    assert got[3][0] == 1.5


def test_frames_window_reports_video_time(synthetic_video):
    ts = [t for t, _ in frames(synthetic_video, fps=4, start=5.0, end=6.0)]
    assert ts[0] == 5.0 and ts[-1] < 6.0


def test_loudness_one_value_per_second_and_zero_without_audio(synthetic_video, silent_video):
    assert len(loudness(synthetic_video)) == 12
    assert not loudness(silent_video).any()


def test_cut_makes_a_clip_of_the_right_length(synthetic_video, tmp_path):
    out = tmp_path / "c.mp4"
    cut(synthetic_video, 2.0, 7.0, str(out))
    assert abs(probe(str(out)).duration - 5.0) < 0.2


def test_thumbnail_writes_a_small_jpeg(synthetic_video, tmp_path):
    out = tmp_path / "t.jpg"
    thumbnail(synthetic_video, 3.0, str(out))
    img = cv2.imread(str(out))
    assert img is not None and img.shape[1] == 320
