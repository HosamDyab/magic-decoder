![magic-decoder, by Hosam Dyab](docs/banner.webp)

# magic-decoder

[![CI](https://github.com/HosamDyab/magic-decoder/actions/workflows/ci.yml/badge.svg)](https://github.com/HosamDyab/magic-decoder/actions/workflows/ci.yml)

Give it a strange string and it finds out how it was encoded, layer by layer, until a person can read it. Useful in CTFs, for malware strings and for logs. No dependencies.

![magic-decoder running in a terminal](docs/screenshot.webp)

### [Try it in your browser](https://hosamdyab.github.io/lab/)

Paste your own text and see the result. Nothing is sent anywhere: the browser version gives the same answers as this Python version.

## Install and run

```bash
git clone https://github.com/HosamDyab/magic-decoder && cd magic-decoder
pip install .
magic-decoder 'VGhpcyBpcyBub3Qgc2VjcmV0IGF0IGFsbC4='
magic-decoder --file strange.txt --all
```

## What it knows

| Group | Layers |
|---|---|
| Numbers | binary, decimal, hexadecimal |
| Alphabets | Base32, Base58, Base64, Base64 URL, Base85, Ascii85 |
| Web | URL encoding, HTML entities |
| Classic | Morse, all 25 rotations, Atbash, reversed text |
| Keys | XOR with any single byte |
| Compression | gzip, zlib, bzip2 |

## How it works

```mermaid
flowchart LR
    I[Input] --> Q[(Queue, most promising first)]
    Q --> R{Readable?}
    R -->|yes| O[Text and the path to it]
    R -->|not yet| P[Peel one layer in every possible way]
    P --> S[Score each result]
    S --> Q
```

The program does not know the answer, so it needs a feeling for language. The score combines four signals:

1. **Letter frequency.** How close is the text to English, measured with chi-squared.
2. **Known words.** How much of the text is made of common words, English and a few German ones.
3. **Rhythm.** Are the spaces where a reader expects them.
4. **Cleanliness.** Noise and symbols lower the score quickly.

A flag such as `LAB{...}` is recognised as well. Rotations and XOR fit any input, so they pay a penalty and only the best key survives. Otherwise the search would drown in noise.

Example of a path that it finds by itself:

```text
base85 > hexadecimal > base64 > base32
```

## Limits

It does not break real encryption, and keys longer than one byte are out of reach. Very short texts have too few letters for a reliable score. Languages other than English and German are recognised by letter frequency only.

## Safety

Decompression stops at 1 MB, so a small file cannot fill the memory. Control characters are removed before anything is printed, because decoded text can contain commands for the terminal.

## Tests

![Test run of magic-decoder, shortened](docs/tests.webp)

The tests wrap a sentence in five random layers, twelve times, and expect it back.

## Development

```bash
pip install -e ".[dev]"
pytest && ruff check .
```

MIT, see [LICENSE](LICENSE).
