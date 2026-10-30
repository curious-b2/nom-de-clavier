import random


def syllable_count(word: str) -> int:
    return sum(character in "aeiou" for character in word)


def test_manner_classification(ipa):
    assert ipa.get_manner_from_features({"syl": 1}) == "vowel"
    assert ipa.get_manner_from_features({"nas": 1}) == "nasal"
    assert ipa.get_manner_from_features({}) == "stop"


def test_make_username_returns_lowercase_word_and_float_score(ipa):
    random.seed(2)
    word, score = ipa.make_username()
    assert isinstance(word, str)
    assert word.islower()
    assert isinstance(score, float)


def test_rank_usernames_samples_then_keeps_easiest(ipa, monkeypatch):
    calls = []

    def fake_make(syl_count=2):
        calls.append(syl_count)
        return (f"w{len(calls)}", float(len(calls)))

    monkeypatch.setattr(ipa, "make_username", fake_make)
    ranked = ipa.rank_usernames()
    assert len(calls) == 20
    assert all(2 <= syl <= 5 for syl in calls)
    assert [name for name, _score in ranked] == ["w20", "w19", "w18", "w17", "w16"]
    assert [score for _name, score in ranked] == [20.0, 19.0, 18.0, 17.0, 16.0]


def test_rank_usernames_defaults_are_sorted_syllable_words(ipa):
    random.seed(0)
    ranked = ipa.rank_usernames()
    assert len(ranked) == 5
    scores = [score for _name, score in ranked]
    assert scores == sorted(scores, reverse=True)
    for name, score in ranked:
        assert isinstance(score, float)
        assert 2 <= syllable_count(name) <= 5
