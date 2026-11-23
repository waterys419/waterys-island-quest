#!/usr/bin/env python3
"""Build waterys-quest.sfc with the pinned PVSnesLib toolchain (shared with ../snes-game).
Phase 5: 1 MB LoROM (32 banks; per-map tilesets). Banks 9..19 and 24 hold one snesmod soundbank each (a module cannot cross a bank)."""
from pathlib import Path
import subprocess,os,sys,struct
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT)
SDK=ROOT/'toolchain/pvsnes/pvsneslib';BIN=SDK/'devkitsnes/bin';TOOLS=SDK/'devkitsnes/tools'
def run(args,**k):subprocess.run(list(map(str,args)),check=True,**k)
(ROOT/'build').mkdir(exist_ok=True)
run([sys.executable,'tools/world.py']);run([sys.executable,'tools/mkscript.py'])   # world.py also makes all graphics (tools/gfx.py)
run([sys.executable,'tools/music.py'])                                              # original songs (.it) + sound effects (.wav)
SONGS=['title','town','world','field','dungeon','battle','boss','future','tower','past','hollow','epic']   # snesmod order = SONG_* in src/music/music.h
FIRST_SONG_BANK=9
def song_bank(i):return FIRST_SONG_BANK+i if i<11 else 24+(i-11)   # banks 20-23 hold tilesets/script: v7 'epic' goes to bank 24
sb=[]
for i,name in enumerate(SONGS):
    # module 0 = the sound effects (spcLoadEffect), module 1 = the song
    run([TOOLS/'smconv','-s','-o',f'build/sb_{name}','-b',song_bank(i),'-f','src/music/sfx.it',f'src/music/{name}.it'],stdout=subprocess.DEVNULL)
    assert (ROOT/f'build/sb_{name}.bnk').stat().st_size<=32768,name+' must fit one 32 KB bank'
    up=name.upper();a=(ROOT/f'build/sb_{name}.asm').read_text().replace('SOUNDBANK__:',f'SB_{up}__:').replace('.SECTION "SOUNDBANK"',f'.SECTION "SB_{up}"')
    (ROOT/f'build/sb_{name}.asm').write_text(a);sb.append(f'build/sb_{name}.asm')
header=(SDK/'snes-examples/hello_world/hdr.asm').read_text().replace('LIBSNES HELLO WORLD','WATERYS ISLAND QUEST'.ljust(21)).replace('SRAMSIZE $00','SRAMSIZE $01').replace('CARTRIDGETYPE $00','CARTRIDGETYPE $02').replace('ROMSIZE $08','ROMSIZE $0A').replace('.ROMBANKS 8','.ROMBANKS 32')
(ROOT/'build/hdr.asm').write_text(header)
run([BIN/'816-tcc','-I'+str(SDK/'pvsneslib/include'),'-I'+str(SDK/'devkitsnes/include'),'-I'+str(ROOT/'src'),'-Wall','-c','src/main.c','-o','build/main.ps'])
run([TOOLS/'816-opt','-q','-i','build/main.ps','-o','build/main.asm'])
objects=[]
for name in ['build/hdr.asm','build/main.asm','src/assets.asm','build/tilesets.asm','build/script.asm']+sb:
    obj='build/'+Path(name).stem+'.obj';run([BIN/'wla-65816','-I','build','-d','-s','-x','-o',obj,name]);objects.append(obj)
objects+=list(map(str,sorted((SDK/'pvsneslib/lib/LoROM_SlowROM').glob('*.obj'))))
(ROOT/'build/linkfile').write_text('[objects]\n'+'\n'.join(objects)+'\n')
run([BIN/'wlalink','-d','-s','-A','-c','-L',SDK/'pvsneslib/lib/LoROM_SlowROM','build/linkfile','waterys-quest.sfc'])
rom=bytearray((ROOT/'waterys-quest.sfc').read_bytes())
assert len(rom)==1024*1024 and rom[0x7fd5]==0x20 and rom[0x7fd7]==10,(len(rom),hex(rom[0x7fd5]),rom[0x7fd7])
rom[0x7fdc:0x7fe0]=bytes([255,255,0,0]);cs=sum(rom)&65535
struct.pack_into('<HH',rom,0x7fdc,cs^65535,cs);(ROOT/'waterys-quest.sfc').write_bytes(rom)
used=sum(1 for b in range(32) if rom[b*32768:(b+1)*32768].rstrip(b'\0'))
print('Built',len(rom),'bytes (1 MB); checksum',hex(cs),'; banks with data:',used,'of 32')
