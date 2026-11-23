#!/usr/bin/env python3
"""16-bit art for Waterys Island Quest (phase 3 art pass). Original, generated in code - no dependencies.
BG: 8 palettes x 16 colours (4bpp), a deduplicating tile bank (max 768 tiles, VRAM $0000-$2FFF), terrain made from
shaded materials with auto-tiled edges (forest canopies, shore foam, path rims, mountains, bricks, roofs).
OBJ: 8 palettes, 16x32 characters (3 directions x 2 walk frames) built from shape regions with automatic
outline + light-from-top-left shading, 16x16 creatures/props/entrance icons.
BG3: 2bpp cloud-shadow tiles (subtracted from the terrain by colour math on the overworld)."""
import math,struct,zlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def hx(s):return (int(s[0:2],16),int(s[2:4],16),int(s[4:6],16))
BGPAL=[
 # 0 UI / text / title logo
 ['000000','2a3a8c','060a1c','5468b8','b8c8f0','ffffff','f8f8f8','0c1030','ffd75a','b8862a','e8584a','6ad86a','ffe38a','ffb347','e0703a','5a2a1a'],
 # 1 grass / forest (12..15 = BG3 cloud shadows, subtracted)
 ['000000','12230f','1f4a24','2f6b2c','4c8f3a','6fb04a','a6d867','3a2414','6b4426','e2504a','f6d34a','f4f0e6','000000','080808','101010','181814'],
 # 2 water / sand / rock (4,5,7 cycle = shimmer)
 ['000000','0e1d4a','17357a','2459a8','3b7fd0','6fb8f0','f0fbff','a8e4ff','a0743c','d8b06a','f0d79a','b89458','5a5a66','8a8a96','c4c4cc','f0a0a8'],
 # 3 path / mountain / snow caps (11..14 = grass greens for rims)
 ['000000','2a1810','6a4528','9a6a3c','c4945a','e2c08a','4a3448','7a5a6e','a8889a','f6f6ff','c8d0e8','1f4a24','2f6b2c','4c8f3a','6fb04a','e0d8c8'],
 # 4 future: ice / snow / metal / frost trees
 ['000000','141c30','2a4a78','4a7ab0','8ac0e8','9aa8c8','d0daf0','ffffff','2c3040','4c5468','7a849c','b4bccc','1e5a5a','3a8c8a','9ae0d8','f2c230'],
 # 5 town
 ['000000','2a1410','7a2420','b83a2e','e0644a','a08c6c','e6d6b0','fff4d8','4a2e1a','8a5a32','3a5a9a','9ac8f0','5a5a62','8a8a90','3c8a3a','f0c040'],
 # 6 dungeon / ruins / shrine
 ['000000','120c18','2e2638','4a4058','6e6480','9a90aa','30283a','463c52','5e546c','4a7a3a','f08a2a','ffd860','8a6a3a','c09a5a','e6c88a','1a1420'],
 # 7 magic / pads / portal
 ['000000','1a1030','4a2a7a','7a4ab8','b07ae8','e8c8ff','8a6a1a','d0a030','ffe070','3a9a4a','8ae07a','e08a2a','ffc070','3a7ad0','9ad0ff','ffffff']]
OBJPAL=[
 # per-character palettes share one index layout: 1 outline,2 skin,3 skin shade,4 hair,5 hair shade,6 hair light,
 # 7 cloth,8 cloth shade,9 cloth light,10 accent,11 accent shade,12 boots,13 boots shade,14 eye,15 white
 ['000000','1a1020','f2c8a0','c88e6a','6a4a8a','40285a','9a7ac0','3a5ac8','243a88','6a8ae8','f0c040','b08820','4a3a5a','2a2038','201828','ffffff'],  # mage
 ['000000','1a1010','f2c8a0','c88e6a','6a3a1a','40220c','9a6030','c03a30','7a2018','e8705a','b8c0cc','6a7280','5a3a2a','3a2418','201010','ffffff'],  # warrior
 ['000000','101a10','f2c8a0','c88e6a','3a2a1a','221810','6a5030','3a7a3a','224a22','6aa85a','8a6a42','5a4228','3a3020','201810','101410','ffffff'],  # rogue
 ['000000','1a1418','f2c8a0','c88e6a','e8c070','b08840','fff0b0','f0f0f8','b0b4cc','ffffff','f0c040','b08820','8a6a42','5a4228','201828','ffffff'],  # priest
 ['000000','1e1028','f2cca8','c8927a','b07ae8','7a4ab8','e0c0ff','8a3ab8','5a2280','c070e8','f0c040','b08820','5a2a6a','3a1848','2a1838','ffffff'],  # Waterys
 ['000000','1a1010','e8b890','b8805a','2a1a10','140c08','5a3a20','e0702a','a04818','ffa860','3a5ac8','243a88','4a3a2a','2a2018','201010','ffffff'],  # Gamersnacks
 # 6 creatures: dog coats, mossling, bat, crab
 ['000000','1a1018','8a5a32','5a3a1a','c08a52','f4f0e6','c0c0cc','f0c050','b08820','3a8a3a','1f5a24','7ac85a','6a3a8a','e0504a','901e1e','ffffff'],
 # 7 props / icons / shade / drone / intern / dwarf / drazkul
 ['000000','141018','4a2e1a','8a5a32','b83a2e','e6d6b0','6e6480','9a90aa','2f6b2c','7a4ab8','d0a030','4c5468','b4bccc','f2c230','2a2a40','ffffff']]

# palette 0 (fixed, UI): colours 12..15 hold the overworld cloud shadows (BG3 palette 3, subtracted by colour math)
UIPAL=BGPAL[0][:12]+['000000','080808','101010','181814']
def theme_pals(m):
    """BG palettes 1..7 for one map (phase 5: per map / theme)."""
    p=[list(x) for x in BGPAL[1:8]]
    if m['kind']=='title':p[0][12:16]=['ffe38a','ffb347','e0703a','5a2a1a']   # logo gold gradient + outline
    return p
def bgr(c):r,g,b=c;return (r>>3)|((g>>3)<<5)|((b>>3)<<10)
def palbytes(pals):return b''.join(struct.pack('<H',bgr(hx(c))) for p in pals for c in p)
def gfx_H(x,y,s=0):return H(x,y,s)
def H(x,y,s=0):
    """deterministic hash noise 0..1"""
    n=(x*374761393+y*668265263+s*1442695041)&0xffffffff
    n=(n^(n>>13))*1274126177&0xffffffff
    return ((n^(n>>16))&0xffff)/65535.0

# ---------------- tile bank ----------------
class Bank:
    def __init__(self,size=768,base=0):self.tiles=[];self.index={};self.size=size;self.pal=[];self.base=base
    def add(self,px,pal):
        """px: 8x8 list of rows of colour indices (0..15). Returns tile word (id | pal<<10 | flips)."""
        key=tuple(tuple(r) for r in px)
        if (key,pal) in self.index:return self.index[(key,pal)]
        tid=len(self.tiles);assert tid<self.size,'BG tile bank full'
        self.tiles.append(key);self.pal.append(pal);w=(self.base+tid)|(pal<<10);self.index[(key,pal)]=w;return w
    def reserve(self,n):
        start=len(self.tiles)
        for _ in range(n):self.tiles.append(tuple(tuple([0]*8) for _ in range(8)));self.pal.append(0)
        return start
    def put(self,tid,px):self.tiles[tid]=tuple(tuple(r) for r in px)
    def planar(self):
        out=bytearray()
        for t in self.tiles:out+=planar4(t)
        return bytes(out)
def planar4(t):
    b=bytearray()
    for pair in (0,2):
        for y in range(8):
            for bit in (pair,pair+1):b.append(sum(((t[y][x]>>bit)&1)<<(7-x) for x in range(8)))
    return bytes(b)
def planar2(t):
    b=bytearray()
    for y in range(8):
        for bit in (0,1):b.append(sum(((t[y][x]>>bit)&1)<<(7-x) for x in range(8)))
    return bytes(b)
def grid(fn):return [[fn(x,y) for x in range(8)] for y in range(8)]

# ---------------- materials (world pixel coords give seamless textures) ----------------
def grass(X,Y,s=0,dark=False):
    n=H(X,Y,1+s);m=H(X//2,Y//3,7+s)
    c=4 if m>0.45 else 3
    if n>0.86:c=5
    if n>0.965:c=6
    if n<0.08:c=2
    # blades: a light pixel over a dark one
    if H(X,Y,33+s)>0.94 and c in(3,4):c=5
    if dark and c>2:c-=1
    return c
def grass_p3(X,Y):return {2:11,3:12,4:13,5:14,6:14}[grass(X,Y)]
def snow(X,Y):
    n=H(X,Y,5);c=7 if H(X//3,Y//2,9)>0.35 else 6
    if n>0.9:c=6
    if n>0.985:c=4
    if n<0.05:c=5
    return c
def snow_p3(X,Y):return 9 if snow(X,Y)>=7 else 10
def water(X,Y,deep=False):
    n=H(X//2,Y,11);wave=(X+2*(Y//4)+int(3*H(Y//4,0,12)))%11
    c=3 if not deep else 2
    if H(X//4,Y//2,13)>0.6:c+=1
    if wave==0 and H(X//3,Y,14)>0.3:c=5
    if wave==1 and H(X//3,Y,14)>0.55:c=4
    return min(c,5)
def ice(X,Y):
    c=3 if H(X//3,Y//2,21)>0.4 else 2
    if (X+Y)%9==0 and H(X,Y,22)>0.5:c=4
    if H(X,Y,23)>0.97:c=7
    return c
def dirt(X,Y):
    n=H(X,Y,31);c=3 if H(X//2,Y//2,32)>0.35 else 4
    if n>0.9:c=5
    if n<0.1:c=2
    return c
def sand(X,Y):
    n=H(X,Y,41);c=9 if H(X//3,Y//2,42)>0.3 else 10
    if n>0.93:c=10
    if n<0.07:c=8
    if n>0.995:c=15
    return c
def metal(X,Y):
    x=X%8;y=Y%8;c=9
    if y==0:c=10
    if y==7 or x==7:c=8
    if (x,y) in((1,1),(6,1),(1,6),(6,6)):c=11
    if H(X//8,Y//8,51)>0.7 and y==3 and 2<=x<=5:c=8
    return c
def stonefloor(X,Y,sandy=False):
    x=X%8;y=Y%8;c=7
    if y==0 or x==0:c=6
    elif x==1 or y==1:c=8
    if H(X,Y,61)>0.93:c=15 if not sandy else 12
    if sandy:c={6:12,7:13,8:14,15:12}.get(c,13)
    return c
def floor_snowmetal(X,Y):return metal(X,Y)

def mass(X,Y,mask,inside_fn,outside_fn,outline,light,shade,round_=2.6,bump=0.0,seed=0,border=0):
    """A 'mass' cell (forest, mountain, wall...). mask bits: 1=N open,2=E open,4=S open,8=W open (neighbour is not
    the same mass). Pixels near open sides are outside (rounded, with bumps), the boundary gets the outline colour,
    the lit (top/left) rim a light tone, the bottom/right rim a shade tone."""
    x=X%8;y=Y%8
    def dist(x,y):
        d=99.0
        if mask&1:d=min(d,y+0.5)
        if mask&4:d=min(d,7.5-y)
        if mask&8:d=min(d,x+0.5)
        if mask&2:d=min(d,7.5-x)
        # rounded corners where two open sides meet
        for bx,by,cx,cy in((8,1,0,0),(2,1,8,0),(8,4,0,8),(2,4,8,8)):
            if mask&bx and mask&by:
                d=min(d,max(0.0,round_-math.hypot(x+0.5-cx,y+0.5-cy))*-1+round_) if False else d
        return d
    d=dist(x,y)
    edge=border+(bump*H((X//3),(Y//3),70+seed) if bump else 0)
    # corner rounding: cut pixels inside the corner radius
    cut=False
    for bx,by,cx,cy in((8,1,-0.5,-0.5),(2,1,8.5,-0.5),(8,4,-0.5,8.5),(2,4,8.5,8.5)):
        if mask&bx and mask&by and math.hypot(x+0.5-(0 if cx<0 else 8),y+0.5-(0 if cy<0 else 8))<round_:cut=True
    if d<edge or cut:return outside_fn(X,Y)
    near=d<edge+1
    if near:return outline
    c=inside_fn(X,Y)
    if d<edge+2:
        if (mask&1 and y<=edge+1.5) or (mask&8 and x<=edge+1.5):return light
        if (mask&4 and y>=6.5-edge-1) or (mask&2 and x>=6.5-edge-1):return shade
    return c

class Terrain:
    """Builds terrain tiles on demand into a Bank. tile(name, X, Y, mask, ...) -> tile word."""
    def __init__(self,bank):self.b=bank
    def g(self,fn,pal):return self.b.add(grid(fn),pal)
    def cell(self,kind,X,Y,mask=0,under='grass',var=0):
        """X,Y: tile coords (pixel origin X*8,Y*8). mask: open sides (see mass)."""
        b=self
        # Variants, not world positions: a few interior variants per material and one per edge shape, so the bank
        # stays small (textures use a virtual origin per variant; neighbouring variants still read as organic).
        nv=3 if mask==0 else 1
        if kind=='grass':nv=4 if var==0 else 3
        if kind in('water','ice') and mask==0:nv=3
        v=int(gfx_H(X,Y,77)*nv)%nv
        PX=(v*8+16*mask)%256;PY=(v//4)*8+(40 if var else 0)
        if kind in('forest','pine','frost','mountain'):PX=(X%2)*8;PY=(Y%2)*8   # 16x16 motifs aligned to 2x2 blocks
        def at(f):return lambda x,y:f(PX+x,PY+y)
        if kind=='grass':
            def f(x,y):
                X2,Y2=PX+x,PY+y;c=grass(X2,Y2)
                if var==1:  # flowers: small clusters
                    h=H(X,Y,91);cx,cy=2+int(4*H(X,Y,92)),2+int(4*H(X,Y,93))
                    col=[9,10,11][int(3*h)%3]
                    if (x,y)==(cx,cy):return 10 if col!=10 else 9
                    if abs(x-cx)+abs(y-cy)==1:return col
                    if (x,y)==(cx+3,cy+2) and h>0.5:return col
                if var==2:  # tuft
                    if 2<=x<=5 and y in(4,5) and H(X2,Y2,94)>0.3:return 5 if y==4 else 2
                return c
            return b.g(f,1)
        if kind=='snow':
            def f(x,y):
                c=snow(PX+x,PY+y)
                if var==1 and (x+y*3+X)%7==0 and y%2==0:return 5   # footprints / cracks
                return c
            return b.g(f,4)
        if kind=='water':
            def f(x,y):
                c=water(PX+x,PY+y)
                # foam on the land side(s)
                if mask&1 and y<=1+(H(PX+x,0,15)>0.6):return 6 if y==0 else 7
                if mask&4 and y>=6-(H(PX+x,1,15)>0.6):return 6 if y==7 else 7
                if mask&8 and x<=1+(H(0,PY+y,16)>0.6):return 6 if x==0 else 7
                if mask&2 and x>=6-(H(1,PY+y,16)>0.6):return 6 if x==7 else 7
                return c
            return b.g(f,2)
        if kind=='ice':
            def f(x,y):
                c=ice(PX+x,PY+y)
                if mask&1 and y<=1:return 7 if y==0 else 6
                if mask&4 and y>=6:return 7 if y==7 else 6
                if mask&8 and x<=1:return 7 if x==0 else 6
                if mask&2 and x>=6:return 7 if x==7 else 6
                return c
            return b.g(f,4)
        if kind=='path':
            out=(lambda X2,Y2:snow_p3(X2,Y2)) if under=='snow' else grass_p3
            def f(x,y):
                X2,Y2=PX+x,PY+y
                return mass(X2,Y2,mask,dirt,out,1 if under!='snow' else 2,4,2,round_=2.2,bump=1.2,seed=3)
            return b.g(f,3)
        if kind=='metalroad':
            def f(x,y):return mass(PX+x,PY+y,mask,metal,snow,1,10,8,round_=1.5,bump=0.8,seed=4)
            return b.g(f,4)
        if kind=='sand':return b.g(at(sand),2)
        if kind=='forest':   # Present oaks
            return b.g(self._canopy(PX,PY,mask,under,leafs=(2,3,4,5,6),out_pal=1,trunk=(7,8)),1)
        if kind=='pine':
            return b.g(self._canopy(PX,PY,mask,under,leafs=(1,2,3,4,5),out_pal=1,trunk=(7,8),pine=True),1)
        if kind=='frost':   # frozen round crowns with snow on top, over snow
            return b.g(self._canopy(PX,PY,mask,'snow',leafs=(1,12,13,14,7),out_pal=4,trunk=(8,9)),4)
        if kind=='mountain':
            snowy=under=='snow'
            out=(lambda a,b2:snow_p3(a,b2)) if snowy else grass_p3
            def rock(X2,Y2):
                x=X2%16;y=Y2%16;half=(y+1)/2.0+0.6
                dx=x+0.5-8
                if abs(dx)<half:            # a peak
                    if abs(abs(dx)-half)<0.8:return 1
                    if y<4+int(2*H(X2//2,0,103)):return 9 if dx<0.5 else 10   # snow tip
                    if dx<-0.5:return 8 if H(X2,Y2,104)>0.25 else 7
                    if dx<1:return 7
                    return 6 if H(X2,Y2,105)>0.2 else 1
                return 6 if H(X2//2,Y2//2,106)>0.3 else 7      # gap between peaks: far rock
            def f(x,y):return mass(PX+x,PY+y,mask,rock,out,1,8,6,round_=3.0,bump=1.2,seed=6)
            return b.g(f,3)
        if kind=='roof':
            def f(x,y):
                c=3 if (y%3)!=2 else 2
                if (x+(y//3)*4)%8==0 and y%3!=2:c=2
                if mask&1 and y==0:c=4
                if mask&1 and y==1:c=4 if x%2 else 3
                if mask&4 and y==7:c=1
                if mask&8 and x==0:c=1
                if mask&2 and x==7:c=1
                return c
            return b.g(f,5)
        if kind=='wall':
            def f(x,y):
                c=6
                if y==0:c=5
                if x in(0,7):c=5
                win=var%2==0
                if win and 2<=x<=5 and 2<=y<=5:
                    c=10 if (x,y) not in((2,2),(3,2),(2,3)) else 11
                    if x in(2,5) or y in(2,5):c=8
                if y==7:c=12
                return c
            return b.g(f,5)
        if kind=='door':
            def f(x,y):
                if x in(0,7):return 5
                if y==0:return 8
                c=9 if (x%3)!=0 else 8
                if (x,y)==(5,4):c=15
                if y==7:c=8
                return c
            return b.g(f,5)
        if kind=='stonewall':   # dungeon / ruins walls: top face when the cell below is wall, bricks when it is open
            sandy=var==1
            def f(x,y):
                X2,Y2=PX+x,PY+y
                if mask&4:   # front face: bricks
                    row=(Y2//4);xo=4 if row%2 else 0
                    c=3
                    if Y2%4==0:c=1 if not sandy else 12
                    elif (X2+xo)%8==0:c=2
                    elif Y2%4==1:c=4
                    if sandy:c={1:12,2:12,3:13,4:14}.get(c,13)
                    if y==7:c=1
                    return c
                c=4 if H(X2//2,Y2//2,111)>0.5 else 5
                if sandy:c=13 if c==4 else 14
                if mask&1 and y==0:c=2 if not sandy else 12
                if mask&8 and x==0:c=2 if not sandy else 12
                if mask&2 and x==7:c=2 if not sandy else 12
                return c
            return b.g(f,6)
        if kind=='metalwall':   # Snowstorm's walls/fences: metal plates, a warning stripe on the front face
            def f(x,y):
                X2,Y2=PX+x,PY+y
                if mask&4:
                    c=9 if (X2//4)%2 else 10
                    if y in(5,6):c=15 if ((X2+y)//2)%2 else 8
                    if y==0:c=11
                    if y==7:c=1
                    return c
                c=metal(X2,Y2)
                if mask&1 and y==0:c=1
                if mask&8 and x==0:c=8
                if mask&2 and x==7:c=8
                return c
            return b.g(f,4)
        if kind=='floor':return b.g(lambda x,y:stonefloor(PX+x,PY+y,var==1),6)
        if kind=='pillar':
            frozen=var==1
            def f(x,y):
                if x in(0,7):return 0 if False else (1 if not frozen else 1)
                c=[2,3,4,5,4,3][min(x-1,5)] if not frozen else [3,4,6,7,6,4][min(x-1,5)]
                if y in(0,1):c=5 if not frozen else 7
                if y==7:c=1 if not frozen else 2
                return c
            # background behind the pillar: floor
            def g2(x,y):
                if x in(0,7):return stonefloor(PX+x,PY+y) if not frozen else snow(PX+x,PY+y)
                return f(x,y)
            return b.g(g2,6 if not frozen else 4)
        if kind=='fence':
            def f(x,y):
                c=grass(PX+x,PY+y)
                if 3<=x<=4 and y>=1:c=8 if x==3 else 7
                if y in(3,6):c=8
                if y==4 and x in range(8):c=7 if False else c
                return c
            return b.g(f,1)
        if kind=='vines':
            def f(x,y):
                n=H(PX+x,PY+y,121);c=3 if n>0.5 else 2
                if (x+y)%4==0:c=4
                if n>0.9:c=9
                if (x*3+y)%7==0:c=1
                return c
            return b.g(f,1)
        if kind=='altar':
            def f(x,y):
                c=4 if y<3 else 3
                if y==0 or x in(0,7):c=1
                if y==7:c=2
                if y==1 and 2<=x<=5:c=11
                if y==2 and 3<=x<=4:c=10
                return c
            return b.g(f,6)
        if kind=='wood':   # tea house floor: planks (town palette)
            def f(x,y):
                X2,Y2=PX+x,PY+y
                row=Y2//8
                c=9 if H((X2+row*11)//16,row,141)>0.3 else 8          # one tone per plank
                if Y2%8==7:c=1                                         # gap between plank rows
                elif (X2+row*11)%16==0:c=1                             # plank ends
                elif Y2%8==0:c=6 if c==9 else 9                        # lit top edge
                return c
            return b.g(f,5)
        if kind=='counter':
            def f(x,y):
                if y<3:return 6 if y==0 else 9
                if y==3:return 1
                return 8 if (x%4) else 1
            return b.g(f,5)
        if kind=='ladder':   # hole in the floor with a ladder going down (dungeon palette)
            def f(x,y):
                if x in(0,7) or y==0:return 3
                if x in(1,6):return 13 if y%2 else 12
                if y%3==1:return 14
                return 1
            return b.g(f,6)
        if kind=='pad':  # 'a','b','c' time pads, 'X' exit, 'Q' portal door
            col={'a':(9,10),'b':(11,12),'c':(13,14),'X':(7,8),'Q':(3,5)}[var]
            def f(x,y):
                d=math.hypot(x-3.5,y-3.5)
                if var=='X':
                    if d>3.6:return 2
                    if (x in(3,4) and 1<=y<=6) or (y==3 and 1<=x<=6) or (y==2 and 2<=x<=5):return col[1] if y<3 else col[0]
                    return 3 if d<2.6 else 2
                if var=='Q':
                    if d>3.7:return 1
                    a=math.atan2(y-3.5,x-3.5)+d*0.9
                    return [2,3,4,5][int((a%(math.pi/2))/(math.pi/8))%4] if d>0.8 else 15
                if d>3.7:return 1
                if d>2.8:return col[0]
                if d>1.9:return 15 if H(x,y,var.__hash__()%7)>0.6 else col[1]
                return col[1] if d<1 else col[0]
            return b.g(f,7)
        raise KeyError(kind)
    def _canopy(self,PX,PY,mask,under,leafs,out_pal,trunk,pine=False):
        o,d,m,l,h=leafs
        out=grass if under!='snow' else snow
        def leaf(X2,Y2):
            x=X2%16;y=Y2%16
            if pine:   # stacked triangular tiers
                tier=y%6;half=1.5+tier*1.1;dx=abs(x+0.5-8)
                if dx>half:return o if dx<half+1 else d
                if tier==5:return d
                return l if x<7 and tier<3 else (m if x<9 else d)
            dx=x+0.5-8;dy=y+0.5-7.5;r=math.hypot(dx,dy)
            if r>7.4:return o if r<8.2 else d          # dark gap between crowns
            t=-(dx+dy)/(1.4142*7.4)                    # light from top-left
            n=H(X2//2,Y2//2,134)
            if t>0.55:return h if n>0.4 else l
            if t>0.15:return l if n>0.35 else m
            if t>-0.35:return m if n>0.25 else d
            return d
        def f(x,y):
            X2,Y2=PX+x,PY+y
            c=mass(X2,Y2,mask,leaf,out,o,h if not pine else l,d,round_=3.4,bump=1.0,seed=7)
            if mask&4 and (Y2%16)>=8 and y>=5:   # trunks under the bottom crowns, with a soft shadow
                xx=X2%16
                if 6<=xx<=9 and c not in leafs[:0]:
                    return trunk[1] if xx<=7 else trunk[0]
            return c
        return f

# ---------------- fonts / UI / logo ----------------
FONT={
'A':'0E11111F111111','B':'1E11111E11111E','C':'0F10101010100F','D':'1E11111111111E','E':'1F10101E10101F','F':'1F10101E101010','G':'0F10101311110F','H':'1111111F111111','I':'0E04040404040E','J':'0702020212120C','K':'11121418141211','L':'1010101010101F','M':'111B1515111111','N':'11191513111111','O':'0E11111111110E','P':'1E11111E101010','Q':'0E11111115120D','R':'1E11111E141211','S':'0F10100E01011E','T':'1F040404040404','U':'1111111111110E','V':'11111111110A04','W':'11111115151B11','X':'11110A040A1111','Y':'11110A04040404','Z':'1F01020408101F',
'0':'0E11131519110E','1':'040C040404040E','2':'0E11010204081F','3':'1E01010601011E','4':'02060A121F0202','5':'1F101E0101110E','6':'0E10101E11110E','7':'1F010204080808','8':'0E11110E11110E','9':'0E11110F01010E',
'.':'00000000000C0C',',':'000000000C0C08',':':'000C0C000C0C00',';':'000C0C000C0C08','!':'04040404040004','?':'0E110102040004','-':'0000001F000000','+':'0004041F040400','/':'01010204081010','>':'10080402040810','<':'01020408040201','=':'00001F001F0000','(':'02040808080402',')':'08040202020408',"'":'04040400000000','%':'19190204081313','_':'0000000000001F','[':'0E08080808080E',']':'0E02020202020E','*':'00150E1F0E1500','#':'0A1F0A0A1F0A00','|':'04040404040404',' ':'00000000000000','"':'0A0A0A00000000','&':'0C12140812150D'}
LOWER={'a':'00,00,0E,01,0F,11,0F','b':'10,10,1E,11,11,11,1E','c':'00,00,0E,10,10,11,0E','d':'01,01,0F,11,11,11,0F',
'e':'00,00,0E,11,1F,10,0E','f':'06,08,1E,08,08,08,08','g':'00,0F,11,11,0F,01,0E','h':'10,10,1E,11,11,11,11',
'i':'04,00,0C,04,04,04,0E','j':'02,00,06,02,02,12,0C','k':'10,10,12,14,18,14,12','l':'0C,04,04,04,04,04,0E',
'm':'00,00,1A,15,15,15,15','n':'00,00,1E,11,11,11,11','o':'00,00,0E,11,11,11,0E','p':'00,00,1E,11,11,1E,10',
'q':'00,00,0F,11,11,0F,01','r':'00,00,16,18,10,10,10','s':'00,00,0F,10,0E,01,1E','t':'08,08,1E,08,08,09,06',
'u':'00,00,11,11,11,11,0F','v':'00,00,11,11,11,0A,04','w':'00,00,11,11,15,15,0A','x':'00,00,11,0A,04,0A,11',
'y':'00,00,11,11,0F,01,0E','z':'00,00,1F,02,04,08,1F'}
for _k,_v in LOWER.items():FONT[_k]=_v.replace(',','')
def glyph(ch,bg):
    bits=FONT.get(ch,FONT[' ']);px=[[bg]*8 for _ in range(8)]
    for yy in range(7):
        v=int(bits[yy*2:yy*2+2],16)
        for xx in range(5):
            if v&(16>>xx):
                px[yy][xx+1]=6
                if yy+1<8 and px[yy+1][xx+2]!=6:px[yy+1][xx+2]=7   # drop shadow
    for yy in range(7):
        v=int(bits[yy*2:yy*2+2],16)
        for xx in range(5):
            if v&(16>>xx):px[yy][xx+1]=6
    return px
UI={}  # name -> tile id
def build_fixed(bank):
    """Fixed BG tiles (phase 5): 0..95 small font over the backdrop (clear), 96..191 small font on the panel fill
    (colour 1, HDMA gradient), then the window pieces, the 8x16 dialogue font (BIG0 + (c-32)*2 top, +1 bottom) and the
    gold name-tag capitals (GOLD0 + c-32 for c 32..95). tools/font.py has the hand-drawn glyphs."""
    import font
    def addt(px):bank.tiles.append(tuple(tuple(r) for r in px));bank.pal.append(0);return len(bank.tiles)-1
    for c in range(32,128):addt(font.small_glyph(chr(c),bg=0))
    for c in range(32,128):addt(font.small_glyph(chr(c),bg=1))
    def piece(name,fn):UI[name]=addt([[fn(x,y) for x in range(8)] for y in range(8)])
    # classic window frame: 1-px dark rim, 2-px light border (white + pale blue), 1-px dark inner line, rounded corners
    def frame(x,y,t,b,l,r):
        X=x+0.5;Y=y+0.5;R=5.0;d=99.0
        if l:d=min(d,X)
        if r:d=min(d,8-X)
        if t:d=min(d,Y)
        if b:d=min(d,8-Y)
        if (l or r) and (t or b):    # corner piece: round the outer corner
            cx=R if l else 8-R;cy=R if t else 8-R
            if ((l and X<cx) or (r and X>cx)) and ((t and Y<cy) or (b and Y>cy)):d=R-math.hypot(X-cx,Y-cy)
        if d<0:return 0
        if d<1:return 2
        if d<2:return 5
        if d<3:return 4
        if d<4:return 7
        return 1
    for name,(t,b,l,r) in {'tl':(1,0,1,0),'t':(1,0,0,0),'tr':(1,0,0,1),'l':(0,0,1,0),'f':(0,0,0,0),'r':(0,0,0,1),'bl':(0,1,1,0),'b':(0,1,0,0),'br':(0,1,0,1)}.items():
        piece(name,lambda x,y,t=t,b=b,l=l,r=r:frame(x,y,t,b,l,r))
    piece('solid',lambda x,y:1)
    def arrow(x,y,down=False):
        if down:x,y=y,x
        inside=x>=1 and abs(y-3.5)<=(x-0.5)/1.6 and x<=6
        edge=x>=0 and abs(y-3.5)<=(x+0.5)/1.6 and x<=7
        return 8 if inside and abs(y-3.5)<(x-1)/1.6 else (9 if inside else (7 if edge else 1))
    piece('cursor',lambda x,y:{1:0}.get(arrow(7-x,y),arrow(7-x,y)))   # gold arrow pointing right, clear background
    piece('next',lambda x,y:arrow(7-y,x))                                 # small arrow pointing down on the panel
    def arrow16(x,y):   # 8x16 cursor for the 16-px rows: gold arrow centred on the text line
        yy=y-2.0;inside=x>=1 and abs(yy-5.5)<=(x-0.5)/1.3 and x<=6
        edge=x>=0 and abs(yy-5.5)<=(x+0.5)/1.3 and x<=7
        return 8 if inside and abs(yy-5.5)<(x-1)/1.3 else (9 if inside else (7 if edge else 1))
    piece('bcur_t',lambda x,y:arrow16(7-x,y));piece('bcur_b',lambda x,y:arrow16(7-x,y+8))
    UI['big0']=len(bank.tiles)
    for c in range(32,128):
        g=font.big_glyph(chr(c));addt(g[:8]);addt(g[8:])
    UI['gold0']=len(bank.tiles)
    for c in range(32,96):addt(font.small_glyph(chr(c),fg=8,shadow=7,bg=1))
    return UI

def logo(bank,text,scale,h,yo):
    """Big title text in gradient gold with a dark outline; returns 32 x (h/8) map of tile words (dedup)."""
    W=256;img=[[0]*W for _ in range(h)];step=6*scale+scale;x0=(W-len(text)*step)//2
    for i,ch in enumerate(text):
        bits=FONT[ch]
        for yy in range(7):
            v=int(bits[yy*2:yy*2+2],16)
            for xx in range(5):
                if v&(16>>xx):
                    for sy in range(scale):
                        for sx in range(scale):
                            y=yo+yy*scale+sy;x=x0+i*step+xx*scale+sx
                            if 0<=y<h:img[y][x]=12+min(2,(yy*scale+sy)*3//(7*scale))   # title set palette 7
    out=[[0]*W for _ in range(h)]
    for y in range(h):
        for x in range(W):
            if img[y][x]:out[y][x]=img[y][x]
            elif any(0<=y+dy<h and 0<=x+dx<W and img[y+dy][x+dx] for dx,dy in((1,0),(-1,0),(0,1),(0,-1),(1,1))):out[y][x]=15
    m=[]
    for ty in range(h//8):
        row=[]
        for tx in range(32):
            px=[[out[ty*8+y][tx*8+x] for x in range(8)] for y in range(8)]
            row.append(0 if not any(any(r) for r in px) else bank.add(px,7))   # title set palette 7 = logo gold
        m.append(row)
    return m

def clouds():
    """BG3 2bpp: a 32x32 map of soft cloud-shadow blobs (BG3 palette 3 -> CGRAM 12..15 = BG palette 0 colours 12..15)."""
    tiles=[tuple(tuple([0]*8) for _ in range(8))];idx={tiles[0]:0};mp=[]
    blobs=[(40,40,26,14),(150,70,34,16),(90,150,30,12),(210,180,28,13),(20,200,22,10)]
    def val(X,Y):
        v=0.0
        for cx,cy,rx,ry in blobs:
            for ox in(-256,0,256):
                for oy in(-256,0,256):
                    d=((X-cx-ox)/rx)**2+((Y-cy-oy)/ry)**2;v=max(v,1-d)
        if v<=0:return 0
        n=v+0.25*(H(X//2,Y//2,141)-0.5)
        return 3 if n>0.55 else 2 if n>0.25 else (1 if n>0.05 and (X+Y)%2==0 else 0)
    for ty in range(32):
        for tx in range(32):
            t=tuple(tuple(val(tx*8+x,ty*8+y) for x in range(8)) for y in range(8))
            if t not in idx:idx[t]=len(tiles);tiles.append(t)
            mp.append(idx[t]|(3<<10))
    assert len(tiles)<=128,len(tiles)
    return b''.join(planar2(t) for t in tiles),struct.pack('<%dH'%len(mp),*mp)

# ---------------- sprites ----------------
class Canvas:
    def __init__(self,w,h):self.w=w;self.h=h;self.r=[[0]*w for _ in range(h)];self.c=[[0]*w for _ in range(h)]
    def ell(self,cx,cy,rx,ry,reg):
        for y in range(self.h):
            for x in range(self.w):
                if ((x+0.5-cx)/rx)**2+((y+0.5-cy)/ry)**2<=1:self.r[y][x]=reg
    def rect(self,x,y,w,h,reg):
        for yy in range(max(0,y),min(self.h,y+h)):
            for xx in range(max(0,x),min(self.w,x+w)):self.r[yy][xx]=reg
    def dot(self,x,y,reg):
        if 0<=x<self.w and 0<=y<self.h:self.r[y][x]=reg
    def poly(self,rows,x0=0,y0=0):
        """rows: list of (y, x_from, x_to, reg)"""
        for y,a,b,reg in rows:
            for x in range(a,b+1):self.dot(x0+x,y0+y,reg)
    def shade(self,tones,outline=1,keep=(),volume=True):
        """tones: reg -> (light, main, shade). Outline on the silhouette; light on edges facing up/left, shade on
        edges facing down/right; volume=True also shades the right third of each horizontal run of a region
        (phase 5: rounder, more 16-bit looking forms)."""
        w,h=self.w,self.h;out=[[0]*w for _ in range(h)]
        for y in range(h):
            x=0
            while x<w:
                r=self.r[y][x]
                if not r:x+=1;continue
                x1=x
                while x1<w and self.r[y][x1]==r:x1+=1
                run=x1-x
                for xx in range(x,x1):
                    if r in keep:out[y][xx]=tones[r][1];continue
                    def nb(dx,dy):
                        a,b=xx+dx,y+dy
                        return self.r[b][a] if 0<=a<w and 0<=b<h else 0
                    if 0 in(nb(1,0),nb(-1,0),nb(0,1),nb(0,-1)):out[y][xx]=outline;continue
                    lt,mn,sh=tones[r]
                    c=mn
                    if volume and run>=4 and xx>=x+run-max(1,run//3):c=sh
                    if nb(0,-1)!=r or nb(-1,0)!=r:c=lt if c==mn else c
                    if nb(0,1)!=r or nb(1,0)!=r:c=sh
                    out[y][xx]=c
                x=x1
        self.c=out;return self
    def put(self,x,y,col):
        if 0<=x<self.w and 0<=y<self.h:self.c[y][x]=col

# region ids for characters
SK,HA,CL,AC,BO,EY,ML,AR,TR=1,2,3,4,5,6,7,8,9
TONES={SK:(2,2,3),HA:(6,4,5),CL:(9,7,8),AC:(10,10,11),BO:(12,12,13),EY:(14,14,14),ML:(15,15,15),AR:(9,7,8),TR:(10,10,11)}
def character(kind,facing,frame):
    """16x32 chibi character: big head (rows 1-14), body (15-26), legs/boots (25-31). kind: mage, warrior, rogue,
    priest, waterys, gamer. facing: down, up, side (faces left; right = h-flip). frame 0/1 = walk step."""
    c=Canvas(16,32);robe=kind in('mage','priest','waterys','meril','mabel','akhir','tilly','rowan','moss','ysolde');big=kind in('gamer','smith','deified','tuck','brindleold','wade','bram')
    side=facing=='side';up=facing=='up';f=frame
    hx0=7.5 if side else 8.0
    # long hair behind the body (Waterys)
    if kind=='waterys':
        if side:c.rect(8,7,6,15,HA)
        else:c.rect(2,8,12,14 if not up else 16,HA);c.poly([(22+i,3+i//2,12-i//2,HA) for i in range(3)] if up else [])
    # legs + boots
    if not robe:
        if side:
            a,b=[(6,8),(5,9)][f]
            c.rect(a,25,3,4,CL);c.rect(b,25,3,4,AR);c.rect(a-1,28,4,3,BO);c.rect(b-1,28,4,3,BO)
        else:
            l,r=(1,0) if f else (0,1)
            c.rect(5,25,3,3+l,CL);c.rect(9,25,3,3+r,CL);c.rect(4,27+l,4,3,BO);c.rect(9,27+r,4,3,BO)
    # body
    if robe:
        c.poly([(y,max(2,5-(y-15)//4),min(13,10+(y-15)//4),CL) for y in range(15,30)])
        c.rect(4 if not side else 5,15,8 if not side else 6,1,TR)
        if not side:c.rect(7,16,2,13,TR)                      # trim down the front
        if side:c.rect(5+f,29,4,2,BO)
        else:c.rect(5-f,29,3,2,BO);c.rect(8+f,29,3,2,BO)
    else:
        w0,w1=(3,12) if big else (4,11)
        if side:w0,w1=(5,10) if not big else (4,11)
        c.rect(w0,15,w1-w0+1,10,CL)
        c.rect(w0,23,w1-w0+1,2,AC)                             # belt
        if not side and not up:c.rect(7,23,2,2,TR)             # buckle
    # arms (own region so they separate from the body), hands
    sw=f if not up else 0
    if side:
        c.rect(7-sw,16,3,7,AR);c.rect(7-sw,22,3,2,SK)
    else:
        a0,a1=(1,13) if big else (2,12)
        c.rect(a0,16+sw,2+big,7,AR);c.rect(a1,16+(1-sw),2+big,7,AR)
        c.rect(a0,22+sw,2+big,2,SK);c.rect(a1,22+(1-sw),2+big,2,SK)
    # head and hair
    c.ell(hx0,9.0,6.6,6.2,SK)
    if up:c.ell(hx0,8.6,6.8,6.4,HA)
    else:
        c.ell(hx0,6.2,6.9,4.4,HA)
        if side:c.rect(int(hx0)+1,5,6,7,HA);c.rect(int(hx0)+5,11,2,3,HA)
        else:c.rect(1,6,3,6,HA);c.rect(12,6,3,6,HA);c.rect(5,8,6,1,HA)   # side locks + bangs
    # headgear
    if kind=='mage':
        # tall pointed hat with a bent tip and a wide brim
        c.poly([(0,10,12,AC),(1,9,11,AC),(2,7,10,AC),(3,6,10,AC),(4,5,11,AC)])
        c.rect(0,5,16,2,AC);c.rect(4,4,8,1,TR)
    if kind=='warrior':
        c.ell(hx0,5.2,7.0,4.0,AC);c.rect(1,6,14,2,AC)
        if not up and not side:c.rect(7,6,2,5,AC)              # nose guard
        if not side:c.rect(1,15,3,3,AC);c.rect(12,15,3,3,AC)   # pauldrons
    if kind=='rogue':
        c.ell(hx0,7.6,7.4,6.6,CL)
        if not up:c.ell(hx0,10.0,4.8,3.8,SK);c.rect(4 if not side else 2,12,8,3,CL)   # face + scarf
    if kind=='priest':c.rect(3,3,10,1,TR);c.dot(8,2,TR)
    if kind=='gamer':c.rect(1,5,14,2,AC);c.dot(14,7,AC);c.dot(15,8,AC)
    if kind=='waterys' and not up:c.rect(3,3,10,1,TR);c.dot(8,2,TR)
    # phase 4 NPCs (placeholder looks, [AUDREY DECIDES] for Akhir / Deified / Meril)
    if kind=='meril':c.ell(hx0,2.6,3.2,2.4,HA);c.rect(4,18,8,10,AC)                       # hair bun, apron
    if kind=='mabel':c.rect(2,4,12,2,AC);c.rect(4,18,8,10,AC)                             # head scarf, apron
    if kind=='akhir':c.ell(hx0,7.2,7.6,6.8,CL);c.ell(hx0,10.2,4.8,3.8,SK);c.rect(7,16,2,13,TR)   # hood, sash
    if kind=='deified':c.ell(hx0,5.0,7.2,4.2,AC);c.rect(1,6,14,2,AC);c.rect(7,0,2,3,TR);c.rect(1,15,3,3,AC);c.rect(12,15,3,3,AC)  # helm, plume, pauldrons
    if kind=='tuck':c.ell(hx0,5.0,7.0,3.8,AC);c.rect(1,6,14,1,AC);c.rect(7,2,2,2,TR);c.ell(hx0,13.4,4.6,2.6,HA)   # miner helmet + lamp, beard
    if kind=='smith':c.rect(3,17,10,9,AC);c.rect(2,5,12,1,HA)                             # leather apron
    if kind=='pip':c.ell(hx0,4.0,4.0,2.6,AC)                                              # little cap
    # phase 6: the Future townsfolk (original placeholders [AUDREY DECIDES] looks)
    if kind=='pipold':c.ell(hx0,4.4,7.0,3.4,AC);c.rect(1,5,14,1,TR);c.rect(3,14,10,3,AC);c.rect(10,16,2,6,AC)   # beanie, long scarf
    if kind=='nell':c.rect(1,5,14,2,TR);c.dot(5,5,EY);c.dot(10,5,EY);c.rect(2,15,12,2,AC);c.rect(4,18,8,1,AC)    # goggles, parka trim
    if kind=='brindleold':c.rect(3,17,10,9,AC);c.rect(2,5,12,1,HA);c.ell(hx0,13.6,5.0,3.0,HA)                 # apron, white beard
    if kind=='dot':c.ell(hx0,4.4,6.8,3.0,AC);c.ell(hx0,1.2,1.8,1.6,TR);c.rect(2,15,12,3,AC)                  # pompom hat, puffy coat
    if kind=='gus':
        c.ell(hx0,7.4,7.6,6.8,CL)                                                                              # hoodie
        if not up:c.ell(hx0,10.2,5.0,3.8,SK)
        if not side and not up:c.rect(7,18,3,3,TR)                                                            # badge logo
    if kind=='tilly':c.rect(2,4,12,2,AC);c.rect(4,18,8,10,AC);c.rect(5,3,6,1,TR)                              # head scarf, apron
    if kind=='wade':c.ell(hx0,4.6,7.6,3.2,AC);c.rect(0,6,16,1,AC);c.ell(hx0,13.4,4.8,2.8,HA)                  # rain hat, beard
    # phase 7: the Past villagers (original placeholders [AUDREY DECIDES] looks)
    if kind=='rowan':c.ell(hx0,13.8,5.2,3.6,HA);c.rect(7,16,2,13,TR);c.rect(14 if not side else 2,8,1,22,AC)   # long beard, sash, staff
    if kind=='fenna':c.rect(2,4,12,2,AC);c.rect(3,18,10,2,TR);c.rect(4,20,8,6,AC)                            # head scarf, belt, apron
    if kind=='moss':c.ell(hx0,7.0,7.6,6.8,AC);c.ell(hx0,10.2,4.8,3.8,SK) if not up else None;c.rect(3,15,10,3,AC)   # shawl over the head
    if kind=='bram':c.ell(hx0,2.6,5.0,2.8,ML);c.rect(4,3,8,3,ML);c.rect(3,17,10,9,ML)                         # chef hat, white apron
    if kind=='wren':c.rect(3,3,10,1,TR);c.dot(4,3,AC);c.dot(8,2,AC);c.dot(12,3,AC)                              # a flower crown
    if kind=='tamsin':c.ell(hx0,4.4,7.0,3.0,AC);c.rect(1 if not side else 0,5,8,1,AC);c.rect(4,15,8,8,TR)      # flat cap, work vest
    if kind=='ysolde':c.rect(3,3,10,1,TR);c.ell(hx0,1.2,2.4,1.6,TR);c.rect(7,16,2,13,TR)                       # sun circlet, sash
    c.shade(TONES)
    # hair shine: a short light arc on the crown (facing the viewer or sideways)
    if kind not in('rogue','akhir','warrior','deified','tuck','mage') or up:
        for (x,y) in((5,3),(6,3),(7,3),(4,4),(5,4)) if not side else ((7,3),(8,3),(9,3),(8,4)):
            if c.r[y][x]==HA and c.c[y][x] not in(1,0):c.c[y][x]=6
    # faces: 2x3 eyes with a white highlight, soft blush, small mouth
    if not up:
        if side:
            c.put(3,9,14);c.put(3,10,14);c.put(3,11,14);c.put(4,10,15);c.put(4,9,14);c.put(2,12,3);c.put(5,12,3)
        else:
            for ex in(5,9):
                for yy in(9,10,11):c.put(ex,yy,14);c.put(ex+1,yy,14)
                c.put(ex,9,15)
            if kind not in('rogue','tuck','akhir','brindleold','wade','rowan'):
                c.put(4,12,3);c.put(11,12,3)          # blush
                c.put(7,13,3);c.put(8,13,3)           # mouth
    if kind in('pip','dot','wren'):   # a kid: shorter body (drop three body rows, shift the head down)
        g=c.c;c.c=[[0]*16 for _ in range(3)]+g[0:16]+g[19:32]
    return c.c

def small(kind,frame):
    """16x16 creatures / props / icons."""
    c=Canvas(16,16)
    if kind.startswith('dog'):
        col={'dog0':(4,2,3),'dog1':(5,5,6),'dog2':(7,7,8)}[kind]
        T={1:col,2:(15,14,14),3:(1,1,1)}
        o=frame
        c.ell(7,9,5.5,3.5,1);c.ell(12,6,3.2,3,1);c.rect(12,2,2,3,1);c.rect(1,6,3,2,1)
        c.rect(3,11,2,4-o,1);c.rect(9,11,2,3+o,1);c.rect(12,8,4,2,1)
        c.shade({1:(col[0],col[0],col[2])},outline=1)
        c.put(13,5,14 if False else 1);c.put(15,8,1)
        return c.c
    if kind=='mossling':
        c.ell(8,10,6.5,5,1);c.ell(8,5,4,3,2);c.dot(5,3,2);c.dot(11,3,2)
        c.shade({1:(11,9,10),2:(11,9,10)});c.put(6,9,15);c.put(10,9,15);c.put(6,10,1);c.put(10,10,1);c.put(8,12,10)
        if frame:c.put(4,14,10);c.put(12,14,10)
        return c.c
    if kind=='bat':
        c.ell(8,8,3.5,3.5,1);w=[0,2][frame]
        c.poly([(6-w,1,6,2),(7-w,0,7,2),(8,1,6,2),(9,2,5,2)]);c.poly([(6-w,9,14,2),(7-w,8,15,2),(8,9,14,2),(9,10,13,2)])
        c.rect(6,4,1,2,1);c.rect(9,4,1,2,1)
        c.shade({1:(12,12,1),2:(12,12,1)},outline=1);c.put(7,8,13);c.put(9,8,13);c.put(8,10,15)
        return c.c
    if kind=='crab':
        c.ell(8,10,6,3.5,1);c.ell(3,5,2.2,2,2);c.ell(13,5,2.2,2,2);c.rect(3,7,1,2,1);c.rect(12,7,1,2,1)
        for lx in(3,6,9,12):c.rect(lx,13,1,2+(frame if lx%2 else 1-frame),1)
        c.shade({1:(13,13,14),2:(13,13,14)});c.put(6,8,15);c.put(10,8,15);c.put(6,9,1);c.put(10,9,1)
        return c.c
    if kind=='shade':
        c.poly([(y,6-y//3,9+y//3,1) for y in range(1,15)]);c.ell(8,4,3.5,3.5,1)
        c.shade({1:(9,14,1)},outline=1);c.put(6,5,13);c.put(9,5,13)
        if frame:c.put(4,14,0);c.put(11,14,0)
        return c.c
    if kind=='drone':
        c.ell(8,9,5,4,1);c.rect(1,3,6,1,2);c.rect(9,3,6,1,2);c.rect(7,2,2,3,2)
        if frame:c.rect(0,3,7,1,2);c.rect(9,3,7,1,2)
        c.shade({1:(12,11,11),2:(12,12,11)},outline=1);c.put(7,9,15);c.put(8,9,13);c.put(5,12,13);c.put(10,12,13)
        return c.c
    if kind=='intern':
        c.ell(8,4,3.5,3.5,1);c.rect(4,7,8,6,2);c.rect(5,13,2,3-frame,3);c.rect(9,13,2,2+frame,3);c.rect(12,8,2,3,4)
        c.shade({1:(5,5,7),2:(14,14,1),3:(1,1,1),4:(5,5,7)},outline=1);c.put(7,4,1);c.put(9,4,1);c.rect(7,8,2,4,4)
        c.c[8][7]=15;c.c[9][7]=13;c.c[9][8]=13
        return c.c
    if kind=='dwarf':
        c.ell(8,6,4,4,1);c.rect(4,8,8,6,2);c.ell(8,10,4,3,3);c.rect(4,14,3,2,4);c.rect(9,14,3,2,4)
        c.shade({1:(5,5,7),2:(4,4,1),3:(3,3,2),4:(2,2,1)},outline=1);c.put(6,6,1);c.put(9,6,1)
        return c.c
    if kind in('draz0','draz1'):
        cl=(11,11,1) if kind=='draz0' else (9,9,1)
        c.poly([(y,5-y//4,10+y//4,1) for y in range(2,16)]);c.ell(8,4,3.5,3.5,1)
        c.shade({1:cl},outline=1);c.rect(6,3,4,3,0)
        for (x,y) in((6,3),(7,3),(8,3),(9,3),(6,4),(9,4),(6,5),(7,5),(8,5),(9,5),(7,4),(8,4)):c.c[y][x]=1
        c.put(7,4,13 if kind=='draz0' else 15);c.put(9,4,13 if kind=='draz0' else 15)
        return c.c
    if kind=='sign':
        c.rect(2,2,12,7,1);c.rect(7,9,2,6,2)
        c.shade({1:(10,3,2),2:(3,3,2)},outline=1)
        for x in range(4,12,2):c.put(x,5,2)
        return c.c
    if kind=='sparkle':
        f=frame
        for i in range(-3+f,4-f):c.put(8+i,8,15);c.put(8,8+i,15)
        c.put(7,7,13);c.put(9,9,13);c.put(9,7,13);c.put(7,9,13)
        return c.c
    if kind=='heart':
        c.ell(5,6,3,3,1);c.ell(11,6,3,3,1);c.poly([(y,2+(y-6),13-(y-6),1) for y in range(6,14)])
        c.shade({1:(4,4,1)},outline=1);return c.c
    if kind.startswith('icon'):
        t=kind[4:]
        if t=='1':   # town: house
            c.poly([(y,7-y,8+y,1) for y in range(1,7)]);c.rect(3,7,10,7,2);c.rect(7,10,2,4,3);c.rect(4,9,2,2,4)
            c.shade({1:(4,4,1),2:(5,5,7),3:(3,3,2),4:(12,12,11)},outline=1)
        elif t=='2':  # cave mouth
            c.ell(8,10,7,6,1);c.ell(8,12,4,4,2);c.rect(0,13,16,3,0)
            c.shade({1:(7,6,14),2:(1,1,1)},outline=1)
        elif t=='3':  # forest: two trees
            c.ell(5,6,4,4,1);c.ell(11,7,4,4,1);c.rect(4,10,2,4,2);c.rect(10,11,2,4,2)
            c.shade({1:(8,8,1),2:(3,3,2)},outline=1)
        elif t=='4':  # ruins: broken columns
            c.rect(2,4,3,10,1);c.rect(7,7,3,7,1);c.rect(12,2,3,12,1);c.rect(0,13,16,2,2)
            c.shade({1:(7,6,14),2:(5,5,7)},outline=1)
        elif t=='5':  # shrine: little temple
            c.poly([(y,7-2*y,8+2*y,1) for y in range(1,4)]);c.rect(2,4,12,2,1);c.rect(3,6,2,7,2);c.rect(11,6,2,7,2);c.rect(1,13,14,2,1)
            c.shade({1:(10,10,6),2:(7,6,14)},outline=1)
        elif t=='6':  # coast: boat
            c.rect(7,1,1,9,2);c.poly([(y,8,8+(y-1),3) for y in range(2,9)]);c.poly([(y,1+(y-10),14-(y-10),1) for y in range(10,14)])
            c.shade({1:(3,3,2),2:(2,2,1),3:(15,15,5)},outline=1)
        elif t=='7':  # time gate: arch
            c.ell(8,8,7,7,1);c.ell(8,9,4,5,2);c.rect(0,13,16,3,0)
            c.shade({1:(9,9,1),2:(15,13,9)},outline=1)
        elif t=='8':  # Snowstorm tower
            c.rect(4,1,8,14,1);c.rect(2,13,12,2,1);c.rect(6,3,4,2,2);c.rect(6,7,4,2,2);c.rect(6,11,4,1,2)
            c.shade({1:(12,11,14),2:(13,13,10)},outline=1)
        return c.c
    raise KeyError(kind)

CHARS=['mage','warrior','rogue','priest','waterys','gamer']
# ---------------- phase 4: more creatures, mini-bosses, the boss, props ----------------
def small2(kind,frame):
    """new 16x16 sprites (palette 6 = creatures, 7 = props/magic)"""
    c=Canvas(16,16)
    if kind=='sprout':   # pal 6: angry leafy bulb
        c.ell(8,11,5,4.5,1);c.poly([(1,6,7,2),(2,5,7,2),(3,5,8,2),(4,6,8,2)]);c.poly([(1,9,10,2),(2,8,11,2),(3,8,11,2),(4,8,10,2)])
        c.rect(7,4,2,3,3)
        for lx in(4,8,11):c.rect(lx,14,2,2-(frame if lx==8 else 0),3)
        c.shade({1:(11,9,10),2:(11,11,10),3:(9,10,10)});c.put(6,10,15);c.put(10,10,15);c.put(6,11,1);c.put(10,11,1);c.rect(7,13,3,1,13)
        return c.c
    if kind=='gull':     # pal 6: white sea bird, gold beak
        w=[0,3][frame]
        c.ell(8,9,4.5,3.5,1);c.ell(11,6,2.6,2.4,1);c.poly([(5,13,15,2),(6,13,15,2)])
        c.poly([(y,2,8,3) for y in range(6-w,9-w)]+[(5-w,4,7,3)])
        c.rect(6,12,1,3,2);c.rect(9,12,1,3,2)
        c.shade({1:(15,15,6),2:(7,7,8),3:(15,6,6)},outline=1);c.put(12,5,1)
        return c.c
    if kind=='mole':     # pal 6: round brown digger with big claws
        c.ell(8,9,6.5,5.5,1);c.ell(8,10,3,2.4,2);c.rect(1,12,4,3,3);c.rect(11,12,4,3,3)
        c.shade({1:(4,2,3),2:(5,5,4),3:(5,6,6)},outline=1);c.put(6,7,1);c.put(10,7,1);c.put(8,9,13)
        if frame:c.put(2,15,1);c.put(13,15,1)
        return c.c
    if kind=='wisp':     # pal 7: candle flame spirit
        f=frame
        c.poly([(y,8-int((y-1)*0.45),7+int((y-1)*0.45),1) for y in range(1+f,10)]);c.ell(8,10.5,4.5,4,1);c.ell(8,10,2.5,2.5,2)
        c.shade({1:(13,10,4),2:(15,15,13)},outline=1);c.put(7,10,1);c.put(9,10,1)
        return c.c
    if kind=='chest0' or kind=='chest1':   # pal 7
        op=kind=='chest1'
        c.rect(2,6,12,8,1);c.rect(2,6 if not op else 2,12,4 if not op else 3,2);c.rect(7,8,2,3,3)
        c.shade({1:(3,2,2),2:(3,3,2),3:(13,10,10)},outline=1)
        if op:c.rect(4,6,8,2,0);c.put(6,5,13);c.put(9,4,15);c.put(11,6,13)
        for x in range(3,13,4):c.put(x,12,10)
        return c.c
    if kind=='crystal':  # pal 7: save crystal
        c.poly([(y,8-min(y,14-y)//2,7+min(y,14-y)//2,1) for y in range(0,15)])
        c.shade({1:(15,9,9)},outline=1);c.put(7,4,15);c.put(6,6,15);c.rect(4,14,8,2,6)
        return c.c
    if kind=='cursor':   # pal 7: down arrow for targets
        c.poly([(y,3+y,12-y,1) for y in range(0,6)]+[(6,7,8,1)]);c.shade({1:(15,13,10)},outline=1)
        return c.c
    return small3(kind,frame)

# ---------------- phase 6: Future creatures and props (pal 6 = wolf, everything else pal 7) ----------------
def small3(kind,frame):
    c=Canvas(16,16);f=frame
    if kind=='wolf':      # pal 6: a pale ice wolf, facing left, red eye
        c.ell(9.5,9,5.5,3.4,1);c.ell(4.5,7,3.2,2.8,1);c.poly([(3,3,4,1),(2,3,3,1),(3,6,6,1)])
        c.rect(0,7,2,2,1);c.rect(5,11,2,4-f,1);c.rect(12,11,2,3+f,1);c.rect(8,11,2,3+f,1)
        c.poly([(6,14,15,1),(5,15,15,1),(7,14,14,1)])
        c.shade({1:(5,6,12)},outline=1);c.put(3,6,13);c.put(0,7,1);c.put(6,9,5);c.put(8,8,5)
        return c.c
    if kind=='mite':      # an ice tick: steel shell, many legs, yellow eyes
        c.ell(8,8.5,4.6,3.6,1)
        for lx,dy in((2,0),(4,1),(11,1),(13,0)):c.rect(lx,10+dy,1,3+((lx+f)%2),2)
        c.rect(5,4,1,2,2);c.rect(10,4,1,2,2)
        c.shade({1:(12,11,14),2:(11,11,14)},outline=1);c.put(6,8,13);c.put(9,8,13);c.put(7,6,15)
        return c.c
    if kind=='loot':      # a loot box with a lid that chomps
        c.rect(2,6,12,8,1);c.rect(2,3-f,12,3,2)
        c.shade({1:(3,2,14),2:(13,10,3)},outline=1)
        if f:
            for x in range(3,13):c.c[5][x]=1
            for x in(4,7,10):c.c[6][x]=15
        c.put(5,4-f,1);c.put(10,4-f,1);c.put(7,9,13);c.put(8,9,13);c.put(7,10,10);c.put(8,10,10)
        for x in range(3,13,3):c.put(x,12,10)
        return c.c
    if kind=='popad':     # a pop-up ad window with a close button that never works
        c.rect(1,3-f,14,11,1);c.rect(1,3-f,14,3,2)
        c.shade({1:(15,15,7),2:(9,9,14)},outline=1)
        c.put(12,4-f,4);c.put(13,4-f,15)
        for x in range(3,13):c.put(x,8-f,13 if x%2 else 10)
        for x in range(3,10):c.put(x,10-f,6)
        c.put(6,12-f,4);c.put(9,12-f,4)
        return c.c
    if kind=='manager':   # a middle manager: grey hair, navy suit, red tie, a clipboard
        c.ell(8,4,3.5,3.5,1);c.rect(4,7,8,6,2);c.rect(5,13,2,3-f,3);c.rect(9,13,2,2+f,3);c.rect(11,8,3,4,4)
        c.shade({1:(5,5,7),2:(11,14,1),3:(14,14,1),4:(15,12,6)},outline=1)
        for x in range(5,11):c.c[1][x]=6 if c.c[1][x] not in(0,) else 0
        c.put(6,4,1);c.put(9,4,1);c.put(7,4,1);c.put(8,4,1);c.rect(7,8,2,4,4) if False else None
        c.c[8][7]=15;c.c[9][7]=4;c.c[10][7]=4;c.c[11][7]=4
        return c.c
    if kind=='secbot':    # a security robot: steel body, yellow visor, blinking red light
        c.ell(8,4.5,4.2,3.2,1);c.rect(3,7,10,6,1);c.rect(3,13,10,3,3);c.rect(1,8,2,4,2);c.rect(13,8,2,4,2)
        c.shade({1:(12,11,14),2:(11,11,14),3:(14,14,1)},outline=1)
        c.rect(5,4,6,1,1) if False else None
        for x in range(5,11):c.c[4][x]=13
        c.c[0][8]=4 if f else 1;c.put(7,9,15);c.put(8,9,13)
        for x in range(4,12,2):c.put(x,14,1)
        return c.c
    if kind in('hearth','hearthlit'):   # the town furnace (cold / lit)
        lit=kind=='hearthlit'
        c.rect(2,5,12,10,1);c.rect(6,0,4,5,2);c.rect(5,8,6,5,3);c.rect(1,14,14,2,2)
        c.shade({1:(12,11,14),2:(11,14,1),3:(14,14,1)},outline=1)
        if lit:
            for y in range(9,12):
                for x in range(6,10):c.c[y][x]=13 if (x+y)%2 else 10
            c.put(7,8,4);c.put(8,12,4);c.put(5,6,13);c.put(10,6,13)
        return c.c
    if kind=='speaker':   # a Snowstorm loudspeaker on a pole
        c.rect(7,7,2,9,2);c.poly([(y,3,3+y,1) for y in range(1,7)]);c.rect(0,3,4,2,1)
        c.shade({1:(12,6,11),2:(11,11,14)},outline=1);c.put(5,3,13);c.put(6,4,15)
        return c.c
    if kind=='records':   # shelves of old folders
        c.rect(1,1,14,14,1);c.shade({1:(3,2,14)},outline=1)
        for y in(5,10):
            for x in range(2,14):c.c[y][x]=14
        cols=[9,13,4,12,10,15,9,4,12,13]
        for i,x in enumerate(range(2,14)):
            c.c[2][x]=c.c[3][x]=c.c[4][x]=cols[i%10] if x%3 else 2
            c.c[7][x]=c.c[8][x]=c.c[9][x]=cols[(i+3)%10] if x%4 else 2
            c.c[12][x]=c.c[13][x]=cols[(i+5)%10] if x%2 else 2
        return c.c
    if kind=='deskbot':   # the front desk robot (a head with a screen face)
        c.ell(8,8,6,5.5,1);c.rect(7,0,2,3,2);c.rect(4,13,8,3,2)
        c.shade({1:(12,11,14),2:(11,14,1)},outline=1)
        for y in range(6,10):
            for x in range(4,12):c.c[y][x]=14
        c.put(5,7,13);c.put(10,7,13);c.rect(0,0,0,0,0) if False else None
        for x in range(6,10):c.c[9][x]=13
        c.c[0][7]=4;c.c[0][8]=4
        return c.c
    if kind in('lever','leveron'):   # a wall switch (up = barrier on, down = off)
        on=kind=='leveron'
        c.rect(4,1,8,14,1);c.shade({1:(12,11,14)},outline=1)
        hy=8 if on else 2
        for y in range(hy,hy+5):c.c[y][7]=c.c[y][8]=4 if y==hy else 7
        c.c[13][7]=8 if on else 4;c.c[13][8]=8 if on else 4
        return c.c
    if kind=='note':      # a sticky note on a desk
        c.rect(4,5,8,8,1);c.shade({1:(13,13,10)},outline=1)
        for y in(7,9,11):
            for x in range(5,11):c.c[y][x]=6 if (x+y)%3 else 13
        return c.c
    if kind=='terminal':  # a computer terminal, green text blinking
        c.rect(2,1,12,9,1);c.rect(3,11,10,4,3);c.rect(7,10,2,1,1)
        c.shade({1:(12,11,14),3:(11,14,1)},outline=1)
        for y in range(3,8):
            for x in range(4,12):c.c[y][x]=14
        for y in(4,6):
            for x in range(5,10):c.c[y][x]=8 if (x+y)%2 else 14
        c.c[6][10]=15;c.c[12][4]=7;c.c[12][8]=7
        return c.c
    if kind in PAST_SMALL:return small_past(kind,frame)
    if kind=='mural':     # the Past: a stone tablet with a carved snowflake
        c.rect(2,1,12,14,1);c.shade({1:(7,6,11)},outline=1)
        for d in range(-4,5):
            c.put(8+d,8,10);c.put(8,8+d,10)
            if abs(d)<4:c.put(8+d,8+d,13);c.put(8+d,8-d,13)
        return c.c
    return small(kind,frame)

# ---------------- phase 7: the Past creatures and props (pal 6 = beasts / roots, pal 7 = everything else) ----------------
PAST_SMALL={'thornling','boarlet','deckhand','reefcrab','rimewisp','sentinel','crawler','seedling',
            'statue','firepit','paws','spring','springflow','stance','shiplog','riddle','stone'}
def small_past(kind,frame):
    c=Canvas(16,16);f=frame
    if kind=='thornling':   # pal 6: a green bulb with white ice thorns, angry eyes
        c.ell(8,10.5,5,4.5,1);c.rect(7,3,2,4,2)
        for (x,y) in((3,6),(12,6),(2,10),(13,10),(8,2)):c.rect(x,y,1,2,3)
        for lx in(5,10):c.rect(lx,14,2,2-(f if lx==5 else 0),2)
        c.shade({1:(9,11,10),2:(10,10,1),3:(15,15,6)},outline=1);c.put(6,10,13);c.put(10,10,13);c.rect(7,12,3,1,1)
        return c.c
    if kind=='boarlet':     # pal 6: a little wild boar facing left, white tusks
        c.ell(9,9.5,5.5,4,1);c.ell(4,9,3,2.6,1);c.rect(1,9,2,2,2);c.rect(5,12,2,3+f,1);c.rect(11,12,2,4-f,1)
        c.poly([(5,8,13,3),(6,7,13,3)])
        c.shade({1:(2,4,3),2:(4,5,3),3:(3,3,1)},outline=1);c.put(3,8,1);c.put(1,11,15);c.put(2,11,15)
        return c.c
    if kind=='deckhand':    # pal 7: a sailor of the white ship: navy cap, striped shirt, a tally board
        c.ell(8,4,3.5,3.5,1);c.rect(4,7,8,6,2);c.rect(5,13,2,3-f,3);c.rect(9,13,2,2+f,3);c.rect(12,8,2,4,4);c.rect(4,1,8,2,3)
        c.shade({1:(5,5,7),2:(15,15,12),3:(14,14,1),4:(3,3,2)},outline=1)
        for y in(8,10,12):
            for x in range(5,12):c.c[y][x]=14
        c.put(7,4,1);c.put(9,4,1)
        return c.c
    if kind=='reefcrab':    # pal 6: a purple reef crab with gold claws
        c.ell(8,10,6,3.5,1);c.ell(3,5,2.4,2.2,2);c.ell(13,5,2.4,2.2,2);c.rect(3,7,1,2,1);c.rect(12,7,1,2,1)
        for lx in(3,6,9,12):c.rect(lx,13,1,2+(f if lx%2 else 1-f),1)
        c.shade({1:(12,12,1),2:(7,7,8)},outline=1);c.put(6,8,15);c.put(10,8,15);c.put(6,9,1);c.put(10,9,1)
        return c.c
    if kind=='rimewisp':    # pal 7: a pale blue flame spirit
        c.poly([(y,8-int((y-1)*0.45),7+int((y-1)*0.45),1) for y in range(1+f,10)]);c.ell(8,10.5,4.5,4,1);c.ell(8,10,2.5,2.5,2)
        c.shade({1:(12,15,11),2:(15,15,12)},outline=1);c.put(7,10,14);c.put(9,10,14)
        return c.c
    if kind=='sentinel':    # pal 7: a stone guardian with gold eyes and a cracked shield
        c.rect(4,2,8,6,1);c.rect(3,8,10,6,1);c.rect(4,14,3,2,1);c.rect(9,14,3,2,1);c.rect(0,7,4,7,2)
        c.shade({1:(6,7,11),2:(10,10,3)},outline=1)
        c.put(6,4,13);c.put(9,4,13);c.c[6][6]=11;c.c[6][9]=11
        if f:c.put(7,11,11);c.put(8,12,11)
        for y in range(8,13):c.c[y][1]=13 if y==10 else c.c[y][1]
        return c.c
    if kind=='crawler':     # pal 6: a knot of roots that walks; frosty tips, green eyes
        c.ell(8,8,5,4,1)
        for (x,y,w,h) in((1,10,4,2),(11,10,4,2),(3,12,2,3),(11,12,2,3),(6,12,2,3+f),(9,12,2,4-f),(7,1,2,4)):c.rect(x,y,w,h,2)
        c.shade({1:(2,4,3),2:(3,2,1)},outline=1);c.put(6,7,11);c.put(10,7,11)
        for (x,y) in((1,10),(14,10),(3,14),(12,14),(7,1)):c.put(x,y,15)
        return c.c
    if kind=='seedling':    # pal 7: an ice sprout with a snowflake bud
        c.rect(7,7,2,8,2);c.poly([(8,3,7,3),(9,2,7,3),(10,3,6,3)]);c.poly([(8,9,12,3),(9,9,13,3),(10,10,12,3)])
        c.ell(8,4.5,3.5,3.5,1)
        c.shade({1:(12,15,11),2:(8,8,1),3:(12,15,11)},outline=1)
        for d in range(-2,3):c.c[4][8+d]=15;c.c[4+d][8]=15
        c.put(6,13+f if 13+f<16 else 15,8)
        return c.c
    if kind=='statue':      # the stone dog: THE WANDERER
        c.ell(7,10,5.5,3.5,1);c.ell(12,6,3.2,3,1);c.rect(12,2,2,3,1);c.rect(1,7,3,2,1);c.rect(3,12,2,3,1);c.rect(9,12,2,3,1)
        c.rect(1,14,14,2,2)
        c.shade({1:(7,7,6),2:(6,6,11)},outline=1);c.put(13,5,1);c.put(15,7,1)
        return c.c
    if kind=='firepit':     # a ring of stones and a crackling fire
        c.ell(8,12,7,3,1);c.ell(8,12,4.5,1.8,0)
        c.poly([(y,8-(y-2)//2,7+(y-2)//2,2) for y in range(3,12)])
        c.shade({1:(6,7,11),2:(10,13,4)},outline=1)
        for y in range(6,11):c.c[y][8]=13
        c.c[11][6]=3;c.c[11][9]=3
        return c.c
    if kind=='paws':        # muddy pawprints (no outline)
        for (x,y) in((2,11),(7,7),(11,3)):
            c.ell(x+1.5,y+2,1.8,1.4,1);c.dot(x,y,1);c.dot(x+2,y-0,1);c.dot(x+3,y+1,1)
        c.shade({1:(3,2,2)},outline=0)
        return c.c
    if kind in('spring','springflow'):   # the forest spring: frozen with ice thorns / flowing again
        flow=kind=='springflow'
        c.ell(8,9,7,5,1);c.ell(8,9,5,3.4,2)
        c.shade({1:(6,7,11),2:(14,12,14) if flow else (12,15,11)},outline=1)
        if flow:
            for (x,y) in((5,8),(9,9),(7,11),(11,8)):c.c[y][x]=15
            c.c[3][3]=8;c.c[2][3]=8;c.c[3][12]=8;c.c[2][12]=8
        else:
            for (x,y) in((2,4),(13,4),(4,2),(11,2)):c.rect(x,y,1,3,0);c.c[y][x]=15;c.c[y+1][x]=12;c.c[y+2][x]=12
        return c.c
    if kind=='stance':      # the temple carving: a fighter in a wide stance under a rising sun
        c.rect(1,1,14,14,1);c.shade({1:(5,5,6)},outline=1)
        for d in range(-3,4):c.c[4][8+d]=10
        c.c[3][7]=10;c.c[3][8]=10;c.c[3][9]=10
        for (x,y) in((8,6),(8,7),(8,8),(7,9),(6,10),(5,11),(9,9),(10,10),(11,11),(7,7),(6,6),(5,5),(9,7),(10,6)):c.c[y][x]=3
        return c.c
    if kind=='shiplog':     # a big logbook on a stand
        c.rect(2,3,12,9,1);c.rect(7,12,2,3,2);c.rect(4,14,8,1,2)
        c.shade({1:(5,5,7),2:(3,3,2)},outline=1)
        for x in range(2,14):c.c[3][x]=3
        c.c[4][8]=1;c.c[5][8]=1;c.c[6][8]=1;c.c[7][8]=1;c.c[8][8]=1;c.c[9][8]=1
        for y in(5,7,9):
            for x in(4,5,6,10,11,12):c.c[y][x]=6
        c.c[5][4]=12
        return c.c
    if kind=='riddle':      # a stone face that talks
        c.ell(8,8,6.5,7,1);c.rect(2,13,12,3,2)
        c.shade({1:(6,7,11),2:(6,6,11)},outline=1)
        c.rect(4,5,3,2,0);c.rect(9,5,3,2,0);c.put(5,5,13);c.put(10,5,13);c.rect(5,10,6,2,0);c.c[11][7]=1
        return c.c
    if kind=='stone':       # the new shrine's corner stone, fresh paint
        c.rect(3,3,10,12,1);c.shade({1:(5,5,7)},outline=1)
        for x in range(4,12):c.c[6][x]=9;c.c[11][x]=10
        c.c[8][7]=13;c.c[8][8]=13;c.c[9][7]=13;c.c[9][8]=13
        return c.c
    raise KeyError(kind)

def big_past(kind,frame=0):
    f=frame
    if kind=='thornhorn':   # pal 6: a huge boar with a back of ice thorns and cold blue-white eyes
        g=scale2(small_past('boarlet',frame))
        for x in range(12,28,3):
            for y in range(4,10):
                if abs(y-4-(x%2))<3 and g[y+4][x] not in(0,):g[y][x]=15 if y<6 else 6
        for (x,y) in((6,16),(7,16),(6,17)):g[y][x]=15
        return g
    if kind=='grudge':      # pal 7: First Mate Grudge, a walrus in a navy coat with gold buttons and a ledger
        c=Canvas(32,32)
        c.ell(16,20,12,10,1);c.ell(16,9,8,7,2);c.rect(9,1,14,3,3);c.rect(7,3,18,1,3)
        c.rect(3,18,5,8,4);c.rect(24,16+2*f,6,9,5)
        c.shade({1:(14,14,1),2:(6,7,11),3:(14,14,1),4:(6,7,11),5:(3,3,2)},outline=1)
        for y in range(15,24):c.c[y][13]=15;c.c[y][19]=15        # tusks
        for y in range(14,18):c.c[y][13]=15;c.c[y][19]=15
        c.c[8][12]=1;c.c[8][20]=1;c.c[7][12]=15;c.c[7][20]=15
        for y in(20,24,28):c.c[y][16]=13
        for x in range(25,29):c.c[19+2*f][x]=5;c.c[21+2*f][x]=5
        for x in range(10,22,2):c.c[12][x]=11
        return c.c
    if kind=='wraith':      # pal 7: a cold shadow with a crown of icicles that drinks the flame
        c=Canvas(32,32)
        c.poly([(y,14-y//3,17+y//3,1) for y in range(6,31)]);c.ell(16,10,7,7,1)
        c.shade({1:(12,15,11)},outline=1)
        for x in range(9,24,3):
            for y in range(0,5):c.c[y][x]=15 if y>1 else 12
        for x in range(9,24):c.c[4][x]=12
        for (x,y) in((12,10),(13,10),(19,10),(20,10)):c.c[y][x]=14
        for (x,y) in((12,11),(20,11)):c.c[y][x]=15
        if f:
            for x in(10,14,18,22):c.c[30][x]=0
        return c.c
    if kind=='founder':     # pal 7: Founder Frost: white fur coat, navy top hat, gold monocle, a golden pen
        c=Canvas(32,32)
        c.rect(8,15,16,13,2);c.rect(4,16,4,10,2);c.rect(24,16,4,10,2);c.rect(11,28,4,4,3);c.rect(17,28,4,4,3)
        c.ell(16,10,5.5,5.5,5);c.rect(10,0,12,5,3);c.rect(7,5,18,1,3)
        c.rect(26,13-f,2,9,4)
        c.shade({2:(15,15,12),3:(14,14,1),5:(5,5,6),4:(10,13,1)},outline=1)
        c.c[10][13]=1;c.c[10][19]=1;c.c[9][18]=10;c.c[10][18]=10;c.c[11][18]=10;c.c[10][20]=10
        for x in range(14,19):c.c[13][x]=1
        for y in range(15,27,2):c.c[y][16]=12
        for x in range(10,22):c.c[4][x]=13
        for (x,y) in((9,17),(22,19),(10,23),(21,25)):c.c[y][x]=12
        return c.c
    if kind=='winterroot':  # pal 7, 48x48: the Winter Root: a huge icy root-heart with the Founder's seed glowing inside
        c=Canvas(48,48)
        c.ell(24,22,15,15,1)
        for (x,y,w,h) in((2,30,12,4),(34,30,12,4),(6,36,6,10),(36,36,6,10),(16,38,5,10),(27,38,5,10),(20,2,8,8),(8,8,6,10),(34,8,6,10)):c.rect(x,y,w,h,2)
        c.ell(24,22,7,7,3)
        c.shade({1:(3,3,2),2:(2,3,1),3:(9,4,1)},outline=1)
        for d in range(-5,6):c.c[22][24+d]=15 if abs(d)<4 else 12;c.c[22+d][24]=15 if abs(d)<4 else 12
        for d in range(-3,4):c.c[22+d][24+d]=12;c.c[22+d][24-d]=12
        for (x,y) in((10,14),(36,14),(14,30),(33,30),(22,6),(26,4),(9,10),(38,10),(8,44),(38,44),(18,46),(29,46)):
            c.c[y][x]=15;c.c[y+1][x]=12 if y+1<48 else c.c[y][x]
        c.c[16][19]=13;c.c[16][29]=13;c.c[17][19]=4;c.c[17][29]=4
        if f:
            for y in range(19,26):
                for x in range(21,28):
                    if c.c[y][x]==15:c.c[y][x]=13
        return c.c
    raise KeyError(kind)

def scale2(px):
    return [[px[y//2][x//2] for x in range(32)] for y in range(32)]

def big(kind,frame=0):
    """32x32 mini-bosses: a creature drawn twice as big, plus a crown/hat (same palette as the creature)"""
    if kind=='kingbat':   # pal 6
        g=scale2(small('bat',frame))
        for x in range(10,22):g[6][x]=7 if x%3 else 15
        for x in(10,13,16,19,21):g[5][x]=7;g[4][x]=8 if x%2 else 7
        return g
    if kind=='captain':   # pal 6: gull captain with a red cap
        g=scale2(small2('gull',frame))
        for y in range(4,8):
            for x in range(17,28):g[y][x]=13 if y<7 else 14
        g[3][21]=13;g[3][22]=13
        return g
    if kind=='warden':    # pal 7: big shade with a gold crown and glowing eyes
        g=scale2(small('shade',frame))
        for x in range(9,23):g[1][x]=10
        for x in(9,12,15,18,21):g[0][x]=13
        for (x,y) in((12,10),(13,10),(18,10),(19,10)):g[y][x]=13
        return g
    if kind=='foreman':   # pal 7: Snowstorm's drilling machine, 48x48, drill pointing left at the party
        c=Canvas(48,48);f=frame
        c.rect(14,14,28,20,1)                       # hull
        c.rect(20,4,16,11,2)                        # cab
        c.rect(10,34,36,9,3)                        # treads
        c.rect(36,8,4,7,2)                          # exhaust stack
        for y in range(16,33):                      # drill cone pointing left
            c.poly([(y,max(0,14-int((8.5-abs(y-24))*1.65)),13,4)])
        c.shade({1:(12,11,6),2:(12,11,6),3:(14,14,1),4:(13,10,10)},outline=1)
        for x in range(22,34):c.c[7][x]=13 if (x//2)%2 else 1      # cab window strip
        c.c[9][24]=4;c.c[9][31]=4                                  # red eyes
        for x in range(16,41,3):c.c[30][x]=13;c.c[31][x+1]=1        # hazard stripe
        for y in range(18,29):c.c[y][27]=15                        # Snowstorm snowflake
        for x in range(22,33):c.c[23][x]=15
        for d in range(1,5):
            for (sx_,sy_) in((1,1),(1,-1),(-1,1),(-1,-1)):c.c[23+sy_*d][27+sx_*d]=15
        for x in range(11,45,3):c.c[38+(f if x%2 else 0)][x]=6;c.c[40-(f if x%2 else 0)][x+1]=6   # treads roll
        for y in range(16,32):                                     # drill spiral spins
            for x in range(0,14):
                if c.c[y][x] in(10,13):c.c[y][x]=13 if (x+y+2*f)%4<2 else 10
        if f:
            for (x,y) in((37,4),(38,3),(39,4),(36,2)):c.c[y][x]=6   # exhaust puff
        return c.c
    # ---- phase 6 (pal 7)
    if kind=='overseer':  # a big command drone with a red scanner eye and warning stripes
        g=scale2(small('drone',frame))
        for (x,y) in((14,17),(15,17),(16,17),(17,17),(15,18),(16,18),(14,18),(17,18)):g[y][x]=4
        g[16][15]=15
        for x in range(2,30,3):
            if g[6][x] not in(0,1):g[6][x]=13
        for x in(12,16,20):g[1][x]=4 if frame else 13
        return g
    if kind=='golem':     # the Season Pass golem: a pile of gift cards with a gold coin face
        c=Canvas(32,32);f=frame
        c.rect(8,11,16,13,1);c.rect(11,2,10,9,2);c.rect(2,12-2*f,6,12,3);c.rect(24,12-2*f,6,12,3)
        c.rect(9,24,6,7,4);c.rect(17,24,6,7,4)
        c.shade({1:(13,10,3),2:(7,9,14),3:(12,7,6),4:(11,14,1)},outline=1)
        for (x,y) in((14,6),(17,6),(14,7),(17,7)):c.c[y][x]=13
        for x in range(13,19):c.c[9][x]=1
        for y in range(14,22):c.c[y][16]=15
        for x in range(13,20):c.c[15][x]=15;c.c[20][x]=15
        for y in range(13,24,3):
            for x in(3,6,25,28):c.c[y-2*f][x]=9
        return c.c
    if kind=='hrshade':   # a cold shadow in a tie, with glasses
        g=scale2(small('shade',frame))
        for (x,y) in((10,9),(11,9),(12,9),(13,9),(18,9),(19,9),(20,9),(21,9),(14,9),(17,9)):g[y][x]=12
        for y in range(14,24):
            for x in(15,16):g[y][x]=4
        g[13][15]=15;g[13][16]=15
        return g
    if kind=='exec':      # VP Frostbyte: sharp navy suit, icy slick hair, red tie, a briefcase
        c=Canvas(32,32);f=frame
        c.rect(9,15,14,12,2);c.rect(5,16,4,10,2);c.rect(23,16,4,10,2)
        c.rect(5,25,4,2,5);c.rect(23,25,4,2,5);c.rect(11,27,4,5,3);c.rect(17,27,4,5,3)
        c.ell(16,8.5,6,6.5,5);c.ell(16,4.0,6.6,3.4,6);c.rect(10,4,2,5,6);c.rect(20,4,2,5,6)
        c.rect(24,23+f,7,6,4)
        c.shade({2:(11,14,1),3:(14,14,1),5:(15,5,7),6:(15,12,7),4:(3,2,1)},outline=1)
        for (x,y) in((13,8),(19,8)):c.c[y][x]=1;c.c[y][x+1]=12
        for x in range(14,19):c.c[12][x]=1
        c.c[12][18]=7
        for y in range(15,21):
            for x in range(16-(21-y)//2,17+(21-y)//2):c.c[y][x]=15
        for y in range(16,24):c.c[y][16]=4
        for x in(12,15,18,21):c.c[1][x]=15;c.c[0][x]=12
        return c.c
    if kind in('thornhorn','grudge','wraith','founder','winterroot'):return big_past(kind,frame)
    if kind=='exec2':     # Frostbyte EX, the Q4 Mech (48x48): VP Frostbyte in a glass dome on a big walker
        c=Canvas(48,48);f=frame
        c.rect(9,34,10,13,3);c.rect(29,34,10,13,3);c.rect(6,15,36,21,1);c.ell(24,9,9,7.5,2)
        c.rect(0,17+2*f,6,15,5);c.rect(42,17-2*f+2,6,15,5);c.rect(14,18,20,12,6);c.ell(24,10,4.5,4.5,4)
        c.shade({1:(12,11,14),2:(15,12,11),3:(11,14,1),4:(15,5,7),5:(7,6,14),6:(14,14,14)},outline=1)
        for x in range(15,33):c.c[29][x]=11
        pts=[(15,27),(18,26),(21,27),(24,24),(27,23),(30,20),(32,19)]
        for (a,b),(a2,b2) in zip(pts,pts[1:]):
            for t in range(0,9):
                x=a+(a2-a)*t//8;y=b+(b2-b)*t//8;c.c[y][x]=13 if (t+f)%3 else 15
        for x in range(8,41,4):c.c[16][x]=4 if (x//4+f)%2 else 13
        c.c[9][22]=1;c.c[9][26]=1;c.c[12][23]=1;c.c[12][24]=1;c.c[12][25]=1
        for x in range(19,30,2):c.c[3][x]=12
        for x in range(10,40,3):c.c[44+(f if x%2 else 0)][x]=1
        return c.c
    raise KeyError(kind)

# static props (cols 6-7 of rows 0-11 in the atlas; always loaded)
STATIC=['dog0','dog1','dog2','sign','sparkle','heart','icon1','icon2','icon3','icon4','icon5','icon6','icon7','icon8',
        'chest0','chest1','crystal','cursor']
TWO_FRAMES={'dog0','dog1','dog2','sparkle','mossling','bat','crab','shade','drone','intern','sprout','gull','mole','wisp',
            'wolf','mite','loot','popad','manager','secbot','exec2',
            'thornling','boarlet','deckhand','reefcrab','rimewisp','sentinel','crawler','seedling','winterroot'}
NPC_KINDS={'meril','mabel','akhir','deified','tuck','smith','pip','pipold','nell','brindleold','dot','gus','tilly','wade',
           'rowan','fenna','moss','bram','wren','tamsin','ysolde'}
BIG_KINDS={'kingbat':6,'captain':6,'warden':7,'foreman':7,'overseer':7,'golem':7,'hrshade':7,'exec':7,'exec2':7,
           'thornhorn':6,'grudge':7,'wraith':7,'founder':7,'winterroot':7}
BIG_SIZE={'foreman':48,'exec2':48,'winterroot':48}
SMALL_PAL={'mossling':6,'bat':6,'crab':6,'sprout':6,'gull':6,'mole':6,'dog0':6,'dog1':6,'dog2':6,'wolf':6,
           'thornling':6,'boarlet':6,'reefcrab':6,'crawler':6}
# NPC palettes (same index layout as the character palettes)
NPCPAL={
 'warm':['000000','1a1020','f2c8a0','c88e6a','d06a3a','8a3a1a','f09a5a','2a9a9a','1a6a6a','6ad0c8','f0e0b0','c0a880','5a3a2a','3a2418','201010','ffffff'],
 'earth':['000000','1a1410','f2c8a0','c88e6a','a0a0a8','6a6a72','d0d0d8','6a7a3a','4a5428','9aaa5a','f0a030','b07018','5a3a2a','3a2418','201010','ffffff'],
 'forge':['000000','1a1010','d8a078','a8704a','2a2a2a','141414','5a5a5a','8a2a2a','5a1a1a','c04a4a','9a6a3a','6a4422','3a2a2a','201818','101010','ffffff'],
 'sky':['000000','101a28','f2c8a0','c88e6a','e8e8f0','a8a8b8','ffffff','4a8ad8','2a5aa0','8ac0f0','f0c040','b08820','4a4a6a','2a2a40','101828','ffffff'],
 'steel':['000000','101418','e0b088','b07850','3a2a1a','201810','6a5030','8a929e','5a626e','c4ccd8','f0c040','b08820','4a3a2a','2a2018','101010','ffffff'],
 # phase 7: the Past (moss green / sun gold)
 'moss':['000000','141a10','f2c8a0','c88e6a','e8e4dc','a8a49c','ffffff','4a7a3a','2e5426','78a85a','c89a4a','8a6a2a','5a3a2a','3a2418','201810','ffffff'],
 'sun':['000000','1a1410','f2c8a0','c88e6a','c87a3a','8a4a1a','f0a860','f4ecd8','c8bca0','ffffff','f0b830','b07818','6a4a2a','3a2418','201810','ffffff']}
NPC_DEFAULT_PAL={'meril':'warm','pip':'warm','mabel':'earth','tuck':'earth','smith':'forge','akhir':'sky','deified':'steel',
 'pipold':'earth','brindleold':'earth','nell':'warm','dot':'warm','gus':'sky','tilly':'earth','wade':'steel',
 'rowan':'moss','fenna':'warm','moss':'moss','bram':'warm','wren':'warm','tamsin':'earth','ysolde':'sun'}

def sprite_px(name,frame=0):
    if name in NPC_KINDS:return character(name,'down',0),16,32
    if name in BIG_KINDS:n=BIG_SIZE.get(name,32);return big(name,frame),n,n
    return small2(name,frame),16,16

def build_obj(sets):
    """OBJ atlas 128x256 (16 KB). Characters: char k at cell rows 2k..2k+1, columns 0..5. Static props: columns 6-7 of
    rows 0..11. Rows 12..15 (32 cells, 4 KB) are the per-area SPRITE SET, swapped in with the map.
    sets: {set name: [sprite names]}. Returns (atlas bytes, static gfx table, {set: (4 KB bytes, gfx table, pal bytes)})."""
    W,Hh=128,256;img=[[0]*W for _ in range(Hh)];gfx={}
    def cell(im,cx,cy,px,w=16,h=16,y0=0):
        for y in range(h):
            for x in range(w):im[cy*16+y-y0][cx*16+x]=px[y][x]
        return cy*32+cx*2
    for k,ch in enumerate(CHARS):
        for j,(fc,fr) in enumerate([('down',0),('down',1),('up',0),('up',1),('side',0),('side',1)]):
            g=cell(img,j,2*k,character(ch,fc,fr),16,32);gfx[f'{ch}_{fc}{fr}']=g
    pos=[(x,y) for y in range(12) for x in (6,7)];i=0
    for name in STATIC:
        for fr in((0,1) if name in TWO_FRAMES else (0,)):
            cx,cy=pos[i];i+=1;gfx[f'{name}{fr}']=cell(img,cx,cy,small2(name,fr))
    assert i<=24,('static props overflow',i)
    out=bytearray()
    for ty in range(Hh//8):
        for tx in range(W//8):out+=planar4([[img[ty*8+y][tx*8+x] for x in range(8)] for y in range(8)])
    SETS={}
    for sname,names in sets.items():
        im=[[0]*W for _ in range(64)];used=set();tab={};pals=[]
        def free(cx,cy,w,h):return all((cx+a,cy+b) not in used and cx+a<8 and cy+b<4 for a in range(w) for b in range(h))
        def alloc(w,h):
            for cy in range(0,4):
                for cx in range(0,8):
                    if free(cx,cy,w,h):
                        for a in range(w):
                            for b in range(h):used.add((cx+a,cy+b))
                        return cx,cy
            raise AssertionError(('sprite set full',sname,names))
        order=sorted(names,key=lambda n:0 if n in BIG_KINDS else (1 if n in NPC_KINDS else 2))
        for name in order:
            frames=(0,1) if (name in TWO_FRAMES or name=='foreman') else (0,)
            for fr in frames:
                px,w,h=sprite_px(name,fr);cx,cy=alloc(w//16,h//16)
                for y in range(h):
                    for x in range(w):im[cy*16+y][cx*16+x]=px[y][x]
                tab[f'{name}{fr}']=(12+cy)*32+cx*2
            if name in NPC_KINDS:
                pk=NPC_DEFAULT_PAL[name]
                if pk not in pals:pals.append(pk)
                tab[f'{name}_pal']=('set',pals.index(pk))
            elif name in BIG_KINDS:tab[f'{name}_pal']=BIG_KINDS[name]
            else:tab[f'{name}_pal']=SMALL_PAL.get(name,7)
        assert len(pals)<=3,(sname,pals)
        b=bytearray()
        for ty in range(8):
            for tx in range(16):b+=planar4([[im[ty*8+y][tx*8+x] for x in range(8)] for y in range(8)])
        pb=b''.join(struct.pack('<H',bgr(hx(c))) for pk in pals for c in NPCPAL[pk])
        pb+=bytes(96-len(pb))
        SETS[sname]=(bytes(b),tab,pb)
    return bytes(out),gfx,SETS

def png(path,w,h,rgb_rows):
    def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+bytes(r) for r in rgb_rows)))+chunk(b'IEND',b''))
