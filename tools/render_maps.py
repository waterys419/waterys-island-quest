#!/usr/bin/env python3
"""Render maps exactly as the ROM's tile words describe them, without HUD or sprites: shots/ow-<era>-full.png and
shots/map-<id>.png. Phase 6: uses the phase 5 layout (fixed tiles 0..FIX_TILES-1 from build/bg.pic + bg.pal, then each
map's own tileset build/ts<id>.bin and BG palettes 1..7 from build/mappals.bin). Pure Python."""
import json,struct,sys,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import gfx
W=json.loads((ROOT/'build/world.json').read_text())
FIX=int(re.search(r'#define FIX_TILES (\d+)',(ROOT/'src/world.h').read_text()).group(1))
fixed=(ROOT/'build/bg.pic').read_bytes();pal0=(ROOT/'build/bg.pal').read_bytes()[:32];mappals=(ROOT/'build/mappals.bin').read_bytes()
def rgb(v):return ((v&31)*255//31,((v>>5)&31)*255//31,((v>>10)&31)*255//31)
def decode(b):
    px=[[0]*8 for _ in range(8)]
    for y in range(8):
        p0,p1,p2,p3=b[y*2],b[y*2+1],b[16+y*2],b[16+y*2+1]
        for x in range(8):
            s=7-x;px[y][x]=((p0>>s)&1)|(((p1>>s)&1)<<1)|(((p2>>s)&1)<<2)|(((p3>>s)&1)<<3)
    return px
def render(m_id,words,w,h,ow,path):
    ts=(ROOT/f'build/ts{m_id}.bin').read_bytes();cache={}
    pals=pal0+mappals[m_id*224:(m_id+1)*224]
    cols=[rgb(struct.unpack_from('<H',pals,i*2)[0]) for i in range(128)]
    def tile(t):
        if t not in cache:cache[t]=decode(fixed[t*32:t*32+32] if t<FIX else ts[(t-FIX)*32:(t-FIX)*32+32])
        return cache[t]
    out=[bytearray(w*8*3) for _ in range(h*8)]
    for ty in range(h):
        for tx in range(w):
            i=(((ty&32)<<6)|((tx&32)<<5)|((ty&31)<<5)|(tx&31)) if ow else ty*32+tx
            wd=words[i];px=tile(wd&1023);p=(wd>>10)&7;hf=(wd>>14)&1;vf=(wd>>15)&1
            for y in range(8):
                line=out[ty*8+y];row=px[7-y if vf else y]
                for x in range(8):
                    c=row[7-x if hf else x];col=cols[p*16+c] if c else cols[0]
                    o=(tx*8+x)*3;line[o:o+3]=bytes(col)
    gfx.png(path,w*8,h*8,out);return path
ERAS=['past','present','future']
if __name__=='__main__':
    for i,m in enumerate(W['maps']):
        ow=m['kind']=='overworld'
        p=ROOT/'shots'/(f"ow-{ERAS[m['era']]}-full.png" if ow else f'map-{i:02d}.png')
        render(i,m['tw'],64 if ow else 32,56 if ow else 28,ow,p)
    print('rendered',len(W['maps']),'maps')
