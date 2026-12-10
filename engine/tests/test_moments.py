import numpy as np

from openclips.events import Event
from openclips.moments import Moment, build_moments, clip_filename


def K(t, a=10):
    return Event(t, "kill", a)


def D(t, a=10):
    return Event(t, "death", a)


quiet = np.zeros(800)


def test_single_kill_is_six_before_three_after():
    (m,) = build_moments([K(100)], quiet, 800)
    assert (m.start, m.end, m.label) == (94, 103, "kill")


def test_kills_within_ten_seconds_join():
    (m,) = build_moments([K(100), K(105), K(110)], quiet, 800)
    assert m.label == "triple-kill" and (m.start, m.end) == (94, 113)


def test_join_is_capped_at_twenty_seconds_keeping_the_end():
    (m,) = build_moments([K(100), K(109), K(118), K(127)], quiet, 800)
    assert m.end == 130 and m.end - m.start == 20


def test_clips_are_clamped_to_the_video():
    a, b = sorted(build_moments([K(2), K(799)], quiet, 800), key=lambda m: m.start)
    assert a.start == 0 and b.end == 800


def test_kills_rank_above_deaths_and_late_game_gets_a_bonus():
    ms = build_moments([D(100, 8), K(300, 8), K(500, 2)], quiet, 800)
    assert [m.events[0].t for m in ms] == [500, 300, 100]


def test_loudness_only_ranks():
    loud = np.zeros(800)
    loud[300:303] = 5
    ms = build_moments([K(100), K(300)], loud, 800)
    assert ms[0].events[0].t == 300 and len(build_moments([], loud, 800)) == 0


def test_file_names_are_unique():
    taken = set()
    m = Moment(94, 103, [K(100)], 5)
    assert clip_filename("rr1", m, taken) == "rr1_01m34s_kill.mp4"
    assert clip_filename("rr1", m, taken) == "rr1_01m34s_kill-2.mp4"
