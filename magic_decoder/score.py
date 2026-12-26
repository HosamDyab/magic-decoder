"""How much does this look like something a person would want to read?"""

from __future__ import annotations

import re
import string

WORDS = frozenset(
    "the be to of and a in that have it for not on with he as you do at this but his by from they we say her she or "
    "an will my one all would there their what so up out if about who get which go me when make can like time no just "
    "him know take people into year your good some could them see other than then now look only come its over think "
    "also back after use two how our work first well way even new want because any these give day most us is are was "
    "were has had been password secret key flag user admin login server message hello world meet note attack access "
    "der die das und ist nicht ein eine mit von für auf sie ich wir es im den dem zu".split()
)
FLAG = re.compile(r"\b[A-Za-z]{2,12}\{[A-Za-z0-9_\-!?]{5,}\}")
CLEAN = set(string.ascii_letters + string.digits + " .,'!?-_:{}\n")
# English letters by frequency, in percent.
LETTERS = dict(
    zip(
        "etaoinshrdlcumwfgypbvkjxqz",
        (
            12.7,
            9.1,
            8.2,
            7.5,
            7.0,
            6.7,
            6.3,
            6.1,
            6.0,
            4.3,
            4.0,
            2.8,
            2.8,
            2.4,
            2.4,
            2.2,
            2.0,
            2.0,
            1.9,
            1.5,
            1.0,
            0.8,
            0.15,
            0.15,
            0.1,
            0.07,
        ),
        strict=True,
    )
)
PRINTABLE = set(string.printable) | set("äöüßÄÖÜéèàç€’“”")


def printable(text: str) -> float:
    return sum(c in PRINTABLE for c in text) / len(text) if text else 0.0


def score(text: str) -> float:
    """0 for noise, about 1 for a readable sentence, more for a flag."""
    if len(text) < 3 or printable(text) < 0.95:
        return 0.0
    tokens = re.findall(r"[A-Za-zäöüß]+", text)
    letters = [c for c in text.lower() if c in LETTERS]
    if not letters:
        return 0.0
    known = sum(len(t) for t in tokens if t.lower() in WORDS) / max(1, sum(map(len, tokens)))
    counts = {c: letters.count(c) * 100 / len(letters) for c in LETTERS}
    chi = sum((counts[c] - f) ** 2 / f for c, f in LETTERS.items())
    shape = 1 / (1 + chi / 110)
    spaces = text.count(" ") / len(text)
    rhythm = 1.0 if 0.08 <= spaces <= 0.28 else 0.45
    clean = sum(c.isalpha() or c in CLEAN for c in text) / len(text)
    flag = 0.35 + 0.65 * min(1.0, known * 1.6) + 0.5 * shape if FLAG.search(text) else 0.0
    return round((flag + (0.55 * min(1.0, known * 1.6) + 0.45 * shape) * rhythm) * clean**3, 4)
