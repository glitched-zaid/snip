"""Base62 encoding used to turn database IDs into short codes."""

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
BASE = len(ALPHABET)
_INDEX = {ch: i for i, ch in enumerate(ALPHABET)}


def encode(n: int) -> str:
    """Encode a non-negative integer as a base62 string."""
    if n < 0:
        raise ValueError("n must be non-negative")
    if n == 0:
        return ALPHABET[0]
    chars = []
    while n:
        n, rem = divmod(n, BASE)
        chars.append(ALPHABET[rem])
    return "".join(reversed(chars))


def decode(code: str) -> int:
    """Decode a base62 string back into an integer."""
    if not code:
        raise ValueError("code must not be empty")
    n = 0
    for ch in code:
        if ch not in _INDEX:
            raise ValueError(f"invalid character {ch!r} in code")
        n = n * BASE + _INDEX[ch]
    return n
