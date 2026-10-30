import pytest

import main


@pytest.fixture(scope="session")
def ipa():
    return main.load_script("ipa-based-generator.py", "ipa_based_generator")


@pytest.fixture(scope="session")
def usernames():
    return main.load_script("username-generator.py", "username_generator")
