from openclips.confirm import alive_drops, confirmed_series


def test_new_value_needs_confirm_reads_in_a_row():
    v = [(0, 6), (1, 6), (2, 5), (3, 5), (4, 6), (5, 5), (6, 5), (7, 5)]
    assert confirmed_series(v, confirm=3, lo=1, hi=60) == [(0, 6), (5, 5)]


def test_none_and_out_of_range_are_skipped():
    v = [(0, 6), (1, None), (2, 99), (3, 5), (4, 5)]
    assert confirmed_series(v, confirm=2, lo=1, hi=60) == [(0, 6), (3, 5)]


def test_double_drop_counts_two_eliminations():
    assert alive_drops([(0, 6), (10, 4)]) == [(10, 4), (10, 4)]


def test_going_back_up_undoes_the_misread_drop():
    assert alive_drops([(0, 6), (42, 5), (59, 6), (475, 5)]) == [(475, 5)]
