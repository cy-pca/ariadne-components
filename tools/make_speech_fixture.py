#!/usr/bin/env python3
"""tools/make_speech_fixture.py: the speech components' test recording (two_sounds.wav).

    python3 tools/make_speech_fixture.py [OUT]        # OUT: tests/fixtures/two_sounds.wav

Two sounds, as libcvc's speech_test makes its two_sounds: a 300 Hz tone at amplitude 0.5 for 0.5 s,
0.5 s of quiet, the tone again for 0.3 s, and 0.3 s of quiet, at 16 kHz, mono, 16-bit PCM: 44 +
25600 * 2 = 51244 bytes. Each tone starts at phase 0, and each sample is worked out in single
precision and rounded half away from zero, as the test's tone() and libcvc's wav_bytes do.

SP0's fake provider (CVC_SPEECH_FAKE=1) hears it as "sound 1 sound 2", the first from 0.0 s and the
second from 1.0 s: a sound ends after 0.2 s below -40 dBFS.

Python's standard library only.
"""
import math
import os
import struct
import sys

RATE = 16000
HZ = 300.0
AMP = 0.5
# (seconds, amplitude): tone, quiet, tone, quiet
PATTERN = [(0.5, AMP), (0.5, 0.0), (0.3, AMP), (0.3, 0.0)]


def f32(x):  # x rounded to a C float
    return struct.unpack("<f", struct.pack("<f", x))[0]


def samples():
    out = []
    for seconds, amp in PATTERN:
        n = int(seconds * RATE)
        out.extend(f32(f32(amp) * f32(math.sin(2.0 * math.pi * HZ * i / RATE))) for i in range(n))
    return out


def lround(x):  # C's lround: halves away from zero (Python's round() goes to even)
    return int(math.floor(x + 0.5)) if x >= 0 else -int(math.floor(-x + 0.5))


def wav_bytes(xs):
    data = b"".join(struct.pack("<h", lround(f32(max(-1.0, min(1.0, x)) * 32767.0))) for x in xs)
    head = b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt "
    head += struct.pack("<IHHIIHH", 16, 1, 1, RATE, RATE * 2, 2, 16)
    return head + b"data" + struct.pack("<I", len(data)) + data


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(root, "tests", "fixtures", "two_sounds.wav")
    if len(sys.argv) > 1:
        out = sys.argv[1]
    b = wav_bytes(samples())
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as f:
        f.write(b)
    print(f"{out}: {len(b)} bytes")


if __name__ == "__main__":
    main()
