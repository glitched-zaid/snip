import pytest

from snip import codec


@pytest.mark.parametrize("n", [0, 1, 61, 62, 10_000, 2**40])
def test_roundtrip(n):
    assert codec.decode(codec.encode(n)) == n


def test_known_values():
    assert codec.encode(0) == "0"
    assert codec.encode(62) == "10"


def test_negative_rejected():
    with pytest.raises(ValueError):
        codec.encode(-1)


@pytest.mark.parametrize("bad", ["", "ab-c", "a b"])
def test_decode_rejects_invalid(bad):
    with pytest.raises(ValueError):
        codec.decode(bad)
