"""One function per encoding. Each returns the decoded bytes, or None when the text does not fit."""

from __future__ import annotations

import base64
import binascii
import bz2
import html
import re
import string
import urllib.parse
import zlib
from collections.abc import Callable, Iterator

from .score import score

LIMIT = 1_000_000  # bytes, so that a small file cannot blow up into a huge one
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
MORSE = {
    ".-": "a",
    "-...": "b",
    "-.-.": "c",
    "-..": "d",
    ".": "e",
    "..-.": "f",
    "--.": "g",
    "....": "h",
    "..": "i",
    ".---": "j",
    "-.-": "k",
    ".-..": "l",
    "--": "m",
    "-.": "n",
    "---": "o",
    ".--.": "p",
    "--.-": "q",
    ".-.": "r",
    "...": "s",
    "-": "t",
    "..-": "u",
    "...-": "v",
    ".--": "w",
    "-..-": "x",
    "-.--": "y",
    "--..": "z",
    "-----": "0",
    ".----": "1",
    "..---": "2",
    "...--": "3",
    "....-": "4",
    ".....": "5",
    "-....": "6",
    "--...": "7",
    "---..": "8",
    "----.": "9",
    ".-.-.-": ".",
    "--..--": ",",
    "..--..": "?",
    "-....-": "-",
    "-..-.": "/",
    "..--.-": "_",
}


def as_text(data: bytes) -> str | None:
    try:
        return data.decode()
    except UnicodeDecodeError:
        return None


def squeeze(text: str) -> str:
    return re.sub(r"\s+", "", text)


def base2(t: str) -> bytes | None:
    s = squeeze(t)
    if len(s) < 16 or len(s) % 8 or set(s) - {"0", "1"}:
        return None
    return bytes(int(s[i : i + 8], 2) for i in range(0, len(s), 8))


def decimal(t: str) -> bytes | None:
    parts = re.split(r"[\s,;]+", t.strip())
    if len(parts) < 4 or not all(p.isascii() and p.isdigit() and len(p) < 4 for p in parts):
        return None
    values = [int(p) for p in parts]
    return bytes(values) if max(values) < 256 else None


def base16(t: str) -> bytes | None:
    s = re.sub(r"0x|\\x|[\s:]", "", t)
    if len(s) < 6 or len(s) % 2 or not re.fullmatch(r"[0-9a-fA-F]+", s):
        return None
    return bytes.fromhex(s)


def base32(t: str) -> bytes | None:
    s = squeeze(t)
    if len(s) < 8 or not re.fullmatch(r"[A-Z2-7]+=*", s):
        return None
    s = s.rstrip("=")
    return base64.b32decode(s + "=" * (-len(s) % 8))


def base58(t: str) -> bytes | None:
    s = t.strip()
    if not 8 <= len(s) <= 2000 or set(s) - set(B58):
        return None
    number = 0
    for c in s:
        number = number * 58 + B58.index(c)
    return b"\0" * (len(s) - len(s.lstrip("1"))) + number.to_bytes((number.bit_length() + 7) // 8, "big")


def base64_(t: str) -> bytes | None:
    s = squeeze(t)
    if len(s) < 6 or not re.fullmatch(r"[A-Za-z0-9+/_-]+={0,2}", s):
        return None
    s = s.rstrip("=").replace("-", "+").replace("_", "/")
    return None if len(s) % 4 == 1 else base64.b64decode(s + "=" * (-len(s) % 4))


def base85(t: str) -> bytes | None:
    s = squeeze(t)
    return base64.b85decode(s) if len(s) >= 8 else None


def ascii85(t: str) -> bytes | None:
    s = squeeze(t)
    if len(s) < 8:
        return None
    return base64.a85decode(s, adobe=s.startswith("<~"))


def url(t: str) -> bytes | None:
    return urllib.parse.unquote_to_bytes(t) if re.search(r"%[0-9a-fA-F]{2}", t) else None


def html_entities(t: str) -> bytes | None:
    return html.unescape(t).encode() if re.search(r"&(#\d+|#x[0-9a-fA-F]+|[a-z]+);", t) else None


def morse(t: str) -> bytes | None:
    s = t.strip().replace("_", "-").replace("|", "/")
    if len(s) < 5 or set(s) - set(".-/ \n"):
        return None
    words = [[MORSE.get(c, "\0") for c in w.split()] for w in re.split(r"/|\s{3,}|\n", s)]
    return " ".join("".join(w) for w in words).strip().encode()


def reverse(t: str) -> bytes | None:
    return t[::-1].encode()


def atbash(t: str) -> bytes | None:
    a = string.ascii_lowercase
    return t.translate(str.maketrans(a + a.upper(), a[::-1] + a[::-1].upper())).encode()


def compressed(data: bytes) -> bytes | None:
    if data[:2] == b"\x1f\x8b" or data[:1] == b"\x78":
        return zlib.decompressobj(47).decompress(data, LIMIT) or None
    if data[:3] == b"BZh":
        return bz2.BZ2Decompressor().decompress(data, LIMIT) or None
    return None


TEXT_LAYERS: dict[str, Callable[[str], bytes | None]] = {
    "binary": base2,
    "decimal": decimal,
    "hexadecimal": base16,
    "morse": morse,
    "url": url,
    "html": html_entities,
    "base32": base32,
    "base58": base58,
    "base64": base64_,
    "base85": base85,
    "ascii85": ascii85,
    "reversed": reverse,
    "atbash": atbash,
}


def rot(text: str) -> Iterator[tuple[str, bytes]]:
    a = string.ascii_lowercase
    for n in range(1, 26):
        b = a[n:] + a[:n]
        yield f"rot{n}", text.translate(str.maketrans(a + a.upper(), b + b.upper())).encode()


def xor(data: bytes) -> Iterator[tuple[str, bytes]]:
    for key in range(1, 256):
        yield f"xor 0x{key:02x}", data.translate(bytes(b ^ key for b in range(256)))


def best(options: Iterator[tuple[str, bytes]]) -> tuple[str, bytes] | None:
    """Only the most readable key is kept. All others are noise."""
    rated = [(score(as_text(d) or ""), n, d) for n, d in options]
    top = max(rated, key=lambda r: r[0])
    return (top[1], top[2]) if top[0] > 0.45 else None


def peel(data: bytes) -> Iterator[tuple[str, bytes]]:
    """All readings of the data that are possible one layer deeper."""
    try:
        if out := compressed(data):
            yield "compressed", out
    except (zlib.error, OSError, EOFError):
        pass
    text = as_text(data)
    if text is not None:
        for name, layer in TEXT_LAYERS.items():
            try:
                out = layer(text)
            except (ValueError, binascii.Error):
                continue
            if out and out != data:
                yield name, out
        if any(c.isalpha() for c in text) and (hit := best(rot(text))):
            yield hit
    if 6 <= len(data) <= 4000 and (hit := best(xor(data))):
        yield hit
