#!/usr/bin/env python3
"""Waterys Island Quest: ORIGINAL soundtrack + sound effects, generated in code (no recorded samples, no transcriptions).

v7 music ("cinematic"): epic film-score style (choir pads, big taiko drums, driving string ostinatos, brass stabs, a
brooding build into a huge hit). Style only: every melody here is original. Instruments: tools/instruments.py.

Modules (snesmod ids = order in SONGS):
  0 title.it    "Waterys Rising"       D minor   title + class select (new theme)
  1 town.it     "Tea in the Square"    G major   towns (warm: harp, flute, soft choir)
  2 world.it    "Three Eras Road"      D major   the Present overworld (adventurous: horn, strings, taiko)
  3 field.it    "Grove and Shore"      C major   forest, coast, ruins, shrine (light: harp, flute)
  4 dungeon.it  "Lantern Low"          D minor   caves, mine, tower, portal hub (tense: low strings, hummed choir)
  5 battle.it   "Clash on the Shore"   A minor   battles (new, driving); order BATTLE_WIN = victory fanfare,
                                                 BATTLE_LOSE = game over
  6 boss.it     "Iron Choir"           D minor   boss fights, the Drill Foreman (new epic); order BOSS_WIN = fanfare
  7 future.it   "Frozen Future"        B minor   the Future overworld, Frozen Town A, the Warming Hut (cold, metal)
  8 tower.it    "Corporate Ladder"     C minor   Snowstorm Tower floors; order TOWER_BOSS = the VP Frostbyte fight
                                                 ("Q4 Projection", new epic), TOWER_WIN = its fanfare
  9 past.it     "Old Island"           D dorian  the Past overworld and Village A (ancient: harp, hummed choir)
 10 hollow.it   "Roots of Winter"      F# minor  Deep Hollow E and below; order HOLLOW_BOSS = the Founder Frost fight
                                                 ("Eternal Winter", new epic), HOLLOW_WIN = its fanfare
 11 epic.it     "The Door in Time"     D minor   the time-portal reveal (order 0: brooding build into a huge hit, then
                                                 a calm loop); order EPIC_FINALE = "To Be Continued" (the finale card)
The fanfare / game-over jingle live in the same module as the fight (spcPlay(order)), so no song load is needed when a
fight ends. Jingles end in a quiet pattern that loops on itself (Bxx jump).

Channels 0-5 = music (0 lead, 1 counter / brass / harp, 2 strings ostinato or bass, 3 choir or pad, 4 low drums,
5 high drums / cymbal); 6-7 stay free for sound effects. Echo (snesmod song message) on the lead, counter and choir.

Sound effects (8 kHz mono WAV -> BRR via snesbrr): move, confirm, hit, heal, door, chest, levelup, cancel.
Melody text: "c5:4 e5:2 r:2" = note:rows (one row = a 16th note); the duration carries over when omitted.
"""
import math, random, struct, sys, wave
from functools import lru_cache
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import itlib as L
import instruments as I
from itlib import Song, make_bell, make_loop, make_pluck

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'src/music'
OUT.mkdir(parents=True, exist_ok=True)
SEMI = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}

# ------------------------------------------------------------------------------------------------ instruments
_BUILD = {
    'choir': (lambda: I.choir('aah'), True), 'ooh': (lambda: I.choir('ooh'), True),
    'chm': (lambda: I.choir_chord('m'), True), 'chM': (lambda: I.choir_chord('M'), True),
    'oohm': (lambda: I.choir_chord('m', 'ooh'), True), 'oohM': (lambda: I.choir_chord('M', 'ooh'), True),
    'str': (lambda: I.strings(False), True), 'lowstr': (lambda: I.strings(True), True),
    'brass': (lambda: I.brass(False), True), 'pow': (lambda: I.brass(True), True),
    'horn': (I.horn, True), 'flute': (I.flute, True), 'bass': (I.bass_low, True), 'ppad': (I.pulse_pad, True),
    'taiko': (I.taiko, False), 'hand': (I.handdrum, False), 'cym': (I.cymbal, False), 'snare': (I.snare_orch, False),
    'shk': (I.shaker, False), 'anvil': (I.anvil, False), 'harp': (I.harp, False), 'cel': (I.celesta, False),
}


@lru_cache(maxsize=None)
def _sample(name):
    return _BUILD[name][0]()


def inst(S, *names):
    for n in names:
        S.samp(n, _sample(n), _BUILD[n][1])


# ------------------------------------------------------------------------------------------------ writing helpers
def note_of(t):
    i = 1
    s = SEMI[t[0]]
    if t[1:2] == '#':
        s += 1
        i = 2
    elif t[1:2] == 'b' and len(t) > 2:
        s -= 1
        i = 2
    return (int(t[i:]) + 1) * 12 + s


def mel(S, p, ch, row0, text, sname, vol, cut=True, total=64):
    """a melody into pattern p (rests cut the looped note); '~' after a duration ties into the next bar (no accent)"""
    r = row0
    d = 4
    evs = []
    for tok in text.replace('|', ' ').split():
        n, _, dd = tok.partition(':')
        if dd:
            d = int(dd)
        evs.append((r, None if n == 'r' else note_of(n), d))
        r += d
    assert r - row0 == total, (text, r - row0)
    for (rr, n, dd) in evs:
        if rr >= 64:
            continue
        if n is None:
            if cut:
                S.ev(p, ch, rr, 254, 0, sname)
        else:
            v = vol + (3 if rr % 16 == 0 else 0) - (3 if rr % 4 else 0)
            S.ev(p, ch, rr, n, max(8, min(64, v)), sname)


def cq(name):
    """'Dm' -> (pitch class, minor?)"""
    i = 1
    root = SEMI[name[0].lower()]
    if name[1:2] == '#':
        root += 1
        i = 2
    elif name[1:2] == 'b':
        root -= 1
        i = 2
    return root % 12, name[i:].startswith('m')


def low(pc, lo):
    return lo + ((pc - lo) % 12)


def choirs(S, p, ch, chords, vol, lo=55, pre='ch', step=16, row0=0):
    """one chord sample per chord (a repeated chord keeps ringing)"""
    last = None
    for bi, c in enumerate(chords):
        if c == last:
            continue
        last = c
        pc, mi = cq(c)
        S.ev(p, ch, row0 + bi * step, low(pc, lo), vol, pre + ('m' if mi else 'M'))


DEG = {'R': 0, '5': 7, '8': 12, '4': 5, '7': 10, '2': 2, '6': 9, 'L': -5}


def osti(S, p, ch, chords, pat, sname, vol, lo=38, step=16, row0=0):
    """string ostinato: pat = 16 chars per bar ('R' root, '5' fifth, '8' octave, '3' third, '7' flat 7th, 'L' fifth
    below, '-' cut, '.' hold/rest); a list of patterns cycles per bar. Accents fall on the beats."""
    pats = pat if isinstance(pat, list) else [pat]
    for bi, c in enumerate(chords):
        pc, mi = cq(c)
        R = low(pc, lo)
        for r, x in enumerate(pats[bi % len(pats)][:step]):
            if x == '.':
                continue
            if x == '-':
                S.ev(p, ch, row0 + bi * step + r, 254, 0, sname)
                continue
            iv = (3 if mi else 4) if x == '3' else DEG[x]
            S.ev(p, ch, row0 + bi * step + r, R + iv, vol if r % 4 == 0 else vol - 6, sname)


def stabs(S, p, ch, chords, pat, sname, vol, lo=50):
    """brass power-chord stabs: 'X' loud, 'x' soft, '-' cut"""
    pats = pat if isinstance(pat, list) else [pat]
    for bi, c in enumerate(chords):
        pc, _ = cq(c)
        for r, x in enumerate(pats[bi % len(pats)]):
            if x in 'Xx':
                S.ev(p, ch, bi * 16 + r, low(pc, lo), vol if x == 'X' else vol - 14, sname)
            elif x == '-':
                S.ev(p, ch, bi * 16 + r, 254, 0, sname)


def arps(S, p, ch, chords, sname, vol, style='up', lo=60):
    """harp / bell arpeggios over each chord"""
    for bi, c in enumerate(chords):
        pc, mi = cq(c)
        R = low(pc, lo)
        t = [R, R + (3 if mi else 4), R + 7, R + 12, R + 12 + (3 if mi else 4), R + 19]
        seq = {'up': [(0, 0), (2, 1), (4, 2), (6, 3), (8, 4), (10, 3), (12, 2), (14, 1)],
               'slow': [(0, 0), (4, 2), (8, 3), (12, 4)],
               'bell': [(0, 5), (6, 4), (12, 3)],
               'roll': [(r, (0, 1, 2, 3, 4, 5, 4, 3)[r // 2]) for r in range(0, 16, 2)]}[style]
        for r, k in seq:
            S.ev(p, ch, bi * 16 + r, t[k], vol if r % 8 == 0 else vol - 6, sname)


KIT = {
    'B': ('taiko', 53, 64, 4), 'T': ('taiko', 58, 60, 4), 't': ('taiko', 58, 36, 4), 'L': ('taiko', 63, 48, 4),
    'H': ('hand', 60, 54, 5), 'h': ('hand', 60, 34, 5), 'S': ('snare', 60, 50, 5), 's': ('snare', 60, 26, 5),
    'C': ('cym', 60, 50, 5), 'c': ('cym', 60, 28, 5), 'k': ('shk', 60, 30, 5),
    'A': ('anvil', 60, 44, 5), 'a': ('anvil', 67, 28, 5), 'M': ('hand', 52, 44, 5),
}


def drums(S, p, low4=None, high5=None, vm=1.0):
    """two drum lanes of 4 bars (16 chars each): low4 = channel 4 (taiko), high5 = channel 5 (hand / snare / cymbal)"""
    for bars in (low4, high5):
        if not bars:
            continue
        for bi, bs in enumerate(bars):
            assert len(bs) == 16, bs
            for r, c in enumerate(bs):
                if c == '.':
                    continue
                sname, note, vol, ch = KIT[c]
                if sname in S.smap:
                    S.ev(p, ch, bi * 16 + r, note, max(8, min(64, int(vol * vm))), sname)


def swell(S, p, ch, r0, r1, v0, v1, step=2):
    """volume ramp on the ringing note (rows that already hold a note keep it)"""
    have = {(e[0], e[1]) for e in S.patterns[p]}
    for r in range(r0, r1, step):
        if (ch, r) not in have:
            S.vol(p, ch, r, max(0, min(64, round(v0 + (v1 - v0) * (r - r0) / max(1, r1 - r0)))))


def loop_to(S, p, order_pos, row=63):
    S.fx(p, row, 'B', order_pos)


def echo_big(S, eon=(0, 1, 3)):
    S.echo(edl=5, efb=58, evol=(36, -36), efir=(64, 32, 16, 8, 4, 2, 1, 0), eon=eon)


def echo_soft(S, eon=(0, 1, 3)):
    S.echo(edl=4, efb=48, evol=(30, -30), efir=(64, 32, 16, 8, 4, 2, 1, 0), eon=eon)


# ------------------------------------------------------------------------------------------------ shared jingles
FANFARE = 'a4:2 d5:2 f#5:2 a5:10 | b5:3 a5:1 g5:4 f#5:4 e5:4 | f#5:2 a5:2 d6:12 | r:16'


def fanfare(S, lead='brass'):
    """victory fanfare in D major (brass, choir, a big taiko hit), then a quiet pattern that loops on itself"""
    pf = S.pat()
    mel(S, pf, 0, 0, FANFARE, lead, 54)
    for r, c in ((0, 'D'), (16, 'G'), (24, 'A'), (32, 'D')):
        pc, mi = cq(c)
        S.ev(pf, 3, r, low(pc, 55), 44, 'chM')
        if 'pow' in S.smap:
            S.ev(pf, 1, r, low(pc, 50), 46, 'pow')
        if 'lowstr' in S.smap:
            S.ev(pf, 2, r, low(pc, 38), 46, 'lowstr')
    for r in (36, 40):
        if 'pow' in S.smap:
            S.ev(pf, 1, r, 50, 40, 'pow')
    swell(S, pf, 3, 40, 64, 44, 0, 4)
    S.ev(pf, 1, 48, 254, 0, 'pow') if 'pow' in S.smap else None
    S.ev(pf, 2, 52, 254, 0, 'lowstr') if 'lowstr' in S.smap else None
    drums(S, pf, ['B...............', 'T.......T.T.....', 'B...............', '................'],
          ['C.......h.......', 'H.......H.H.....', 'C...............', '................'])
    pidle = S.pat()
    for bi, c in enumerate(['D', 'G', 'D', 'A']):
        pc, _ = cq(c)
        S.ev(pidle, 3, bi * 16, low(pc, 55), 16, 'chM')
    return pf, pidle


# ================================================================================================ the new themes
def build_boss():
    """'Iron Choir' (the Drill Foreman, the Present): D minor, a cello ostinato in 3+3+2, taiko, brass, choir"""
    S = Song('boss.it', 'IRON CHOIR', 152, pans=[32, 42, 24, 36, 30, 34])
    inst(S, 'brass', 'pow', 'chm', 'chM', 'lowstr', 'choir', 'taiko', 'hand', 'cym')
    echo_big(S)
    OST = 'R..R..R.R..R..8.'
    cI = ['Dm', 'Dm', 'Bb', 'A']
    pi = S.pat()
    for bi, c in enumerate(cI):
        osti(S, pi, 2, [c], OST if bi < 2 else 'R.R.R.R.R.R.R.R.', 'lowstr', 30 + bi * 6, row0=bi * 16, step=16)
    choirs(S, pi, 3, cI, 14)
    swell(S, pi, 3, 2, 62, 14, 48, 2)
    stabs(S, pi, 1, cI, ['................', '................', '................', 'X...X...X.X.XXXX'], 'pow', 44)
    drums(S, pi, ['B...............', 'B.......t.......', 'T...t...T...t...', 'T.t.T.t.TTTTTTTT'],
          ['................', '................', 'h...h...h...h...', 'h.h.h.h.HhHhHHHH'])
    A1 = 'a4:6 d5:2 f5:8 | f5:4 e5:4 d5:8 | c5:6 f5:2 a5:8 | g5:8 e5:8'
    A2 = 'a4:6 d5:2 f5:8 | bb5:6 a5:2 f5:8 | g5:4 f5 e5 d5 | c#5:8 e5:8'
    B1 = 'f5:8 g5:8 | a5:6 g5:2 f5:4 e5:4 | d5:8 a5:4 d6:4 | d6:16'
    B2 = 'bb5:8 a5:4 g5:4 | d6:6 c6:2 bb5:4 a5:4 | a5:6 g5:2 e5:4 c#5:4 | e5:8 a5:8'
    cA1 = ['Dm', 'Bb', 'F', 'C']
    cA2 = ['Dm', 'Bb', 'Gm', 'A']
    cB1 = ['Bb', 'C', 'Dm', 'Dm']
    cB2 = ['Gm', 'Bb', 'A', 'A']
    G = ['T..T..T.T...T..t', 'T..T..T.T..T..t.', 'T..T..T.T...T..t', 'T..T..T.T.TtTTTT']
    g = ['C.h.H.h.h.h.H.h.', 'h.h.H.h.h.h.H.hh', 'h.h.H.h.h.h.H.h.', 'h.h.H.h.H.H.HHHH']
    pats = []
    for m, c, ld in ((A1, cA1, 'brass'), (A2, cA2, 'brass'), (B1, cB1, 'choir'), (B2, cB2, 'choir')):
        p = S.pat()
        pats.append(p)
        mel(S, p, 0, 0, m, ld, 52 if ld == 'brass' else 56)
        osti(S, p, 2, c, OST, 'lowstr', 44)
        choirs(S, p, 3, c, 36 if ld == 'brass' else 30)
        stabs(S, p, 1, c, ['X.....x.....x...', '......x...x.....'] if ld == 'brass' else ['X...............', 'X.....X.....X...'], 'pow', 42)
        drums(S, p, G, g)
    loop_to(S, pats[3], 1)
    pf, pidle = fanfare(S)
    loop_to(S, pidle, 6)
    S.order([pi] + pats + [pf, pidle])
    S.win = 5
    return S


def build_battle():
    """'Clash on the Shore': A minor, driving strings, brass lead, taiko + snare"""
    S = Song('battle.it', 'CLASH ON THE SHORE', 156, pans=[32, 42, 24, 36, 30, 34])
    inst(S, 'brass', 'pow', 'chm', 'chM', 'lowstr', 'taiko', 'snare', 'cym')
    echo_soft(S)
    A1 = 'a5:6 e5:2 a5:4 b5:4 | c6:6 b5:2 a5:4 f5:4 | g5:6 d5:2 g5:4 a5:4 | b5:8 e5:8'
    A2 = 'a5:6 e5:2 a5:4 b5:4 | c6:6 d6:2 e6:4 c6:4 | d6:6 c6:2 a5:4 f5:4 | g#5:8 b5:8'
    B1 = 'c6:4 a5:4 f5:4 a5:4 | b5:4 g5:4 d5:4 g5:4 | c6:6 b5:2 a5:4 e5:4 | a5:16'
    B2 = 'c6:4 a5:4 f5:4 c6:4 | d6:4 b5:4 g5:4 d6:4 | e6:8 d6:4 b5:4 | g#5:8 e5:8'
    cA1 = ['Am', 'F', 'G', 'Em']
    cA2 = ['Am', 'F', 'Dm', 'E']
    cB1 = ['F', 'G', 'Am', 'Am']
    cB2 = ['F', 'G', 'E', 'E']
    OST = 'R.R.8.R.R.R.5.8.'
    pats = []
    for i, (m, c) in enumerate(((A1, cA1), (A2, cA2), (B1, cB1), (B2, cB2))):
        p = S.pat()
        pats.append(p)
        mel(S, p, 0, 0, m, 'brass', 50)
        osti(S, p, 2, c, OST, 'lowstr', 44, lo=33)
        choirs(S, p, 3, c, 32)
        stabs(S, p, 1, c, ['......X.......x.', '..X.....X.......'] if i < 2 else ['X.......X.......'], 'pow', 38)
        drums(S, p, ['T..T..T.T..T..t.', 'T..T..T.T..T..t.', 'T..T..T.T..T..t.', 'T..T..T.T.T.TTTT'],
              [('C' if i in (0, 2) else 's') + '.s.S.s.s.s.S.s.', 's.s.S.s.s.s.S.ss', 's.s.S.s.s.s.S.s.', 's.s.S.s.S.S.SSSS'])
    loop_to(S, pats[3], 0)
    pf, pidle = fanfare(S)
    loop_to(S, pidle, 5)
    pg = S.pat()
    mel(S, pg, 0, 0, 'e5:8 d5:8 | c5:8 b4:8 | a4:8 g#4:8 | a4:16', 'brass', 38)
    cg = ['Am', 'G', 'Am', 'E', 'F', 'E', 'Am', 'Am']     # a chord per half bar under the falling line
    choirs(S, pg, 3, cg, 26, step=8)
    osti(S, pg, 2, cg, 'R.......', 'lowstr', 34, lo=33, step=8)
    swell(S, pg, 3, 50, 64, 26, 10, 2)
    drums(S, pg, ['B...............', '................', 't...............', '................'])
    pgi = S.pat()
    choirs(S, pgi, 3, ['Am', 'F', 'Am', 'E'], 12)
    loop_to(S, pgi, 7)
    S.order(pats + [pf, pidle, pg, pgi])
    S.win = 4
    S.lose = 6
    return S


TOWER_FLOORS = ('c5:2 r eb5 r g5:4 f5:2 eb5 | d5:4 eb5:2 f5 g5:8 | ab5:2 g5 f5 eb5 d5:4 bb4 | b4:8 d5',
                'c5:2 r eb5 r g5:4 c6 | bb5:2 ab5 g5 f5 eb5:8 | f5:2 g5 ab5 bb5 c6:4 ab5 | g5:16')


def build_tower():
    """'Corporate Ladder' (Snowstorm Tower floors, industrial) + 'Q4 Projection' (VP Frostbyte, new epic) + fanfare"""
    S = Song('tower.it', 'CORPORATE LADDER', 116, pans=[32, 42, 24, 36, 30, 34])
    inst(S, 'brass', 'pow', 'chm', 'chM', 'lowstr', 'taiko', 'anvil', 'hand', 'cym')
    echo_soft(S, eon=(0, 1, 3, 5))
    T1, T2 = TOWER_FLOORS
    cT1 = ['Cm', 'Eb', 'Bb', 'G']
    cT2 = ['Cm', 'Eb', 'Fm', 'G']
    floors = []
    for i, (m, c) in enumerate(((T1, cT1), (T2, cT2), (T1, cT1), (T2, cT2))):
        p = S.pat()
        floors.append(p)
        mel(S, p, 0, 0, m, 'brass', 40 if i < 2 else 44)
        osti(S, p, 2, c, 'R.RR.RR.R.RR.R8.', 'lowstr', 36)
        choirs(S, p, 3, c, 18)
        if i >= 2:
            stabs(S, p, 1, c, ['x.......x.......'], 'pow', 34)
        drums(S, p, ['t.......t.......', 't.......t...t...', 't.......t.......', 't.......t.t.t.t.'],
              ['A...a.a.A...a.a.', 'A...a.a.A...a.aa', 'A...a.a.A...a.a.', 'A...a.a.A.A.a.aa'])
    S.fx(floors[0], 0, 'T', 116)
    loop_to(S, floors[3], 0)
    Q1 = 'c5:6 g4:2 c5:4 d5:4 | eb5:8 d5:4 c5:4 | bb4:6 eb5:2 g5:8 | f5:8 d5:8'
    Q2 = 'c5:6 g4:2 c5:4 d5:4 | eb5:6 f5:2 g5:4 ab5:4 | c6:6 bb5:2 ab5:4 f5:4 | g5:8 b4:8'
    Q3 = 'eb5:8 ab5:8 | f5:8 bb5:8 | g5:6 f5:2 eb5:4 d5:4 | c5:16'
    Q4 = 'c6:8 ab5:4 eb5:4 | d6:8 bb5:4 f5:4 | b5:6 c6:2 d6:4 b5:4 | g5:16'
    cQ1 = ['Cm', 'Ab', 'Eb', 'Bb']
    cQ2 = ['Cm', 'Ab', 'Fm', 'G']
    cQ3 = ['Ab', 'Bb', 'Cm', 'Cm']
    cQ4 = ['Ab', 'Bb', 'G', 'G']
    boss = []
    for i, (m, c) in enumerate(((Q1, cQ1), (Q2, cQ2), (Q3, cQ3), (Q4, cQ4))):
        p = S.pat()
        boss.append(p)
        mel(S, p, 0, 0, m, 'brass', 54)
        osti(S, p, 2, c, 'R.R.R.8.R.R.R.5.', 'lowstr', 44)
        choirs(S, p, 3, c, 36)
        stabs(S, p, 1, c, ['X.....X.....X...', '..X.....X...X...'], 'pow', 40)
        drums(S, p, ['B..T..T.T..T..T.', 'T..T..T.T..T.TTT', 'B..T..T.T..T..T.', 'T..T..T.T.T.TTTT'],
              [('C' if i in (0, 2) else 'A') + '.h.A.h.h.h.A.h.', 'H.h.A.h.h.h.A.hh', 'A.h.A.h.h.h.A.h.', 'A.h.A.h.A.A.AAAA'])
    S.fx(boss[0], 0, 'T', 156)
    loop_to(S, boss[3], 4)
    pf, pidle = fanfare(S)
    loop_to(S, pidle, 9)
    S.order(floors + boss + [pf, pidle])
    S.boss = 4
    S.win = 8
    return S


HOLLOW_HALLS = ('f#5:8 a5:4 g#5 | f#5:4 c#5:12 | d5:4 c#5 b4 d5 | c#5:16',
                'f#5:8 a5:4 b5 | c#6:4 a5:12 | b5:4 a5 g#5 f#5 | e#5:16')


def build_hollow():
    """'Roots of Winter' (Deep Hollow: a hummed choir melody, bells, distant drums) + 'Eternal Winter' (Founder Frost,
    new epic in 3+3+2) + fanfare"""
    S = Song('hollow.it', 'ROOTS OF WINTER', 84, pans=[32, 44, 24, 36, 30, 34])
    inst(S, 'choir', 'brass', 'pow', 'chm', 'chM', 'lowstr', 'cel', 'taiko', 'hand', 'cym')
    echo_big(S, eon=(0, 1, 3, 4))
    R1, R2 = HOLLOW_HALLS
    cR1 = ['F#m', 'F#m', 'D', 'C#']
    cR2 = ['F#m', 'A', 'Bm', 'C#']
    halls = []
    for m, c in ((R1, cR1), (R2, cR2), (R1, cR1), (R2, cR2)):
        p = S.pat()
        halls.append(p)
        mel(S, p, 0, 0, m, 'choir', 40)
        arps(S, p, 1, c, 'cel', 26, 'bell', lo=66)
        osti(S, p, 2, c, 'R.......5.......', 'lowstr', 30, lo=30)
        choirs(S, p, 3, c, 18)
        drums(S, p, ['B...............', '........t.......', 'B.......t.......', '........t...t...'],
              ['................', '........h.......', '................', '........h...h...'], vm=0.8)
    S.fx(halls[0], 0, 'T', 84)
    loop_to(S, halls[3], 0)
    E1 = 'c#6:3 b5:3 a5:2 f#5:8 | f#5:3 a5:3 c#6:2 d6:8 | c#6:3 b5:3 a5:2 e5:4 a5:4 | g#5:16'
    E2 = 'c#6:3 b5:3 a5:2 f#5:8 | f#5:3 a5:3 d6:2 f#6:8 | e6:3 d6:3 b5:2 f#5:4 d6:4 | c#6:8 e#5:8'
    E3 = 'a5:8 f#5:8 | b5:8 g#5:8 | c#6:6 b5:2 a5:4 g#5:4 | f#5:16'
    E4 = 'd6:8 a5:4 f#5:4 | e6:8 b5:4 g#5:4 | e#6:6 d#6:2 c#6:4 g#5:4 | c#6:16'
    cE1 = ['F#m', 'D', 'A', 'E']
    cE2 = ['F#m', 'D', 'Bm', 'C#']
    cE3 = ['D', 'E', 'F#m', 'F#m']
    cE4 = ['D', 'E', 'C#', 'C#']
    boss = []
    for i, (m, c, ld) in enumerate(((E1, cE1, 'brass'), (E2, cE2, 'brass'), (E3, cE3, 'choir'), (E4, cE4, 'choir'))):
        p = S.pat()
        boss.append(p)
        mel(S, p, 0, 0, m, ld, 52 if ld == 'brass' else 56)
        osti(S, p, 2, c, 'R..R..R.8..8..5.', 'lowstr', 44, lo=30)
        choirs(S, p, 3, c, 36 if ld == 'brass' else 30)
        if ld == 'brass':
            arps(S, p, 1, c, 'cel', 30, 'roll', lo=66)
        else:
            stabs(S, p, 1, c, ['X.....X.....X...', 'X.......X.......'], 'pow', 42)
        drums(S, p, ['B..T..T.T..T..T.', 'T..T..T.T..T..TT', 'B..T..T.T..T..T.', 'T..T..T.TTT.TTTT'],
              [('C' if i in (0, 2) else 'H') + '.h.h.H.h.h.h.H.', 'h.h.h.H.h.h.h.HH', 'H.h.h.H.h.h.h.H.', 'h.h.h.H.H.H.HHHH'])
    S.fx(boss[0], 0, 'T', 148)
    loop_to(S, boss[3], 4)
    pf, pidle = fanfare(S)
    loop_to(S, pidle, 9)
    S.order(halls + boss + [pf, pidle])
    S.boss = 4
    S.win = 8
    return S


def build_epic():
    """'The Door in Time': the portal reveal (order 0: a brooding build into a huge hit on D major, then a calm loop)
    and 'To Be Continued' (order EPIC_FINALE: the finale card theme, a big final statement, then a quiet loop)"""
    S = Song('epic.it', 'THE DOOR IN TIME', 84, pans=[32, 42, 24, 36, 30, 34])
    inst(S, 'horn', 'choir', 'pow', 'chm', 'chM', 'lowstr', 'taiko', 'hand', 'cym')
    echo_big(S, eon=(0, 1, 3, 4))
    # --- portal reveal: brood (4 bars), build (4 bars), the hit + majestic theme (4 bars), calm loop
    p1 = S.pat()
    c1 = ['Dm', 'Dm', 'Bb', 'Bb']
    for bi, c in enumerate(c1):
        osti(S, p1, 2, [c], 'R.......R.......', 'lowstr', 24 + bi * 3, row0=bi * 16)
    choirs(S, p1, 3, c1, 8)
    swell(S, p1, 3, 2, 64, 8, 30, 2)
    drums(S, p1, ['B...............', '................', 'B...............', 'B.......t.......'])
    p2 = S.pat()
    c2 = ['Gm', 'Gm', 'A', 'A']
    for bi, c in enumerate(c2):
        osti(S, p2, 2, [c], ['R...R...R...R...', 'R.R.R.R.R.R.R.R.', 'R.R.R.R.R.R.R.R.', 'RRRRRRRRRRRRRR-.'][bi], 'lowstr', 34 + bi * 5,
             row0=bi * 16)
    choirs(S, p2, 3, c2, 30)
    swell(S, p2, 3, 2, 64, 30, 56, 2)
    mel(S, p2, 0, 0, 'r:16 | d5:16 | e5:16 | e5:12 r:4', 'horn', 34)
    swell(S, p2, 0, 18, 60, 34, 52, 2)
    stabs(S, p2, 1, c2, ['................', '................', 'x.......x.......', 'X...X...X.X.XX-.'], 'pow', 46)
    drums(S, p2, ['T.......t.......', 'T...t...T...t...', 'T.t.T.t.T.t.T.t.', 'TtTtTtTtTTTTTT..'],
          ['................', 'h...h...h...h...', 'h.h.h.h.h.h.h.h.', 'hhhhhhhhHHHHHH..'])
    S.ev(p2, 3, 62, 254, 0, 'chm')     # a breath before the hit
    p3 = S.pat()
    c3 = ['D', 'Bb', 'C', 'D']
    mel(S, p3, 0, 0, 'a5:8 f#5:4 d5:4 | f5:8 d5:4 bb4:4 | c5:4 e5:4 g5:4 c6:4 | a5:16', 'choir', 60)
    osti(S, p3, 2, c3, 'R.R.R.8.R.R.R.5.', 'lowstr', 48)
    choirs(S, p3, 3, c3, 52)
    stabs(S, p3, 1, c3, ['X.......X...X...', 'X.......X.......', 'X.......X...X...', 'X...............'], 'pow', 48)
    drums(S, p3, ['B..T..T.T...T...', 'B..T..T.T...T.t.', 'B..T..T.T...T...', 'B...............'],
          ['C.h.H.h.h.h.H.h.', 'C.h.H.h.h.h.H.hh', 'C.h.H.h.h.h.H.h.', 'C...............'])
    p4 = S.pat()
    c4 = ['D', 'Bb', 'C', 'D']
    choirs(S, p4, 3, c4, 22)
    osti(S, p4, 2, c4, 'R.......5.......', 'lowstr', 26)
    mel(S, p4, 0, 0, 'a5:16 | f5:16 | g5:16 | f#5:16', 'horn', 30)
    drums(S, p4, ['t...............', '................', 't...............', '................'])
    loop_to(S, p4, 3)
    # --- to be continued
    F1 = 'f#5:6 e5:2 d5:4 b4:4 | d5:8 g5:8 | f#5:6 e5:2 d5:4 a5:4 | e5:16'
    F2 = 'f#5:6 e5:2 d5:4 b4:4 | d5:8 b5:8 | g5:6 f#5:2 e5:4 b4:4 | a#4:8 c#5:8'
    F3 = 'b5:8 a5:4 g5:4 | a5:8 c#6:4 e6:4 | d6:6 c#6:2 a5:4 f#5:4 | b5:16'
    F4 = 'b5:8 d6:4 b5:4 | c#6:8 e6:4 c#6:4 | d6:16 | r:16'
    cF1 = ['Bm', 'G', 'D', 'A']
    cF2 = ['Bm', 'G', 'Em', 'F#']
    cF3 = ['G', 'A', 'D', 'Bm']
    cF4 = ['G', 'A', 'D', 'D']
    fin = []
    for i, (m, c) in enumerate(((F1, cF1), (F2, cF2), (F3, cF3), (F4, cF4))):
        p = S.pat()
        fin.append(p)
        big = i >= 2
        mel(S, p, 0, 0, m, 'choir' if big else 'horn', 58 if big else 46)
        osti(S, p, 2, c, 'R.R.R.8.R.R.R.5.' if big else 'R.......R...5...', 'lowstr', 46 if big else 32)
        choirs(S, p, 3, c, 46 if big else 28)
        if big:
            stabs(S, p, 1, c, ['X.......x.......', 'X.......X...X...'], 'pow', 44)
            drums(S, p, ['B..T..T.T...T...', 'B..T..T.T..T.TTT', 'B..T..T.T...T...', 'B...............'] if i == 3 else
                  ['B..T..T.T...T...', 'T..T..T.T..T..t.', 'B..T..T.T...T...', 'T..T..T.T.TtTTTT'],
                  ['C.h.H.h.h.h.H.h.', 'h.h.H.h.h.h.H.hh', 'C.h.H.h.h.h.H.h.', 'C...............' if i == 3 else 'h.h.H.h.H.H.HHHH'])
        else:
            drums(S, p, ['B...............', '........t.......', 'B...............', 't.......t...t...'],
                  ['................', '....h.......h...', '................', '....h...h...h.h.'])
    S.ev(fin[3], 1, 48, 254, 0, 'pow')
    swell(S, fin[3], 3, 50, 64, 40, 20, 2)
    pfi = S.pat()
    choirs(S, pfi, 3, ['D', 'G', 'D', 'A'], 16)
    osti(S, pfi, 2, ['D', 'G', 'D', 'A'], 'R...............', 'lowstr', 22)
    loop_to(S, pfi, 8)
    S.order([p1, p2, p3, p4] + fin + [pfi])
    S.finale = 4
    return S


def build_title():
    """'Waterys Rising': D minor; a sea swell intro (hummed choir, harp), the theme on horn, then the whole orchestra"""
    S = Song('title.it', 'WATERYS RISING', 100, pans=[32, 42, 24, 36, 30, 34])
    inst(S, 'horn', 'choir', 'harp', 'pow', 'chm', 'chM', 'lowstr', 'taiko', 'hand', 'cym')
    echo_big(S, eon=(0, 1, 3, 4))
    cA1 = ['Dm', 'Bb', 'F', 'C']
    cA2 = ['Dm', 'Bb', 'Gm', 'A']
    cB1 = ['Bb', 'F', 'C', 'Dm']
    cB2 = ['Bb', 'F', 'Gm', 'A']
    pi = S.pat()
    choirs(S, pi, 3, cA1, 10)
    swell(S, pi, 3, 2, 64, 10, 30, 2)
    arps(S, pi, 1, cA1, 'harp', 28, 'up', lo=62)
    osti(S, pi, 2, cA1, 'R...............', 'lowstr', 26)
    drums(S, pi, ['B...............', '................', 'B...............', 'B.......t...t.t.'])
    A1 = 'd5:4 a4:4 d5:4 e5:4 | f5:8 e5:4 d5:4 | c5:4 f5:4 a5:6 g5:2 | g5:16'
    A2 = 'd5:4 a4:4 d5:4 e5:4 | f5:8 g5:4 a5:4 | bb5:6 a5:2 g5:4 f5:4 | e5:12 r:4'
    B1 = 'f5:6 g5:2 a5:4 bb5:4 | a5:8 c6:8 | g5:6 a5:2 bb5:4 c6:4 | a5:12 r:4'
    B2 = 'd6:6 c6:2 bb5:4 a5:4 | c6:8 a5:4 f5:4 | g5:4 bb5:4 d6:4 c6:2 bb5:2 | a5:16'
    pats = []
    for i, (m, c) in enumerate(((A1, cA1), (A2, cA2), (B1, cB1), (B2, cB2))):
        p = S.pat()
        pats.append(p)
        big = i >= 2
        mel(S, p, 0, 0, m, 'choir' if big else 'horn', 58 if big else 48)
        choirs(S, p, 3, c, 40 if big else 24)
        if big:
            osti(S, p, 2, c, 'R..R..R.R..R..8.', 'lowstr', 44)
            stabs(S, p, 1, c, ['X.......x.......', '........X...X...'], 'pow', 40)
            drums(S, p, ['B..T..T.T...T...', 'T..T..T.T...T..t', 'B..T..T.T...T...', 'T..T..T.T.TtTTTT'],
                  [('C' if i == 2 else 'h') + '...H...h...H...', 'h...H...h...H.h.', 'h...H...h...H...', 'h...H...H.H.HHHH'])
        else:
            arps(S, p, 1, c, 'harp', 26, 'up', lo=62)
            osti(S, p, 2, c, 'R.......5.......', 'lowstr', 32)
            drums(S, p, ['B...............', '........t.......', 'B...............', '........t...t.t.'],
                  ['................', '....h.......h...', '................', '....h...h...h.h.'])
    S.order([pi] + pats)
    loop_to(S, pats[3], 1)
    return S


# ================================================================================================ the places, re-orchestrated
def build_town():
    """'Tea in the Square': warm; harp, flute, a soft hummed choir, hand drum and shaker"""
    S = Song('town.it', 'TEA IN THE SQUARE', 96, pans=[32, 40, 26, 36, 30, 34])
    inst(S, 'flute', 'harp', 'oohm', 'oohM', 'bass', 'hand', 'shk')
    echo_soft(S)
    A1 = 'b4:2 d5 g5:4 f#5:2 e5 d5:4 | e5:2 g5 b5:4 a5:2 g5 e5:4 | c5:2 e5 a5:4 g5:2 e5 c5:4 | d5:4 f#5 a5 r'
    A2 = 'b4:2 d5 g5:4 f#5:2 e5 d5:4 | e5:2 g5 b5:4 c6:2 b5 g5:4 | a5:2 g5 e5:4 c5:2 e5 a5:4 | g5:12 r:4'
    B1 = 'e5:4 e5:2 d5 c5:4 e5 | f#5:4 f#5:2 e5 d5:4 a5 | b5:4 a5:2 g5 f#5:4 d5 | e5:8 b4'
    cA1 = ['G', 'Em', 'C', 'D']
    cA2 = ['G', 'Em', 'Am', 'G']
    cB = ['C', 'D', 'Bm', 'Em']
    pats = []
    for i, (m, c) in enumerate(((A1, cA1), (A2, cA2), (B1, cB), (A2, cA2))):
        p = S.pat()
        pats.append(p)
        if i < 2:
            mel(S, p, 0, 0, m, 'harp', 50)
            arps(S, p, 1, c, 'harp', 22, 'slow', lo=55)
        else:
            mel(S, p, 0, 0, m, 'flute', 44)
            arps(S, p, 1, c, 'harp', 24, 'up', lo=55)
        choirs(S, p, 3, c, 22, pre='ooh')
        osti(S, p, 2, c, 'R.......5...R...', 'bass', 34, lo=31)
        drums(S, p, None, ['M...k.k.H...k.k.', 'M...k.k.H...k.kk', 'M...k.k.H...k.k.', 'M...k.k.H.k.H.hh'], vm=0.8)
    S.order(pats)
    return S


def build_world():
    """'Three Eras Road' (the Present overworld): adventurous; horn melody, strings ostinato, taiko and hand drums"""
    S = Song('world.it', 'THREE ERAS ROAD', 128, pans=[32, 42, 24, 36, 30, 34])
    inst(S, 'horn', 'harp', 'pow', 'chm', 'chM', 'lowstr', 'taiko', 'hand', 'cym')
    echo_soft(S)
    A1 = 'd5:6 a4:2 d5:4 e5 | f#5:6 e5:2 c#5:4 a4 | b4:6 c#5:2 d5:4 f#5 | g5:8 f#5:4 e5'
    A2 = 'd5:6 a4:2 d5:4 e5 | f#5:6 g5:2 a5:4 f#5 | g5:4 f#5 e5 d5 | e5:12 r:4'
    B1 = 'b5:6 a5:2 f#5:4 d5 | g5:6 f#5:2 e5:4 b4 | a5:6 f#5:2 d5:4 a4 | c#5:4 e5 a5:8'
    B2 = 'b5:6 a5:2 f#5:4 d5 | g5:6 a5:2 b5:4 g5 | a5:4 g5 f#5 e5 | a5:8 r:8'
    cA1 = ['D', 'A', 'Bm', 'G']
    cA2 = ['D', 'A', 'G', 'A']
    cB1 = ['Bm', 'G', 'D', 'A']
    cB2 = ['Bm', 'G', 'A', 'A']
    pi = S.pat()
    choirs(S, pi, 3, cA1, 16)
    swell(S, pi, 3, 2, 64, 16, 32, 4)
    osti(S, pi, 2, cA1, 'R.R.R.R.R.R.R.R.', 'lowstr', 34)
    drums(S, pi, ['B...............', 'T.......t.......', 'T...t...T...t...', 'T.t.T.t.T.TtTtTt'],
          ['C...............', '................', 'h...h...h...h...', 'h.h.h.h.H.H.HHHH'])
    pats = []
    for i, (m, c) in enumerate(((A1, cA1), (A2, cA2), (B1, cB1), (B2, cB2))):
        p = S.pat()
        pats.append(p)
        mel(S, p, 0, 0, m, 'horn', 50)
        osti(S, p, 2, c, 'R.R.8.R.R.R.5.R.', 'lowstr', 40)
        choirs(S, p, 3, c, 30)
        if i < 2:
            arps(S, p, 1, c, 'harp', 22, 'up', lo=62)
        else:
            stabs(S, p, 1, c, ['X.......x.......', '........X...X...'], 'pow', 36)
        drums(S, p, ['T.....T.T.......', 'T.....T.T...t...', 'T.....T.T.......', 'T.....T.T.T.TtTt'],
              [('C' if i in (0, 2) else 'h') + '.h.H.h.h.h.H.h.', 'h.h.H.h.h.h.H.hh', 'h.h.H.h.h.h.H.h.', 'h.h.H.h.H.H.HHHH'], vm=0.85)
    S.order([pi] + pats + [pats[0], pats[1]])
    return S


def build_field():
    """'Grove and Shore': light and green; harp, flute, a soft choir, shaker"""
    S = Song('field.it', 'GROVE AND SHORE', 108, pans=[32, 42, 26, 36, 30, 34])
    inst(S, 'flute', 'harp', 'oohm', 'oohM', 'bass', 'hand', 'shk')
    echo_soft(S)
    A1 = 'e5:3 g5:1 c6:4 g5 e5 | f5:3 a5:1 c6:4 a5 f5 | g5:3 f5:1 e5:4 d5 b4 | c5:16'
    A2 = 'e5:3 g5:1 c6:4 g5 e5 | f5:3 a5:1 c6:4 d6 c6 | b5:4 g5 d5 f5 | e5:8 d5'
    B1 = 'a5:4 g5 f5 e5 | d5:4 e5 f5 g5 | e5:4 d5 c5 b4 | a4:8 c5'
    B2 = 'a5:4 g5 f5 e5 | d5:4 e5 f5 a5 | g5:4 f5 e5 d5 | c5:12 r:4'
    cA1 = ['C', 'F', 'G', 'C']
    cA2 = ['Am', 'F', 'G', 'G']
    cB1 = ['F', 'G', 'Em', 'Am']
    cB2 = ['Dm', 'F', 'G', 'C']
    pats = []
    for i, (m, c) in enumerate(((A1, cA1), (A2, cA2), (B1, cB1), (B2, cB2))):
        p = S.pat()
        pats.append(p)
        mel(S, p, 0, 0, m, 'harp' if i < 2 else 'flute', 50 if i < 2 else 44)
        arps(S, p, 1, c, 'harp', 22, 'up' if i < 2 else 'roll', lo=55)
        choirs(S, p, 3, c, 20, pre='ooh')
        osti(S, p, 2, c, 'R.....R.5.......', 'bass', 34, lo=31)
        drums(S, p, None, ['M.k.k.k.H.k.k.k.', 'M.k.k.k.H.k.k.kk', 'M.k.k.k.H.k.k.k.', 'M.k.k.k.H.k.H.hh'], vm=0.75)
    S.order(pats)
    return S


def build_dungeon():
    """'Lantern Low': tense; low string pulses, a hummed choir, bells, a far-off taiko"""
    S = Song('dungeon.it', 'LANTERN LOW', 88, pans=[32, 44, 24, 36, 30, 34])
    inst(S, 'flute', 'cel', 'oohm', 'oohM', 'lowstr', 'taiko', 'hand')
    echo_big(S, eon=(0, 1, 3, 4))
    A1 = 'd5:8 f5:4 e5 | d5:4 a4:12 | bb4:4 a4 g4 bb4 | a4:16'
    A2 = 'd5:8 f5:4 g5 | a5:4 f5:12 | g5:4 f5 e5 d5 | c#5:16'
    B1 = 'f5:4 e5 d5 f5 | g5:4 f5 e5 c5 | d5:12 a4:4 | d5:8 r:8'
    cA1 = ['Dm', 'Dm', 'Bb', 'A']
    cA2 = ['Dm', 'Dm', 'Gm', 'A']
    cB = ['Bb', 'C', 'Dm', 'Dm']
    pi = S.pat()
    choirs(S, pi, 3, cA1, 14, pre='ooh')
    swell(S, pi, 3, 2, 64, 14, 26, 4)
    osti(S, pi, 2, cA1, 'R...R...R...R...', 'lowstr', 28, lo=33)
    arps(S, pi, 1, cA1, 'cel', 24, 'bell', lo=62)
    drums(S, pi, ['B...............', '................', 'B...............', '........t.......'], vm=0.8)
    pats = []
    for m, c in ((A1, cA1), (A2, cA2), (B1, cB), (A2, cA2)):
        p = S.pat()
        pats.append(p)
        mel(S, p, 0, 0, m, 'flute', 40)
        arps(S, p, 1, c, 'cel', 22, 'bell', lo=62)
        choirs(S, p, 3, c, 20, pre='ooh')
        osti(S, p, 2, c, 'R...R...R...R.R.', 'lowstr', 32, lo=33)
        drums(S, p, ['B...............', '........t.......', 'B...............', '........t...t...'],
              ['........h.......', '............h...', '........h.......', '........h...h.h.'], vm=0.75)
    S.order([pi] + pats)
    return S


def build_future():
    """'Frozen Future': cold and industrial; glass bells, a hollow synth pad, metal hits, low strings"""
    S = Song('future.it', 'FROZEN FUTURE', 88, pans=[32, 44, 24, 36, 30, 34])
    inst(S, 'flute', 'cel', 'ppad', 'lowstr', 'taiko', 'anvil', 'hand')
    echo_big(S, eon=(0, 1, 3, 5))
    A1 = 'f#5:8 e5:4 d5 | b4:8 d5:4 e5 | f#5:6 a5:2 g5:4 f#5 | e5:16'
    A2 = 'f#5:8 e5:4 d5 | b4:8 d5:4 g5 | f#5:4 e5 d5 c#5 | b4:16'
    B1 = 'd5:6 e5:2 f#5:8 | g5:6 f#5:2 e5:8 | f#5:4 a5 b5 a5 | f#5:12 r:4'
    B2 = 'g5:4 f#5 e5 d5 | e5:4 d5 c#5 a4 | b4:4 c#5 d5 e5 | f#5:16'
    cA1 = ['Bm', 'G', 'D', 'A']
    cA2 = ['Bm', 'G', 'Em', 'F#']
    cB1 = ['G', 'A', 'D', 'Bm']
    cB2 = ['Em', 'A', 'Bm', 'F#']

    def pad(p, c, v):
        for bi, ch in enumerate(c):
            pc, mi = cq(ch)
            S.ev(p, 3, bi * 16, low(pc, 47) + (3 if mi else 4), v, 'ppad')
    pi = S.pat()
    pad(pi, cA1, 22)
    osti(S, pi, 2, cA1, 'R.......R.......', 'lowstr', 28, lo=35)
    arps(S, pi, 1, cA1, 'cel', 24, 'bell', lo=62)
    drums(S, pi, ['B...............', '................', 'B...............', '................'],
          ['A...............', '........a.......', 'A...............', '........a...a...'])
    pats = []
    for m, c in ((A1, cA1), (A2, cA2), (B1, cB1), (B2, cB2)):
        p = S.pat()
        pats.append(p)
        mel(S, p, 0, 0, m, 'flute', 40)
        arps(S, p, 1, c, 'cel', 22, 'up', lo=62)
        pad(p, c, 20)
        osti(S, p, 2, c, 'R..R..R.R.......', 'lowstr', 32, lo=35)
        drums(S, p, ['t.......t.......', 't.......t.......', 't.......t.......', 't.......t...t...'],
              ['A.....a.....a...', 'A.....a.....a...', 'A.....a.....a...', 'A.....a...a.a.a.'], vm=0.75)
    S.order([pi] + pats)
    return S


def build_past():
    """'Old Island': ancient and a bit mysterious; harp, a hummed choir, a wooden flute, frame drum"""
    S = Song('past.it', 'OLD ISLAND', 96, pans=[32, 42, 26, 36, 30, 34])
    inst(S, 'flute', 'harp', 'oohm', 'oohM', 'bass', 'taiko', 'hand')
    echo_big(S, eon=(0, 1, 3, 4))
    A1 = 'd5:6 e5:2 f5:4 a5 | g5:6 f5:2 e5:8 | c5:4 d5 e5 g5 | d5:16'
    A2 = 'd5:6 e5:2 f5:4 a5 | b5:6 a5:2 g5:4 e5 | f5:4 e5 d5 c5 | d5:12 r:4'
    B1 = 'a5:6 g5:2 f5:4 e5 | f5:6 g5:2 a5:8 | c6:4 b5 a5 g5 | a5:12 e5:4'
    B2 = 'f5:4 g5 a5 c6 | b5:6 a5:2 g5:8 | f5:4 e5 c5 e5 | d5:16'
    cA1 = ['Dm', 'G', 'C', 'Dm']
    cA2 = ['Dm', 'G', 'Am', 'Dm']
    cB1 = ['F', 'C', 'Am', 'Em']
    cB2 = ['F', 'G', 'C', 'Dm']
    pi = S.pat()
    choirs(S, pi, 3, cA1, 16, pre='ooh')
    arps(S, pi, 1, cA1, 'harp', 26, 'roll', lo=57)
    osti(S, pi, 2, cA1, 'R.......5.......', 'bass', 36, lo=31)
    drums(S, pi, ['B...............', '................', 'B...............', '........t.......'])
    pats = []
    for m, c in ((A1, cA1), (A2, cA2), (B1, cB1), (B2, cB2)):
        p = S.pat()
        pats.append(p)
        mel(S, p, 0, 0, m, 'flute', 42)
        arps(S, p, 1, c, 'harp', 22, 'roll', lo=57)
        choirs(S, p, 3, c, 20, pre='ooh')
        osti(S, p, 2, c, 'R.......5.......', 'bass', 38, lo=31)
        drums(S, p, ['B...............', '........t.......', 'B...............', '........t...t...'],
              ['....h.......h...', '....h...M...h...', '....h.......h...', '....h...M...h.h.'], vm=0.7)
    S.order([pi] + pats)
    return S


SONGS = [('title', build_title), ('town', build_town), ('world', build_world), ('field', build_field),
         ('dungeon', build_dungeon), ('battle', build_battle), ('boss', build_boss), ('future', build_future),
         ('tower', build_tower), ('past', build_past), ('hollow', build_hollow), ('epic', build_epic)]


# ------------------------------------------------------------------------------------------------ sound effects
# short original synth blips, 8 kHz mono 16-bit WAV (snesbrr -> BRR; played at pitch 4 = 8 kHz)
SFX_RATE = 8000


def sfx_wave(kind):
    sr = SFX_RATE
    out = []

    def tone(freqs, dur, shape='sq', decay=6.0, vol=1.0):
        n = int(sr * dur)
        ph = 0.0
        for i in range(n):
            t = i / sr
            f = freqs(t) if callable(freqs) else freqs
            ph += f / sr
            x = {'sq': 1.0 if (ph % 1) < 0.5 else -1.0, 'tri': 4 * abs((ph % 1) - 0.5) - 1, 'sin': math.sin(2 * math.pi * ph)}[shape]
            out.append(x * vol * math.exp(-t * decay))
    rng = random.Random(5)
    if kind == 'move':
        tone(1320, 0.035, 'sq', 30, 0.5)
    elif kind == 'confirm':
        tone(988, 0.05, 'sq', 10, 0.6)
        tone(1480, 0.08, 'sq', 14, 0.6)
    elif kind == 'cancel':
        tone(660, 0.05, 'sq', 10, 0.6)
        tone(440, 0.08, 'sq', 14, 0.6)
    elif kind == 'hit':
        n = int(sr * 0.16)
        for i in range(n):
            t = i / sr
            out.append((rng.uniform(-1, 1) * 0.8 + 0.6 * math.sin(2 * math.pi * (160 - 500 * t) * t)) * math.exp(-t * 22))
    elif kind == 'heal':
        for f in (784, 988, 1175, 1568):
            tone(f, 0.07, 'tri', 8, 0.7)
    elif kind == 'door':
        n = int(sr * 0.22)
        for i in range(n):
            t = i / sr
            out.append((0.7 * math.sin(2 * math.pi * (90 + 60 * t) * t) + 0.3 * rng.uniform(-1, 1)) * math.exp(-t * 10))
    elif kind == 'chest':
        for f in (659, 784, 1047, 1319):
            tone(f, 0.045, 'sq', 6, 0.5)
        tone(1568, 0.12, 'tri', 10, 0.7)
    elif kind == 'levelup':
        for f in (523, 659, 784, 1047, 1319):
            tone(f, 0.05, 'sq', 5, 0.5)
        tone(1568, 0.16, 'tri', 8, 0.7)
    m = max(abs(x) for x in out) or 1
    return [x / m * 0.9 for x in out]


SFX = ['move', 'confirm', 'cancel', 'hit', 'heal', 'door', 'chest', 'levelup']


def main():
    print(f"{'module':10} {'title':20} {'tempo':>5} {'pats':>4} {'orders':>6} {'sec':>5} {'it bytes':>8} {'BRR est':>7}")
    meta = {}
    for name, b in SONGS:
        S = b()
        data = S.build_it()
        (OUT / f'{name}.it').write_bytes(data)
        meta[name] = (getattr(S, 'win', 0), getattr(S, 'lose', 0), getattr(S, 'boss', 0), getattr(S, 'finale', 0))
        if '--wav' in sys.argv:
            (ROOT / 'build').mkdir(exist_ok=True)
            S.render_wav(ROOT / f'build/{name}.wav')
        print(f'{name:10} {S.songname:20} {S.tempo:5} {len(S.patterns):4} {len(S.orders):6} {S.seconds():5.0f} {len(data):8} {S.brr_estimate():7}')
    for k in SFX:
        w = sfx_wave(k)
        with wave.open(str(OUT / f'sfx_{k}.wav'), 'wb') as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(SFX_RATE)
            f.writeframes(b''.join(struct.pack('<h', int(x * 30000)) for x in w))
    # effects module: one sample per sound effect (8-bit, 8 kHz), module 0 of every soundbank (spcLoadEffect / spcEffect)
    FX = Song('sfx.it', 'EFFECTS', 125)
    for k in SFX:
        w = sfx_wave(k)
        FX.samp(k, (bytes(int(max(-127, min(127, x * 120))) & 255 for x in w), SFX_RATE), False)
    p0 = FX.pat()
    FX.ev(p0, 0, 0, 60, 1, SFX[0])
    FX.order([p0])
    (OUT / 'sfx.it').write_bytes(FX.build_it())
    (OUT / 'music.h').write_text(
        '/* generated by tools/music.py */\n' + ''.join(f'#define SONG_{n.upper()} {i}\n' for i, (n, _) in enumerate(SONGS))
        + f'#define NSONGS {len(SONGS)}\n#define BATTLE_WIN {meta["battle"][0]}\n#define BATTLE_LOSE {meta["battle"][1]}\n'
        + f'#define BOSS_WIN {meta["boss"][0]}\n'
        + f'#define TOWER_BOSS {meta["tower"][2]}\n#define TOWER_WIN {meta["tower"][0]}\n'
        + f'#define HOLLOW_BOSS {meta["hollow"][2]}\n#define HOLLOW_WIN {meta["hollow"][0]}\n'
        + f'#define EPIC_FINALE {meta["epic"][3]}\n'
        + ''.join(f'#define SFX_{k.upper()} {i}\n' for i, k in enumerate(SFX)) + f'#define NSFX {len(SFX)}\n')
    print('wrote', len(SONGS), 'modules,', len(SFX), 'sfx')


if __name__ == '__main__':
    main()
