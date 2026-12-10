from openclips.packs.freefire.names import MATCH, parse_kill_message, similar


def test_parse_kill_message():
    assert parse_kill_message("サディップ Eliminated Sr siyam (Grenade)") == ("サディップ", "Sr siyam")
    assert parse_kill_message("Mirac eliminated Tawsif") == ("Mirac", "Tawsif")
    assert parse_kill_message("Safe Zone will shrink in 00:28") is None
    assert parse_kill_message("Eliminated Tawsif") is None


def test_similar_survives_ocr_noise_and_scripts():
    assert similar("Joshoretop01", "Joshoretopo1") >= MATCH
    assert similar("**RUCK*FF**", "RUCKFF") >= MATCH
    assert similar("Www", "サディップ") < MATCH
    assert similar("", "Www") == 0.0


def test_headshot_is_a_kill_message():
    assert parse_kill_message('"RUCK\'FF Headshot MR AUAL SIR (VSK94)') == ('"RUCK\'FF', "MR AUAL SIR")
