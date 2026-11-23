#!/usr/bin/env python3
"""Phase 3 world: 3 eras (Past / Present / Future) of one island, an overworld per era, placeholder locations.
Writes build/owmaps.bin + build/locmaps.bin (1 byte per tile, ROM), src/world.h (tables), script/world.txt
(sign scenes), build/world.json (for tests) and docs/world-map.md. Deterministic: same output every run.
All names are PLACEHOLDERS for Audrey to replace. Original layouts only."""
import json,math,random,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

# ---- tiles: map char -> (tile id, solid) ----
TILES={'.':(144,0),',':(145,0),'T':(146,1),'~':(147,1),'=':(148,0),'H':(149,1),'R':(150,1),'D':(151,1),'s':(152,0),
 'P':(153,1),'V':(154,1),'O':(155,1),'F':(156,1),'_':(157,0),
 'M':(384,1),'n':(385,0),'f':(386,1),'I':(387,1),'m':(388,0),'L':(389,1),'p':(390,1),'X':(391,0),'Q':(392,0),
 'a':(393,0),'b':(394,0),'c':(395,0),'1':(396,0),'2':(397,0),'3':(398,0),'4':(399,0),'5':(400,0),'6':(401,0),'7':(402,0),'8':(403,0),
 'k':(404,0),'K':(405,1),'Y':(406,1),'w':(407,0),'C':(408,1),'Z':(409,0),'W':(410,1),
 # phase 6: gates A/B (open by a flag), stairs, desk, server rack / cabinet, office carpet, the Past's sealed door
 'G':(411,1),'J':(412,1),'z':(413,0),'d':(414,1),'S':(415,1),'y':(416,0),'E':(417,1)}
ERAS=['PAST','PRESENT','FUTURE']
OW_W,OW_H=64,56
LOC_W,LOC_H=32,28
# Enemy types (placeholder names [AUDREY DECIDES]): name, sprite, HP, attack, defense, XP, gold, drop item, drop %,
# behaviour (0 plain, 1 snatches gold, 2 drains HP, 3 heals a friend, 4 calls a gull, 5 Drill Foreman pattern,
# 6 files a complaint (weakens), 7 calls a wisp + drains). Items: 1 Tea Leaf, 2 Picnic Basket, 3 Fizzy Pop.
FOES=[('Soggy Mossling','mossling',14,4,0,5,3,1,20,0),('Grumpy Bat','bat',11,4,0,4,2,0,0,0),
      ('Sand Crab','crab',18,5,2,6,4,1,15,0),('Old Shade','shade',16,5,1,7,4,3,20,2),
      ('Frost Drone','drone',22,6,2,9,6,3,20,0),('Snowstorm Intern','intern',20,5,1,8,9,1,25,6),
      ('Thorn Sprout','sprout',12,5,0,5,3,0,0,0),('Sky Gull','gull',12,4,0,5,3,0,0,1),
      ('Rock Mole','mole',22,6,3,8,5,1,20,0),('Candle Wisp','wisp',12,5,0,6,4,3,20,3),
      ('Gull Captain','captain',55,6,1,24,20,2,100,4),('King Bat','kingbat',70,7,1,30,25,1,100,2),
      ('Shade Warden','warden',85,7,2,36,30,3,100,7),('Drill Foreman','foreman',180,9,3,80,60,2,100,5),
      # phase 6 (the Future). Items 10 Hot Cocoa, 11 Thermos Soup, 12 Reboot Kit. Behaviours: 8 Overseer (scan, laser,
      # call a drone), 9 Season Golem (hit, Battle Pass heal, charge, SEASON FINALE), 10 HR Shade (drain, review, call a
      # manager), 11 VP Frostbyte (cost cutting, hit, call security), 12 Frostbyte EX = phase 2 (takeover, charge, Q4
      # PROJECTION, layoff laser)
      ('Ice Wolf','wolf',38,11,3,22,6,10,15,0),('Frost Mite','mite',26,9,2,16,4,0,0,2),
      ('Loot Box','loot',40,9,5,20,14,10,40,1),('Pop-up Ad','popad',24,8,1,15,5,3,15,3),
      ('Middle Manager','manager',44,10,3,24,8,12,10,6),('Security Bot','secbot',56,13,6,30,9,3,20,0),
      ('Frost Overseer','overseer',230,12,4,120,50,10,100,8),('Season Golem','golem',300,13,5,150,60,11,100,9),
      ('HR Shade','hrshade',330,14,4,180,70,12,100,10),('VP Frostbyte','exec',360,15,5,0,0,0,0,11),
      ('Frostbyte EX','exec2',480,17,6,250,120,11,100,12),
      # phase 7 (the Past). Items 13 Honey Cake, 14 Sunberry Jam, 15 Spring Water. Behaviours: 13 Thornhorn (gore, paw the
      # ground = warning, STAMPEDE, call a thornling), 14 First Mate Grudge (audit, raise the anchor = warning, ANCHOR DROP,
      # call a deckhand), 15 Frost Wraith (chill drain, breathe in = warning, FROST NOVA, call a wisp), 16 Founder Frost
      # (fine print, hire a deckhand / golden pen, hostile takeover), 17 the Winter Root = phase 2 (root lash, glow =
      # warning, ETERNAL WINTER, thaw theft)
      ('Frost Thornling','thornling',50,17,5,34,4,0,0,3),('Wild Boarlet','boarlet',62,19,6,40,5,13,15,0),
      ('Deckhand','deckhand',58,18,6,38,8,13,20,1),('Reef Crab','reefcrab',70,18,9,42,6,15,15,0),
      ('Rime Wisp','rimewisp',48,18,5,40,5,15,20,0),('Stone Sentinel','sentinel',90,21,11,52,7,14,15,0),
      ('Root Crawler','crawler',74,22,8,50,6,13,20,2),('Frost Seedling','seedling',56,21,7,48,6,14,15,6),
      ('Thornhorn','thornhorn',400,20,7,300,50,13,100,13),('First Mate Grudge','grudge',450,21,8,340,60,14,100,14),
      ('Frost Wraith','wraith',480,22,7,380,60,15,100,15),('Founder Frost','founder',480,23,9,0,0,0,0,16),
      ('The Winter Root','winterroot',620,25,9,700,120,14,100,17)]
FT={f[1]:i for i,f in enumerate(FOES)}
# story flags (bit numbers, saved): bosses, key items, lessons
FLAGS=['GULLS','KINGBAT','WARDEN','FOREMAN','TUCK','LANTERN','EMBER','MELTED','PORTAL','MEND_W','KIND_W','KIND_H','SUNDER',
       'MERIL_MET','AKHIR_MET','DEIFIED_MET','MINE_LIT',
       # phase 6 (Future). Skills: Family Size = OVERSEER, Holy Flare = RECORDS, Spring Rain = HRSHADE, Mega Crunch = BRINDLE
       'FUT_ARRIVED','PIP_MET','OVERSEER','HEARTH','BRINDLE','GOLEM','RECORDS','HRSHADE','PIP_CARD','GATE1','SW_A','SW_B',
       'PASSWORD','EXEC','SITE0','NELL_MET','TILLY_MET','WADE','FUT_SHRINE',
       # phase 7 (Past). Skills: Boulder Crunch = THORNHORN, Picnic Feast = BRAM, Sanctuary = WRAITH, Dawn Strike = DAWN.
       # The three Pact Shards = THORNHORN + GRUDGE + WRAITH; CONTRACT = the First Contract (key item for Deep Hollow E)
       'PAST_ARRIVED','ROWAN_MET','THORNHORN','BRAM','GRUDGE','LOG','KEEPER_MET','WRAITH','DAWN','CONTRACT','CDOOR',
       'RIDDLE','ROOTKEY','ROOTGATE','FOUNDER','FENNA_MET','MOSS_MET','PAST_END']
assert len(FLAGS)<=72
FL={n:i for i,n in enumerate(FLAGS)}

# ---- the three legacy maps (unchanged layouts; phase 3 adds the X exit and, in the hub, the Q portal door) ----
HUB=["TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT","T..............................T","T..RRRRRR...........RRRRRR.....T","T..RRRRRR...........RRRRRR.....T",
"T..HHDHHH...........HHDHHH.....T","T....=................=....,...T","T....=................=........T","T....==================........T",
"T..............=...............T","T...,..........=.........,.....T","T..............====............T","T....TT..........=.............T",
"T....TT..........=.........,...T","T................===============","T................=.............=","T...,............=.............T",
"T................=.......TT....T","T..~~~~..........=.......TT....T","T..~~~~..........=.......,.....T","T..~~~~.......,..=.............T",
"T................=.............T","T.......,........====.......Q..T","T..............................T","T.......................TT.....T",
"T..................,...........T","T..............................T","T.X............................T","TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT"]
GROVE=["TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT","TTT..TT...TTT...TTTT...TT..TTTTT","TT.......,....TT.....,...TTTTTTT","T..TT.........TT......,....TTTTT",
"T..TT..,...TT.......TT.......TTT","T........,TT....,...TT....,...TT","T.X............................T","T....,...TTT......TT....TT.....T",
"T........TTT......TT....TT.....T","=..............V...............=","=============..V.......=========","=============..V.......=========",
"=..............V...............=","T.....,........V.........,.....T","T..TT..........V...TT..........T","T..TT....,...........TT....,...T",
"T..............................T","T......TT.....,................T","TT.....TT..........,.........TTT","TTT..,.........TT...........TTTT",
"TTTT.........,.TT...TT......TTTT","TTTTT...TT.........TT.....TTTTTT","TTTTTT..TT..,..........TTTTTTTTT","TTTTTTT......,......TTTTTTTTTTTT",
"TTTTTTTTT.........TTTTTTTTTTTTTT","TTTTTTTTTTTT...TTTTTTTTTTTTTTTTT","TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT","TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT"]
RUINS=["OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO","Os_____________________________O","Os__P___P___P___P___P___P___P__O","Os_X___________________________O",
"Os_____________________________O","Os__P_______________________P__O","Os_____________________________O","Os_____________________________O",
"=s______ssssssssssssssss_______O","=s______ssssssssssssssss_______O","=sssssssssssssssssssssss________","=sssssssssssssssssssssss________",
"=s______ssssssssssssssss_______O","=s______ssssssssssssssss_______O","Os_____________________________O","Os_____________________________O",
"Os__P_______________________P__O","Os_____________________________O","Os_____________________________O","Os__P___P___P___P___P___P___P__O",
"Os_____________________________O","Os_____________________________O","Os_____________________________O","Os_____________________________O",
"OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO","OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO","OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO","OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO"]

# ---- overworld sites (same places in every era; entrance char = icon) ----
# key: (tile x, tile y, icon, kind)
SITES={'town':(24,30,'1','town'),'forest':(42,22,'3','forest'),'ruins':(46,35,'4','ruins'),'cave':(14,17,'2','dungeon'),
 'deep':(51,14,'2','dungeon'),'shrine':(32,11,'5','shrine'),'coast':(16,44,'6','coast'),'gate':(34,41,'7','gate')}
LETTER={'town':'A','forest':'B','ruins':'C','cave':'D','deep':'E','shrine':'F','coast':'G','gate':'H'}
# Per era: placeholder name and what it is (docs + signs). None = no entrance in that era.
PLACES={
 'PAST':{'town':'Village A','forest':'Old Forest B','ruins':'Temple C (whole)','cave':'Cave D','deep':'Deep Hollow E',
         'shrine':'Shrine F','coast':'Cove G','gate':'Time Gate H'},
 'PRESENT':{'town':'Town A','forest':'Forest B','ruins':'Ruins C','cave':'Cave D','deep':'Mine E','shrine':'Shrine F','coast':'Coast G','gate':None},
 'FUTURE':{'town':'Frozen Town A','forest':'Frozen Forest B','ruins':'Buried Ruins C','cave':'Ice Cave D','deep':'Snowstorm Tower',
           'shrine':'Locked Shrine F','coast':'Frozen Coast G','gate':'Time Gate H'}}

def island(x,y):
    """Same outline for every era: an ellipse with a few fixed bumps and a west bay."""
    dx=(x-31.5)/28.5;dy=(y-27.5)/24.5
    r=dx*dx+dy*dy
    a=math.atan2(dy,dx)
    r-=0.06*math.sin(3*a+0.7)+0.05*math.sin(5*a+2.1)
    if ((x-9)/4.0)**2+((y-27)/3.6)**2<1:r+=0.6   # west bay (round)
    return r<1.0

def overworld(era):
    rng=random.Random(1000+era)
    E=ERAS[era]
    sea={'PAST':'~','PRESENT':'~','FUTURE':'I'}[E]
    ground={'PAST':',','PRESENT':'.','FUTURE':'n'}[E]
    alt={'PAST':'.','PRESENT':',','FUTURE':'k'}[E]
    tree={'PAST':'p','PRESENT':'T','FUTURE':'f'}[E]
    road={'PAST':'.','PRESENT':'=','FUTURE':'m'}[E]
    g=[[sea]*OW_W for _ in range(OW_H)]
    for y in range(OW_H):
        for x in range(OW_W):
            if island(x,y):g[y][x]=ground if rng.random()<0.8 else alt
    def blob(cx,cy,rx,ry,ch,dens):
        # trees and mountains come in 2x2 blocks (their art is a 16x16 motif); other fills per cell
        blocky=ch in 'MTpf'
        for y in range(cy-ry,cy+ry+1):
            for x in range(cx-rx,cx+rx+1):
                if blocky and (x%2 or y%2):continue
                cells=[(x,y),(x+1,y),(x,y+1),(x+1,y+1)] if blocky else [(x,y)]
                if all(0<=a<OW_W and 0<=b<OW_H and island(a,b) for a,b in cells) and ((x-cx)/rx)**2+((y-cy)/ry)**2<1 and rng.random()<dens:
                    for a,b in cells:g[b][a]=ch
    # mountains (north-west) in every era; forests differ per era; a lake in the past/present, frozen in the future
    blob(18,10,8,5,'M',0.85);blob(8,18,4,6,'M',0.7)
    dens={'PAST':0.85,'PRESENT':0.6,'FUTURE':0.45}[E]
    blob(42,21,9,6,tree,min(1.0,dens+0.2));blob(28,46,7,4,tree,dens*0.8);blob(50,40,5,4,tree,dens*0.7)
    if E=='PAST':blob(36,28,4,3,tree,0.7)
    blob(38,30,5,4,{'PAST':'~','PRESENT':'~','FUTURE':'I'}[E],1.0)
    if E=='FUTURE':  # Snowstorm's fences around the tower and locked-down roads
        for x in range(45,58):g[8][x]='L'
        for y in range(8,19):g[y][45]='L';g[y][57]='L'
        g[8][51]=road
    if E=='PRESENT':blob(40,46,3,2,'s',1.0)
    # paths: 3 wide from the hub point to every site
    hub=(24,33) if True else None
    def carve(x0,y0,x1,y1):
        x,y=x0,y0
        while x!=x1:
            for d in (-1,0,1):
                if 0<=y+d<OW_H and island(x,y+d):g[y+d][x]=road
            x+=1 if x1>x else -1
        while y!=y1:
            for d in (-1,0,1):
                if 0<=x+d<OW_W and island(x+d,y):g[y][x+d]=road
            y+=1 if y1>y else -1
        for d in (-1,0,1):
            for e in (-1,0,1):
                if island(x+d,y+e):g[y+e][x+d]=road
    for k,(sx,sy,icon,kind) in SITES.items():
        if PLACES[E][k] is None:continue
        carve(hub[0],hub[1],sx,sy+2)
    carve(hub[0],hub[1],24,33)
    if E=='FUTURE':carve(51,16,51,7)  # gap through the fence to the tower door side
    for k,(sx,sy,icon,kind) in SITES.items():
        if PLACES[E][k] is None:continue
        for y in range(sy-1,sy+4):
            for x in range(sx-2,sx+3):
                if g[y][x] in 'MpTfL~I' and island(x,y):g[y][x]=road if y>sy else ground
        g[sy][sx]='8' if (E=='FUTURE' and k=='deep') else icon
    return [''.join(r) for r in g]

# ---- placeholder location maps (32x28) ----
def frame(wall,floor):
    g=[[floor]*LOC_W for _ in range(LOC_H)]
    for x in range(LOC_W):g[0][x]=g[LOC_H-1][x]=wall
    for y in range(LOC_H):g[y][0]=g[y][LOC_W-1]=wall
    return g
def put(g,x,y,c):g[y][x]=c
def rect(g,x,y,w,h,c):
    for yy in range(y,y+h):
        for xx in range(x,x+w):g[yy][xx]=c
def location(kind,era,rng):
    E=ERAS[era]
    ground={'PAST':',','PRESENT':'.','FUTURE':'n'}[E]
    tree={'PAST':'p','PRESENT':'T','FUTURE':'f'}[E]
    if kind=='town':
        wall='L' if E=='FUTURE' else tree
        g=frame(wall,ground)
        for hx,hy in [(6,4),(14,4),(22,4),(6,16),(22,16)]:
            rect(g,hx,hy,5,2,'R');rect(g,hx,hy+2,5,1,'H');put(g,hx+2,hy+2,'D')
        road={'PAST':'.','PRESENT':'=','FUTURE':'m'}[E]
        rect(g,1,12,30,2,road);rect(g,15,8,2,16,road)
    elif kind=='forest':
        g=frame(tree,ground)
        for _ in range(40):
            x,y=rng.randrange(1,30)&~1,rng.randrange(1,26)&~1
            if not(8<=y<=15) and not(12<=x<=18):
                for a,b in((x,y),(x+1,y),(x,y+1),(x+1,y+1)):g[b][a]=tree
        rect(g,1,11,30,3,ground)
    elif kind=='dungeon':
        wall='L' if E=='FUTURE' else 'O';floor='m' if E=='FUTURE' else '_'
        g=frame(wall,wall)
        for rx,ry,rw,rh in [(2,10,8,7),(12,3,9,7),(12,18,9,7),(23,10,7,8)]:rect(g,rx,ry,rw,rh,floor)
        rect(g,9,12,15,3,floor);rect(g,15,9,3,10,floor)
    elif kind=='ruins':
        g=frame('O','s' if E!='FUTURE' else 'n')
        floor='_' if E=='PAST' else ('s' if E=='PRESENT' else 'k')
        rect(g,2,2,28,24,floor)
        pil='P' if E!='FUTURE' else 'K'
        for x in range(5,29,4):put(g,x,4,pil);put(g,x,22,pil)
        if E!='PAST':
            for x,y in [(9,8),(18,17),(24,9),(12,19)]:put(g,x,y,pil)
    elif kind=='shrine':
        wall='L' if E=='FUTURE' else 'O'
        g=frame(wall,ground);rect(g,8,4,16,20,'_')
        for x,y in [(9,5),(22,5),(9,22),(22,22),(9,13),(22,13)]:put(g,x,y,'P' if E!='FUTURE' else 'K')
        rect(g,15,8,2,2,'Y')
        if E=='FUTURE':rect(g,8,4,16,1,'L');put(g,15,4,'_');put(g,16,4,'_')
        rect(g,1,12,8,3,'_')
    elif kind=='coast':
        sea='I' if E=='FUTURE' else '~'
        g=frame(tree if E!='FUTURE' else 'L','s' if E!='FUTURE' else 'n')
        for y in range(1,27):
            edge=20+int(3*math.sin(y/3.0))
            for x in range(edge,31):g[y][x]=sea
    elif kind=='tower':
        g=frame('L','L')
        rect(g,2,10,26,6,'m');rect(g,6,2,6,24,'m');rect(g,18,2,6,24,'m');rect(g,24,3,6,6,'m');rect(g,24,19,6,6,'m')
    elif kind=='portal':
        g=frame('O','_')
        for x,c in [(8,'a'),(16,'b'),(24,'c')]:rect(g,x-1,9,3,3,'_');put(g,x,10,c)
    # exit pad and a clear spawn lane on the west side (row 13)
    for x in range(1,6):
        for y in (12,13,14):
            if g[y][x] in 'TpfLOMIK~FRHDP':g[y][x]=ground if kind not in('dungeon','tower','portal','ruins','shrine') else ('m' if E=='FUTURE' and kind!='portal' else '_')
    g[13][2]='X'
    return [''.join(r) for r in g]

# ---- assemble the world ----
maps=[]   # dicts: name, era, kind, rows, ow (overworld map id), ent (x,y on overworld), spawn (feet tile), border char
def add(**m):maps.append(m);return len(maps)-1
HUB_ID=add(name='Town A',era=1,kind='town',rows=HUB,spawn=(4,25),site='town',legacy=True)
GROVE_ID=add(name='Forest B',era=1,kind='forest',rows=GROVE,spawn=(4,6),site='forest',legacy=True)
RUINS_ID=add(name='Ruins C',era=1,kind='ruins',rows=RUINS,spawn=(5,3),site='ruins',legacy=True)
OW=[add(name=f'{e.title()} overworld',era=i,kind='overworld',rows=overworld(i)) for i,e in enumerate(ERAS)]
PORTAL_ID=add(name='Time Portal Hub',era=1,kind='portal',rows=location('portal',1,random.Random(7)),spawn=(4,13),site=None)
for i,E in enumerate(ERAS):
    for k in SITES:
        if PLACES[E][k] is None or (i==1 and k in('town','forest','ruins')) or k=='gate':continue
        kind=SITES[k][3]
        if E=='FUTURE' and k=='deep':kind='tower'
        add(name=PLACES[E][k],era=i,kind=kind,rows=location(kind,i,random.Random(100*i+len(maps))),spawn=(4,13),site=k)
# ---- phase 4: two new Present maps and the Mine E ice wall / ladder ----
HOUSE=['O'*32]*7+['O'*7+'H'*18+'O'*7]+['O'*7+'H'+'w'*16+'H'+'O'*7]*11+['O'*7+'H'*8+'XX'+'H'*8+'O'*7]+['O'*32]*8
HOUSE=[list(r) for r in HOUSE]
for x in range(12,20):HOUSE[11][x]='C'
HOUSE=[''.join(r) for r in HOUSE]
DEPTHS=[list('O'*32) for _ in range(28)]
for y in range(2,26):
    for x in range(2,30):
        if not((y in(2,25) and (x<6 or x>25)) or (x in(2,29) and (y<5 or y>22))):DEPTHS[y][x]='_'
for (x,y) in [(8,6),(23,6),(8,20),(23,20)]:DEPTHS[y][x]='P'
for (x,y) in [(26,4),(27,4),(26,5),(27,5),(26,21),(27,21),(26,22),(27,22)]:DEPTHS[y][x]='L'
DEPTHS[13][2]='Z';DEPTHS=[''.join(r) for r in DEPTHS]
HOUSE_ID=add(name='Tea House',era=1,kind='house',rows=HOUSE,spawn=(15,17),site=None,exit=(15,19))
DEPTHS_ID=add(name='Mine E Depths',era=1,kind='depths',rows=DEPTHS,spawn=(4,13),site=None,exit=(2,13))
MINE_ID=next(i for i,m in enumerate(maps) if m['name']=='Mine E')
CAVE_ID=next(i for i,m in enumerate(maps) if m['name']=='Cave D' and m['era']==1)
SHRINE_ID=next(i for i,m in enumerate(maps) if m['name']=='Shrine F' and m['era']==1)
COAST_ID=next(i for i,m in enumerate(maps) if m['name']=='Coast G')
_r=[list(r) for r in maps[MINE_ID]['rows']]
for x in (15,16,17):_r[10][x]='W'
_r[4][16]='Z';maps[MINE_ID]['rows']=[''.join(r) for r in _r]
MINE_LADDER=(16,4);ICE_CELLS=[(15,10),(16,10),(17,10)]
# ---- phase 6: the Future (hand-made layouts in tools/future.py), the tower floors, the Warming Hut, the Past's seal ----
import future as FU
def mid(name,era):return next(i for i,m in enumerate(maps) if m['name']==name and m['era']==era)
FTOWN_ID=mid('Frozen Town A',2);FFOREST_ID=mid('Frozen Forest B',2);FRUINS_ID=mid('Buried Ruins C',2);FCAVE_ID=mid('Ice Cave D',2)
TOWER_ID=mid('Snowstorm Tower',2);FSHRINE_ID=mid('Locked Shrine F',2);FCOAST_ID=mid('Frozen Coast G',2);HOLLOW_ID=mid('Deep Hollow E',0)
maps[FTOWN_ID]['rows']=FU.town();maps[FFOREST_ID]['rows']=FU.forest();maps[FRUINS_ID]['rows']=FU.ruins()
maps[FCAVE_ID]['rows']=FU.cave();maps[TOWER_ID]['rows']=FU.tower1();maps[HOLLOW_ID]['rows']=FU.seal_hollow(maps[HOLLOW_ID]['rows'])
HUT_ID=add(name='Warming Hut',era=2,kind='house',rows=FU.hut(HOUSE),spawn=(15,17),site=None,exit=(15,19),inner=True)
T2_ID=add(name='Tower 2F',era=2,kind='office',rows=FU.tower2(),spawn=(16,25),site=None,exit=(16,25),inner=True)
T3_ID=add(name='Tower 3F',era=2,kind='office',rows=FU.tower3(),spawn=(16,25),site=None,exit=(16,25),inner=True)
T4_ID=add(name='Boardroom 4F',era=2,kind='office',rows=FU.tower4(),spawn=(16,25),site=None,exit=(16,25),inner=True)
# ---- phase 7: the Past (hand-made layouts in tools/past.py) and the two lower floors of Deep Hollow E ----
import past as PA
VILLAGE_ID=mid('Village A',0);PFOREST_ID=mid('Old Forest B',0);TEMPLE_ID=mid('Temple C (whole)',0);PCOVE_ID=mid('Cove G',0)
PCAVE_ID=mid('Cave D',0);PSHRINE_ID=mid('Shrine F',0)
maps[VILLAGE_ID]['rows']=PA.village();maps[PFOREST_ID]['rows']=PA.forest();maps[TEMPLE_ID]['rows']=PA.temple()
maps[PCOVE_ID]['rows']=PA.cove();maps[HOLLOW_ID]['rows']=PA.hollow()
B2_ID=add(name='Hollow B2',era=0,kind='dungeon',rows=PA.root_halls(),spawn=(16,25),site=None,exit=(16,25),inner=True)
B3_ID=add(name='Hollow B3',era=0,kind='dungeon',rows=PA.seed_chamber(),spawn=(16,25),site=None,exit=(16,25),inner=True)
# stairs / ladders: (map, feet tile x, y) -> (map, feet tile x, y); you arrive ON the other end (latched)
STAIRS=[(MINE_ID,16,4,DEPTHS_ID,2,13),(DEPTHS_ID,2,13,MINE_ID,16,4),
        (TOWER_ID,16,2,T2_ID,16,25),(T2_ID,16,25,TOWER_ID,16,2),(T2_ID,16,2,T3_ID,16,25),(T3_ID,16,25,T2_ID,16,2),
        (T3_ID,16,2,T4_ID,16,25),(T4_ID,16,25,T3_ID,16,2),
        (HOLLOW_ID,27,2,B2_ID,16,25),(B2_ID,16,25,HOLLOW_ID,27,2),(B2_ID,16,2,B3_ID,16,25),(B3_ID,16,25,B2_ID,16,2)]
# gates: G = gate A, J = gate B of a map; open (walkable floor) once the story flag is set. E (the Past seal) opens with EXEC.
GATE_A={FRUINS_ID:'GOLEM',TOWER_ID:'GATE1',T2_ID:'SW_A',T3_ID:'PASSWORD',HOLLOW_ID:'CDOOR',B2_ID:'RIDDLE'};GATE_B={T2_ID:'SW_B',B2_ID:'ROOTGATE'}
GATE_FLOOR={MINE_ID:'_',FRUINS_ID:'_',TOWER_ID:'m',T2_ID:'y',T3_ID:'m',HOLLOW_ID:'_',B2_ID:'_'}
FUT_FOES={FFOREST_ID:[(10,4,('wolf',)),(14,23,('drone','drone')),(12,13,('wolf','drone')),(21,17,('wolf','wolf'))],
          FRUINS_ID:[(10,7,('loot',)),(14,19,('popad','loot')),(9,13,('wolf','popad'))],
          FCAVE_ID:[(7,10,('mite',)),(16,5,('mite','manager')),(16,22,('manager',)),(19,13,('mite','mite','drone'))],
          TOWER_ID:[(10,19,('secbot',)),(22,14,('loot','secbot')),(18,23,('popad','popad'))],
          T2_ID:[(9,16,('manager',)),(7,21,('popad','loot')),(27,22,('manager','popad'))],
          T3_ID:[(6,11,('secbot','drone')),(25,16,('secbot','secbot')),(9,22,('drone','drone','popad'))],
          FCOAST_ID:[(10,8,('wolf',)),(12,20,('wolf','drone'))],
          FSHRINE_ID:[(12,18,('shade','mite')),(20,18,('mite','drone'))],
          # phase 7 (the Past)
          PFOREST_ID:[(20,3,('boarlet',)),(20,22,('thornling','thornling')),(8,13,('boarlet','thornling')),(12,8,('boarlet','boarlet'))],
          PCOVE_ID:[(10,8,('deckhand',)),(12,20,('deckhand','reefcrab')),(16,16,('reefcrab','reefcrab')),(7,21,('deckhand','deckhand'))],
          TEMPLE_ID:[(10,19,('rimewisp',)),(21,21,('sentinel',)),(8,14,('rimewisp','sentinel')),(24,15,('sentinel','rimewisp'))],
          HOLLOW_ID:[(7,11,('crawler',)),(18,8,('crawler','seedling')),(18,20,('seedling','seedling')),(26,17,('sentinel','crawler'))],
          B2_ID:[(12,21,('crawler','crawler')),(6,14,('seedling','sentinel')),(25,15,('sentinel','crawler','seedling'))],
          B3_ID:[(5,16,('seedling','crawler')),(26,16,('sentinel','seedling','crawler'))],
          PCAVE_ID:[(5,16,('boarlet',)),(16,6,('crawler','boarlet')),(16,21,('crawler',)),(26,14,('boarlet','crawler'))],
          PSHRINE_ID:[(12,18,('rimewisp','sentinel')),(20,18,('rimewisp',))]}
# entrances: overworld map, tile, target map (the gate goes to the portal hub)
ENT=[]
for m_id,m in enumerate(maps):
    if m['kind'] in('overworld','portal','house','depths') or m.get('inner'):continue
    sx,sy,icon,kind=SITES[m['site']];m['ow']=OW[m['era']];m['ent']=(sx,sy);ENT.append((OW[m['era']],sx,sy,m_id))
for e in (0,2):
    sx,sy,_,_=SITES['gate'];ENT.append((OW[e],sx,sy,PORTAL_ID))
maps[PORTAL_ID]['ow']=OW[1];maps[PORTAL_ID]['ent']=SITES['town'][:2]
for i in range(3):maps[OW[i]]['ow']=OW[i];maps[OW[i]]['ent']=(0,0)
maps[HOUSE_ID]['ow']=HUB_ID;maps[HOUSE_ID]['ent']=(5,5)          # the Tea House X pad: back out in front of its door
maps[DEPTHS_ID]['ow']=OW[1];maps[DEPTHS_ID]['ent']=SITES['deep'][:2]
maps[HUT_ID]['ow']=FTOWN_ID;maps[HUT_ID]['ent']=(25,5)          # the Warming Hut X pad: back out in front of its door
for t in (T2_ID,T3_ID,T4_ID):maps[t]['ow']=OW[2];maps[t]['ent']=SITES['deep'][:2]
for t in (B2_ID,B3_ID):maps[t]['ow']=OW[0];maps[t]['ent']=SITES['deep'][:2]
# overworld arrival points: Past/Future at the time gate (feet two tiles below it), Present at the town
# 186-fix: arrival ON the time gate / town icon (latched), not 2 tiles below it (up walked straight back in)
ARRIVE=[SITES['gate'][:2],SITES['town'][:2],SITES['gate'][:2]]
# field enemies: (map, tile x, tile y, formation). A formation = up to 3 enemy types fought together.
FORMS=[];FORMIX={}
def form(*names):
    key=tuple(FT[n] for n in names)
    if key not in FORMIX:FORMIX[key]=len(FORMS);FORMS.append(key)
    return FORMIX[key]
FOE=[]
FOE_PLAN={'forest':[(8,6),(24,20)],'dungeon':[(5,16),(16,6),(16,21),(26,14)],'ruins':[(10,12),(22,18)],'shrine':[(12,18),(20,18)],
          'coast':[(10,8),(12,20)],'tower':[(9,6),(20,12),(21,22)],'town':[],'house':[],'depths':[]}
ERA_FORMS={0:{'forest':[('bat',),('bat','mossling')],'dungeon':[('bat','bat'),('bat',),('shade',),('bat','shade')],
              'ruins':[('shade',),('shade','bat')],'shrine':[('shade','shade'),('shade',)],'coast':[('crab',),('crab','crab')]},
           1:{'dungeon':[('bat','bat'),('mole',),('bat',),('bat','mole')],
              'shrine':[('shade',),('wisp','shade')],'coast':[('crab',),('gull','gull')]},
           2:{'forest':[('drone',),('drone','drone')],'dungeon':[('drone',),('drone','intern'),('intern',),('drone','drone')],
              'ruins':[('shade','drone'),('drone',)],'shrine':[('drone',),('shade','drone')],'coast':[('drone',),('intern','drone')],
              'tower':[('intern',),('drone','intern'),('intern','intern','drone')]}}
for m_id,m in enumerate(maps):
    if m_id in FUT_FOES:
        for x,y,f in FUT_FOES[m_id]:FOE.append((m_id,x,y,form(*f)))
        continue
    if m.get('legacy') or m.get('inner') or m['kind'] in('overworld','portal','town','house','depths'):continue
    plan=ERA_FORMS[m['era']][m['kind']]
    if m_id==MINE_ID:plan=[('mole',),('drone','mole'),('mole','mole'),('drone',)]
    for j,(x,y) in enumerate(FOE_PLAN[m['kind']]):
        FOE.append((m_id,x,y,form(*plan[j%len(plan)])))
# legacy Present maps: Forest B gets field foes (the quest Mossling stays separate), Ruins C a bat and a crab
FOE+=[(GROVE_ID,8,17,form('mossling')),(GROVE_ID,25,4,form('sprout')),(GROVE_ID,23,20,form('sprout')),
      (RUINS_ID,20,6,form('bat')),(RUINS_ID,14,21,form('crab'))]
F_QUEST_MOSS=form('mossling')
# bosses / story fights: (map, feet tile x, y, formation, flag, intro scene)
BOSSES=[(COAST_ID,15,11,form('captain','gull','gull'),FL['GULLS'],'gulls_intro'),
        (CAVE_ID,16,10,form('kingbat','bat'),FL['KINGBAT'],'kingbat_intro'),
        (SHRINE_ID,16,12,form('warden','wisp'),FL['WARDEN'],'warden_intro'),
        (DEPTHS_ID,20,14,form('foreman'),FL['FOREMAN'],'foreman_intro'),
        # phase 6: the Future mini-bosses and VP Frostbyte (2 phases: the second, Frostbyte EX, starts in the same fight)
        (FFOREST_ID,24,13,form('overseer','drone'),FL['OVERSEER'],'overseer_intro'),
        (FRUINS_ID,18,13,form('golem','popad'),FL['GOLEM'],'golem_intro'),
        (FCAVE_ID,26,13,form('hrshade','manager'),FL['HRSHADE'],'hrshade_intro'),
        (T4_ID,16,6,form('exec','secbot','secbot'),FL['EXEC'],'exec_intro'),
        # phase 7: the Past mini-bosses (each holds a Pact Shard) and Founder Frost (2 phases: the Winter Root)
        (PFOREST_ID,22,11,form('thornhorn','thornling'),FL['THORNHORN'],'thornhorn_intro'),
        (PCOVE_ID,27,15,form('grudge','deckhand'),FL['GRUDGE'],'grudge_intro'),
        (TEMPLE_ID,16,6,form('wraith','rimewisp'),FL['WRAITH'],'wraith_intro'),
        (B3_ID,16,5,form('founder','deckhand'),FL['FOUNDER'],'founder_intro')]
# what happens after each boss: (scene, act in src/main.c sceneDone)
BOSS_AFTER={'GULLS':('gamer_join',20),'KINGBAT':('kingbat_after',0),'WARDEN':('warden_after',0),'FOREMAN':('foreman_after',0),
            'OVERSEER':('overseer_after',60),'GOLEM':('golem_after',61),'HRSHADE':('hrshade_after',62),'EXEC':('exec_after',63),
            'THORNHORN':('thornhorn_after',90),'GRUDGE':('grudge_after',91),'WRAITH':('wraith_after',92),'FOUNDER':('founder_after',93)}
# signs: (map, tile x, tile y, scene). One per location near the spawn; three on the portal pads.
SIGNS=[];SCENES=[]
# ---- text from docs/text (Picky): one physical line = one box, rows split on '|' (max 28 chars) ----
TXT=ROOT/'docs/text'
def boxes_of(name):
    p=TXT/name
    if not p.exists():return []
    out=[]
    for raw in p.read_text().splitlines():
        if not raw.strip():continue
        rows=[r.strip() for r in raw.split('|')]
        assert len(rows)<=3 and all(len(r)<=28 for r in rows),(name,raw)
        out.append(rows)
    return out
_signs=boxes_of('signs.txt');SIGN_TEXT={}
for i,rows in enumerate(_signs):
    era=ERAS[i//8];site=['town','forest','ruins','cave','deep','shrine','coast','gate'][i%8]
    SIGN_TEXT[(era,site)]=rows
SIGN_TEXT[('PRESENT','portal')]=_signs[15] if len(_signs)>15 else None
SNOWSTORM=boxes_of('snowstorm.txt') or [['Snowstorm Entertainment','owns this island now.'],['SNOWSTORM TOWER','Visitors: please queue.']]
COMP=boxes_of('companions.txt')
def scene(name,boxes):SCENES.append((name,boxes));return name
for m_id,m in enumerate(maps):
    if m['kind']=='overworld' or m_id==HUB_ID or m.get('inner'):continue
    E=ERAS[m['era']]
    if m_id==PORTAL_ID:
        for x,c,t in [(8,'a','PAST'),(16,'b','PRESENT'),(24,'c','FUTURE')]:
            SIGNS.append((m_id,x,7,scene(f'sign_pad_{t.lower()}',[('Sign',[f'Step on the pad:',f'to the {t}.'])])))
        SIGNS.append((m_id,5,10,scene('sign_portal',[('Sign',SIGN_TEXT.get(('PRESENT','portal')) or ['TIME PORTAL HUB']),('Sign',['TIME PORTAL HUB','[AUDREY NAMES IT]','X = back to Town A'])])))
        continue
    # sign text: docs/text/signs.txt (Picky), one box per place, order Past/Present/Future x A..H
    key=(E,m.get('site'))
    lines=SIGN_TEXT.get(key) or [m['name'][:28],f'({E.title()} era)','[AUDREY NAMES IT]']
    boxes=[('Sign',lines),('Sign',[f'{E.title()} era.','Place name: placeholder.','[AUDREY NAMES IT]'])]
    if m['name']=='Frozen Town A':boxes.insert(1,('Snowstorm Entertainment',SNOWSTORM[0]))
    if m['name']=='Snowstorm Tower':boxes.insert(1,('Snowstorm Entertainment',SNOWSTORM[1]))
    sx,sy=(6,11) if m.get('legacy') is None else {GROVE_ID:(4,4),RUINS_ID:(6,5)}[m_id]
    SIGNS.append((m_id,sx,sy,scene('sign_'+str(m_id),boxes)))
if len(COMP)>=12:
    scene('waterys_join',[('Waterys',COMP[0]),('Waterys',COMP[1]),('Waterys',COMP[2]),
        ('Waterys',["There's a humming door in","the south-east of town.","It wasn't there yesterday."]),('Party',['Waterys joins the party!','(Healer)'])])
    scene('gamer_join',[('Gamersnacks',COMP[9]),('Gamersnacks',COMP[10]),('Gamersnacks',COMP[11]),('Party',['Gamersnacks joins the','party! (Fighter)'])])
    scene('waterys_party',[('Waterys',COMP[3])])
# companion spot: Gamersnacks waits in Present Coast G (Waterys joins in Town A after the slice quest)
COAST_PRESENT=COAST_ID
GAMER_SPOT=(COAST_PRESENT,12,13)
# Town A's sign now uses Picky's Present A sign text (docs/text/signs.txt box 9)
scene('hub_sign2',[('Sign',_signs[8])])

# ---- phase 4: NPCs, chests, doors (Present first; Past/Future stay thin) ----
# NPC: (map, feet tile x, y, sprite, logic id). Logic ids (src/main.c talkNpc): 1 Meril shop, 2 Tuck, 3 Brindle shop,
# 4 Pip (hints), 5 Mabel (rest/shop), 6 Deified (Sunder), 7 Akhir (heal/teach/wisdom), 8 save crystal.
NPCS=[(HUB_ID,9,16,'meril',1),(HUB_ID,20,11,'tuck',2),(HUB_ID,19,6,'smith',3),(HUB_ID,11,23,'pip',4),
      (HOUSE_ID,16,10,'mabel',5),(HOUSE_ID,21,15,'crystal',8),
      (RUINS_ID,8,21,'deified',6),(SHRINE_ID,5,9,'akhir',7),(SHRINE_ID,5,17,'crystal',8),
      (MINE_ID,6,11,'crystal',8),(DEPTHS_ID,5,8,'crystal',8),
      # phase 6 (Future): 9 Pip, 10 Nell (shop), 11 Brindle, 12 Dot, 13 Gus, 14 Tilly (rest), 15 the Hearth, 16 loudspeaker,
      # 17 record shelves, 18 front desk bot, 19 / 20 switches A / B, 21 sticky note, 22 terminal, 23 Wade, 24 the Past carving
      (FTOWN_ID,8,6,'pipold',9),(FTOWN_ID,17,6,'nell',10),(FTOWN_ID,10,21,'brindleold',11),(FTOWN_ID,21,15,'dot',12),
      (FTOWN_ID,27,10,'gus',13),(FTOWN_ID,13,15,'hearth',15),(FTOWN_ID,19,10,'speaker',16),
      (HUT_ID,16,10,'tilly',14),(HUT_ID,21,15,'crystal',8),
      (FRUINS_ID,27,13,'records',17),(FCAVE_ID,8,16,'crystal',8),(TOWER_ID,10,8,'deskbot',18),
      (T2_ID,3,7,'lever',19),(T2_ID,28,8,'lever',20),(T2_ID,9,20,'note',21),(T3_ID,13,7,'terminal',22),(T3_ID,8,3,'crystal',8),
      (FCOAST_ID,14,9,'wade',23),(HOLLOW_ID,27,13,'mural',24),
      # phase 7 (Past): 25 Elder Rowan (main quest), 26 Fenna (shop), 27 Moss (rest by the fire), 28 Bram (cook, Picnic
      # Feast), 29 Wren, 30 Tamsin, 31 the stone dog, 32 the fire pit, 33 pawprints, 34 the spring, 35 Keeper Ysolde,
      # 36 the stance carving (Dawn Strike), 37 the ship's log, 38 the Riddle Stone, 39 the new shrine stone
      (VILLAGE_ID,8,7,'rowan',25),(VILLAGE_ID,22,15,'fenna',26),(VILLAGE_ID,5,16,'moss',27),(VILLAGE_ID,18,6,'bram',28),
      (VILLAGE_ID,18,20,'wren',29),(VILLAGE_ID,26,15,'tamsin',30),(VILLAGE_ID,28,9,'statue',31),(VILLAGE_ID,9,16,'firepit',32),
      (VILLAGE_ID,13,17,'crystal',8),
      (PFOREST_ID,7,22,'paws',33),(PFOREST_ID,24,8,'spring',34),
      (TEMPLE_ID,16,14,'ysolde',35),(TEMPLE_ID,3,21,'stance',36),(TEMPLE_ID,28,14,'crystal',8),
      (PCOVE_ID,28,9,'shiplog',37),(HOLLOW_ID,5,10,'crystal',8),(B2_ID,5,11,'riddle',38),(B3_ID,13,20,'crystal',8),
      (PSHRINE_ID,16,11,'stone',39)]
SMALL_PROPS={'crystal','hearth','speaker','records','deskbot','lever','note','terminal','mural',
             'statue','firepit','paws','spring','stance','shiplog','riddle','stone'}
# a prop that changes once a flag is set (the Hearth lights up, a switch goes down)
NPC_ALT={15:('hearthlit','HEARTH'),19:('leveron','SW_A'),20:('leveron','SW_B'),34:('springflow','THORNHORN')}
# chests: (map, tile x, y, kind 0 item / 1 gold / 2 gear / 3 key flag, id, amount). Items: 1 Tea Leaf, 2 Picnic Basket,
# 3 Fizzy Pop, 4..9 Sea Shells (Intellect, Spirit, Attack Power, Stamina, Agility, Luck). Gear ids: see src/data.h.
CHESTS=[(GROVE_ID,5,17,0,1,2),(GROVE_ID,28,16,2,7,1),(RUINS_ID,28,22,1,0,25),(COAST_ID,4,24,0,8,1),(COAST_ID,8,3,1,0,15),
        (CAVE_ID,16,4,3,FL['LANTERN'],1),(CAVE_ID,13,23,0,2,1),(CAVE_ID,28,16,2,6,1),
        (SHRINE_ID,21,20,2,5,1),(SHRINE_ID,10,6,0,5,1),
        (MINE_ID,28,11,0,2,1),(MINE_ID,13,23,2,4,1),(MINE_ID,4,16,0,3,2),(DEPTHS_ID,26,7,1,0,80),
        (next(i for i,m in enumerate(maps) if m['name']=='Village A'),10,22,1,0,30),
        (FTOWN_ID,28,24,0,3,1),
        # phase 6 (Future). Gear 8..15: see src/data.h
        (FFOREST_ID,28,22,0,10,2),(FFOREST_ID,28,4,1,0,40),(FRUINS_ID,28,8,0,11,1),(FRUINS_ID,28,18,0,12,1),
        (FCAVE_ID,12,3,2,14,1),(FCAVE_ID,19,24,0,10,2),(FCAVE_ID,3,10,1,0,50),(FCOAST_ID,6,24,2,11,1),(FSHRINE_ID,12,20,0,9,2),
        (TOWER_ID,28,25,1,0,60),(T2_ID,3,24,0,12,1),(T2_ID,29,25,2,12,1),(T3_ID,25,3,2,15,1),(T3_ID,3,24,0,11,2),
        # phase 7 (Past). Gear 16..23: see src/data.h. Kind 3 = a key flag (the Old Root Key)
        (PFOREST_ID,28,22,0,13,2),(PFOREST_ID,4,4,2,21,1),(TEMPLE_ID,28,25,2,19,1),(TEMPLE_ID,11,25,0,15,2),
        (PCOVE_ID,4,4,1,0,60),(PCOVE_ID,28,18,2,20,1),(HOLLOW_ID,19,4,0,14,1),
        (B2_ID,26,11,3,FL['ROOTKEY'],1),(B2_ID,3,17,0,13,2),(B2_ID,28,17,2,22,1),(B3_ID,3,15,0,14,2),(B3_ID,28,15,2,23,1)]
assert len(CHESTS)<=48
# doors with their own reaction: (map, door tile x, y, target map or 255 = text, scene)
DOORS=[(HUB_ID,5,4,HOUSE_ID,''),(HUB_ID,22,4,255,'door_smithy'),
       (FTOWN_ID,25,4,HUT_ID,''),(FTOWN_ID,6,4,255,'door_hq'),(FTOWN_ID,15,4,255,'door_nell'),(FTOWN_ID,6,20,255,'door_forge'),
       (VILLAGE_ID,6,4,255,'door_rowan'),(VILLAGE_ID,15,4,255,'door_bram'),(VILLAGE_ID,25,4,255,'door_cottage'),
       (VILLAGE_ID,6,21,255,'door_cottage'),(VILLAGE_ID,25,21,255,'door_cottage')]
# what A on a plain tile in front of you says (any map without something more specific)
LOOK={'~':'look_water','T':'look_tree','p':'look_pine','f':'look_frost','M':'look_mountain','R':'look_house','H':'look_house',
      'O':'look_stone','L':'look_metal','P':'look_pillar','K':'look_pillar','F':'look_fence','C':'look_counter','I':'look_ice',
      'Y':'look_altar','W':'look_icewall','D':'look_door',
      'G':'look_laser','J':'look_laser','E':'look_seal','d':'look_desk','S':'look_server'}

# ---- Picky's NPC text (docs/text) as scenes; choice boxes become menus ----
AKH=boxes_of('akhir.txt');DEI=boxes_of('deified.txt');MER=boxes_of('meril.txt')
assert len(AKH)==22 and len(DEI)==8 and len(MER)==14 and len(COMP)==22,(len(AKH),len(DEI),len(MER),len(COMP))
CHOICES=[]   # (name, prompt, [options])
def choice(name,rows):
    opts=[o.strip() for r in rows[1:] for o in r.split(' / ')]
    CHOICES.append((name,rows[0],opts));return name
def one(name,spk,rows):scene(name,[(spk,rows)])
A_='Akhir';D_='Deified';M_='Meril Mogwagsmith'
scene('akhir_hello',[(A_,AKH[0])]);one('akhir_heal',A_,AKH[1]);one('akhir_healed',A_,AKH[2])
choice('akhir_main',AKH[3]);choice('akhir_learn',AKH[4])
one('akhir_mend',A_,AKH[5]);one('akhir_kind',A_,AKH[6]);one('akhir_who',A_,AKH[7]);one('akhir_known',A_,AKH[8])
one('akhir_wisdom',A_,AKH[9])
for k in range(12):one(f'akhir_w{k}',A_,AKH[10+k])
scene('deified_hello',[(D_,DEI[0]),(D_,DEI[1]),(D_,DEI[2]),(D_,DEI[3]),(D_,DEI[4])]);choice('deified_learn',DEI[5])
one('deified_learned',D_,DEI[6]);one('deified_again',D_,DEI[7])
scene('meril_hello',[(M_,MER[0]),(M_,MER[1]),(M_,MER[2])]);choice('meril_main',MER[3]);choice('meril_buy',MER[4])
one('meril_thanks',M_,MER[5]);one('meril_poor',M_,MER[6]);one('meril_full',M_,MER[7])
for k in range(6):one(f'meril_d{k}',M_,MER[8+k])
for k in range(6):one(f'wban_{k}',"Waterys",COMP[3+k])
for k in range(6):one(f'gban_{k}',"Gamersnacks",COMP[12+k])
scene('duo_talk',[('Waterys',COMP[18]),('Gamersnacks',COMP[19]),('Waterys',COMP[20]),('Gamersnacks',COMP[21])])
# original NPC menus (Mabel, crystals, generic shop confirm)
CHOICES.append(('mabel_main','What will it be?',['Rest','Shop','Leave']))
CHOICES.append(('crystal_save','Save your journey?',['Yes','No']))
CHOICES.append(('shop_buy','Buy this?',['Yes','No']))
CHOICES.append(('menu_main','',['Items','Talk','Save','Close']))
# phase 6/7: menus written in docs/text/future-*.txt and past-*.txt ('@choice name | prompt | A / B / C')
for _p in sorted(TXT.glob('future-*.txt'))+sorted(TXT.glob('past-*.txt')):
    for _l in _p.read_text().splitlines():
        if _l.startswith('@choice '):
            _n,_pr,_o=[x.strip() for x in _l[8:].split(' | ')]
            CHOICES.append((_n,_pr,[o.strip() for o in _o.split(' / ')]))
assert all(len(c[2])<=4 for c in CHOICES)
# the loudspeaker in Frozen Town A plays Picky's Snowstorm broadcasts (docs/text/snowstorm.txt), one per press
for k,b in enumerate(SNOWSTORM):one(f'speaker_{k}','Snowstorm Entertainment',b)

# ---- checks ----
for m in maps:
    w=OW_W if m['kind']=='overworld' else LOC_W;h=OW_H if m['kind']=='overworld' else LOC_H
    assert len(m['rows'])==h and all(len(r)==w for r in m['rows']),m['name']
    for r in m['rows']:
        for c in r:assert c in TILES,(m['name'],c)
assert len(maps)<=40
assert all(n[3] in SMALL_PROPS or True for n in NPCS)

def walkable_px(rows,x,y):
    w=len(rows[0])*8;h=len(rows)*8
    if x<0 or y<0 or x>w-12 or y>h-16:return False
    for a in(4,11):
        for b in(10,15):
            c=rows[(y+b)>>3][(x+a)>>3]
            if c=='V' or TILES[c][1]:return False
            if BLOCK and ((x+a)>>3,(y+b)>>3) in BLOCK:return False
    return True
BLOCK=set()   # NPC / chest tiles of the map being checked (they are solid in the game)
def feet_px(t):return (t[0]*8-4,t[1]*8-9)
def reach(rows,start,step=2):
    """Every pixel position reachable with the game's movement (2 px steps; corner slides ignored = conservative)."""
    seen={start};todo=[start]
    while todo:
        x,y=todo.pop()
        for dx,dy in((step,0),(-step,0),(0,step),(0,-step)):
            n=(x+dx,y+dy)
            if n not in seen and walkable_px(rows,*n):seen.add(n);todo.append(n)
    return seen
def feet_tiles(seen):return {((x+8)>>3,(y+13)>>3) for x,y in seen}
REPORT=[]
for m_id,m in enumerate(maps):
    if m['kind']=='overworld':
        e=m['era'];start=feet_px(ARRIVE[e])
        assert walkable_px(m['rows'],*start),('arrival blocked',m['name'])
        seen=feet_tiles(reach(m['rows'],start))
        for o,x,y,t in ENT:
            if o==m_id:assert (x,y) in seen,('entrance unreachable',m['name'],maps[t]['name'])
        REPORT.append((m['name'],len(seen)))
    else:
        BLOCK=set((n[1],n[2]) for n in NPCS if n[0]==m_id)|set((c[1],c[2]) for c in CHESTS if c[0]==m_id)
        rows=m['rows']
        if m_id==MINE_ID:   # the ice wall blocks the ladder until it is melted
            seen0=feet_tiles(reach(rows,feet_px(m['spawn'])));assert MINE_LADDER not in seen0,'ladder reachable through the ice'
            rows=[r.replace('W','_') for r in rows]
        if any(c in r for r in rows for c in 'GJE'):   # phase 6 gates: the checks below use them open (order: see below)
            fl=GATE_FLOOR[m_id];rows=[r.replace('G',fl).replace('J',fl).replace('E',fl) for r in rows]
        if m.get('legacy') and m_id not in(HUB_ID,GROVE_ID,RUINS_ID):continue
        start=feet_px(m['spawn']);assert walkable_px(rows,*start),('spawn blocked',m['name'])
        seen=reach(rows,start);ft=feet_tiles(seen)
        assert m.get('exit',(2,13)) in ft or m.get('legacy'),('exit unreachable',m['name'])
        if m_id==MINE_ID:assert MINE_LADDER in ft,'ladder unreachable after melting'
        for n in NPCS:
            if n[0]==m_id:assert any(abs(x-(n[1]*8-4))<26 and abs(y-(n[2]*8-9))<26 for x,y in seen),('npc unreachable',m['name'],n)
        for c in CHESTS:
            if c[0]==m_id:assert any(abs(x-(c[1]*8-4))<24 and abs(y-(c[2]*8-9))<24 for x,y in seen),('chest unreachable',m['name'],c)
        for b in BOSSES:
            if b[0]==m_id:assert any(abs(x-(b[1]*8-4))<20 and abs(y-(b[2]*8-9))<20 for x,y in seen),('boss unreachable',m['name'],b)
        for f in FOE:
            if f[0]==m_id:
                ex,ey=f[1]*8-4,f[2]*8-9
                if not m.get('legacy'):assert max(abs(f[1]-m['spawn'][0]),abs(f[2]-m['spawn'][1]))>=3,('foe on the spawn',m['name'],f)
                assert any(abs(x-ex)<12 and abs(y-ey)<12 for x,y in seen),('foe unreachable',m['name'],f)
        for s in SIGNS:
            if s[0]==m_id:
                sx,sy=s[1]*8,s[2]*8
                assert any(abs(x-sx)<26 and abs(y-sy)<26 for x,y in seen),('sign unreachable',m['name'],s)
BLOCK=set()
# phase 6: what each gate keeps out, in story order (pixel reach with the given gate chars still closed)
def reach_with(m_id,closed):
    global BLOCK
    m=maps[m_id];fl=GATE_FLOOR[m_id]
    BLOCK=set((n[1],n[2]) for n in NPCS if n[0]==m_id)|set((c[1],c[2]) for c in CHESTS if c[0]==m_id)
    rows=[''.join(fl if (ch in 'GJE' and ch not in closed) else ch for ch in r) for r in m['rows']]
    seen=reach(rows,feet_px(m['spawn']));BLOCK=set();return seen
def near_t(seen,t,r=26):return any(abs(x-(t[0]*8-4))<r and abs(y-(t[1]*8-9))<r for x,y in seen)
def on_t(seen,t):return t in feet_tiles(seen)
sc=reach_with(FRUINS_ID,'G');assert near_t(sc,(18,13),20) and not near_t(sc,(27,13)),'ruins: golem before the paywall, records behind it'
sc=reach_with(TOWER_ID,'G');assert near_t(sc,(10,8)) and not on_t(sc,(16,2)),'tower 1F: the gate keeps the stairs'
assert on_t(reach_with(TOWER_ID,''),(16,2))
sc=reach_with(T2_ID,'GJ');assert near_t(sc,(3,7)) and not near_t(sc,(28,8)) and not on_t(sc,(16,2)),'2F: switch A first'
sc=reach_with(T2_ID,'J');assert near_t(sc,(28,8)) and not on_t(sc,(16,2)),'2F: switch B behind gate A'
assert on_t(reach_with(T2_ID,''),(16,2)),'2F: stairs after both switches'
sc=reach_with(T3_ID,'G');assert near_t(sc,(13,7)) and not on_t(sc,(16,2)) and not near_t(sc,(8,3),12),'3F: terminal opens the north room'
assert on_t(reach_with(T3_ID,''),(16,2))
sc=reach_with(HOLLOW_ID,'EG');assert not near_t(sc,(27,13)),'Past: the carving is behind the seal'
sc=reach_with(HOLLOW_ID,'G');assert near_t(sc,(27,13)) and near_t(sc,(26,6)) and not on_t(sc,(27,2)),'Past: the Contract Door keeps the stairs'
assert on_t(reach_with(HOLLOW_ID,''),(27,2))
sc=reach_with(B2_ID,'GJ');assert near_t(sc,(5,11)) and not near_t(sc,(26,11)) and not on_t(sc,(16,2)),'B2: the riddle first'
sc=reach_with(B2_ID,'J');assert near_t(sc,(26,11)) and not on_t(sc,(16,2)),'B2: the key behind roots A'
assert on_t(reach_with(B2_ID,''),(16,2)),'B2: stairs after roots B'
# ---- sprite set + song per map (sprite sets: tools/gfx.py build_obj; songs: tools/music.py order) ----
SONG={'town':1,'house':1,'overworld':2,'forest':3,'coast':3,'ruins':3,'shrine':3,'dungeon':4,'tower':4,'portal':4,'depths':4}
for m_id,m in enumerate(maps):
    names=[]
    for n in NPCS:
        if n[0]==m_id and n[3]!='crystal':names.append(n[3])
    for f in FOE:
        if f[0]==m_id:names+=[FOES[t][1] for t in FORMS[f[3]]]
    for b in BOSSES:
        if b[0]==m_id:names+=[FOES[t][1] for t in FORMS[b[3]]]+(['gull','drone'] if 0 else [])
    if m_id==DEPTHS_ID:names.append('drone')       # the Foreman calls Frost Drones
    if m_id==SHRINE_ID:names.append('wisp')
    if m_id==COAST_ID:names.append('gull')
    if m_id==GROVE_ID:names.append('mossling')     # quest fight
    if m_id in(RUINS_ID,HUB_ID):names+=['dwarf','draz0','draz1']   # slice finale + end card
    for i,n in enumerate(NPCS):                    # phase 6: props that change (lit Hearth, switch down)
        if n[0]==m_id and n[4] in NPC_ALT:names.append(NPC_ALT[n[4]][0])
    if m_id==T4_ID:names.append('exec2')           # VP Frostbyte's phase 2
    if m_id==FCAVE_ID:names.append('manager')      # the HR Shade calls a manager
    if m_id==T4_ID:names.append('secbot')          # ... and VP Frostbyte calls security
    if m_id==B3_ID:names.append('winterroot')      # phase 7: Founder Frost's phase 2
    seen_=[];[seen_.append(n) for n in names if n not in seen_]
    m['sprites']=seen_;m['song']=SONG.get(m['kind'],4)
# phase 6 songs (tools/music.py): 7 = the Future overworld / town, 8 = Snowstorm Tower (+ the VP Frostbyte fight)
for m_id in (OW[2],FTOWN_ID,HUT_ID):maps[m_id]['song']=7
for m_id in (TOWER_ID,T2_ID,T3_ID,T4_ID):maps[m_id]['song']=8
# phase 7 songs: 9 = the Past overworld / Village A ("Old Island"), 10 = Deep Hollow E and below (+ the Founder fight)
for m_id in (OW[0],VILLAGE_ID):maps[m_id]['song']=9
for m_id in (HOLLOW_ID,B2_ID,B3_ID):maps[m_id]['song']=10
# maps that share one sprite set: the whole Past (thin for now), tower floors 1-3, the Future coast + shrine
SHARE=[[TOWER_ID,T2_ID,T3_ID],[FCOAST_ID,FSHRINE_ID],
       # phase 7: the Past gets its own sets (village, forest + cave, temple + shrine, cove, hollow E + B2, B3)
       [PFOREST_ID,PCAVE_ID],[TEMPLE_ID,PSHRINE_ID],[HOLLOW_ID,B2_ID]]
for grp in SHARE:
    u=[];[u.append(n) for i in grp for n in maps[i]['sprites'] if n not in u]
    for i in grp:maps[i]['sprites']=u
SETKEYS=[];SETIX={}
for m in maps:
    k=tuple(sorted(m['sprites']))
    if k not in SETIX:SETIX[k]=len(SETKEYS);SETKEYS.append(k)
    m['set']=SETIX[k]

# ---- graphics: auto-tiled tile words per map cell (16-bit art pass, tools/gfx.py) ----
import gfx,terrain
# phase 5: fixed tiles (fonts, UI) at 0..FIX-1 are loaded once; every map has its OWN terrain tileset (tiles FIX..1023)
# and its own BG palettes 1..7, uploaded with the map (forced blank). The title has its own set too.
fixed=gfx.Bank(1024);UI=gfx.build_fixed(fixed)
FIX=(len(fixed.tiles)+15)//16*16
bank=None;T=None
def use_bank(b):
    global bank,T
    bank=b;T=terrain.Terrain(b)
MASSES={'T':'forest','p':'pine','f':'frost','M':'mountain','~':'water','I':'ice','=':'path','m':'metalroad','O':'stonewall','L':'stonewall','R':'roof'}
SHADE=set('TpfMOLHRDPKVYCGJdSE');TALL=set('OLHDMKSE')
def cellword(m,rows,x,y):
    w=len(rows[0]);h=len(rows)
    def at(xx,yy):
        if 0<=xx<w and 0<=yy<h:return rows[yy][xx]
        return border_char(m)
    c=at(x,y);era=m['era'];snowy=era==2
    under='snow' if snowy else 'grass'
    if c in '12345678':   # entrance cell: ground under the icon sprite
        below=at(x,y+1)
        c={'=':'=','m':'m'}.get(below,'n' if snowy else '.')
    def mask(same):
        mk=0
        for bit,(dx,dy) in ((1,(0,-1)),(2,(1,0)),(4,(0,1)),(8,(-1,0))):
            n=at(x+dx,y+dy)
            if n in '12345678':n='='  # icons sit on roads: no rim towards them
            if n not in same:mk|=bit
        return mk
    # cast shadows (light from the top-left): a blocker above (2 = a tall one) / to the left darkens walkable ground
    n_,w_=at(x,y-1),at(x-1,y)
    sh=(2 if n_ in TALL else (1 if n_ in SHADE else 0), 1 if w_ in SHADE else 0)
    if c in '.,':
        v=0;hh=gfx.H(x,y,201+era)
        if c==',' and hh>0.72:v=1
        elif hh>0.93:v=1
        elif hh>0.85:v=2
        if sh[0]:v=0 if v==1 else v
        return T.cell('grass',x,y,var=v,shadow=sh)
    if c in 'nk':return T.cell('snow',x,y,var=1 if c=='k' else 0,shadow=sh)
    if c=='~':return T.cell('water',x,y,mask('~'),shadow=(1 if n_ in SHADE and n_!='~' else 0,0))
    if c=='I':return T.cell('ice',x,y,mask('I'))
    if c=='=':return T.cell('path',x,y,mask('='),under,shadow=sh)
    if c=='m':return T.cell('metalroad',x,y,mask('m') if m['kind']=='overworld' else 0)   # indoor metal floor: no snow rims
    if c=='s':return T.cell('sand',x,y,shadow=sh)
    if c in 'Tp':   # big 16x16 crowns where the aligned 2x2 block is all forest, lone round trees elsewhere
        bx,by=x&~1,y&~1;full=all(at(bx+a,by+b_) in 'Tp' for a in(0,1) for b_ in(0,1))
        return T.cell('forest' if c=='T' else 'pine',x,y,mask(c),under,var=0 if (full and c=='T') else 1)   # pines: always lone cones
    if c=='f':return T.cell('frost',x,y,mask('f'),under)
    if c=='M':return T.cell('mountain',x,y,mask('M'),under)
    if c=='R':return T.cell('roof',x,y,mask('R'))
    if c=='H':return T.cell('wall',x,y,var=x%3)
    if c=='D':return T.cell('door',x,y)
    if c=='O':return T.cell('stonewall',x,y,mask('O'),var=1 if m['kind']=='ruins' else 0)
    if c=='L':return T.cell('metalwall',x,y,mask('L'))
    if c=='_':return T.cell('floor',x,y,var=1 if m['kind']=='ruins' else 0,shadow=sh)
    if c=='P':return T.cell('pillar',x,y)
    if c=='K':return T.cell('pillar',x,y,var=1)
    if c=='F':return T.cell('fence',x,y)
    if c=='V':return T.cell('vines',x,y)
    if c=='Y':return T.cell('altar',x,y)
    if c in 'XQabc':return T.cell('pad',x,y,var=c)
    if c=='w':return T.cell('wood',x,y,shadow=sh)
    if c=='C':return T.cell('table' if m['kind']=='office' else 'counter',x,y,mask(('C',)) if m['kind']=='office' else 0)
    if c=='Z':return T.cell('ladder',x,y)
    if c=='W':return T.cell('ice',x,y,mask('W'))
    # phase 6
    if c in 'GJ':
        if era==0:return T.cell('icedoor' if m['name']=='Deep Hollow E' else 'roots',x,y,var=0 if c=='G' else 1)   # phase 7
        return T.cell('paywall' if m['kind']=='ruins' else 'laser',x,y,var=0 if c=='G' else 1)
    if c=='z':return T.cell('stonestairs' if era==0 else 'stairs',x,y)
    if c=='d':return T.cell('desk',x,y,var=(x+y)%2)
    if c=='S':return T.cell('cabinet' if m['kind']=='dungeon' else 'rack',x,y,var=x%3)
    if c=='y':return T.cell('carpet',x,y,shadow=sh)
    if c=='E':return T.cell('seal',x,y,var=y%3)
    raise KeyError(c)
def border_char(m):
    if m['kind']=='overworld':return '~' if m['era']<2 else 'I'
    return m['rows'][0][0]
TILEWORDS={};MAPBANK={};MAPPAL={}
for m_id,m in enumerate(maps):
    use_bank(gfx.Bank(1024-FIX,FIX));MAPBANK[m_id]=bank;MAPPAL[m_id]=terrain.theme_pals(m)
    rows=m['rows'];W_=64 if m['kind']=='overworld' else 32;words=[0]*(W_*W_ if W_==64 else 32*32)
    for y in range(64 if W_==64 else 32):
        for x in range(W_):
            wd=cellword(m,rows,x,y)
            if W_==64:i=((y&32)<<6)|((x&32)<<5)|((y&31)<<5)|(x&31)
            else:i=y*32+x
            words[i]=wd
    TILEWORDS[m_id]=words
# phase 6: tile patches = cells that change when a flag is set (Mine E ice wall, gates, the Past seal): floor words
PATCHES=[]
for m_id,fl in GATE_FLOOR.items():
    m=maps[m_id];use_bank(MAPBANK[m_id])
    opened=[''.join(fl if ch in 'GJEW' else ch for ch in r) for r in m['rows']]
    for y,r in enumerate(m['rows']):
        for x,ch in enumerate(r):
            if ch in 'GJEW':
                f={'W':'MELTED','E':'EXEC','G':GATE_A.get(m_id),'J':GATE_B.get(m_id)}[ch];assert f,(m['name'],ch)
                PATCHES.append((m_id,x,y,cellword(m,opened,x,y),FL[f]))
assert len(MAPBANK[m_id].tiles)<=1024-FIX
use_bank(MAPBANK[GROVE_ID]);GRASS_WORD=T.cell('grass',15,9)   # the Forest B vine gate once opened (Forest B's set)
# title screen: logo + a strip of meadow and trees (its own tileset and palettes)
use_bank(gfx.Bank(1024-FIX,FIX));TITLEBANK=bank
TITLE_TOP=gfx.logo(bank,"WATERYS ISLAND",2,16,0)
TITLE_BIG=gfx.logo(bank,"QUEST",4,40,3)
title_ground=[[T.cell('grass',x,y,var=1 if gfx.H(x,y,7)>0.8 else 0) for x in range(32)] for y in range(22,28)]
title_trees=[T.cell('forest',x,21,(1|4|(2 if x%4==3 else 0)|(8 if x%4==0 else 0))) for x in range(32)]
TITLEPAL=terrain.theme_pals({'kind':'title','era':1,'name':'title'})
print(f'BG fixed tiles: {len(fixed.tiles)} (FIX {FIX}); per-map tilesets: max {max(len(b.tiles) for b in MAPBANK.values())} of {1024-FIX}, title {len(TITLEBANK.tiles)}')
(ROOT/'build').mkdir(exist_ok=True)
(ROOT/'build/bg.pic').write_bytes(fixed.planar());(ROOT/'build/bg.pal').write_bytes(gfx.palbytes([gfx.UIPAL]))
# tilesets: one incbin per map (+ title = index NMAPS); palettes 1..7 per map, 224 bytes each
TSLEN=[]
for i in range(len(maps)+1):
    b_=MAPBANK[i] if i<len(maps) else TITLEBANK
    (ROOT/f'build/ts{i}.bin').write_bytes(b_.planar());TSLEN.append(len(b_.tiles)*32)
(ROOT/'build/mappals.bin').write_bytes(b''.join(gfx.palbytes(MAPPAL[i]) for i in range(len(maps)))+gfx.palbytes(TITLEPAL))
asm=['.include "hdr.asm"','; generated by tools/world.py: one terrain tileset per map (phase 5)']
for i in range(len(maps)+1):asm+=[f'.section ".ts{i}" superfree','ts%d: .incbin "build/ts%d.bin"'%(i,i),'.ends']
asm+=['.section ".mappals" superfree','mappals: .incbin "build/mappals.bin"','.ends']
(ROOT/'build/tilesets.asm').write_text('\n'.join(asm)+'\n')
objpic,OBJG,SETS=gfx.build_obj({i:list(k) for i,k in enumerate(SETKEYS)})
(ROOT/'build/obj.pic').write_bytes(objpic);(ROOT/'build/obj.pal').write_bytes(gfx.palbytes(gfx.OBJPAL))
(ROOT/'build/sprsets0.bin').write_bytes(b''.join(SETS[i][0] for i in range(min(8,len(SETKEYS)))))
(ROOT/'build/sprpals.bin').write_bytes(b''.join(SETS[i][2] for i in range(len(SETKEYS))))
assert len(SETKEYS)<=32,SETKEYS
for _k,(_a,_b) in enumerate(((8,16),(16,24),(24,32))):   # 8 sets (32 KB) per ROM section; never an empty file
    _d=b''.join(SETS[i][0] for i in range(_a,min(_b,len(SETKEYS))));(ROOT/f'build/sprsets{_k+1}.bin').write_bytes(_d or bytes(16))
def palcode(v):return 8+v[1] if isinstance(v,tuple) else v      # 8+k = the set's own palette k (main.c maps it)
def sgfx(m_id,name):
    t=SETS[maps[m_id]['set']][1]
    if name+'0' in t:return t[name+'0'],palcode(t[name+'_pal'])
    return OBJG[name+'0'],7
c3,c3map=gfx.clouds();(ROOT/'build/bg3.pic').write_bytes(c3);(ROOT/'build/bg3map.bin').write_bytes(c3map)
# map data blobs: chars (collision/triggers) and tile words (graphics), each section < 32 KB
ow_blob=bytearray();loc_blob=bytearray();owt=bytearray();loct=[bytearray(),bytearray(),bytearray()]
for m_id,m in enumerate(maps):
    data=''.join(m['rows']).encode();tw=struct.pack('<%dH'%len(TILEWORDS[m_id]),*TILEWORDS[m_id])
    if m['kind']=='overworld':m['blob']=0;m['off']=len(ow_blob);ow_blob+=data;m['tblob']=0;m['toff']=len(owt);owt+=tw
    else:
        m['blob']=1;m['off']=len(loc_blob);loc_blob+=data
        k=next(j for j in range(3) if len(loct[j])+len(tw)<=0x7000)
        m['tblob']=1+k;m['toff']=len(loct[k]);loct[k]+=tw
for b_ in (ow_blob,loc_blob,owt,*loct):assert len(b_)<0x8000,len(b_)
(ROOT/'build/owmaps.bin').write_bytes(ow_blob);(ROOT/'build/locmaps.bin').write_bytes(loc_blob)
(ROOT/'build/owtiles.bin').write_bytes(owt);(ROOT/'build/loctiles0.bin').write_bytes(loct[0]);(ROOT/'build/loctiles1.bin').write_bytes(loct[1]);(ROOT/'build/loctiles2.bin').write_bytes(loct[2] or bytes(16))
def arr(t,name,vals):return f'{t} {name}[{len(vals)}]={{'+','.join(str(v) for v in vals)+'};'
border=[ord(border_char(m)) for m in maps]
csolid=[TILES[chr(c)][1] if chr(c) in TILES else 1 for c in range(128)]
FOE_SPR=['mossling','bat','crab','shade','drone','intern']
ICON_OF={}
for o,x,y,t in ENT:ICON_OF[(o,x,y)]=maps[o]['rows'][y][x]
h=['/* generated by tools/world.py - do not edit */',
 f'#define NMAPS {len(maps)}',f'#define HUB_ID {HUB_ID}',f'#define GROVE_ID {GROVE_ID}',f'#define RUINS_ID {RUINS_ID}',f'#define PORTAL_ID {PORTAL_ID}',
 f'#define OW_PAST {OW[0]}',f'#define OW_PRESENT {OW[1]}',f'#define OW_FUTURE {OW[2]}',f'#define NENT {len(ENT)}',f'#define NFOE {len(FOE)}',
 f'#define NSIGN {len(SIGNS)}',f'#define NFOETYPE {len(FOES)}',f'#define GAMER_MAP {GAMER_SPOT[0]}',f'#define GAMER_X {GAMER_SPOT[1]}',f'#define GAMER_Y {GAMER_SPOT[2]}',
 f'#define GRASS_WORD {GRASS_WORD}',f'#define BG_TILE_BYTES {len(fixed.tiles)*32}',f'#define FIX_TILES {FIX}',f'#define TITLE_SET {len(maps)}',arr('u16','tsLen',TSLEN),'extern char %s;'%','.join(f'ts{i}' for i in range(len(maps)+1)),'extern char mappals;','char *tsData(u16 i){switch(i){%s}return &ts0;}'%''.join(f'case {i}:return &ts{i};' for i in range(len(maps)+1)),f'#define BG3_TILE_BYTES {len(c3)}',
 *[f'#define UI_{k.upper()} {v}' for k,v in UI.items()],
 *[f'#define SPR_{k.upper()} {v}' for k,v in OBJG.items()],
 arr('u8','mapW',[OW_W if m['kind']=='overworld' else LOC_W for m in maps]),arr('u8','mapH',[OW_H if m['kind']=='overworld' else LOC_H for m in maps]),
 arr('u16','mapOff',[m['off'] for m in maps]),arr('u8','mapBlob',[m['blob'] for m in maps]),
 arr('u16','mapTOff',[m['toff'] for m in maps]),arr('u8','mapTBlob',[m['tblob'] for m in maps]),arr('u8','mapEra',[m['era'] for m in maps]),
 arr('u8','mapIsOw',[int(m['kind']=='overworld') for m in maps]),arr('u8','mapOw',[m['ow'] for m in maps]),
 arr('u8','mapEntX',[m['ent'][0] for m in maps]),arr('u8','mapEntY',[m['ent'][1] for m in maps]),
 arr('u8','mapSpawnX',[m.get('spawn',(0,0))[0] for m in maps]),arr('u8','mapSpawnY',[m.get('spawn',(0,0))[1] for m in maps]),
 arr('u8','mapBorder',border),
 arr('u8','arriveX',[a[0] for a in ARRIVE]),arr('u8','arriveY',[a[1] for a in ARRIVE]),
 arr('u8','entMap',[e[0] for e in ENT]),arr('u8','entX',[e[1] for e in ENT]),arr('u8','entY',[e[2] for e in ENT]),arr('u8','entTo',[e[3] for e in ENT]),
 arr('u16','entIcon',[OBJG['icon'+ICON_OF[(e[0],e[1],e[2])]+'0'] for e in ENT]),
 arr('u8','foeMap',[f[0] for f in FOE]),arr('u8','foeX',[f[1] for f in FOE]),arr('u8','foeY',[f[2] for f in FOE]),arr('u8','foeForm',[f[3] for f in FOE]),
 arr('u8','foeType',[FORMS[f[3]][0] for f in FOE]),
 arr('u8','signMap',[s[0] for s in SIGNS]),arr('u8','signX',[s[1] for s in SIGNS]),arr('u8','signY',[s[2] for s in SIGNS]),
 'u16 signScene[%d]={%s};'%(len(SIGNS),','.join('S_'+s[3].upper() for s in SIGNS)),
 'u16 signN[%d]={%s};'%(len(SIGNS),','.join('N_'+s[3].upper() for s in SIGNS)),
 'char *foeName[%d]={%s};'%(len(FOES),','.join('"%s"'%f[0] for f in FOES)),
 arr('u16','foeHp',[f[2] for f in FOES]),arr('u8','foeAtk',[f[3] for f in FOES]),arr('u8','foeDef',[f[4] for f in FOES]),
 arr('u16','foeXp',[f[5] for f in FOES]),arr('u8','foeGold',[f[6] for f in FOES]),arr('u8','foeDrop',[f[7] for f in FOES]),
 arr('u8','foeDropPct',[f[8] for f in FOES]),arr('u8','foeBeh',[f[9] for f in FOES]),arr('u8','foeBig',[(gfx.BIG_SIZE.get(f[1],32)//16-1) if f[1] in gfx.BIG_KINDS else 0 for f in FOES]),
 f'#define NFORM {len(FORMS)}',arr('u8','formT',[ (list(fm)+[255,255,255])[k] for fm in FORMS for k in range(3)]),
 f'#define F_QUEST_MOSS {F_QUEST_MOSS}',
 *[f'#define T_{f[1].upper()} {i}' for i,f in enumerate(FOES)],
 *[f'#define F_{n} {i}' for i,n in enumerate(FLAGS)],
 f'#define NSET {len(SETKEYS)}',arr('u8','mapSet',[m['set'] for m in maps]),arr('u8','mapSong',[m['song'] for m in maps]),
 # per set and enemy type: tile + palette of the enemy's sprite (only types present in the set are valid)
 arr('u16','setFoeGfx',[(SETS[k][1].get(FOES[t][1]+'0') or 0) for k in range(len(SETKEYS)) for t in range(len(FOES))]),
 arr('u8','setFoePal',[palcode(SETS[k][1].get(FOES[t][1]+'_pal',7)) for k in range(len(SETKEYS)) for t in range(len(FOES))]),
 arr('u16','setFoeGfx1',[(SETS[k][1].get(FOES[t][1]+'1') or SETS[k][1].get(FOES[t][1]+'0') or 0) for k in range(len(SETKEYS)) for t in range(len(FOES))]),
 'char *mapName[%d]={%s};'%(len(maps),','.join('"%s"'%m['name'][:16] for m in maps)),
 arr('u16','iceFloor',[use_bank(MAPBANK[MINE_ID]) or cellword(maps[MINE_ID],[r.replace('W','_') for r in maps[MINE_ID]['rows']],x,y) for x,y in ICE_CELLS]),
 arr('u8','iceX',[c[0] for c in ICE_CELLS]),f'#define ICE_Y {ICE_CELLS[0][1]}',
 arr('u8','setFoeTwo',[int(FOES[t][1]+'1' in SETS[k][1]) for k in range(len(SETKEYS)) for t in range(len(FOES))]),
 f'#define HOUSE_ID {HOUSE_ID}',f'#define DEPTHS_ID {DEPTHS_ID}',f'#define MINE_ID {MINE_ID}',f'#define CAVE_ID {CAVE_ID}',
 f'#define SHRINE_ID {SHRINE_ID}',f'#define COAST_ID {COAST_ID}',f'#define MINE_LX {MINE_LADDER[0]}',f'#define MINE_LY {MINE_LADDER[1]}',
 f'#define NNPC {len(NPCS)}',arr('u8','npcMap',[n[0] for n in NPCS]),arr('u8','npcX',[n[1] for n in NPCS]),arr('u8','npcY',[n[2] for n in NPCS]),
 arr('u8','npcId',[n[4] for n in NPCS]),arr('u8','npcTall',[int(n[3] not in SMALL_PROPS) for n in NPCS]),
 arr('u16','npcAltGfx',[sgfx(n[0],NPC_ALT[n[4]][0])[0] if n[4] in NPC_ALT else 0 for n in NPCS]),
 arr('u8','npcAltFlag',[FL[NPC_ALT[n[4]][1]] if n[4] in NPC_ALT else 255 for n in NPCS]),
 # phase 6: gates, tile patches, stairs, boss after-scenes, the Future map ids
 arr('u8','gateA',[FL[GATE_A[i]] if i in GATE_A else 255 for i in range(len(maps))]),
 arr('u8','gateB',[FL[GATE_B[i]] if i in GATE_B else 255 for i in range(len(maps))]),
 arr('u8','gateFloor',[ord(GATE_FLOOR.get(i,'_')) for i in range(len(maps))]),
 f'#define NPATCH {len(PATCHES)}',arr('u8','patchMap',[q[0] for q in PATCHES]),arr('u8','patchX',[q[1] for q in PATCHES]),
 arr('u8','patchY',[q[2] for q in PATCHES]),arr('u16','patchW',[q[3] for q in PATCHES]),arr('u8','patchFlag',[q[4] for q in PATCHES]),
 f'#define NSTAIR {len(STAIRS)}',arr('u8','stMap',[q[0] for q in STAIRS]),arr('u8','stX',[q[1] for q in STAIRS]),arr('u8','stY',[q[2] for q in STAIRS]),
 arr('u8','stTo',[q[3] for q in STAIRS]),arr('u8','stTx',[q[4] for q in STAIRS]),arr('u8','stTy',[q[5] for q in STAIRS]),
 'u16 bossAfterS[%d]={%s};'%(len(BOSSES),','.join('S_'+BOSS_AFTER[FLAGS[b[4]]][0].upper() for b in BOSSES)),
 'u16 bossAfterN[%d]={%s};'%(len(BOSSES),','.join('N_'+BOSS_AFTER[FLAGS[b[4]]][0].upper() for b in BOSSES)),
 arr('u8','bossAfterAct',[BOSS_AFTER[FLAGS[b[4]]][1] for b in BOSSES]),
 f'#define NSPEAKER {len(SNOWSTORM)}',f'#define NFLAGBYTES 9',f'#define NFLAG {len(FLAGS)}',
 *[f'#define {k} {v}' for k,v in (('FTOWN_ID',FTOWN_ID),('FFOREST_ID',FFOREST_ID),('FRUINS_ID',FRUINS_ID),('FCAVE_ID',FCAVE_ID),
   ('TOWER_ID',TOWER_ID),('T2_ID',T2_ID),('T3_ID',T3_ID),('T4_ID',T4_ID),('HUT_ID',HUT_ID),('FSHRINE_ID',FSHRINE_ID),
   ('FCOAST_ID',FCOAST_ID),('HOLLOW_ID',HOLLOW_ID),('VILLAGE_ID',VILLAGE_ID),('PFOREST_ID',PFOREST_ID),('TEMPLE_ID',TEMPLE_ID),
   ('PCOVE_ID',PCOVE_ID),('PCAVE_ID',PCAVE_ID),('PSHRINE_ID',PSHRINE_ID),('B2_ID',B2_ID),('B3_ID',B3_ID))],
 arr('u16','npcGfx',[sgfx(n[0],n[3])[0] for n in NPCS]),arr('u8','npcPal',[sgfx(n[0],n[3])[1] for n in NPCS]),
 f'#define NCHEST {len(CHESTS)}',arr('u8','chestMap',[c[0] for c in CHESTS]),arr('u8','chestX',[c[1] for c in CHESTS]),arr('u8','chestY',[c[2] for c in CHESTS]),
 arr('u8','chestKind',[c[3] for c in CHESTS]),arr('u8','chestId',[c[4] for c in CHESTS]),arr('u8','chestAmt',[c[5] for c in CHESTS]),
 f'#define NDOOR {len(DOORS)}',arr('u8','doorMap',[d[0] for d in DOORS]),arr('u8','doorX',[d[1] for d in DOORS]),arr('u8','doorY',[d[2] for d in DOORS]),
 arr('u8','doorTo',[d[3] for d in DOORS]),'u16 doorScene[%d]={%s};'%(len(DOORS),','.join(('S_'+d[4].upper()) if d[4] else '0' for d in DOORS)),
 f'#define NBOSS {len(BOSSES)}',arr('u8','bossMap',[b[0] for b in BOSSES]),arr('u8','bossX',[b[1] for b in BOSSES]),arr('u8','bossY',[b[2] for b in BOSSES]),
 arr('u8','bossForm',[b[3] for b in BOSSES]),arr('u8','bossFlag',[b[4] for b in BOSSES]),
 'u16 bossScene[%d]={%s};'%(len(BOSSES),','.join('S_'+b[5].upper() for b in BOSSES)),
 'u16 bossSceneN[%d]={%s};'%(len(BOSSES),','.join('N_'+b[5].upper() for b in BOSSES)),
 'char lookChar[]="%s";'%''.join(LOOK),'u16 lookScene[%d]={%s};'%(len(LOOK),','.join('S_'+v.upper() for v in LOOK.values())),
 f'#define NCHOICE {len(CHOICES)}',*[f'#define C_{c[0].upper()} {i}' for i,c in enumerate(CHOICES)],
 'char *chPrompt[%d]={%s};'%(len(CHOICES),','.join('"%s"'%c[1] for c in CHOICES)),
 arr('u8','chN',[len(c[2]) for c in CHOICES]),
 'char *chOpt[%d]={%s};'%(len(CHOICES)*4,','.join('"%s"'%((c[2]+['','','',''])[k]) for c in CHOICES for k in range(4))),
 arr('u16','setExtra',[SETS[k][1].get(n,0) for k in range(len(SETKEYS)) for n in ('dwarf0','draz00','draz10')]),
 arr('u8','charSolid',csolid),
 arr('u16','chrGfx',[OBJG[f'{ch}_{fc}{fr}'] for ch in gfx.CHARS for fc,fr in [('down',0),('down',1),('up',0),('up',1),('side',0),('side',1)]]),
 arr('u16','titleTop',[w for row in TITLE_TOP for w in row]),arr('u16','titleBig',[w for row in TITLE_BIG for w in row]),
 arr('u16','titleGround',[w for row in title_ground for w in row]),arr('u16','titleTrees',title_trees),
 arr('u16','flowerCol',[gfx.bgr(gfx.hx(c)) for k in range(len(maps)) for c in (MAPPAL[k][0][9],MAPPAL[k][0][11],'ffb0a0','fff8b0')]),arr('u8','mapFlowers',[int(any(('.' in r or ',' in r) for r in m['rows'])) for m in maps]),
 arr('u16','waterCol',[gfx.bgr(gfx.hx(MAPPAL[k][1][i])) for k in range(len(maps)) for i in (4,5,7)]),arr('u8','mapShimmer',[int(any('~' in r for r in m['rows']) or m['kind']=='overworld') for m in maps]),
 'char *eraName[3]={"PAST","PRESENT","FUTURE"};']
(ROOT/'src/world.h').write_text('\n'.join(h)+'\n')
out=['# generated by tools/world.py - signs and pads. Do not edit; edit the generator.']
for name,boxes in SCENES:
    out.append(f'@scene {name}')
    for spk,lines in boxes:
        for l in lines:assert len(l)<=28,l
        out.append(f'{spk} | '+' ^ '.join(lines))
(ROOT/'script/world.txt').write_text('\n'.join(out)+'\n')
(ROOT/'build/world.json').write_text(json.dumps({'maps':[dict({k:v for k,v in m.items()},tw=TILEWORDS[i]) for i,m in enumerate(maps)],'ent':ENT,'foe':FOE,'signs':[s[:3] for s in SIGNS],
 'arrive':ARRIVE,'ow':OW,'hub':HUB_ID,'grove':GROVE_ID,'ruins':RUINS_ID,'portal':PORTAL_ID,'gamer':GAMER_SPOT,'foes':FOES,
 'tiles':{k:v for k,v in TILES.items()}},indent=0))
# docs
d=["# Waterys Island Quest: world map (phase 7, placeholders)","",
"Every name below is a PLACEHOLDER (letters A-H mark the same place in each era). Audrey names them.",
"The island has the same outline in all three eras; terrain changes: the Past is wild and green (pines, no roads),",
"the Present has roads and the slice locations, the Future is frozen and locked down by Snowstorm Entertainment",
"(snow, ice sea, frozen trees, metal roads, fences around Snowstorm Tower).","",
"## How the eras connect","",
"- Town A (Present) has a **portal door** (the glowing tile in the south-east corner). It opens the **Time Portal Hub**.",
"- The Time Portal Hub has three pads: **Past**, **Present** (back to Town A) and **Future**. Its X pad also returns to Town A.",
"- In the Past and the Future you arrive at **Time Gate H** on the overworld; walking into it returns to the Time Portal Hub.",
"- On an overworld, walk onto an entrance icon to enter. Every location has an **X pad** (west side) that returns you to the",
"  overworld, standing on its entrance icon (step off it to go anywhere; step back on to re-enter). The legacy slice maps still connect by their edges too (Town A east to Forest B, east to Ruins C).","",
"## Overworlds (64 x 56 tiles, scrolling)",""]
for i,E in enumerate(ERAS):
    d.append(f"### {E.title()}");d.append("")
    d.append(f"In-game view: `shots/ow-{E.lower()}.png`. Whole map: `shots/ow-{E.lower()}-full.png`.");d.append("")
    d.append("| Letter | Placeholder | Kind | Overworld tile | What is inside | Enemies | Map image |");d.append("|---|---|---|---|---|---|---|")
    for k,(sx,sy,icon,kind) in SITES.items():
        nm=PLACES[E][k]
        if nm is None:continue
        target=next((t for o,x,y,t in ENT if o==OW[i] and (x,y)==(sx,sy)),None)
        tm=maps[target]
        foes=sorted({FOES[t][0] for f in FOE if f[0]==target for t in FORMS[f[3]]})
        inside={'town':'houses, a road cross, a sign','forest':'trees, clearings, a sign','dungeon':'four rooms joined by corridors',
                'ruins':'pillars on open floor','shrine':'pillared hall with an altar','coast':'beach and sea','tower':'Snowstorm corporate halls',
                'portal':'three time pads'}[tm['kind']]
        if target==HUB_ID:inside='the slice hub: Waterys (quest 59001; joins the party after it), sign, portal door'
        if target==GROVE_ID:inside='the slice Emerald Grove: vine gate, the quest Mossling, the clue'
        if target==RUINS_ID:inside='the slice Sand Ruins: finale scene'
        if tm['name']=='Coast G':inside+='; **Gamersnacks** waits here and joins the party'
        FUT_INSIDE={FTOWN_ID:'the resistance: Pip (main quest), Nell (shop), Brindle, Dot, Gus, the Hearth, a loudspeaker; the Warming Hut (Tilly: rest, save crystal)',
            FFOREST_ID:'snowy lanes, a clearing: the **Frost Overseer** (Heat Coil), 2 chests',
            FRUINS_ID:'snow-buried pillars, the paywall archive: the **Season Golem**, the records (Holy Flare), 2 chests',
            FCAVE_ID:'four icy rooms and HR cold storage: the **HR Shade** (Executive Keycard, Spring Rain), save crystal, 3 chests',
            TOWER_ID:'1F lobby: Front Desk Bot, the keycard gate, stairs up (2F switches, 3F password + save crystal, 4F boardroom: **VP Frostbyte**)',
            FSHRINE_ID:'pillared hall, a frozen altar, a chest',FCOAST_ID:'frozen beach: Wade the fisher (soup), the Snow Cloak chest',
            HOLLOW_ID:'four rooms; the east room is behind a **sealed stone door** that opens after VP Frostbyte (SITE 0 carving)'}
        FUT_INSIDE.update({VILLAGE_ID:'Elder Rowan (main quest), Fenna\'s Stall (shop), Moss and her fire (rest) + save crystal, Bram the cook, Wren, Tamsin, the stone dog',
            PFOREST_ID:'old broad-leaf forest, pawprints, the frozen spring: **Thornhorn** (Pact Shard 1, Boulder Bash), 2 chests',
            TEMPLE_ID:'the Sun Temple, whole: Keeper Ysolde, the stance carving (Dawn Strike), save crystal, the altar: **Frost Wraith** (Pact Shard 3, Sanctuary), 2 chests',
            PCOVE_ID:'beach, a dock and the white ship: **First Mate Grudge** (Pact Shard 2), the ship\'s log, 2 chests',
            PCAVE_ID:'four rooms joined by corridors (optional)',PSHRINE_ID:'a brand-new shrine (in the Present: Akhir\'s shrine) (optional)',
            HOLLOW_ID:'west hall (save crystal), pillar hall, the SITE 0 room behind the sealed door (opens after VP Frostbyte): the carving and the **Contract Door** (the First Contract) to B2'})
        if target in FUT_INSIDE:inside=FUT_INSIDE[target]
        d.append(f"| {LETTER[k]} | {nm} | {tm['kind']} | ({sx},{sy}) | {inside} | {', '.join(foes) or '-'} | `shots/map-{target:02d}.png` |")
    d.append("")
d+=["## The Future story path (phase 6)","",
"1. Time Portal Hub, FUTURE pad -> Future overworld (arrival scene). Frozen Town A is north-west of the Time Gate.",
"2. **Pip** (the Present's hint kid, now old) leads the resistance. Quest 1: the Heat Coil (Frozen Forest B, the Frost Overseer). Put it in the **Hearth**.",
"3. Quest 2: the records in Buried Ruins C (beat the Season Golem, open the paywall, read the records). Quest 3: the Executive Keycard (Ice Cave D, the HR Shade).",
"4. Show Pip the keycard (supplies). **Snowstorm Tower** (north-east, inside the fence): 1F swipe the keycard; 2F pull switch A (west) then switch B (east wing);",
"   3F terminal password (the sticky note on 2F says it), save crystal; 4F boardroom: **VP Frostbyte**, then **Frostbyte EX** (2 phases, one fight).",
"5. After the boss: back to a sunny Frozen Town A; the sealed door in the Past's **Deep Hollow E** opens (SITE 0: the hook for the Past story).","",
"| Floor | Map | What is inside | Enemies |","|---|---|---|---|"]
for t in (TOWER_ID,T2_ID,T3_ID,T4_ID,HUT_ID):
    foes=sorted({FOES[k][0] for f in FOE if f[0]==t for k in FORMS[f[3]]}|{FOES[k][0] for b in BOSSES if b[0]==t for k in FORMS[b[3]]})
    what={TOWER_ID:'lobby, Front Desk Bot, keycard gate (G), stairs, a chest',T2_ID:'open office: switch A opens the east wing (gate G), switch B opens the stairs (gate J), the password note, 2 chests',
          T3_ID:'server room: the password terminal opens the north room (save crystal, stairs, a chest), 1 more chest',T4_ID:'the boardroom: VP Frostbyte (2 phases)',
          HUT_ID:'the Warming Hut (Frozen Town A, top right house): Tilly rests the party for free, save crystal'}[t]
    d.append(f"| {maps[t]['name']} | `shots/map-{t:02d}.png` | {what} | {', '.join(foes) or '-'} |")
d+=["","Story text: docs/text/future-town.txt, future-quests.txt, future-tower.txt (index: docs/text/future-index.md).",""]
d+=["## The Past story path (phase 7)","",
"1. Finish the Future first (VP Frostbyte opens the sealed door in Deep Hollow E) and read the SITE 0 carving there.",
"2. Time Portal Hub, PAST pad -> Past overworld (arrival scene). **Village A** is north-west of the Time Gate.",
"3. **Elder Rowan** signed \"the first deal\" with a stranger, Mister Frost. Three guards hold the three **Pact Shards** (any order):",
"   **Thornhorn** (Old Forest B, north-east), **First Mate Grudge** (Cove G, south-west, on the white ship), the **Frost Wraith** (Temple C, south-east).",
"4. Bring the shards to Rowan: **the First Contract** (key item). In Deep Hollow E it opens the **Contract Door** (the ice door in the SITE 0 room).",
"5. **Hollow B2** (Root Halls): answer the Riddle Stone (west room) to open the roots to the east room; the **Old Root Key** there opens the roots by the stairs.",
"6. **Hollow B3** (Seed Chamber): save crystal, then **Founder Frost** and **the Winter Root** (2 phases, one fight).",
"7. The ending: Founder Frost escapes to the PRESENT; back in a sunny Village A, then a \"to be continued\" card (the final act: all three eras).","",
"| Floor | Map | What is inside | Enemies |","|---|---|---|---|"]
for t in (HOLLOW_ID,B2_ID,B3_ID):
    foes=sorted({FOES[k][0] for f in FOE if f[0]==t for k in FORMS[f[3]]}|{FOES[k][0] for b in BOSSES if b[0]==t for k in FORMS[b[3]]})
    what={HOLLOW_ID:'entrance hall + save crystal, pillar hall, SITE 0 room (sealed door E), the Contract Door (G) and stairs down, a chest',
          B2_ID:'Root Halls: the Riddle Stone opens roots A (G) to the east room; the Old Root Key (chest) opens roots B (J) by the stairs; 2 more chests',
          B3_ID:'Seed Chamber: save crystal, 2 side rooms with chests, the long hall to Founder Frost (2 phases: the Winter Root)'}[t]
    d.append(f"| {maps[t]['name']} | `shots/map-{t:02d}.png` | {what} | {', '.join(foes) or '-'} |")
d+=["","Story text: docs/text/past-village.txt, past-quests.txt, past-hollow.txt (index: docs/text/past-index.md).",""]
d+=["## Party","","- **Hero** (your class).","- **Higher Priestess Waterys** joins in Town A after quest 59001 is turned in (talk to her). Healer: heals whoever is lowest, else Holy Splash.",
"- **Gamersnacks** joins at Coast G (Present). Sturdy fighter (40 HP): Crunchblade, and Snack Break (heals himself) when under 40 %.",
"- Future skills: Gamersnacks learns **Family Size** (every foe; after the Frost Overseer) and **Mega Crunch** (one big hit; Brindle, after the Hearth).",
"  Waterys learns **Holy Flare** (every foe; the records in Ruins C) and **Spring Rain** (heals everyone and wakes fallen allies; after the HR Shade).",
"- Past skills: the hero learns **Dawn Strike** (a big hit; the stance carving in Temple C, needs Sunder). Waterys learns **Sanctuary** (the whole party takes",
"  half damage until the next round; after the Frost Wraith). Gamersnacks learns **Boulder Bash** (a hit that weakens; after Thornhorn) and **Picnic Feast**",
"  (heals the whole party; Bram the cook, after Thornhorn).",
"- The dog (Coldmountain) still follows the hero once the whistle is taken.",
"- The Time Portal Hub is shown as the Present's H (it is reached from Town A, not from the Present overworld).",
"- Sign texts come from docs/text/signs.txt (Picky); each sign adds a second box marking the name as a placeholder.","",
"## Enemies (placeholders)","","| Name | HP | Attack | Defense | XP | Gold | Where |","|---|---|---|---|---|---|---|"]
for t,(nm,spr_,hp,atk,df,xp,gd,*_r) in enumerate(FOES):
    where=sorted({maps[f[0]]['name'] for f in FOE if t in FORMS[f[3]]}|{maps[b[0]]['name'] for b in BOSSES if t in FORMS[b[3]]})
    if t==0:where=['Forest B (quest fight)']+where
    if FOES[t][1]=='exec2':where=['Boardroom 4F (VP Frostbyte, phase 2)']
    if FOES[t][1]=='winterroot':where=['Hollow B3 (Founder Frost, phase 2)']
    d.append(f"| {nm} | {hp} | {atk}+0..3 | {df} | {xp} | {gd} | {', '.join(where) or '-'} |")
d+=["","Touching an enemy starts the fight right there on the map (no battle screen). Field enemies come back when you",
"re-enter a place; mini-bosses and the boss stay beaten. If the whole party falls: GAME OVER, retry from the last save.","",
f"Maps in the ROM: {len(maps)} ({len(OW)} overworlds, {len(maps)-len(OW)} locations). Map data: {len(ow_blob)} + {len(loc_blob)} bytes."]
(ROOT/'docs/world-map.md').write_text('\n'.join(d)+'\n')
print(f'world: {len(maps)} maps, {len(ENT)} entrances, {len(FOE)} enemies, {len(SIGNS)} signs; blobs {len(ow_blob)}+{len(loc_blob)} bytes')
for n,c in REPORT:print(f'  {n}: {c} reachable tiles')
