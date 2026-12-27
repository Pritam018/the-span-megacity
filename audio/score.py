"""Original score and sound design, synthesised from nothing and locked to the cuts.
python3 audio/score.py score.wav"""
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scene.timing import FPS, LENGTHS, TOTAL, start

SR = 48000
DUR = TOTAL / FPS
N = int(SR * DUR)
T = np.arange(N) / SR
CUT = [start(i) / FPS for i in range(len(LENGTHS))]
rng = np.random.default_rng(3)
mix = np.zeros((N, 2))


def add(sig, at, gain=1.0, pan=0.0):
    i = max(0, int(at * SR))
    sig = sig[:N - i]
    a = (pan + 1) * np.pi / 4
    mix[i:i + len(sig), 0] += sig * np.cos(a) * gain
    mix[i:i + len(sig), 1] += sig * np.sin(a) * gain


def env(n, attack, release):
    e = np.ones(n)
    a, r = min(n, int(attack * SR)), min(n, int(release * SR))
    e[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    e[n - r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return e


def band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (f / hi) ** 4) * (1 - 1 / (1 + (f / max(lo, 1)) ** 4))
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def noise(dur, lo, hi):
    x = band(rng.standard_normal(int(dur * SR)), lo, hi)
    return x / np.abs(x).max()


def chord(freqs, at, dur, gain, bright=0.25):
    n = int(dur * SR)
    t = np.arange(n) / SR
    for k, f in enumerate(freqs):
        for det, pan in ((-0.3, -0.7), (0.0, 0.0), (0.37, 0.7)):
            p = 2 * np.pi * (f + det) * t + rng.uniform(0, 6.28)
            s = np.sin(p) + bright * np.sin(2 * p) + bright * 0.4 * np.sin(3 * p)
            add(s * env(n, 1.3, 1.7), at, gain / (1 + k * 0.25), pan)


def boom(at, gain, f0=88, f1=34, dur=2.4):
    t = np.arange(int(dur * SR)) / SR
    phase = 2 * np.pi * (f1 * t + (f0 - f1) * 0.25 * (1 - np.exp(-t / 0.25)))
    add(np.sin(phase) * np.exp(-t / 0.7) * env(len(t), 0.005, 0.3), at, gain)
    add(noise(dur, 30, 420) * np.exp(-t / 0.22), at, gain * 0.35)


def whoosh(peak, dur, gain, way):
    t = np.linspace(-1, 1, int(dur * SR))
    s = (noise(dur, 250, 2400) * 0.7 + noise(dur, 60, 260)) * np.exp(-(t * 2.6) ** 2)
    i = int((peak - dur / 2) * SR)
    pan = np.clip(t * 1.4, -1, 1) * way
    a = (pan + 1) * np.pi / 4
    seg = slice(i, i + len(s))
    mix[seg, 0] += (s * np.cos(a) * gain)[:len(mix[seg])]
    mix[seg, 1] += (s * np.sin(a) * gain)[:len(mix[seg])]


def bell(at, f, gain, pan):
    t = np.arange(int(3 * SR)) / SR
    s = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / d)
            for m, a, d in ((1, 1, 1.1), (2.76, 0.35, 0.45), (5.4, 0.15, 0.2)))
    add(s * env(len(t), 0.004, 0.4), at, gain, pan)


# the city's floor: a drone and two independent winds
swell = 0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * T)
add((np.sin(2 * np.pi * 55 * T) + 0.4 * np.sin(2 * np.pi * 110.3 * T)) * swell * env(N, 2.0, 2.5), 0, 0.11)
for ch in (-0.9, 0.9):
    add(noise(DUR, 90, 700) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.11 * T + ch)) * env(N, 1.0, 2.0), 0, 0.09, ch)

# harmony follows the edit: minor at dawn, major when the sun clears the ring
for first, count, notes, gain in (
        (0, 2, (110.0, 164.81, 246.94, 261.63), 0.030), (2, 2, (87.31, 130.81, 220.0, 329.63), 0.032),
        (4, 2, (130.81, 196.0, 329.63, 293.66), 0.034), (6, 2, (73.42, 110.0, 174.61, 329.63), 0.040),
        (8, 1, (82.41, 123.47, 220.0, 246.94), 0.046), (9, 2, (110.0, 164.81, 277.18, 329.63, 440.0), 0.052)):
    end = CUT[first + count] if first + count < len(CUT) else DUR
    chord(notes, CUT[first], end - CUT[first] + 1.2, gain, 0.4 if first == 9 else 0.22)

for i, g in ((1, 0.30), (3, 0.18), (4, 0.20), (6, 0.50), (7, 0.30), (8, 0.22), (9, 0.65), (10, 0.35)):
    boom(CUT[i], g)
for i, f in enumerate((880, 659.25, 987.77, 880, 659.25, 1318.5, 587.33, 880, 987.77, 1108.73, 880)):
    bell(CUT[i] + 0.9, f, 0.028, (-1) ** i * 0.5)
beat = CUT[4]
while beat < CUT[9] - 0.1:
    boom(beat, 0.09, 70, 45, 0.5)
    beat += 0.625
whoosh(CUT[1] + 2.4, 1.6, 0.20, 1)
whoosh(CUT[4] + 1.8, 3.2, 0.34, -1)
whoosh(CUT[5] + 1.2, 1.4, 0.20, 1)
whoosh(CUT[7] + 2.0, 3.0, 0.22, -1)
whoosh(CUT[10] + 1.0, 2.4, 0.18, 1)
n = int(2.6 * SR)
ramp = np.linspace(0, 1, n) ** 2.5
add(noise(2.6, 400, 5000) * ramp, CUT[9] - 2.6, 0.13)
add(np.sin(2 * np.pi * np.cumsum(110 + 330 * ramp) / SR) * ramp * env(n, 0.1, 0.05), CUT[9] - 2.6, 0.07)

# one shared hall
tail = np.arange(int(2.8 * SR)) / SR
size = 1 << int(np.ceil(np.log2(N + len(tail))))
for ch in range(2):
    ir = band(rng.standard_normal(len(tail)) * np.exp(-tail / 0.8), 150, 4500)
    ir /= np.sqrt(np.sum(ir ** 2))
    wet = np.fft.irfft(np.fft.rfft(mix[:, ch], size) * np.fft.rfft(ir, size), size)[:N]
    mix[:, ch] = mix[:, ch] * 0.85 + wet * 0.28

mix *= env(N, 0.6, 2.4)[:, None]
mix *= 0.84 / np.abs(mix).max()
with wave.open(sys.argv[1] if len(sys.argv) > 1 else "score.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print("score %.1f s" % DUR)
