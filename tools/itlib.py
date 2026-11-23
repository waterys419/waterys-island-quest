"""itlib.py: Impulse Tracker writer + synth helpers. Taken from research/snes-music-staging/music2.py (Qwen, original work)
for Waterys Island Quest, with one addition: Song.fx() writes an effect column (Bxx position jump, Cxx pattern break), so
one module can hold a loop plus a fanfare/jingle that loops on itself. The song DATA lives in tools/music.py."""
import math
import random
import struct
import sys
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
WAVDIR = HERE / "previews"
SR = 32000          # sample generation rate == BRR native rate
C5 = 261.626        # MIDI 60 frequency
SEMI = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}


def u16(b, o, n):
    struct.pack_into("<H", b, o, n)


def u32(b, o, n):
    struct.pack_into("<I", b, o, n)


def m2f(m):
    return C5 * 2.0 ** ((m - 60) / 12.0)


# --------------------------------------------------------------------------
# Melody DSL:  "d5. b4 a4- r f#5"   '.' = +1 row, '-' = +3 rows, base 1 row.
# One row = one 16th note at speed 6. Returns [(row, midi|None, dur)].
# --------------------------------------------------------------------------
def parse_mel(s):
    out = []
    row = 0
    for tok in s.replace("|", " ").split():
        if not tok:
            continue
        i = 1
        sharp = flat = False
        if i < len(tok) and tok[i] == "#":
            sharp, i = True, i + 1
        elif i < len(tok) and tok[i] == "b":
            flat, i = True, i + 1
        if i < len(tok) and tok[i].isdigit():
            i += 1
        pitch, suf = tok[:i], tok[i:]
        assert set(suf) <= {".", "-"}, f"bad token {tok!r}"
        dur = 1 + suf.count(".") + 3 * suf.count("-")
        if pitch[0].lower() == "r":
            out.append((row, None, dur))
        else:
            semi = SEMI[pitch[0].lower()] + sharp - flat
            octv = int(pitch[-1])
            out.append((row, (octv + 1) * 12 + semi, dur))
        row += dur
    return out


# --------------------------------------------------------------------------
# Waveform synthesis. All deterministic. Loop waves return (bytes, c5speed)
# with an exact integer number of cycles in the loop (seamless, BRR-safe).
# --------------------------------------------------------------------------
def _q8(arr, peak=110):
    # remove DC first: asymmetric pulses otherwise bias the waveform,
    # wasting headroom and thumping on note starts (SPC700 has no DC block)
    mean = sum(arr) / len(arr) if arr else 0.0
    arr = [x - mean for x in arr]
    m = max((abs(x) for x in arr), default=1.0) or 1.0
    s = peak / m
    return bytes(int(max(-127, min(127, round(x * s)))) & 255 for x in arr)


def _frac(ph):
    return (ph / (2 * math.pi)) % 1.0


def shape(kind, ph, t, duty=0.5):
    f = _frac(ph)
    if kind == "pulse":
        return 1.0 if f < duty else -1.0
    if kind == "tri":
        return 4.0 * abs(f - 0.5) - 1.0
    if kind == "saw":
        return 2.0 * f - 1.0
    if kind == "sine":
        return math.sin(ph)
    if kind == "organ":
        return (math.sin(ph) + 0.5 * math.sin(2 * ph + 0.4)
                + 0.33 * math.sin(3 * ph + 1.1) + 0.18 * math.sin(4 * ph + 2.0))
    if kind == "softpad":
        return (0.62 * math.sin(ph) + 0.40 * math.sin(2 * ph + 0.7)
                + 0.30 * math.sin(3 * ph + 2.1) + 0.16 * math.sin(5 * ph + 0.9)
                + 0.10 * math.sin(7 * ph + 1.7))
    if kind == "sawbass":
        x = 0.0
        for n in range(1, 9):
            x += math.sin(n * ph + 0.3 * n) / (n ** 1.35)
        x += 0.35 * (1.0 if f < 0.5 else -1.0)
        return x
    raise ValueError(kind)


def make_loop(kind, L, cycles, vib_cycles=0, vib_depth=0.0,
              trem_cycles=0, trem_depth=0.0, duty=0.5):
    """Looped wave: `cycles` nominal cycles of ~261.6 Hz inside L samples.
    Optional baked vibrato (pitch FM) and tremolo (AM), both loop-seamless."""
    f = cycles * SR / L
    vib_rate = vib_cycles * SR / L if vib_cycles else 0.0
    trem_rate = trem_cycles * SR / L if trem_cycles else 0.0
    k = (f * vib_depth / (2 * math.pi * vib_rate)) if vib_cycles else 0.0
    out = []
    for i in range(L):
        t = i / SR
        if vib_cycles:
            ph = 2 * math.pi * (f * t + k * (1 - math.cos(2 * math.pi * vib_rate * t)))
        else:
            ph = 2 * math.pi * f * t
        x = shape(kind, ph, t, duty)
        if trem_cycles:
            x *= 1.0 - trem_depth * (0.5 + 0.5 * math.sin(2 * math.pi * trem_rate * t))
        out.append(x)
    c5 = round(C5 * L / cycles)
    return _q8(out), c5


def make_kick(L=4200):
    out = []
    for i in range(L):
        t = i / SR
        f = 46 + (152 - 46) * math.exp(-t * 34)
        env = math.exp(-t * 9.5)
        out.append(math.sin(2 * math.pi * f * t) * env)
    return _q8(out), SR


def make_snare(L=4400, tone=190, seed=7):
    rng = random.Random(seed)
    out = []
    for i in range(L):
        t = i / SR
        n = rng.uniform(-1, 1) * math.exp(-t * 26)
        body = math.sin(2 * math.pi * tone * t) * math.exp(-t * 40) * 0.7
        hp = math.sin(2 * math.pi * tone * 2.7 * t) * math.exp(-t * 30) * 0.3
        out.append(n * 0.9 + body + hp)
    return _q8(out), SR


def make_hat(L=1500, seed=11, bright=1.0):
    rng = random.Random(seed)
    prev = 0.0
    out = []
    for i in range(L):
        t = i / SR
        n = rng.uniform(-1, 1)
        hp = (n - prev) * bright
        prev = n
        out.append(hp * math.exp(-t * 90))
    return _q8(out), SR


def make_openhat(L=3600, seed=13):
    rng = random.Random(seed)
    prev = 0.0
    out = []
    for i in range(L):
        t = i / SR
        n = rng.uniform(-1, 1)
        hp = (n - prev) * 0.9
        prev = n
        out.append(hp * math.exp(-t * 21))
    return _q8(out), SR


def make_tom(L=3600, f0=240, f1=118):
    out = []
    for i in range(L):
        t = i / SR
        f = f1 + (f0 - f1) * math.exp(-t * 14)
        out.append(math.sin(2 * math.pi * f * t) * math.exp(-t * 11))
    return _q8(out), SR


def make_crash(L=8000, seed=17):
    rng = random.Random(seed)
    prev = 0.0
    out = []
    for i in range(L):
        t = i / SR
        n = rng.uniform(-1, 1)
        hp = (n - prev)
        prev = n
        shimmer = 0.55 + 0.45 * math.sin(2 * math.pi * 3.1 * t)
        taper = min(1.0, (L - i) / 1500.0)   # short fade so the trimmed tail never clicks
        out.append(hp * shimmer * math.exp(-t * 7.0) * taper)
    return _q8(out), SR


def make_pluck(L=6400, ratio=2.0, decay=17.0):
    """FM one-shot: bell/pluck at nominal 261.6 Hz; pitch-shifted by rate."""
    out = []
    for i in range(L):
        t = i / SR
        ph = 2 * math.pi * C5 * t
        mod = math.sin(ratio * ph) * math.exp(-t * decay * 1.6)
        x = math.sin(ph + 1.7 * mod) * math.exp(-t * decay)
        x += 0.4 * math.sin(2 * ph) * math.exp(-t * decay * 2)
        out.append(x)
    return _q8(out), SR


def make_bell(L=11000):
    out = []
    for i in range(L):
        t = i / SR
        ph = 2 * math.pi * C5 * t
        mod = math.sin(3.01 * ph) * math.exp(-t * 9)
        x = math.sin(ph + 2.2 * mod) * math.exp(-t * 5.0)
        x += 0.3 * math.sin(4.07 * 2 * math.pi * C5 * t) * math.exp(-t * 9)
        out.append(x)
    return _q8(out), SR


# --------------------------------------------------------------------------
# Song container: samples, patterns (event lists), orders; IT + WAV writers.
# --------------------------------------------------------------------------
class Song:
    def __init__(self, filename, songname, tempo, speed=6, pans=None, vols=None):
        self.filename = filename
        self.songname = songname
        self.tempo = tempo
        self.speed = speed
        self.pans = pans or [32, 46, 32, 20, 32, 32]
        self.vols = vols or [64] * 6
        self.samples = []          # (name, data, c5, loop, vol)
        self.smap = {}             # name -> 1-based index
        self.patterns = []         # list of list of (ch,row,note,vol,sidx)
        self.orders = []

    # -- samples -----------------------------------------------------------
    def samp(self, name, data_c5, loop, vol=64):
        data, c5 = data_c5
        self.samples.append((name, data, c5, loop, vol))
        self.smap[name] = len(self.samples)
        return name

    # -- patterns ----------------------------------------------------------
    def pat(self):
        self.patterns.append([])
        return len(self.patterns) - 1

    def ev(self, p, ch, row, note, vol, sname):
        self.patterns[p].append((ch, row, note, vol, self.smap[sname]))

    def vol(self, p, ch, row, vol):
        """volume column only (no new note): the playing note gets louder/softer (swells, fades)"""
        self.patterns[p].append((ch, row, None, vol, 0))

    def echo(self, edl=4, efb=64, evol=(40, -40), efir=(64, 32, 16, 8, 4, 2, 1, 0), eon=(0, 1, 2, 3)):
        """snesmod echo, written as a [[SNESMOD]] song message (see pvsneslib_snesmod.txt). eon = 0-based channels.
        Each edl step costs 2 KB of sound RAM."""
        ev = evol if isinstance(evol, (tuple, list)) else (evol,)
        self.message = ("[[SNESMOD]]\r" + f"edl {edl}\r" + f"efb {efb}\r" + "evol " + " ".join(map(str, ev)) + "\r"
                        + "efir " + " ".join(map(str, efir)) + "\r" + "eon " + " ".join(str(c + 1) for c in eon) + "\r")
        self.edl = edl

    def fx(self, p, row, cmd, param, ch=5):
        """effect column event (IT letters: B = jump to order, C = pattern break). One per row."""
        self.fxs = getattr(self, "fxs", {})
        self.fxs[(p, row)] = (ch, ord(cmd.upper()) - 64, param)

    def order(self, plist):
        self.orders = list(plist)

    # -- timing ------------------------------------------------------------
    def rows_per_sec(self):
        return self.tempo * 0.4 / self.speed

    def seconds(self):
        return 64 * len(self.orders) / self.rows_per_sec()

    # -- IT serialization --------------------------------------------------
    def build_it(self):
        pats = []
        for evs in self.patterns:
            byrow = {}
            last = {}
            for ch, row, note, vol, sidx in evs:
                last[(row, ch)] = (ch, note, vol, sidx)     # IT allows ONE event per channel per row: later wins
            self.dropped_dupes = getattr(self, "dropped_dupes", 0) + len(evs) - len(last)
            for (row, ch), ev in last.items():
                byrow.setdefault(row, []).append(ev)
            data = bytearray()
            pidx = len(pats)
            for row in range(64):
                fxe = getattr(self, "fxs", {}).get((pidx, row))
                if fxe:
                    fch = fxe[0]
                    if not any(e[0] == fch for e in byrow.get(row, [])):
                        data += bytes([0x80 | (fch + 1), 8, fxe[1], fxe[2]])
                for ch, note, vol, sidx in sorted(byrow.get(row, []), key=lambda e: e[0]):
                    if note is None:     # volume column only
                        if fxe and fxe[0] == ch:
                            data += bytes([0x80 | (ch + 1), 12, vol, fxe[1], fxe[2]])
                        else:
                            data += bytes([0x80 | (ch + 1), 4, vol])
                        continue
                    # snesmod/SPC limit: playback rate must stay under 128 kHz, else the SPC misbehaves.
                    # Fold too-high notes down an octave (keeps the tune, loses a little brilliance).
                    c5 = self.samples[sidx - 1][2]
                    while note < 120 and c5 * 2 ** ((note - 60) / 12.0) > 124000:
                        note -= 12
                    if note >= 254:      # note cut / off: note column only
                        data += bytes([0x80 | (ch + 1), 9, note, fxe[1], fxe[2]] if (fxe and fxe[0] == ch) else [0x80 | (ch + 1), 1, note])
                    elif fxe and fxe[0] == ch:
                        data += bytes([0x80 | (ch + 1), 15, note, sidx, vol, fxe[1], fxe[2]])
                    else:
                        data += bytes([0x80 | (ch + 1), 7, note, sidx, vol])
                data.append(0)
            pats.append(struct.pack("<HHI", len(data), 64, 0) + bytes(data))
        ns, npat = len(self.samples), len(pats)
        header = bytearray(192)
        header[:4] = b"IMPM"
        name = self.songname.encode()[:25]
        header[4:4 + len(name)] = name
        header[30:32] = bytes([16, 7])
        u16(header, 32, len(self.orders) + 1)
        u16(header, 34, len(self.samples))     # one instrument per sample (snesmod needs instrument mode)
        u16(header, 36, ns)
        u16(header, 38, npat)
        u16(header, 40, 0x0214)
        u16(header, 42, 0x0214)
        u16(header, 44, 1 | 4 | 8)            # flags: stereo, instrument mode, linear slides
        msg = getattr(self, "message", "").encode()
        u16(header, 46, 1 if msg else 0)      # special: bit 0 = song message attached
        header[48:54] = bytes([128, 128, self.speed, self.tempo, 128, 0])  # GV, MV, speed, tempo, sep, PWD (canonical IT offsets)
        pan = bytearray(64)
        for i in range(64):
            pan[i] = self.pans[i] if i < 6 else 128   # 128 = channel off
        header[64:128] = bytes(pan)
        vol = bytearray(64)
        for i in range(6):
            vol[i] = self.vols[i]
        header[128:192] = bytes(vol)
        orders = bytes(self.orders + [255])
        pos = 192 + len(orders) + (ns + ns + npat) * 4
        instrument_offsets = [pos + i * 554 for i in range(ns)]
        pos += ns * 554
        sample_offsets = [pos + i * 80 for i in range(ns)]
        pos += ns * 80
        pattern_offsets = []
        for p in pats:
            pattern_offsets.append(pos)
            pos += len(p)
        sheads, sdatas, iheads = [], [], []
        for idx, (nm, data, c5, loop, svol) in enumerate(self.samples):
            if loop and len(data) % 16:
                # snesmod/BRR: loop length must be a multiple of 16 -> resample, keep pitch via c5speed
                n0 = len(data)
                n1 = max(16, round(n0 / 16) * 16)
                sg = [d - 256 if d > 127 else d for d in data]
                out = []
                for i in range(n1):
                    x = i * n0 / n1
                    a = int(x)
                    fr = x - a
                    out.append(int(round(sg[a % n0] * (1 - fr) + sg[(a + 1) % n0] * fr)) & 255)
                data = bytes(out)
                c5 = int(round(c5 * n1 / n0))
            ih = bytearray(554)
            ih[:4] = b"IMPI"
            dos = nm.upper().replace(" ", "")[:12].encode()
            ih[4:4 + len(dos)] = dos
            ih[17] = 0                       # NNA: note cut
            ih[18] = 0
            ih[19] = 0
            u16(ih, 20, 0)                   # fadeout
            ih[24] = 128                     # global volume
            ih[25] = 32 | 128                # default pan (ignored)
            ih[26] = 0
            ih[27] = 0
            u16(ih, 28, 0x0214)
            ih[30] = 1
            nm25 = nm.upper().encode()[:25]
            ih[32:32 + len(nm25)] = nm25
            ih[60] = 0
            ih[61] = 0xff
            u16(ih, 62, 0xffff)
            for note in range(120):
                ih[64 + note * 2] = note
                ih[64 + note * 2 + 1] = idx + 1
            iheads.append(bytes(ih))
            h = bytearray(80)
            h[:4] = b"IMPS"
            dos = nm.upper().replace(" ", "")[:12].encode()
            h[4:4 + len(dos)] = dos
            h[17:20] = bytes([64, 0x11 if loop else 0x01, svol])
            sname = nm.upper().encode()[:25]
            h[20:20 + len(sname)] = sname
            h[46] = 1
            h[47] = 32
            u32(h, 48, len(data))
            u32(h, 52, 0)
            u32(h, 56, len(data) if loop else 0)
            u32(h, 60, c5)
            u32(h, 72, pos)
            sheads.append(bytes(h))
            sdatas.append(data)
            pos += len(data)
        if msg:
            u16(header, 54, len(msg) + 1)
            u32(header, 56, pos)
            pos += len(msg) + 1
        return (header + orders
                + b"".join(struct.pack("<I", o) for o in instrument_offsets + sample_offsets + pattern_offsets)
                + b"".join(iheads) + b"".join(sheads) + b"".join(pats) + b"".join(sdatas) + (msg + b"\0" if msg else b""))

    def brr_estimate(self):
        return sum((len(d) + 15) // 16 * 9 for (_, d, _, _, _) in self.samples)

    # -- offline WAV render (preview mixer; monophonic channels) -----------
    def render_wav(self, path):
        from array import array
        rps = self.rows_per_sec()
        row_sec = 1.0 / rps
        nframes = int(round(64 * len(self.orders) * row_sec * SR))
        # global row for each order entry
        order_start = [64 * i for i in range(len(self.orders))]
        # channel event list: (start_frame, end_frame_or_None, sname, note, vol)
        sdata = {nm: (d, c5, loop) for (nm, d, c5, loop, _) in self.samples}
        chevs = [[] for _ in range(6)]
        for oi, pidx in enumerate(self.orders):
            base = order_start[oi]
            for ch, row, note, vol, sidx in self.patterns[pidx]:
                if note is None or note >= 254:
                    continue
                nm = [k for k, v in self.smap.items() if v == sidx][0]
                f0 = int(round((base + row) * row_sec * SR))
                chevs[ch].append((f0, nm, note, vol))
        for ch in chevs:
            ch.sort()
        Lmix = array("f", bytes(4 * nframes))
        Rmix = array("f", bytes(4 * nframes))
        period_cache = {}

        def period(sname, note):
            key = (sname, note)
            hit = period_cache.get(key)
            if hit is not None:
                return hit
            data, c5, loop = sdata[sname]
            rate = c5 * 2.0 ** ((note - 60) / 12.0) / SR
            plen = max(2, int(round(len(data) / rate)))
            arr = array("f", bytes(4 * plen))
            for i in range(plen):
                idx = int(i * rate)
                if idx >= len(data):
                    break
                v = data[idx]
                arr[i] = (v - 256 if v > 127 else v) / 128.0
            period_cache[key] = (arr, loop, rate)
            return period_cache[key]

        for ch in range(6):
            evs = chevs[ch]
            gl = min(1.0, (64 - self.pans[ch]) / 32.0)
            gr = min(1.0, self.pans[ch] / 32.0)
            cv = self.vols[ch] / 64.0
            for ei, (f0, nm, note, vol) in enumerate(evs):
                arr, loop, rate = period(nm, note)
                plen = len(arr)
                f1 = evs[ei + 1][0] if ei + 1 < len(evs) else nframes
                if not loop:
                    f1 = min(f1, f0 + int(plen))
                f1 = min(f1, nframes)
                if f1 <= f0:
                    continue
                g = vol / 64.0 * cv
                s = f0
                reps = (f1 - f0 + plen - 1) // plen
                chunk = arr * reps if reps > 1 else arr
                chunk = chunk[: f1 - f0]
                if abs(g - 1.0) > 1e-9:
                    chunk = array("f", [x * g for x in chunk])
                seg_l = array("f", [a + b * gl for a, b in zip(Lmix[s:f1], chunk)])
                seg_r = array("f", [a + b * gr for a, b in zip(Rmix[s:f1], chunk)])
                Lmix[s:f1] = seg_l
                Rmix[s:f1] = seg_r
        peak = max(max(abs(x) for x in Lmix), max(abs(x) for x in Rmix), 1e-6)
        gn = 0.92 / peak
        with wave.open(str(path), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            frames = bytearray()
            for i in range(nframes):
                l = max(-1.0, min(1.0, Lmix[i] * gn))
                r = max(-1.0, min(1.0, Rmix[i] * gn))
                frames += struct.pack("<hh", int(l * 32767), int(r * 32767))
            w.writeframes(bytes(frames))


# --------------------------------------------------------------------------
# Arrangement helpers. All write into pattern `p` starting at bar `b0`
# (row b0*16). `chords` = list of (voicing, bass_root) per bar.
# --------------------------------------------------------------------------
def put_melody(S, p, ch, b0, mel, sname, vol, bar=0):
    evs = parse_mel(mel)
    total = sum(d for (_, _, d) in evs)
    assert total == 64, f"melody must be exactly 4 bars/64 rows, got {total}: {mel}"
    for (r, m, dur) in evs:
        if m is not None:
            v = vol + (4 if r % 16 == 0 else 0) - (4 if r % 4 else 0)
            S.ev(p, ch, b0 * 16 + r, m, max(8, min(64, v)), sname)


def put_melody_at(S, p, ch, row0, mel, sname, vol):
    """Same as put_melody but free row offset (for echoes/counter lines)."""
    for (r, m, dur) in parse_mel(mel):
        if m is not None and row0 + r < 64:
            S.ev(p, ch, row0 + r, m, vol, sname)


def put_pad(S, p, ch, b0, chords, sname, vol):
    for bi, (voic, _) in enumerate(chords):
        for j, n in enumerate(sorted(set(voic))[:4]):
            S.ev(p, ch, b0 * 16 + bi * 16 + j, n, vol - j, sname)


def put_bass(S, p, ch, b0, chords, sname, vol, style):
    for bi, (_, root) in enumerate(chords):
        R, F, O = root, root + 7, root + 12
        base = b0 * 16 + bi * 16
        rows = []
        if style == "drive8":
            rows = [(0, R, vol), (2, R, vol - 8), (4, R, vol - 4), (6, F, vol - 6),
                    (8, R, vol), (10, R, vol - 8), (12, F, vol - 4), (14, R, vol - 6)]
        elif style == "bounce8":
            rows = [(0, R, vol), (2, O, vol - 12), (4, R, vol - 4), (6, F, vol - 10),
                    (8, R, vol), (10, O, vol - 12), (12, F, vol - 4), (14, R, vol - 8)]
        elif style == "gallop16":
            for r in range(16):
                if r % 16 in (7, 15):
                    continue
                rows.append((r, R if r % 2 == 0 else O, vol if r % 4 == 0 else vol - 8))
        elif style == "funk":
            rows = [(0, R, vol), (3, R, vol - 6), (6, F, vol - 4), (10, R, vol),
                    (11, O, vol - 10), (14, F, vol - 4)]
        elif style == "night":
            rows = [(0, R, vol), (8, F, vol - 6)]
        elif style == "walk8":
            rows = [(0, R, vol), (2, R, vol - 6), (4, F, vol - 2), (6, R, vol - 6),
                    (8, O, vol - 2), (10, R, vol - 6), (12, F, vol - 2), (14, R + 2, vol - 6)]
        elif style == "pulse16":
            for r in range(16):
                rows.append((r, R if r % 2 == 0 else O, vol if r % 4 == 0 else vol - 10))
        else:
            raise ValueError(style)
        for (r, n, v) in rows:
            S.ev(p, ch, base + r, n, v, sname)


def put_arp(S, p, ch, b0, chords, sname, vol, style):
    for bi, (voic, _) in enumerate(chords):
        v4 = sorted(set(voic))[:4]
        base = b0 * 16 + bi * 16
        if style == "16up":
            seq = v4 + [v4[1] + 12, v4[2] + 12, v4[3] + 12, v4[2], v4[1]]
            for r in range(16):
                S.ev(p, ch, base + r, seq[r % len(seq)], vol if r % 4 == 0 else vol - 8, sname)
        elif style == "updown":
            pat = [0, 1, 2, 3, 2, 1]
            for r in range(16):
                n = v4[pat[r % 6]] + (12 if (r % 12) >= 6 else 0)
                S.ev(p, ch, base + r, n, vol if r % 4 == 0 else vol - 6, sname)
        elif style == "stab":
            for i, r in enumerate((2, 6, 10, 14)):
                S.ev(p, ch, base + r, v4[(bi * 2 + i) % len(v4)] + 12, vol, sname)
        elif style == "8th":
            pat = [0, 1, 2, 3, 2, 1]
            for i, r in enumerate(range(0, 16, 2)):
                S.ev(p, ch, base + r, v4[pat[i % 6]], vol if r % 4 == 0 else vol - 6, sname)
        elif style == "shimmer":
            seq = [v4[0] + 24, v4[1] + 24, v4[2] + 24, v4[3] + 24]
            for r in range(0, 16, 2):
                S.ev(p, ch, base + r, seq[(r // 2) % 4], vol, sname)
        else:
            raise ValueError(style)


DRUM_MAP = {
    "K": ("kick", 58, 60, 4),
    "S": ("snare", 52, 60, 5),
    "s": ("snare", 24, 60, 5),
    "h": ("hat", 30, 60, 5),
    "H": ("hat", 44, 60, 5),
    "o": ("openhat", 40, 60, 5),
    "T": ("tom", 46, 60, 4),
    "t": ("tom", 38, 55, 4),
    "C": ("crash", 44, 60, 5),
}


def put_drums(S, p, b0, bars, volmul=1.0):
    """bars: list of 16-char strings; chars per DRUM_MAP; '.' = rest."""
    for bi, bs in enumerate(bars):
        assert len(bs) == 16, bs
        for r, c in enumerate(bs):
            if c == "." or c not in DRUM_MAP:
                continue
            sname, vol, note, ch = DRUM_MAP[c]
            if sname in S.smap:
                S.ev(p, ch, b0 * 16 + bi * 16 + r, note,
                     max(8, min(64, int(vol * volmul))), sname)


# --------------------------------------------------------------------------
# Standard drum kit per song (varied tuning/seed so songs feel distinct).
# --------------------------------------------------------------------------
def kit(S, snare_tone=190, seed=7, crash=False, openhat=True, tom=True):
    S.samp("kick", make_kick(), False)
    S.samp("snare", make_snare(tone=snare_tone, seed=seed), False)
    S.samp("hat", make_hat(seed=seed + 4), False)
    if openhat:
        S.samp("openhat", make_openhat(seed=seed + 6), False)
    if tom:
        S.samp("tom", make_tom(), False)
    if crash:
        S.samp("crash", make_crash(seed=seed + 10), False)


