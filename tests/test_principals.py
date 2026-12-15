import pytest

from principals import ACTORS, authenticate


def test_realm():
    for actor in ACTORS:
        assert authenticate(actor) == actor
    with pytest.raises(ValueError):
        authenticate("outside")
