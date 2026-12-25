"""Builds StreamHype's sounds. All original, made in code, so no copyright claims.
Run:  python make_sounds.py      (needs numpy)  ->  writes sounds/*.wav next to this file
"""
import os, wave
import numpy as np

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "sounds")
rng = np.random.default_rng(3)


def t_(d):
    return np.arange(int(d * SR)) / SR


def mtof(m):
    return 440 * 2 ** ((m - 69) / 12)


def saw(f, d, bright=1.0):
    """Band-limited saw by adding harmonics."""
    t = t_(d)
    out = np.zeros_like(t)
    n = 1
    while n * f < min(12000, SR / 2) and n < 40:
        out += np.sin(2 * np.pi * n * f * t) / n * (bright ** (n - 1))
        n += 1
    return out


def env(d, a=0.005, decay=3.0, rel=0.05):
    t = t_(d)
    e = np.minimum(t / a, 1) * np.exp(-t * decay)
    tail = int(rel * SR)
    if tail and len(e) > tail:
        e[-tail:] *= np.linspace(1, 0, tail)
    return e


def noise(d, lo, hi):
    n = int(d * SR)
    s = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    s[(f < lo) | (f > hi)] = 0
    x = np.fft.irfft(s, n)
    return x / (np.abs(x).max() + 1e-9)


def boom(d=0.9, f0=140, f1=38):
    t = t_(d)
    f = f1 + (f0 - f1) * np.exp(-t * 18)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5)


def riser(d, lo=300, hi=6000):
    t = t_(d)
    x = noise(d, 200, 12000)
    # sweep a band upward by mixing filtered layers
    out = np.zeros_like(x)
    for k, (a, b) in enumerate(((200, 1200), (800, 3000), (2000, 7000), (5000, 12000))):
        w = np.clip(t / d * 4 - k, 0, 1) * np.clip(k + 2 - t / d * 4, 0, 1)
        out += noise(d, a, b) * w
    return out * (t / d) ** 2


def chord(notes, d, bright=0.8, decay=2.5, gain=1.0):
    s = sum(saw(mtof(m), d, bright) for m in notes) / len(notes)
    return s * env(d, 0.01, decay) * gain


def mix(length, *parts):
    out = np.zeros(int(length * SR))
    for start, sig, g in parts:
        i = int(start * SR)
        seg = sig[: max(0, len(out) - i)]
        out[i:i + len(seg)] += seg * g
    return out


def write(name, x, peak=0.9, stereo_width=0.0):
    x = np.tanh(x / (np.abs(x).max() + 1e-9) * 1.3)
    x = x / np.abs(x).max() * peak
    L = x
    R = np.roll(x, int(stereo_width * SR)) if stereo_width else x
    pcm = (np.stack([L, R], 1) * 32767).astype(np.int16)
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"{name}: {len(x) / SR:.1f}s")


# --- KNOCK: whoosh -> punch -> minor stab
write("knock.wav", mix(1.6,
    (0.0, riser(0.28), 0.5),
    (0.26, boom(1.0), 1.0),
    (0.26, noise(0.12, 1500, 9000) * env(0.12, 0.001, 30), 0.6),
    (0.28, chord([52, 59, 64, 67], 1.2, 0.85, 3.5), 0.55),
), stereo_width=0.004)

# --- SQUAD WIPE: longer riser -> double impact -> rising arpeggio
arp = np.concatenate([saw(mtof(m), 0.11, 0.8) * env(0.11, 0.003, 9) for m in (64, 67, 71, 76, 79, 83)])
write("wipe.wav", mix(2.6,
    (0.0, riser(0.6), 0.55),
    (0.58, boom(1.3, 160, 34), 1.0),
    (0.58, noise(0.4, 3000, 14000) * env(0.4, 0.001, 8), 0.35),
    (0.62, arp, 0.45),
    (1.30, chord([52, 64, 67, 71, 76], 1.3, 0.85, 2.2), 0.6),
    (1.30, boom(0.8, 120, 40), 0.6),
), stereo_width=0.006)

# --- WIN: brassy fanfare  C - F - G - C
fan = []
pattern = [([60, 64, 67], 0.0, 0.32), ([60, 64, 67], 0.36, 0.14), ([60, 64, 67], 0.52, 0.14),
           ([65, 69, 72], 0.70, 0.45), ([67, 71, 74], 1.20, 0.45), ([72, 76, 79, 84], 1.72, 2.4)]
parts = [(st, chord(n, d + 0.25, 0.9, 1.4 if d > 1 else 4), 0.7) for n, st, d in pattern]
parts += [(1.72, boom(1.2, 130, 40), 0.8), (1.72, noise(2.6, 4000, 15000) * env(2.6, 0.002, 1.6), 0.28),
          (0.0, boom(0.6, 110, 45), 0.5)]
write("win.wav", mix(4.6, *parts), stereo_width=0.007)

# --- FAIL: sad "wah wah wah waaah" (generic descending trombone gag)
def wah(m, d, vib=False):
    t = t_(d)
    f = mtof(m) * (1 + (0.025 * np.sin(2 * np.pi * 6 * t) * np.clip(t / 0.3, 0, 1) if vib else 0))
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = sum(np.sin(n * ph) / n ** 1.1 for n in range(1, 14))
    # "wah": brightness opens then closes
    open_ = np.clip(np.sin(np.pi * np.clip(t / d, 0, 1)), 0, 1)
    s = s * (0.4 + 0.6 * open_)
    return s * env(d, 0.03, 0.6 if vib else 1.2, 0.08)
write("fail.wav", mix(3.4,
    (0.0, wah(58, 0.42), 0.8), (0.48, wah(57, 0.42), 0.8),
    (0.96, wah(56, 0.42), 0.8), (1.44, wah(55, 1.9, vib=True), 0.9),
))

# --- CLUTCH: swell -> huge hit -> shimmer
t = t_(1.0)
swell = sum(saw(mtof(m), 1.0, 0.7) for m in (52, 59, 64)) * (t / 1.0) ** 3
shimmer = sum(np.sin(2 * np.pi * mtof(m) * t_(1.6)) for m in (88, 91, 95)) * env(1.6, 0.002, 2.5)
write("clutch.wav", mix(2.8,
    (0.0, swell, 0.5), (0.0, riser(1.0), 0.4),
    (1.0, boom(1.4, 180, 32), 1.0),
    (1.0, noise(0.25, 800, 12000) * env(0.25, 0.001, 14), 0.7),
    (1.0, chord([40, 52, 59, 64, 71], 1.6, 0.9, 1.8), 0.55),
    (1.05, shimmer, 0.18),
), stereo_width=0.006)

# --- FIGHT LOOP: 128 BPM, E minor, 8 bars, loops seamlessly
BPM = 128
B = 60 / BPM
bars = 8
L = int(bars * 4 * B * SR)
loop = np.zeros(L + SR * 2)


def put(sig, start, g):
    i = int(start * SR)
    loop[i:i + len(sig)] += sig[: len(loop) - i] * g


kick = boom(0.35, 150, 45)
snare = noise(0.22, 900, 8000) * env(0.22, 0.001, 18) + np.sin(2 * np.pi * 190 * t_(0.22)) * env(0.22, 0.001, 25) * 0.5
hat = noise(0.04, 7000, 15000) * env(0.04, 0.001, 80)
prog = [40, 40, 36, 38]                      # E, E, C, D (bass roots)
stabs = [[64, 67, 71], [64, 67, 71], [60, 64, 67], [62, 66, 69]]
for bar in range(bars):
    t0 = bar * 4 * B
    root = prog[bar % 4]
    for beat in range(4):
        put(kick, t0 + beat * B, 0.9)
        if beat in (1, 3):
            put(snare, t0 + beat * B, 0.5)
    for s16 in range(16):
        put(hat, t0 + s16 * B / 4, 0.18 if s16 % 2 else 0.1)
        if s16 % 4 != 0:                       # rolling off-beat bass
            put(np.tanh(2 * saw(mtof(root), B / 4 * 0.9, 0.6)) * env(B / 4 * 0.9, 0.003, 10), t0 + s16 * B / 4, 0.32)
    for k, st in enumerate((0, 1.5, 3.0)):     # syncopated synth stabs
        put(chord(stabs[bar % 4], B * 0.6, 0.9, 7), t0 + st * B, 0.32)
    if bar % 2 == 1:                            # lead hook every other bar
        for k, m in enumerate((76, 74, 71, 74)):
            put(saw(mtof(m), B * 0.45, 0.75) * env(B * 0.45, 0.004, 6), t0 + (2 + k * 0.5) * B, 0.16)
# fold the tail back onto the start so the loop is seamless
tail = loop[L:]
loop = loop[:L]
loop[:len(tail)] += tail[:L]
write("fight_loop.wav", loop, peak=0.85)
