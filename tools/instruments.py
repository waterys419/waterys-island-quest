"""instruments.py: the cinematic instrument samples for Waterys Island Quest (all synthesized here, no recorded samples).

Every looped sample holds a whole number of cycles of every voice in it, so the loop is seamless (BRR-safe, loop length a
multiple of 16). Ensembles (choir, strings) are several voices with cycle counts one apart: they beat slowly against each
other like a real section. Chord samples (choir minor / major, brass power chord) put a whole chord on ONE SNES voice.

Each function returns (bytes 8-bit signed, c5speed) like itlib's make_* helpers. c5speed = the rate that plays MIDI 60.
"""
import math
import random
from itlib import C5, _q8


def _formant(f, peaks):
    """sum of resonance bumps: peaks = [(centre Hz, width Hz, gain)]"""
    return sum(g * math.exp(-((f - c) / w) ** 2) for (c, w, g) in peaks)


def additive(L, voices, amp, vib=None, nyq=0.45):
    """L samples; voices = [(cycles in the loop, gain)]; amp(k, cycles) = amplitude of harmonic k.
    vib = (lfo cycles in the loop, depth as a fraction of the pitch): a phase-continuous vibrato.
    Harmonics above nyq*L cycles are left out (no aliasing)."""
    out = [0.0] * L
    rng = random.Random(L * 7 + len(voices))
    tw = 2 * math.pi / L
    for vi, (N, g) in enumerate(voices):
        k = 1
        while k * N < nyq * L:
            a = amp(k, N)
            if a > 1e-4:
                ph0 = rng.random() * 2 * math.pi
                if vib:
                    m, d = vib
                    # phase of harmonic k: k*N*(i + d*L/(2*pi*m) * sin(2*pi*m*i/L + offset)) * tw; offset differs per voice
                    off = vi * 1.7
                    kk = k * N * tw
                    beta = d * L / (2 * math.pi * m)
                    for i in range(L):
                        out[i] += g * a * math.sin(kk * (i + beta * math.sin(m * tw * i + off)) + ph0)
                else:
                    w = k * N * tw
                    for i in range(L):
                        out[i] += g * a * math.sin(w * i + ph0)
            k += 1
    return out


def _pack(out, L, Nref, peak=112):
    """quantize and give c5speed so that MIDI 60 plays the voice with Nref cycles per loop"""
    return _q8(out, peak), round(C5 * L / Nref)


# --- choir "aah": formants of an open vowel; ref pitch ~ C4. Dark and soft (fast 1/k roll-off) -----------------------
AAH = [(730, 160, 1.0), (1090, 200, 0.55), (2440, 400, 0.18), (300, 120, 0.35)]
OOH = [(320, 110, 1.0), (800, 180, 0.30), (2300, 400, 0.05)]


def _vox(peaks, ref=261.6, Nroot=120):
    def amp(k, N):
        f = ref * k * N / Nroot
        return (0.25 + 1.2 * _formant(f, peaks)) / (k ** 0.9)
    return amp


def choir(vowel='aah'):
    """single-note choir section: 3 voices ~14 cents apart (L=4096, 120 cycles)"""
    L, N = 4096, 120
    out = additive(L, [(N, 1.0), (N + 1, 0.7), (N - 1, 0.7)], _vox(AAH if vowel == 'aah' else OOH))
    return _pack(out, L, N)


def choir_chord(kind='m', vowel='aah'):
    """a whole choir chord on one voice. Just intonation (pure): minor 10:12:15, major 4:5:6, plus the octave.
    Root = MIDI 60 at c5speed. Each chord tone has a twin one cycle off, so the section shimmers."""
    L, N = 4096, 120
    tones = [N, 144, 180, 240] if kind == 'm' else [N, 150, 180, 240]
    gains = [1.0, 0.8, 0.8, 0.45]
    voices = []
    for t, g in zip(tones, gains):
        voices += [(t, g), (t + 1, g * 0.6)]
    out = additive(L, voices, _vox(AAH if vowel == 'aah' else OOH))
    return _pack(out, L, N)


# --- strings: bright bowed ensemble (saw-like, a body resonance), 3 players ----------------------------------------
STR_BODY = [(500, 300, 0.6), (1300, 500, 0.5), (3000, 900, 0.35)]


def strings(sub=False):
    """string section; sub=True adds the octave below (cellos + basses in one voice, for ostinatos)"""
    L, N = 4096, 96

    def amp(k, n):
        f = 261.6 * k * n / N
        return (1.0 / k) * (0.55 + _formant(f, STR_BODY))
    voices = [(N, 1.0), (N + 1, 0.55), (N - 1, 0.55)]
    if sub:
        voices = [(48, 1.0), (49, 0.5), (N, 0.7), (N + 1, 0.4)]
    out = additive(L, voices, amp)
    return _pack(out, L, N if not sub else 48)


# --- brass: bright, nasal; a power chord (root, fifth, octave) for stabs ---------------------------------------------
BRASS = [(1200, 500, 1.0), (2400, 700, 0.5)]


def brass(power=False):
    L, N = 1024, 16

    def amp(k, n):
        f = 261.6 * k * n / N
        return (1.0 / k ** 0.7) * (0.35 + _formant(f, BRASS))
    voices = [(N, 1.0)] if not power else [(N, 1.0), (24, 0.8), (32, 0.6)]
    return _pack(additive(L, voices, amp), L, N)


# --- horn / flute leads with a gentle vibrato (one LFO cycle per loop: ~5 Hz around C5) ------------------------------
def horn():
    L, N = 3200, 100

    def amp(k, n):
        f = 523.0 * k
        return (1.0 / k ** 1.5) * (0.4 + _formant(f, [(500, 250, 1.0), (1100, 400, 0.4)]))
    return _pack(additive(L, [(N, 1.0)], amp, vib=(1, 0.0045)), L, N)


def flute():
    L, N = 3200, 100

    def amp(k, n):
        return {1: 1.0, 2: 0.22, 3: 0.12, 4: 0.04}.get(k, 0.0)
    out = additive(L, [(N, 1.0)], amp, vib=(1, 0.005))
    rng = random.Random(3)
    out = [x + 0.03 * rng.uniform(-1, 1) for x in out]      # a little breath (it loops, which is fine for breath)
    return _pack(out, L, N)


# --- drums (one-shots) ----------------------------------------------------------------------------------------------
def taiko(sr=7000, dur=0.42):
    """big low drum: a falling body tone, a second membrane mode and a short skin slap. Stored at 8 kHz (it is low)."""
    n = int(sr * dur)
    rng = random.Random(21)
    out = []
    lp = 0.0
    for i in range(n):
        t = i / sr
        f = 62 + 70 * math.exp(-t * 28)
        body = math.sin(2 * math.pi * (62 * t + 70 * (1 - math.exp(-t * 28)) / 28)) * math.exp(-t * 6.5)
        mode2 = 0.35 * math.sin(2 * math.pi * f * 1.59 * t) * math.exp(-t * 11)
        lp += 0.35 * (rng.uniform(-1, 1) - lp)
        slap = 0.9 * lp * math.exp(-t * 45)
        out.append(body + mode2 + slap)
    tail = 200
    for j in range(tail):
        out[-tail + j] *= (tail - j) / tail
    return _q8(out, 120), sr * 2 ** 0  # played at MIDI 60 = its natural pitch


def handdrum(sr=12000, dur=0.16, seed=31):
    """high taiko / shime: a tight high body and a crack"""
    n = int(sr * dur)
    rng = random.Random(seed)
    out = []
    for i in range(n):
        t = i / sr
        f = 300 + 180 * math.exp(-t * 40)
        body = math.sin(2 * math.pi * f * t) * math.exp(-t * 22)
        crack = rng.uniform(-1, 1) * math.exp(-t * 70)
        out.append(body + 0.7 * crack)
    return _q8(out, 116), sr


def cymbal(sr=11000, dur=0.27, seed=41):
    """crash for the big hits: bright noise, slow decay, short taper"""
    n = int(sr * dur)
    rng = random.Random(seed)
    out = []
    prev = 0.0
    for i in range(n):
        t = i / sr
        x = rng.uniform(-1, 1)
        hp = x - prev
        prev = x
        taper = min(1.0, (n - i) / 900.0)
        out.append(hp * math.exp(-t * 5.0) * taper * (0.6 + 0.4 * math.sin(2 * math.pi * 4 * t)))
    return _q8(out, 110), sr


def snare_orch(sr=12000, dur=0.12, seed=51):
    """tight orchestral snare (for rolls and drive)"""
    n = int(sr * dur)
    rng = random.Random(seed)
    out = []
    for i in range(n):
        t = i / sr
        out.append(rng.uniform(-1, 1) * math.exp(-t * 30) + 0.5 * math.sin(2 * math.pi * 210 * t) * math.exp(-t * 50))
    return _q8(out, 110), sr


def shaker(sr=16000, dur=0.05, seed=61):
    n = int(sr * dur)
    rng = random.Random(seed)
    out = []
    prev = 0.0
    for i in range(n):
        t = i / sr
        x = rng.uniform(-1, 1)
        out.append((x - prev) * math.sin(math.pi * i / n))
        prev = x
    return _q8(out, 90), sr


def anvil(sr=12000, dur=0.24):
    """industrial metal hit (Future / tower): inharmonic partials"""
    n = int(sr * dur)
    out = []
    for i in range(n):
        t = i / sr
        x = sum(a * math.sin(2 * math.pi * f * t) for f, a in ((523, 1.0), (1411, 0.6), (2290, 0.4), (3170, 0.25)))
        out.append(x * math.exp(-t * 12))
    return _q8(out, 110), round(sr * 261.626 / 523)     # MIDI 60 plays it a little low; tune by note


def harp(L=4000, sr=16000):
    """plucked harp: a bright attack that mellows (stored at 16 kHz, pitched at C5 = 523 Hz -> MIDI 72 natural)"""
    out = []
    for i in range(L):
        t = i / sr
        x = 0.0
        for k, a in ((1, 1.0), (2, 0.5), (3, 0.25), (4, 0.12), (5, 0.06)):
            x += a * math.sin(2 * math.pi * 523.25 * k * t) * math.exp(-t * (3.5 + 3 * k))
        out.append(x)
    return _q8(out, 112), round(sr / 2)        # c5speed: MIDI 60 = half the natural pitch


def celesta(L=4000, sr=16000):
    """glassy bell (Future): FM, a clean tine"""
    out = []
    for i in range(L):
        t = i / sr
        ph = 2 * math.pi * 523.25 * t
        x = math.sin(ph + 1.2 * math.sin(3.5 * ph) * math.exp(-t * 8)) * math.exp(-t * 4.0)
        out.append(x)
    return _q8(out, 112), round(sr / 2)


def bass_low():
    """deep string bass for under the ostinato (L=512, 4 cycles, warm)"""
    L, N = 512, 4

    def amp(k, n):
        return 1.0 / k ** 1.3 if k <= 12 else 0.0
    return _pack(additive(L, [(N, 1.0)], amp), L, N)


def pulse_pad():
    """cold synth pad for the Future (a slow-beating pair of hollow waves)"""
    L, N = 4096, 64

    def amp(k, n):
        return (1.0 / k) if k % 2 else 0.25 / k
    return _pack(additive(L, [(N, 1.0), (N + 1, 0.8)], amp), L, N)
