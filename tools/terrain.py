"""Phase 5 terrain art for Waterys Island Quest (original, generated in code).
Per-map palettes (theme_pals) with fixed colour ROLES per BG palette, so one generator serves every era / area:
 P1 nature : 1 outline, 2 cast shadow on grass, 3-6 grass dark..highlight, 7-8 bark, 9-11 flowers, 12-15 tree canopy
             (a darker, bluer green than the grass, so trees never blend into the meadow)
 P2 shore  : 1-5 water deep..light, 6 foam, 7 shimmer, 8-11 sand (dark, mid, light, ripple), 12-14 pebbles, 15 shell
 P3 earth  : 1 outline, 2-5 dirt, 6-8 rock, 9-10 snow caps, 11-14 = P1 grass 3-6 (path rims), 15 pebble
 P4 frost  : 1 outline, 2-4 ice, 5-7 snow, 8-11 metal, 12-14 frost canopy, 15 warning yellow
 P5 town   : 1 outline, 2-4 roof, 5-7 plaster, 8-9 wood, 10-11 glass, 12-13 stone, 14 green, 15 gold
 P6 inside : 1 outline, 2-4 wall top, 5-7 wall face (mortar, brick, lit brick), 8-10 floor, 11-12 moss, 13 gold,
             14 ember, 15 deep shadow
 P7 magic  : time pads, exit pad, portal (title: 12-15 = logo gold)
Light comes from the top-left: blockers get a 1-px dark outline, a lit top/left rim and a shaded bottom/right rim, and
cast a shadow onto the walkable cell below them (and a thinner one to the right)."""
import math
from gfx import H,grid,mass,hx

# ---------------------------------------------------------------- palettes
def _p(*c):return ['000000']+list(c)
NATURE={
 0:_p('0a1a0e','2c5a26','3f8a32','58a63e','78c04c','aee070','4a2c18','7e4e28','ff7ab0','ffd84a','f6f2ea','0c2c22','17503a','25704a','3e9458'),
 1:_p('0c1a10','2f5a24','4a8a30','64a43a','82bc48','b4dc6c','4a2c18','7a4a26','e2504a','f6d34a','f4f0e6','0f3022','1c5034','2c6e42','4c9450'),
 2:_p('0c1a10','2f5a24','4a8a30','64a43a','82bc48','b4dc6c','4a2c18','7a4a26','e2504a','f6d34a','f4f0e6','0f3022','1c5034','2c6e42','4c9450')}
SHORE={
 0:_p('08304e','0e4c74','176c9c','2a90c0','58b8e0','f4fcff','a0e8ff','a87a42','d4ae6c','ecd298','c09a5c','6e6a72','9a96a0','c8c4cc','f4a8b0'),
 1:_p('0c2a5c','14407e','1f5ea8','3480cc','5aa8e8','f4fcff','a8dcff','a07440','d0aa68','ecd096','b89458','6a6a74','96969e','c4c4cc','f0a0a8'),
 2:_p('142040','1e3460','2a4c80','3e6ca0','6a98c8','f0f8ff','b8d8f0','8a8a96','b4b4c0','d8d8e4','9c9cac','5a5a66','8a8a96','c4c4cc','f0a0a8')}
EARTH={
 0:_p('2a1810','70482a','946640','b48a58','d6b07a','4a3448','7a5a6e','a8889a','f6f6ff','c8d0e8','','','','','e8d8b8'),
 1:_p('2a1810','6a4528','8e623a','b08452','d0aa72','4a3a4a','76606e','a48c98','f6f6ff','c8d0e8','','','','','e8d8b8'),
 2:_p('1a1820','5a5866','7a7888','9a98a8','bcbac8','3a3a50','5e6078','8a8ea8','f6f6ff','c8d0e8','','','','','dcdce8')}
FROST=_p('0a1020','2a4a78','4a7ab0','8ac0e8','9aa8c8','d0daf0','ffffff','2c3040','4c5468','7a849c','b4bccc','1e4a52','3a7c80','8ad0d0','f2c230')
TOWN={
 0:_p('1e1008','6a2a1a','a24a2a','d27a42','a08c6c','e6d6b0','fff4d8','4a2e1a','8a5a32','34507a','9ac8f0','5a5a62','8a8a90','3c8a3a','f0c040'),
 1:_p('1e1008','7a2420','b83a2e','e0644a','a08c6c','e6d6b0','fff4d8','4a2e1a','8a5a32','34507a','9ac8f0','5a5a62','8a8a90','3c8a3a','f0c040'),
 2:_p('10141e','3a4a6a','5a7090','8aa0c0','8a94a8','c8d0dc','eef2f8','3a3440','6a6070','2a4a7a','a0d8ff','4a4a58','7a7a88','3c7a6a','f2c230')}
INSIDE={   # 1 outline, 2-4 wall top, 5-7 wall face, 8-10 floor, 11-12 moss, 13 gold, 14 ember, 15 deep shadow
 'cave':_p('0a0810','1e1a2c','2e2840','463e5c','2a2236','4e4462','706488','4a4250','6a6070','8c8294','3e6a34','6a9a48','ffd860','f08a2a','121018'),
 'mine':_p('100a06','2a1c14','3e2a1c','56402a','3a2618','6a4a2e','946a40','4e4440','6e625a','908478','4a6a3a','7a9a50','ffd860','f08a2a','1a1410'),
 'ruins':_p('2a1a0c','6e5230','8c6c40','a88a54','7a5a34','b08a52','d8b478','b8945c','d4b07a','ecd29c','6a7a3a','9aaa5a','ffd860','f08a2a','5a4026'),
 'shrine':_p('0e0a16','2a2040','3e3058','56487a','3a2c50','5e4c7e','8670aa','5c5468','7c7488','a098ac','3e7a5a','6aaa7a','ffd860','f08a2a','16101e'),
 'portal':_p('0e0a16','221a3a','34285a','4c3c7e','2e2448','4e3e72','6e5a9e','4a4468','68628a','8c86ac','3e6a7a','6a9aaa','ffd860','f08a2a','100c1c'),
 'house':_p('1e1008','4a2e1a','6a4428','8a5a32','5a3a22','8a5a32','b07a44','6a4428','8a5a32','b07a44','3c8a3a','6aaa5a','f0c040','e0644a','2a1810'),
 # phase 6: Snowstorm Tower (8-10 = blue office carpet, 11-12 plant green, 14 alarm red) and the Future's Ice Cave D
 'office':_p('0e1018','2a3040','3a4258','4e5874','3a4258','566480','7484a8','2a2a5a','3a3a7a','4c4c94','2e7a4a','4aa060','f2c230','e04040','141428'),
 # phase 7: Deep Hollow E and below (dark earth, roots; 11-12 = frost blue instead of moss)
 'hollow':_p('0a0806','2a1e14','3e2c1c','58402a','34261a','5e4630','86684a','4a4038','6a5e52','8c8072','5a8a9a','9ad0dc','ffd860','f08a2a','120e0a'),
 'icecave':_p('0a1020','1e3050','2c4670','3e6290','2a3e60','48668e','6a90b8','4a5a78','6a7a98','8c9cb8','8ad0d0','c8f0f0','ffd860','f08a2a','101830')}
MAGIC=_p('1a1030','4a2a7a','7a4ab8','b07ae8','e8c8ff','8a6a1a','d0a030','ffe070','3a9a4a','8ae07a','e08a2a','ffc070','3a7ad0','9ad0ff','ffffff')

def inside_style(m):
    k=m['kind']
    if k=='ruins':return 'ruins'
    if k=='shrine':return 'shrine'
    if k=='portal':return 'portal'
    if k=='house':return 'house'
    if k in('depths',) or m['name'].startswith('Mine'):return 'mine'
    if k in('tower','office'):return 'office'
    if k=='dungeon' and m.get('era')==2:return 'icecave'
    if m['name'] in('Deep Hollow E','Hollow B2','Hollow B3'):return 'hollow'
    return 'cave'

def theme_pals(m):
    era=m.get('era',1);era=era if era in(0,1,2) else 1
    p1=list(NATURE[era]);p2=list(SHORE[era]);p3=list(EARTH[era])
    p3[11:15]=p1[3:7]                          # path rims use the same grass as the meadow
    p4=list(FROST);p5=list(TOWN[era]);p6=list(INSIDE['cave' if m['kind']=='title' else inside_style(m)]);p7=list(MAGIC)
    if m['kind']=='title':p7[12:16]=['ffe38a','ffb347','e0703a','5a2a1a']   # logo gold gradient + outline (title set)
    return [p1,p2,p3,p4,p5,p6,p7]

# ---------------------------------------------------------------- materials (seamless, world pixel coordinates)
def grass(X,Y,s=0):
    """P1 meadow: soft patches of mid/light, dark specks, blades (a highlight pixel over a dark one)."""
    patch=H(X//4,Y//3,7+s)+0.5*H(X//9,Y//7,8+s)
    c=5 if patch>0.95 else 4
    if patch<0.55:c=4 if H(X//2,Y//2,9+s)>0.45 else 3
    n=H(X,Y,1+s)
    if n>0.93:c=6
    elif n<0.06:c=3
    if H(X,Y-1,33+s)>0.93 and c in(4,5):c=6           # blade tip
    if H(X,Y-1,33+s)>0.93 and c==3:c=4
    if H(X,Y,34+s)>0.95:c=3                            # blade root
    return c
def grass_p3(X,Y):return {2:11,3:11,4:12,5:13,6:14}[grass(X,Y)]
def snow(X,Y):
    n=H(X,Y,5);c=7 if H(X//4,Y//3,9)>0.4 else 6
    if n>0.92:c=6
    if n>0.99:c=4
    if n<0.04:c=5
    if (X+2*Y)%13==0 and H(X//3,Y,10)>0.6:c=5           # wind ripples
    return c
def snow_p3(X,Y):return 9 if snow(X,Y)>=7 else 10
def water(X,Y):
    c=3 if H(X//5,Y//3,13)>0.45 else 2
    if H(X//7,Y//5,16)>0.75:c=4
    wave=(X+3*(Y//3)+int(4*H(Y//3,0,12)))%12
    if wave==0 and H(X//3,Y,14)>0.3:c=5
    if wave==1 and H(X//3,Y,14)>0.5:c=4
    if wave==2 and H(X//2,Y,17)>0.8:c=7
    return c
def ice(X,Y):
    c=3 if H(X//3,Y//2,21)>0.4 else 2
    if (X+Y)%9==0 and H(X,Y,22)>0.5:c=4
    if H(X,Y,23)>0.97:c=7
    return c
def dirt(X,Y):
    c=3 if H(X//3,Y//2,32)>0.4 else 4
    if H(X//6,Y//4,35)>0.8:c=5
    n=H(X,Y,31)
    if n>0.93:c=5
    if n<0.08:c=2
    if H(X,Y,36)>0.985:c=15                            # pebble
    if (X//2+Y)%11==0 and H(X//4,Y,37)>0.65:c=2         # ruts
    return c
def sand(X,Y):
    """P2: dunes in two tones with ripple lines, pebbles and the odd shell (no flat patches)."""
    big=H(X//10,Y//7,42)+0.6*H(X//5,Y//4,43)
    c=10 if big>0.95 else 9
    if big<0.45:c=8 if H(X//2,Y//2,44)>0.6 else 9
    rip=(X+2*Y+int(6*H(Y//6,X//16,45)))%9
    if rip==0:c=11
    elif rip==1 and c==10:c=9
    n=H(X,Y,41)
    if n>0.985:c=12+(H(X,Y,46)>0.5)
    if n<0.01:c=15
    return c
def metal(X,Y):
    """P4 walkable metal floor: light plates, lit top edge, rivets"""
    x=X%8;y=Y%8;c=10
    if y==0:c=11
    if y==7 or x==7:c=9
    if (x,y) in((1,1),(6,1),(1,6),(6,6)):c=11
    if H(X//8,Y//8,51)>0.7 and y==3 and 2<=x<=5:c=9
    return c
def metaltop(X,Y):
    """P4 top of a metal wall: dark plates (clearly not floor)"""
    x=X%8;y=Y%8;c=8
    if x==0 or y==0:c=1
    if (x,y) in((2,2),(5,5)):c=9
    return c

def flagstone(X,Y,s=0):
    """P6 floor: irregular flagstones (two sizes), lit top-left edges, cracks and moss."""
    bw,bh=(8,8) if H(X//16,Y//16,60+s)>0.4 else (8,4)
    off=4 if (Y//bh)%2 else 0
    x=(X+off)%bw;y=Y%bh
    stone=H((X+off)//bw,Y//bh,61+s)
    c=9 if stone>0.35 else (10 if stone>0.2 else 8)
    if c==9 and H(X//2,Y//2,62+s)>0.8:c=10
    if x==0 or y==0:c=8                                   # joints
    elif x==1 or y==1:c=10 if c!=8 else 9                 # lit edge
    elif x==bw-1 or y==bh-1:c=8 if H(X,Y,63+s)>0.5 else c # shaded edge
    if H(X,Y,64+s)>0.975:c=8                              # chips
    if H(X//3,Y//2,65+s)>0.93 and (x+y)%3==0:c=11         # moss in the joints
    return c

# ---------------------------------------------------------------- terrain cells
class Terrain:
    """tile word for one map cell. kind as in tools/world.py; mask = open sides (1 N, 2 E, 4 S, 8 W);
    shadow = (north blocker, west blocker) casting a shadow onto this walkable cell."""
    def __init__(self,bank):self.b=bank
    def g(self,fn,pal):return self.b.add(grid(fn),pal)
    def cell(self,kind,X,Y,mask=0,under='grass',var=0,shadow=(0,0)):
        b=self;sn,sw=shadow
        nv=4 if mask==0 else 2
        v=int(H(X,Y,77)*nv)%nv
        PX=(v*8+16*mask)%256;PY=(v//2)*8+(40 if var else 0)
        if kind in('forest','pine','frost','mountain'):PX=(X%2)*8;PY=(Y%2)*8
        def shade(x,y,c,col):
            """cast shadow from a blocker above (3 px, ragged) / to the left (2 px)"""
            if sn and y<=1+(H(PX+x,PY,5)>0.5)+(sn==2):return col
            if sw and x<=0+(H(PX,PY+y,6)>0.6):return col
            return c
        if kind=='grass':
            def f(x,y):
                X2,Y2=PX+x,PY+y;c=grass(X2,Y2)
                if var==1:   # flower clusters with a dark centre
                    h=H(X,Y,91);cx,cy=2+int(4*H(X,Y,92)),2+int(4*H(X,Y,93))
                    col=[9,10,11][int(3*h)%3]
                    if (x,y)==(cx,cy):return 10 if col!=10 else 9
                    if abs(x-cx)+abs(y-cy)==1:return col
                    if (x,y)==(cx+1,cy+1):return 3
                    if (x,y)==(cx+3,cy+2) and h>0.5:return col
                if var==2:   # tuft
                    if 2<=x<=5 and y==4 and (x+X)%2==0:return 6
                    if 1<=x<=6 and y==5:return 3
                return shade(x,y,c,2)
            return b.g(f,1)
        if kind=='snow':
            def f(x,y):
                c=snow(PX+x,PY+y)
                if var==1 and (x+y*3+X)%7==0 and y%2==0:return 5
                return shade(x,y,c,5)
            return b.g(f,4)
        if kind=='water':
            def f(x,y):
                c=water(PX+x,PY+y)
                if mask&1 and y<=1+(H(PX+x,0,15)>0.6):return 6 if y==0 else 7
                if mask&4 and y>=6-(H(PX+x,1,15)>0.6):return 6 if y==7 else 7
                if mask&8 and x<=1+(H(0,PY+y,16)>0.6):return 6 if x==0 else 7
                if mask&2 and x>=6-(H(1,PY+y,16)>0.6):return 6 if x==7 else 7
                if sn and y<=2:return max(1,c-2)          # shade under the bank
                return c
            return b.g(f,2)
        if kind=='ice':
            def f(x,y):
                c=ice(PX+x,PY+y)
                if mask&1 and y==0:return 1
                if mask&1 and y==1:return 7
                if mask&4 and y==7:return 1
                if mask&4 and y==6:return 2
                if mask&8 and x==0:return 1
                if mask&8 and x==1:return 7
                if mask&2 and x==7:return 1
                return c
            return b.g(f,4)
        if kind=='path':
            out=(lambda X2,Y2:snow_p3(X2,Y2)) if under=='snow' else grass_p3
            def f(x,y):
                X2,Y2=PX+x,PY+y
                c=mass(X2,Y2,mask,dirt,out,1 if under!='snow' else 2,5,2,round_=2.2,bump=1.2,seed=3)
                if sn and c in(2,3,4,5,15) and y<=1+(H(X2,0,5)>0.5):return 2
                return c
            return b.g(f,3)
        if kind=='metalroad':
            def f(x,y):return mass(PX+x,PY+y,mask,metal,snow,1,10,8,round_=1.5,bump=0.8,seed=4)
            return b.g(f,4)
        if kind=='sand':
            def f(x,y):return shade(x,y,sand(PX+x,PY+y),8)
            return b.g(f,2)
        if kind in('forest','pine') and var==1:   # a lone tree (its 2x2 block is not all forest): round crown + trunk
            pine=kind=='pine';seed=int(H(X,Y,171)*3)
            def f(x,y):
                X2,Y2=X*8+x,Y*8+y
                c=grass(X2,Y2) if under!='snow' else snow(X2,Y2)
                if y==7 and 2<=x<=6:c=2                          # shadow at the base
                if 3<=x<=4 and y>=5:c=1 if (x==3 and y==7) else (8 if x==3 else 7)
                if pine:
                    half=0.5+y*0.62;dx=abs(x-3.5)
                    if y<=5 and dx<=half+0.6:
                        if dx>half-0.4 or y==0:return 1
                        return 15 if (x<3 and y<3) else (14 if x<4 else 13)
                    return c
                dx=x-3.5;dy=y-3.0;r=math.hypot(dx,dy*1.08)
                if r<=3.9:
                    if r>3.0:return 1
                    t=-(dx+dy)/3.0;n=H(X2,Y2,172+seed)
                    if t>0.5:return 15 if n>0.3 else 14
                    if t>0.0:return 14 if n>0.3 else 13
                    if t>-0.6:return 13 if n>0.2 else 12
                    return 12
                return c
            return b.g(f,1)
        if kind=='forest':
            return b.g(self._canopy(PX,PY,mask,under,leafs=(1,12,13,14,15),trunk=(7,8)),1)
        if kind=='pine':
            return b.g(self._canopy(PX,PY,mask,under,leafs=(1,12,13,14,15),trunk=(7,8),pine=True),1)
        if kind=='frost':
            return b.g(self._canopy(PX,PY,mask,'snow',leafs=(1,12,13,14,7),trunk=(8,9)),4)
        if kind=='mountain':
            snowy=under=='snow'
            out=(lambda a,b2:snow_p3(a,b2)) if snowy else grass_p3
            def rock(X2,Y2):
                x=X2%16;y=Y2%16;half=(y+1)/2.0+0.6
                dx=x+0.5-8
                if abs(dx)<half:
                    if abs(abs(dx)-half)<0.8:return 1
                    if y<4+int(2*H(X2//2,0,103)):return 9 if dx<0.5 else 10
                    if dx<-0.5:return 8 if H(X2,Y2,104)>0.25 else 7
                    if dx<1:return 7
                    return 6 if H(X2,Y2,105)>0.2 else 1
                return 6 if H(X2//2,Y2//2,106)>0.3 else 7
            def f(x,y):return mass(PX+x,PY+y,mask,rock,out,1,8,6,round_=3.0,bump=1.2,seed=6)
            return b.g(f,3)
        if kind=='roof':   # P5: shingle rows, a lit ridge, a dark eave with outline
            def f(x,y):
                X2=X*8+x
                row=y//3;c=3 if (y%3)!=2 else 2
                if (X2+row*4)%8==0 and y%3!=2:c=2
                if (X2+row*4)%8==1 and y%3==0:c=4
                if mask&1 and y==0:return 1
                if mask&1 and y==1:return 4
                if mask&4 and y==6:return 2
                if mask&4 and y==7:return 1
                if mask&8 and x==0:return 1
                if mask&2 and x==7:return 1
                if mask&8 and x==1:return 4 if c!=2 else 3
                if mask&2 and x==6:return 2
                return c
            return b.g(f,5)
        if kind=='wall':   # P5: plaster between timber posts, a lit window, stone base
            def f(x,y):
                c=6 if H(X*8+x,y,151)>0.15 else 5
                if y==0:c=8
                if x==0:c=8
                if x==7:c=1 if mask&2 else 8
                if mask&8 and x==0:c=1
                win=var%2==0
                if win and 2<=x<=5 and 1<=y<=4:
                    c=10
                    if (x,y) in((2,1),(3,1),(2,2)):c=11
                    if x in(2,5) and False:c=8
                if win and y==5 and 2<=x<=5:c=9
                if y==6:c=12 if (x+X)%3 else 13
                if y==7:c=1
                return c
            return b.g(f,5)
        if kind=='door':
            def f(x,y):
                if x in(0,7):return 1
                if y==0:return 8
                if x in(1,6):return 9
                c=9 if (x%2) else 8
                if (x,y)==(5,4):c=15
                if y==7:c=1
                return c
            return b.g(f,5)
        if kind=='stonewall':   # P6: dark textured top; front face = lit bricks; outline where wall meets floor
            def f(x,y):
                X2,Y2=PX+x,PY+y
                if mask&4:      # front face
                    row=(Y2//4);xo=4 if row%2 else 0
                    c=6
                    if Y2%4==0:c=5
                    elif (X2+xo)%8==0:c=5
                    elif Y2%4==1:c=7
                    elif (X2+xo)%8==1:c=7
                    if H(X2,Y2,112)>0.9 and c==6:c=11            # moss on bricks
                    if y==0 and mask&4:c=1 if not (mask&1) else c
                    if y==7:c=1
                    if mask&8 and x==0:c=1
                    if mask&2 and x==7:c=1
                    return c
                n=H(X2//2,Y2//2,111);c=3 if n>0.45 else 2
                if H(X2,Y2,113)>0.85:c=4
                if mask&1 and y==0:c=1
                if mask&1 and y==1:c=4
                if mask&8 and x==0:c=1
                if mask&8 and x==1:c=4
                if mask&2 and x==7:c=1
                return c
            return b.g(f,6)
        if kind=='metalwall':
            def f(x,y):
                X2,Y2=PX+x,PY+y
                if mask&4:
                    c=9 if (X2//4)%2 else 10
                    if y in(5,6):c=15 if ((X2+y)//2)%2 else 8
                    if y==0:c=11
                    if y==7:c=1
                    if mask&8 and x==0:c=1
                    if mask&2 and x==7:c=1
                    return c
                c=metaltop(X2,Y2)
                if mask&1 and y==0:c=1
                if mask&8 and x==0:c=1
                if mask&2 and x==7:c=1
                return c
            return b.g(f,4)
        if kind=='floor':
            def f(x,y):return shade(x,y,flagstone(PX+x,PY+y,var),15)
            return b.g(f,6)
        if kind=='pillar':
            frozen=var==1
            def f(x,y):
                if frozen:
                    if x in(0,7):return snow(PX+x,PY+y)
                    if x in(1,6):return 1
                    c=[2,3,4,4][min(x-2,3)] if x>=2 else 2
                    if y<2:c=7
                    if y==7:c=1
                    return c
                if x in(0,7):return shade(x,y,flagstone(PX+x,PY+y),15)
                if x in(1,6):return 1
                c=[7,6,6,5][x-2]
                if y==0:c=1
                if y in(1,2):c=4 if x<5 else 3
                if y==7:c=1
                return c
            return b.g(f,6 if not frozen else 4)
        if kind=='fence':
            def f(x,y):
                c=grass(PX+x,PY+y)
                if y==7 and 1<=x<=6:c=2                      # shadow
                if 3<=x<=4 and 1<=y<=6:c=8 if x==3 else 7     # post
                if x==2 and 1<=y<=6:c=1
                if x==5 and 1<=y<=6:c=1
                if y==1 and 2<=x<=5:c=1
                if y in(3,5):c=8 if c not in(1,) else c       # rails
                if y in(2,4) and (x<2 or x>5):c=1
                return c
            return b.g(f,1)
        if kind=='vines':
            def f(x,y):
                X2,Y2=PX+x,PY+y
                n=H(X2,Y2,121);c=13 if n>0.5 else 12
                if (X2+Y2)%5==0:c=14
                if (X2*3+Y2)%7==0:c=1
                if n>0.93:c=9                                  # berries
                if n>0.88 and n<=0.93:c=15
                if x==0 or x==7:c=1
                return c
            return b.g(f,1)
        if kind=='altar':
            def f(x,y):
                if y==0 or x in(0,7) or y==7:return 1
                c=4 if y<3 else 3
                if y==1 and 2<=x<=5:c=13
                if y==2 and 3<=x<=4:c=14
                if y==6:c=2
                return c
            return b.g(f,6)
        if kind=='wood':   # tea house floor: planks
            def f(x,y):
                X2,Y2=PX+x,PY+y
                row=Y2//4
                c=9 if H((X2+row*11)//16,row,141)>0.35 else 8
                if Y2%4==3:c=2
                elif (X2+row*11)%16==0:c=2
                elif Y2%4==0:c=10 if c==9 else 9
                if H(X2,Y2,142)>0.97:c=2                       # knots
                return shade(x,y,c,15)
            return b.g(f,6)
        if kind=='counter':
            def f(x,y):
                if y==0:return 1
                if y<3:return 10 if y==1 else 9
                if y==3:return 1
                if x in(0,7):return 1
                return 8 if (x%4) else 2
            return b.g(f,6)
        if kind=='ladder':
            def f(x,y):
                if x in(0,7) or y==0:return 1
                if x in(1,6):return 10 if y%2 else 9
                if y%3==1:return 13
                return 15
            return b.g(f,6)
        if kind=='pad':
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
                if d>1.9:return 15 if H(x,y,ord(var)%7)>0.6 else col[1]
                return col[1] if d<1 else col[0]
            return b.g(f,7)
        # ---- phase 6 (the Future and the Past's seal)
        if kind=='table':   # P5: the long boardroom table, polished, a shine along the top-left
            def f(x,y):
                X2,Y2=X*8+x,Y*8+y
                if mask&1 and y==0:return 1
                if mask&4 and y==7:return 1
                if mask&8 and x==0:return 1
                if mask&2 and x==7:return 1
                if mask&4 and y==6:return 8
                c=9
                if (X2+Y2)%11==0:c=13
                if (X2+Y2)%11==1:c=12
                return c
            return b.g(f,5)
        if kind=='laser':   # P7: a laser barrier between two dark posts (gate A cyan, gate B pink-orange)
            hi,lo=(14,13) if var==0 else (12,11)
            def f(x,y):
                if x in(0,7):return 1 if y in(0,7) else 2
                if y in(1,4,6):return 15 if (x+y+X)%4==0 else hi
                if y in(2,5):return lo if (x+X)%2 else 1
                return 1
            return b.g(f,7)
        if kind=='paywall':   # P7: gold bars and a coin slot
            def f(x,y):
                if y in(0,7):return 1
                if x%3==1:return 8 if y<3 else 7
                if x%3==2:return 6
                if (x,y) in((4,3),(4,4)) and Y%2==0:return 15
                return 1
            return b.g(f,7)
        if kind=='stairs':   # P4: metal steps going up, lit top edges
            def f(x,y):
                if x in(0,7):return 1
                c=11 if y%2==0 else 9
                if y in(0,1):c=8 if y==0 else 9
                if x==1:c=10 if c==11 else 8
                if x==6:c=8
                return c
            return b.g(f,4)
        if kind=='desk':   # P5: an office desk seen from above, a monitor glowing on every other one
            def f(x,y):
                if y==0 or x in(0,7) or y==7:return 1
                c=9 if y<5 else 8
                if y==1:c=6
                if var==0 and 2<=x<=5 and 1<=y<=3:c=11 if (x,y)==(2,1) else 10
                if var==1 and (x,y) in((5,2),(5,3),(4,3)):c=14   # a small plant
                if y==6:c=8 if x%3 else 1
                return c
            return b.g(f,5)
        if kind=='rack':   # P4: a server rack: dark metal, rows of blinking lights
            def f(x,y):
                if x in(0,7) or y==0:return 1
                if y==7:return 1
                c=8
                if y%2==1 and 1<=x<=6:c=9
                if y%2==0 and x in(2,4) and (x+y+var)%3==0:c=15
                if y%2==0 and x==5 and (y+var)%2==0:c=14
                return c
            return b.g(f,4)
        if kind=='cabinet':   # P4: a frozen filing cabinet (frost on top)
            def f(x,y):
                if x in(0,7) or y==7:return 1
                if y<2:return 7 if y==0 else 6
                c=10 if (y-2)%3 else 9
                if (y-2)%3==1 and 3<=x<=4:c=8
                return c
            return b.g(f,4)
        if kind=='carpet':   # P6 office: blue carpet with a soft diamond weave
            def f(x,y):
                X2,Y2=PX+x,PY+y
                c=9
                if (X2+Y2)%8==0 or (X2-Y2)%8==0:c=8
                if H(X2,Y2,181)>0.93:c=10
                return shade(x,y,c,15)
            return b.g(f,6)
        if kind=='roots':   # P3 (phase 7): a wall of frozen roots, woven brown with frost on the bark
            def f(x,y):
                X2,Y2=X*8+x,Y*8+y
                a=(X2+2*Y2+(0 if var==0 else 3))%10;b=(2*X2-Y2+40)%10
                c=1
                if a<3:c=3 if a==0 else 4
                if b<3:c=4 if b==1 else 2
                if c in(3,4) and H(X2,Y2,201)>0.78:c=9      # frost on the bark
                if c==2 and H(X2,Y2,202)>0.85:c=10
                return c
            return b.g(f,3)
        if kind=='icedoor':   # P4 (phase 7): the Contract Door, a block of ice with a keyhole shaped like a page
            def f(x,y):
                X2=X*8+x
                if y==0:return 1
                c=3 if (X2+y)%5 else 4
                if H(X2,y,211)>0.8:c=7
                if X%2==0 and x==7 or X%2==1 and x==0:c=2
                if (X%2==0 and x in(6,7) or X%2==1 and x in(0,1)) and 2<=y<=5:c=15 if y in(2,5) else 1
                return c
            return b.g(f,4)
        if kind=='stonestairs':   # P6 (phase 7): worn stone steps going down into the dark
            def f(x,y):
                if x in(0,7):return 1
                c=9 if y%2==0 else 8
                if y%2==1:c=15 if x>2 else 8
                if y==0:c=10
                return c
            return b.g(f,6)
        if kind=='seal':   # P6: a stone door with a carved snowflake glowing faintly gold
            def f(x,y):
                X2,Y2=X*8+x,Y*8+y
                c=6 if H(X2,Y2,191)>0.2 else 5
                if x in(0,7):c=1
                cy=4 if var==1 else (8 if var==0 else 0)
                yy=Y2%24-12+cy
                if var==1 and (x==3 or y==3 or abs(x-3)==abs(y-3)) and 1<=x<=6 and 0<=y<=6:c=13
                if var!=1 and x==3 and 1<=x<=6:c=7
                return c
            return b.g(f,6)
        raise KeyError(kind)
    def _canopy(self,PX,PY,mask,under,leafs,trunk,pine=False):
        o,d,m,l,h=leafs
        out=(lambda X2,Y2:grass(X2,Y2)) if under!='snow' else snow
        def leaf(X2,Y2):
            x=X2%16;y=Y2%16
            if pine:
                tier=y%6;half=1.5+tier*1.1;dx=abs(x+0.5-8)
                if dx>half:return o if dx<half+1 else d
                if tier==5:return d
                if x<7 and tier<3:return h if tier==0 or H(X2,Y2,135)>0.6 else l
                return m if x<9 else d
            dx=x+0.5-8;dy=y+0.5-7.5;r=math.hypot(dx,dy)
            if r>7.4:return o if r<8.2 else d
            t=-(dx+dy)/(1.4142*7.4)
            n=H(X2//2,Y2//2,134)
            if t>0.55:return h if n>0.35 else l
            if t>0.15:return l if n>0.35 else m
            if t>-0.35:return m if n>0.25 else d
            return d if n>0.15 else o
        def f(x,y):
            X2,Y2=PX+x,PY+y
            c=mass(X2,Y2,mask,leaf,out,o,h,d,round_=3.4,bump=1.0,seed=7)
            if mask&4 and (Y2%16)>=8 and y>=4:   # trunks under the bottom crowns
                xx=X2%16
                if 6<=xx<=9 and c not in(o,):
                    if y==7 or xx in(6,9):return o
                    return trunk[1] if xx==7 else trunk[0]
            return c
        return f
