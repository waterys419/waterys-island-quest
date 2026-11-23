#!/usr/bin/env python3
"""Record every track from the REAL ROM (the SNES sound chip as emulated, echo included) into shots/music/*.wav, so the
music can be heard without playing. Uses the jbSong/jbOrder preview hook in src/main.c (the game itself never sets it).

usage: python3 tools/music_preview.py [core] [name ...]     core = bsnes_mercury_accuracy (default) or snes9x
Prints, per track: length, peak, loudness (RMS dBFS), clipped samples, the longest near-silence."""
import math, struct, sys, wave
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from emulator import Emulator

H = {l.split()[1]: int(l.split()[2]) for l in (ROOT / 'src/music/music.h').read_text().splitlines() if l.startswith('#define')}
TRACKS = [  # (file, song, order, seconds)
    ('01-title-waterys-rising', 'TITLE', 0, 54),
    ('02-town-tea-in-the-square', 'TOWN', 0, 42),
    ('03-present-overworld-three-eras-road', 'WORLD', 0, 54),
    ('04-field-grove-and-shore', 'FIELD', 0, 38),
    ('05-dungeon-lantern-low', 'DUNGEON', 0, 56),
    ('06-battle-clash-on-the-shore', 'BATTLE', 0, 50),
    ('07-victory-fanfare', 'BATTLE', 'BATTLE_WIN', 12),
    ('08-game-over', 'BATTLE', 'BATTLE_LOSE', 14),
    ('09-boss-drill-foreman-iron-choir', 'BOSS', 0, 48),
    ('10-future-overworld-frozen-future', 'FUTURE', 0, 56),
    ('11-snowstorm-tower-corporate-ladder', 'TOWER', 0, 42),
    ('12-boss-vp-frostbyte-q4-projection', 'TOWER', 'TOWER_BOSS', 44),
    ('13-past-overworld-old-island', 'PAST', 0, 52),
    ('14-deep-hollow-roots-of-winter', 'HOLLOW', 0, 50),
    ('15-boss-founder-frost-eternal-winter', 'HOLLOW', 'HOLLOW_BOSS', 46),
    ('16-time-portal-reveal-the-door-in-time', 'EPIC', 0, 52),
    ('17-finale-to-be-continued', 'EPIC', 'EPIC_FINALE', 62),
]


def poke(e, name, v):
    a = e.labels[name]
    a = a - 0x7e0000 if a >= 0x7e0000 else a
    e.ram[a] = v & 255
    e.ram[a + 1] = v >> 8


def analyse(pcm, rate):
    n = len(pcm) // 4
    s = struct.unpack('<' + 'h' * (2 * n), pcm)
    peak = max(abs(x) for x in s) if s else 0
    clip = sum(1 for x in s if abs(x) >= 32767)
    rms = math.sqrt(sum(x * x for x in s) / max(1, len(s)))
    win = int(rate * 0.05)
    quiet = longest = 0
    for i in range(0, n - win, win):
        seg = s[2 * i:2 * (i + win)]
        if max(abs(x) for x in seg) < 300:
            quiet += 1
            longest = max(longest, quiet)
        else:
            quiet = 0
    return peak, clip, 20 * math.log10(max(rms, 1) / 32768), longest * 0.05


def main():
    args = sys.argv[1:]
    core = args.pop(0) if args and args[0] in ('snes9x', 'bsnes_mercury_accuracy', 'bsnes') else 'bsnes_mercury_accuracy'
    pick = args
    out = ROOT / 'shots/music'
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for fname, song, order, sec in TRACKS:
        if pick and not any(fname.startswith(p) for p in pick):
            continue
        e = Emulator(core=core)
        e.step(90)
        poke(e, 'jbOrder', H[order] if isinstance(order, str) else order)
        poke(e, 'jbSong', H['SONG_' + song])
        e.step(40)                                   # the song loads (blocking, ~15 frames)
        e.audio_pcm = bytearray()
        e.record_audio = True
        e.step(int(sec * e.fps))
        rate = int(round(e.sample_rate))
        path = out / (fname + '.wav')
        with wave.open(str(path), 'wb') as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(bytes(e.audio_pcm))
        pk, clip, db, quiet = analyse(bytes(e.audio_pcm), rate)
        rows.append((fname, sec, pk, clip, db, quiet))
        print(f'{fname:42} {sec:3}s peak {pk:5} clipped {clip:5} rms {db:6.1f} dBFS  longest quiet {quiet:4.1f}s', flush=True)
        e.close()
    return rows


if __name__ == '__main__':
    main()
