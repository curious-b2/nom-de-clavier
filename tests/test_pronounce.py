from pronounce import (
    APPROX_NOTE,
    DEFAULT_VOICE,
    IPA_LETTERS,
    IPA_NOTE,
    LABEL_TO_VOICE,
    speech_for,
    synthesize,
)


def test_default_accent_is_us_lessac():
    assert DEFAULT_VOICE == "en_US-lessac-medium"
    assert LABEL_TO_VOICE["US (Lessac)"] == DEFAULT_VOICE
    assert LABEL_TO_VOICE["Scottish (Alba)"] == "en_GB-alba-medium"
    assert LABEL_TO_VOICE["Northern English"] == "en_GB-northern_english_male-medium"


def test_ipa_letters_match_generator(ipa):
    expected = set(ipa.VOWELS + ipa.ONSET + ipa.CODA)
    assert IPA_LETTERS == expected


def test_ipa_name_uses_phoneme_spelling():
    text, note, phonemic = speech_for("nukin", "ipa")
    assert text == "[[nˈukin]]"
    assert note == IPA_NOTE
    assert phonemic is True


def test_adjacent_ipa_vowels_stay_separate():
    text, note, phonemic = speech_for("ae", "ipa")
    assert text == "[[ˈae]]"
    assert note == IPA_NOTE
    assert phonemic is True


def test_other_styles_are_a_best_approximation():
    text, note, phonemic = speech_for("nukin", "easy-to-say")
    assert text == "nukin"
    assert note == APPROX_NOTE
    assert phonemic is False

    text, note, phonemic = speech_for("Ab3_x", "random")
    assert text == "Ab3_x"
    assert note == APPROX_NOTE
    assert phonemic is False


def test_ipa_style_with_other_characters_is_an_approximation():
    text, note, phonemic = speech_for("nu3", "ipa")
    assert text == "nu3"
    assert note == APPROX_NOTE
    assert phonemic is False


def test_phoneme_audio_differs_from_plain_spelling():
    phonemic, _rate = synthesize("[[nˈukin]]", phonemic=True)
    plain, rate = synthesize("nukin", phonemic=False)
    assert rate > 0
    assert len(phonemic) > 1000
    assert phonemic != plain
