import base64
import codecs
import gzip
import json
import random

import pytest

from magic_decoder.cli import clean, main
from magic_decoder.layers import B58, MORSE, compressed
from magic_decoder.score import score
from magic_decoder.search import decode

TEXT = "Meet me at the river after the museum closes, and bring the key."
FLAG = "LAB{layers_like_an_onion}"


def b58(data: bytes) -> bytes:
    n, out = int.from_bytes(data, "big"), ""
    while n:
        n, r = divmod(n, 58)
        out = B58[r] + out
    return out.encode()


ENCODERS = {
    "base64": base64.b64encode,
    "base64 url": base64.urlsafe_b64encode,
    "base32": base64.b32encode,
    "base85": base64.b85encode,
    "ascii85": base64.a85encode,
    "base58": b58,
    "hexadecimal": lambda b: b.hex().encode(),
    "binary": lambda b: " ".join(f"{x:08b}" for x in b).encode(),
    "decimal": lambda b: " ".join(map(str, b)).encode(),
    "url": lambda b: "".join(f"%{x:02X}" for x in b).encode(),
    "html": lambda b: "".join(f"&#{x};" for x in b).encode(),
    "gzip": gzip.compress,
    "rot13": lambda b: codecs.encode(b.decode(), "rot13").encode(),
    "reversed": lambda b: b[::-1],
    "xor": lambda b: bytes(x ^ 0x5F for x in b),
}


@pytest.mark.parametrize("name", ENCODERS)
def test_one_layer(name):
    assert decode(ENCODERS[name](TEXT.encode()))[0].text == TEXT


@pytest.mark.parametrize("name", ["base64", "base32", "base85", "hexadecimal", "gzip"])
def test_finds_flags(name):
    assert decode(ENCODERS[name](FLAG.encode()))[0].text == FLAG


def test_five_random_layers():
    rng = random.Random(7)
    solid = ["base64", "base32", "base85", "hexadecimal", "gzip"]
    for _ in range(12):
        data = TEXT.encode()
        for name in rng.choices(solid, k=5):
            data = ENCODERS[name](data)
        assert decode(data)[0].text == TEXT


def test_guess_under_a_known_layer():
    data = base64.b64encode(ENCODERS["rot13"](TEXT.encode()))
    result = decode(data)[0]
    assert (result.text, result.path) == (TEXT, ("base64", "rot13"))


def test_morse():
    back = {v: k for k, v in MORSE.items()}
    text = "meet me at the river"
    assert decode(" / ".join(" ".join(back[c] for c in w) for w in text.split()))[0].text == text


def test_plain_text_stays_plain():
    assert decode(TEXT)[0].path == ()


def test_noise_gives_nothing():
    assert decode(random.Random(1).randbytes(60)) == []


def test_score_prefers_language():
    assert score(TEXT) > 0.7 > score("Zrrg zr ng gur evire nsgre gur zhfrhz")
    assert score("\x00\x01\x02abc") == 0


def test_a_small_file_cannot_fill_the_memory():
    assert len(compressed(gzip.compress(b"0" * 5_000_000))) == 1_000_000


def test_terminal_commands_are_removed():
    assert "\x1b" not in clean("\x1b[2Jhello")


def test_cli(capsys, tmp_path):
    f = tmp_path / "x.txt"
    f.write_bytes(base64.b64encode(TEXT.encode()))
    assert main(["-f", str(f), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["path"] == ["base64"]
    assert main(["\x01\x02\x03\x04"]) == 1
