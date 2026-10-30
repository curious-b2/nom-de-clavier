import random
import string

import pytest


def test_build_pool_lower_and_custom(usernames):
    assert list(usernames.build_pool("lower")) == list(string.ascii_lowercase)
    assert usernames.build_pool("mixed", "ab") == ["a", "b"]


def test_build_pool_unknown_mode(usernames):
    with pytest.raises(ValueError):
        usernames.build_pool("no-such")


def test_generate_usernames_respects_count_and_length(usernames):
    random.seed(0)
    names = usernames.generate_usernames(7, 4, 6, list("abc"))
    assert len(names) == 7
    assert all(4 <= len(name) <= 6 for name in names)
    assert all(set(name) <= set("abc") for name in names)


def test_easy_to_read_skips_ambiguous_characters(usernames):
    random.seed(1)
    blocked = set("0O1lI")
    pool = list(string.ascii_letters + string.digits)
    for _ in range(25):
        name = usernames.generate_easy_to_read(pool, 20)
        assert blocked.isdisjoint(name)


def test_easy_to_say_uses_consonant_vowel_pattern(usernames):
    random.seed(3)
    vowels = set("aeiouAEIOU")
    pool = list(string.ascii_letters)
    name = usernames.generate_easy_to_say(pool, 9)
    assert len(name) == 9
    for index, character in enumerate(name):
        if index % 3 == 1:
            assert character in vowels
        else:
            assert character not in vowels


def test_phonetic_class_for_basic_letters(usernames):
    assert usernames.get_phonetic_class("a") == "vowel"
    assert usernames.get_phonetic_class("b") == "consonant"
    assert usernames.get_phonetic_class("y") == "semivowel"
