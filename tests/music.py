"""v7 music test: every soundbank loads and plays, jingles play from their order, songs switch fast, and sound effects
on top of every song never stall the sound driver (the old streamed-SFX hang). Uses the jbSong/jbOrder/jbSfx hook in
src/main.c (RAM writes, test only). Usage: python3 tests/music.py [core]"""
import sys, os, struct
sys.path.insert(0, os.path.dirname(__file__))
from emulator import Emulator, ROOT

H = {l.split()[1]: int(l.split()[2]) for l in (ROOT / 'src/music/music.h').read_text().splitlines() if l.startswith('#define')}


def poke(e, name, v):
    a = e.labels[name]
    a = a - 0x7e0000 if a >= 0x7e0000 else a
    e.ram[a] = v & 255
    e.ram[a + 1] = v >> 8


def peak_of(e, frames, sfx_every=0, sfx_from=0):
    e.audio_pcm = bytearray()
    e.record_audio = True
    for f in range(frames):
        if sfx_every and f % sfx_every == 0:
            poke(e, 'jbSfx', 1 + (sfx_from + f // sfx_every) % H['NSFX'])
        e.step(1)
    e.record_audio = False
    s = struct.unpack('<' + 'h' * (len(e.audio_pcm) // 2), bytes(e.audio_pcm))
    return max(abs(x) for x in s) if s else 0


def main():
    core = sys.argv[1] if len(sys.argv) > 1 else 'snes9x'
    e = Emulator(core=core)
    e.step(90)
    n = H['NSONGS']
    fx0 = e.read('sfxCount')
    jingles = [('BATTLE', 'BATTLE_WIN'), ('BATTLE', 'BATTLE_LOSE'), ('BOSS', 'BOSS_WIN'), ('TOWER', 'TOWER_BOSS'),
               ('TOWER', 'TOWER_WIN'), ('HOLLOW', 'HOLLOW_BOSS'), ('HOLLOW', 'HOLLOW_WIN'), ('EPIC', 'EPIC_FINALE')]
    plays = [(s, 0) for s in range(n)] + [(H['SONG_' + a], H[b]) for a, b in jingles]
    # 1. each song / jingle plays, with a sound effect every 20 frames on top
    for i, (s, o) in enumerate(plays):
        poke(e, 'jbOrder', o)
        poke(e, 'jbSong', s)
        e.step(60)                                   # a song load takes up to ~40 frames
        assert e.read('song') == s, ('song not loaded', s, e.read('song'))
        pk = peak_of(e, 240, sfx_every=20, sfx_from=i)
        assert pk > 3000, ('silent', s, o, pk)
        print(f'song {s:2} order {o:2}: plays (peak {pk}) with effects on top; load {e.read("songLoadFrames")} frames', flush=True)
    # 2. fast switching: a new song every 12 frames for 3 rounds, effects in between
    t0 = e.frame
    for r in range(3):
        for s in range(n):
            poke(e, 'jbOrder', 0)
            poke(e, 'jbSong', (s * 5 + r) % n)
            e.step(6)
            poke(e, 'jbSfx', 1 + s % H['NSFX'])
            e.step(6)
    poke(e, 'jbOrder', 0)
    poke(e, 'jbSong', H['SONG_TITLE'])
    e.step(60)
    assert e.read('song') == H['SONG_TITLE']
    pk = peak_of(e, 180)
    assert pk > 3000, ('silent after fast switching', pk)
    loads = e.read('songLoads')
    fx = e.read('sfxCount') - fx0
    assert fx >= len(plays) * 12, ('sound effects not played', fx)
    print(f'fast switching: {3 * n} song requests in {e.frame - t0} frames (loads block, so some requests replace others), '
          f'music still plays (peak {pk}); total loads {loads}; {fx} sound effects played')
    print(f'MUSIC PASS ({core}): {n} songs + {len(jingles)} jingles, effects on every song, fast switching')
    e.close()


if __name__ == '__main__':
    main()
