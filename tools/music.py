#!/usr/bin/env python3
"""Waterys Island Quest: ORIGINAL soundtrack + sound effects, generated in code (no samples, no transcriptions).

Modules (snesmod ids = order in SONGS):
  0 title.it    "Island Morning"     F major   title + class select
  1 town.it     "Tea in the Square"  G major   towns
  2 world.it    "Three Eras Road"    D major   overworlds
  3 field.it    "Grove and Shore"    C major   forest, coast, ruins, shrine
  4 dungeon.it  "Lantern Low"        D minor   caves, mine, tower, portal hub
  5 battle.it   "Bonk and Bounce"    A minor   battles; order BATTLE_WIN = victory fanfare, BATTLE_LOSE = game over
  6 boss.it     "Drill Foreman"      E minor   boss fights; order BOSS_WIN = victory fanfare
  7 future.it   "Frozen Future"      B minor   the Future overworld, Frozen Town A, the Warming Hut (phase 6)
  8 tower.it    "Corporate Ladder"   C minor   Snowstorm Tower floors; order TOWER_BOSS = the VP Frostbyte fight
                                               ("Q4 Projection", faster), TOWER_WIN = its victory fanfare (phase 6)
  9 past.it     "Old Island"         D dorian  the Past overworld and Village A: warm, a little mysterious (phase 7)
 10 hollow.it   "Roots of Winter"    F# minor  Deep Hollow E and below; order HOLLOW_BOSS = the Founder Frost fight
                                               ("Eternal Winter", faster), HOLLOW_WIN = its victory fanfare (phase 7)
The fanfare / game-over jingle live in the same module as the fight (spcPlay(order)), so no song load is needed when a
fight ends. They end in a quiet pattern that loops on itself (Bxx jump).
Channels 0-5 = music; 6-7 stay free for sound effects.

Sound effects (8 kHz mono WAV -> BRR via snesbrr): move, confirm, hit, heal, door, chest, levelup, cancel.
Melody text: "c5:4 e5:2 r:2" = note:rows (one row = a 16th note); the duration carries over when omitted.
"""
import math,random,struct,sys,wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import itlib as L
from itlib import Song,make_loop,make_pluck,make_bell,make_kick,make_snare,make_hat,make_openhat,make_tom,make_crash,put_drums
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'src/music';OUT.mkdir(parents=True,exist_ok=True)
SEMI={'c':0,'d':2,'e':4,'f':5,'g':7,'a':9,'b':11}

def note_of(t):
    i=1;s=SEMI[t[0]]
    if t[1:2]=='#':s+=1;i=2
    elif t[1:2]=='b' and len(t)>2:s-=1;i=2
    return (int(t[i:])+1)*12+s

def mel(S,p,ch,row0,text,sname,vol,cut=True,total=64):
    """write a melody into pattern p; looped instruments get a note cut on rests"""
    r=row0;d=4;evs=[]
    for tok in text.replace('|',' ').split():
        n,_,dd=tok.partition(':')
        if dd:d=int(dd)
        evs.append((r,None if n=='r' else note_of(n),d));r+=d
    assert r-row0==total,(text,r-row0)
    for (rr,n,dd) in evs:
        if rr>=64:continue
        if n is None:
            if cut:S.ev(p,ch,rr,254,0,sname)
        else:
            v=vol+(4 if rr%16==0 else 0)-(3 if rr%4 else 0)
            S.ev(p,ch,rr,n,max(8,min(64,v)),sname)

def chord(name):
    """'C', 'Am', 'F#m', 'Bb', 'E7' -> (4 voicing notes around middle C, bass root octave 2/3)"""
    i=1;root=SEMI[name[0].lower()]
    if name[1:2]=='#':root+=1;i=2
    elif name[1:2]=='b':root-=1;i=2
    q=name[i:]
    iv={'':(0,4,7,12),'m':(0,3,7,12),'7':(0,4,7,10),'m7':(0,3,7,10),'sus':(0,5,7,12)}[q]
    base=48+(root%12)
    if base>53:base-=12
    v=[base+x for x in iv]
    return v,36+(root%12) if (root%12)<8 else 24+(root%12)

def pad(S,p,ch,chords,sname,vol,beats=16):
    for bi,c in enumerate(chords):
        v,_=chord(c)
        for j,n in enumerate(v[:3]):pass
        S.ev(p,ch,bi*beats,v[1] if True else v[0],vol,sname)
def pad3(S,p,chs,chords,sname,vol):
    """sustained 2-note pad on two channels (chs) so chords ring"""
    for bi,c in enumerate(chords):
        v,_=chord(c)
        S.ev(p,chs[0],bi*16,v[1],vol,sname)
        if len(chs)>1:S.ev(p,chs[1],bi*16,v[2],vol-4,sname)

def bass(S,p,ch,chords,sname,vol,style):
    for bi,c in enumerate(chords):
        _,R=chord(c);F=R+7;O=R+12;b=bi*16
        rows={'root4':[(0,R),(4,R),(8,F),(12,R)],
              'walk':[(0,R),(4,F),(8,O),(12,F)],
              'drive':[(r,R if r%8 else R) for r in range(0,16,2)],
              'gallop':[(r,R if r%4!=2 else O) for r in range(16) if r%4!=3],
              'slow':[(0,R),(8,F)],
              'bounce':[(0,R),(3,O),(6,F),(8,R),(11,O),(14,F)]}[style]
        for r,n in rows:S.ev(p,ch,b+r,n,vol if r%4==0 else vol-8,sname)

def arp(S,p,ch,chords,sname,vol,style='up8'):
    for bi,c in enumerate(chords):
        v,_=chord(c);b=bi*16;v=[x+12 for x in v]
        if style=='up8':seq=[(r,v[(r//2)%4]) for r in range(0,16,2)]
        elif style=='updown':pat=[0,1,2,3,2,1];seq=[(r,v[pat[(r//2)%6]]) for r in range(0,16,2)]
        elif style=='16':seq=[(r,v[r%4]+(12 if r>=8 else 0)) for r in range(16)]
        elif style=='stab':seq=[(r,v[1+(r//4)%3]) for r in (2,6,10,14)]
        elif style=='bell':seq=[(0,v[3]+12),(6,v[2]+12),(12,v[1]+12)]
        for r,n in seq:S.ev(p,ch,b+r,n,vol if r%4==0 else vol-6,sname)

def half(sample):
    """drums at half rate: half the ARAM/ROM, same pitch (c5 halved)"""
    data,c5=sample;return data[::2],c5//2

def drumkit(S,seed=7,tone=190,crash=False,tom=True,openhat=False):
    S.samp('kick',half(make_kick(3400)),False)
    S.samp('snare',half(make_snare(3600,tone=tone,seed=seed)),False)
    S.samp('hat',half(make_hat(1200,seed=seed+4)),False)
    if openhat:S.samp('openhat',half(make_openhat(2800,seed=seed+6)),False)
    if tom:S.samp('tom',half(make_tom(3000)),False)
    if crash:S.samp('crash',half(make_crash(6000,seed=seed+10)),False)

def lead_sq(duty=0.5):return make_loop('pulse',512,4,duty=duty)
def lead_vib(kind='pulse',duty=0.4):return make_loop(kind,6400,50,vib_cycles=1,vib_depth=0.010,duty=duty)

# --------------------------------------------------------------------------------------------------------------
def build_title():
    S=Song('title.it','ISLAND MORNING',112,pans=[32,44,32,22,40,32])
    S.samp('lead',lead_vib('pulse',0.35),True);S.samp('pluck',make_pluck(4000,ratio=2.0,decay=12),False)
    S.samp('bass',make_loop('tri',489,4),True);S.samp('pad',make_loop('softpad',974,8),True);drumkit(S,seed=41,tone=210,crash=True)
    A1='a4:4 c5 f5:6 e5:2 | d5:4 c5 g4:8 | a4:4 d5 f5 e5:2 d5 | c5:4 bb4 a4 g4'
    A2='a4:4 c5 f5:6 g5:2 | a5:4 g5 e5:8 | f5:4 d5 bb5:6 a5:2 | g5:8 r:4 c5:4'
    B1='d5:6 e5:2 f5:4 a5 | bb5:6 a5:2 g5:4 f5 | a5:6 g5:2 f5:4 c5 | e5:8 g5'
    B2='d5:6 e5:2 f5:4 a5 | bb5:4 d6 c6 bb5 | a5:4 g5 e5 g5 | f5:12 r:4'
    cA1=['F','C','Dm','Bb'];cA2=['F','C','Bb','C'];cB1=['Dm','Bb','F','C'];cB2=['Dm','Bb','C','F']
    pi=S.pat();pad3(S,pi,(3,1),cA1,'pad',28);bass(S,pi,2,cA1,'bass',40,'slow');arp(S,pi,0,cA1,'pluck',30,'updown')
    pats=[]
    for m,c in ((A1,cA1),(A2,cA2),(B1,cB1),(B2,cB2)):
        p=S.pat();pats.append(p);mel(S,p,0,0,m,'lead',46);arp(S,p,1,c,'pluck',24,'updown');S.ev(p,3,0,chord(c[0])[0][1],22,'pad')
        for bi,cc in enumerate(c):S.ev(p,3,bi*16,chord(cc)[0][1],22,'pad')
        bass(S,p,2,c,'bass',46,'walk');put_drums(S,p,0,['K.....h.S.....h.','K.....h.S...h.h.','K.....h.S.....h.','K.....h.S.h.TtTt'])
    S.order([pi,pats[0],pats[1],pats[2],pats[3]]);return S

def build_town():
    S=Song('town.it','TEA IN THE SQUARE',96,pans=[30,40,32,24,36,32])
    S.samp('lead',make_pluck(4000,ratio=3.0,decay=9),False);S.samp('flute',lead_vib('tri'),True)
    S.samp('bass',make_loop('tri',489,4),True);S.samp('pad',make_loop('softpad',974,8),True);drumkit(S,seed=51,tone=230,tom=False)
    A1='b4:2 d5 g5:4 f#5:2 e5 d5:4 | e5:2 g5 b5:4 a5:2 g5 e5:4 | c5:2 e5 a5:4 g5:2 e5 c5:4 | d5:4 f#5 a5 r'
    A2='b4:2 d5 g5:4 f#5:2 e5 d5:4 | e5:2 g5 b5:4 c6:2 b5 g5:4 | a5:2 g5 e5:4 c5:2 e5 a5:4 | g5:12 r:4'
    B1='e5:4 e5:2 d5 c5:4 e5 | f#5:4 f#5:2 e5 d5:4 a5 | b5:4 a5:2 g5 f#5:4 d5 | e5:8 b4'
    cA1=['G','Em','C','D'];cA2=['G','Em','Am','G'];cB=['C','D','Bm','Em']
    pats=[]
    for m,c,ins in ((A1,cA1,'lead'),(A2,cA2,'lead'),(B1,cB,'flute'),(A2,cA2,'flute')):
        p=S.pat();pats.append(p);mel(S,p,0,0,m,ins,48 if ins=='lead' else 40)
        pad3(S,p,(3,1),c,'pad',24);bass(S,p,2,c,'bass',44,'walk')
        put_drums(S,p,0,['K.......s.......','K...h...s...h...','K.......s.......','K...h...s...h.h.'],volmul=0.7)
    S.order(pats);return S

def build_world():
    S=Song('world.it','THREE ERAS ROAD',132,pans=[32,46,32,20,36,32])
    S.samp('lead',lead_vib('pulse',0.45),True);S.samp('spark',make_pluck(3600,ratio=2.0,decay=15),False)
    S.samp('bass',make_loop('sawbass',731,6),True);S.samp('pad',make_loop('softpad',974,8),True);drumkit(S,seed=61,tone=200,crash=True,openhat=True)
    A1='d5:6 a4:2 d5:4 e5 | f#5:6 e5:2 c#5:4 a4 | b4:6 c#5:2 d5:4 f#5 | g5:8 f#5:4 e5'
    A2='d5:6 a4:2 d5:4 e5 | f#5:6 g5:2 a5:4 f#5 | g5:4 f#5 e5 d5 | e5:12 r:4'
    B1='b5:6 a5:2 f#5:4 d5 | g5:6 f#5:2 e5:4 b4 | a5:6 f#5:2 d5:4 a4 | c#5:4 e5 a5:8'
    B2='b5:6 a5:2 f#5:4 d5 | g5:6 a5:2 b5:4 g5 | a5:4 g5 f#5 e5 | a5:8 r:8'
    cA1=['D','A','Bm','G'];cA2=['D','A','G','A'];cB1=['Bm','G','D','A'];cB2=['Bm','G','A','A']
    pi=S.pat();pad3(S,pi,(3,1),cA1,'pad',26);bass(S,pi,2,cA1,'bass',40,'drive');put_drums(S,pi,0,['C...............','................','K...K...K...K...','K.S.K.S.K.S.TtTt'])
    pats=[]
    for m,c in ((A1,cA1),(A2,cA2),(B1,cB1),(B2,cB2)):
        p=S.pat();pats.append(p);mel(S,p,0,0,m,'lead',44);arp(S,p,1,c,'spark',22,'up8')
        for bi,cc in enumerate(c):S.ev(p,3,bi*16,chord(cc)[0][1],22,'pad')
        bass(S,p,2,c,'bass',46,'drive');put_drums(S,p,0,['K...h.S.h...h.h.','K...h.S.h.K.h.ho','K...h.S.h...h.h.','K...h.S.h.h.TtTo'])
    S.order([pi]+pats+[pats[0],pats[1]]);return S

def build_field():
    S=Song('field.it','GROVE AND SHORE',108,pans=[30,44,32,22,36,32])
    S.samp('lead',make_pluck(4000,ratio=2.0,decay=10),False);S.samp('whistle',lead_vib('sine'),True)
    S.samp('bass',make_loop('tri',489,4),True);S.samp('pad',make_loop('softpad',974,8),True);drumkit(S,seed=71,tone=240,tom=False)
    A1='e5:3 g5:1 c6:4 g5 e5 | f5:3 a5:1 c6:4 a5 f5 | g5:3 f5:1 e5:4 d5 b4 | c5:16'
    A2='e5:3 g5:1 c6:4 g5 e5 | f5:3 a5:1 c6:4 d6 c6 | b5:4 g5 d5 f5 | e5:8 d5'
    B1='a5:4 g5 f5 e5 | d5:4 e5 f5 g5 | e5:4 d5 c5 b4 | a4:8 c5'
    B2='a5:4 g5 f5 e5 | d5:4 e5 f5 a5 | g5:4 f5 e5 d5 | c5:12 r:4'
    cA1=['C','F','G','C'];cA2=['Am','F','G','G'];cB1=['F','G','Em','Am'];cB2=['Dm','F','G','C']
    pats=[]
    for m,c,ins in ((A1,cA1,'lead'),(A2,cA2,'lead'),(B1,cB1,'whistle'),(B2,cB2,'whistle')):
        p=S.pat();pats.append(p);mel(S,p,0,0,m,ins,48 if ins=='lead' else 38);arp(S,p,1,c,'lead',20,'stab')
        pad3(S,p,(3,),c,'pad',22);bass(S,p,2,c,'bass',44,'bounce')
        put_drums(S,p,0,['K.....h.S.......','K.....h.S...h...','K.....h.S.......','K.....h.S...h.h.'],volmul=0.8)
    S.order(pats);return S

def build_dungeon():
    S=Song('dungeon.it','LANTERN LOW',92,pans=[30,42,32,22,36,32])
    S.samp('bell',make_bell(6000),False);S.samp('lead',lead_vib('tri'),True)
    S.samp('bass',make_loop('sawbass',731,6),True);S.samp('pad',make_loop('softpad',974,8),True);drumkit(S,seed=81,tone=160,tom=True)
    A1='d5:8 f5:4 e5 | d5:4 a4:12 | bb4:4 a4 g4 bb4 | a4:16'
    A2='d5:8 f5:4 g5 | a5:4 f5:12 | g5:4 f5 e5 d5 | c#5:16'
    B1='f5:4 e5 d5 f5 | g5:4 f5 e5 c5 | d5:12 a4:4 | d5:8 r:8'
    cA1=['Dm','Dm','Bb','A'];cA2=['Dm','Dm','Gm','A'];cB=['Bb','C','Dm','Dm']
    pi=S.pat();pad3(S,pi,(3,),cA1,'pad',26);bass(S,pi,2,cA1,'bass',40,'slow');arp(S,pi,1,cA1,'bell',26,'bell')
    pats=[]
    for m,c in ((A1,cA1),(A2,cA2),(B1,cB),(A2,cA2)):
        p=S.pat();pats.append(p);mel(S,p,0,0,m,'lead',38);arp(S,p,1,c,'bell',24,'bell')
        pad3(S,p,(3,),c,'pad',22);bass(S,p,2,c,'bass',42,'slow')
        put_drums(S,p,0,['K.......t.......','K...........h...','K.......t.......','K.......t...t.h.'],volmul=0.7)
    S.order([pi]+pats);return S

FANFARE='c5:2 e5 g5 c6:6 a5:2 b5 | c6:2 b5 a5 g5:6 e5:2 g5 | c6:12 r:4 | r:16'
def fanfare(S,cin='C'):
    """victory fanfare (2 bars + a held chord) then an idle pattern that loops on itself; returns (fanfare, idle)"""
    pf=S.pat();mel(S,pf,0,0,FANFARE,'lead',52)
    for bi,c in enumerate(['C','G','C','C']):
        v,R=chord(c);S.ev(pf,3,bi*16,v[1],30,'pad');S.ev(pf,1,bi*16,v[2]+12,26,'pad');S.ev(pf,2,bi*16,R,44,'bass')
    S.ev(pf,2,48,254,0,'bass');S.ev(pf,1,48,254,0,'pad');S.ev(pf,3,56,254,0,'pad')
    put_drums(S,pf,0,['C.....S.S.S.....','K.....S.S.S.....','C...............','................'])
    pidle=S.pat()
    for bi,c in enumerate(['C','F','C','G']):
        v,R=chord(c);S.ev(pidle,3,bi*16,v[1],18,'pad');S.ev(pidle,2,bi*16,R,26,'bass')
    return pf,pidle

def build_battle():
    S=Song('battle.it','BONK AND BOUNCE',160,pans=[32,46,32,20,36,32])
    S.samp('lead',lead_sq(0.40),True);S.samp('bass',make_loop('sawbass',731,6),True);S.samp('pad',make_loop('softpad',974,8),True)
    drumkit(S,seed=91,tone=200,crash=True)
    A1='a4:2 c5 e5 a5 g5:4 e5 | f5:2 e5 d5 c5 d5:4 a4 | g4:2 b4 d5 g5 f5:4 d5 | e5:4 g#5 b5:8'
    A2='a4:2 c5 e5 a5 g5:4 e5 | f5:2 g5 a5 c6 b5:4 a5 | f5:2 e5 d5 f5 a5:4 d5 | e5:4 b4 g#4:8'
    B1='c6:4 a5:2 f5 c5:4 f5 | d6:4 b5:2 g5 d5:4 g5 | b5:4 g5:2 e5 b4:4 e5 | a5:8 c6'
    B2='c6:4 a5:2 f5 c5:4 f5 | d6:4 b5:2 g5 d5:4 g5 | e6:4 d6:2 b5 g#5:4 e5 | b5:16'
    cA1=['Am','F','G','E'];cA2=['Am','F','Dm','E'];cB1=['F','G','Em','Am'];cB2=['F','G','E','E']
    pats=[]
    for m,c in ((A1,cA1),(A2,cA2),(B1,cB1),(B2,cB2)):
        p=S.pat();pats.append(p);mel(S,p,0,0,m,'lead',44)
        for bi,cc in enumerate(c):v,_=chord(cc);S.ev(p,3,bi*16,v[1],22,'pad');S.ev(p,1,bi*16,v[2],18,'pad')
        bass(S,p,2,c,'bass',46,'drive');put_drums(S,p,0,['K.h.S.h.K.h.S.hh','K.h.S.h.K.K.S.h.','K.h.S.h.K.h.S.hh','K.h.S.h.S.S.TtTt'])
    S.fx(pats[3],63,'B',0)          # loop the fight music; the fanfare / game over are only reached by spcPlay(order)
    pf,pidle=fanfare(S);S.fx(pidle,63,'B',5)
    # game over: slow descending line, then a hushed loop
    pg=S.pat();mel(S,pg,0,0,'e5:8 d5 | c5:8 b4 | a4:8 g#4 | a4:16','lead',36)
    for bi,c in enumerate(['Am','F','E','Am']):v,R=chord(c);S.ev(pg,3,bi*16,v[1],22,'pad');S.ev(pg,2,bi*16,R,34,'bass')
    S.ev(pg,0,60,254,0,'lead')
    pgi=S.pat()
    for bi,c in enumerate(['Am','F','Am','E']):v,R=chord(c);S.ev(pgi,3,bi*16,v[1],14,'pad')
    S.fx(pgi,63,'B',7)
    S.order(pats+[pf,pidle,pg,pgi]);S.win=4;S.lose=6;return S

def build_boss():
    S=Song('boss.it','DRILL FOREMAN',168,pans=[32,46,32,20,36,32])
    S.samp('lead',lead_sq(0.25),True);S.samp('bass',make_loop('sawbass',731,6),True);S.samp('pad',make_loop('softpad',974,8),True)
    drumkit(S,seed=101,tone=170,crash=True)
    A1='e5:2 e5 g5 e5 b5:4 a5 | g5:2 e5 c5 e5 g5:4 c6 | a5:2 f#5 d5 f#5 a5:4 d6 | b5:4 a5 f#5 d#5'
    A2='e5:2 e5 g5 e5 b5:4 a5 | c6:2 b5 g5 e5 c6:4 e6 | d6:2 c6 a5 f#5 d6:4 a5 | b5:16'
    B1='e6:4 d6 b5 g5 | c6:4 b5 g5 e5 | a5:4 c6 e6 c6 | b5:8 d#6'
    cA1=['Em','C','D','B'];cA2=['Em','C','D','B'];cB=['Em','C','Am','B']
    pats=[]
    for m,c in ((A1,cA1),(A2,cA2),(B1,cB),(A2,cA2)):
        p=S.pat();pats.append(p);mel(S,p,0,0,m,'lead',44)
        for bi,cc in enumerate(c):v,_=chord(cc);S.ev(p,3,bi*16,v[1],24,'pad');S.ev(p,1,bi*16,v[0]+12,18,'pad')
        bass(S,p,2,c,'bass',48,'gallop');put_drums(S,p,0,['K.K.S.K.K.K.S.K.','K.K.S.K.K.K.S.SS','K.K.S.K.K.K.S.K.','K.K.S.K.S.S.TtTt'])
    S.fx(pats[3],63,'B',0)
    pf,pidle=fanfare(S);S.fx(pidle,63,'B',5)
    S.order(pats+[pf,pidle]);S.win=4;return S

def build_future():
    S=Song('future.it','FROZEN FUTURE',88,pans=[30,44,32,22,36,32])
    S.samp('bell',make_bell(6000),False);S.samp('lead',lead_vib('sine'),True)
    S.samp('bass',make_loop('tri',489,4),True);S.samp('pad',make_loop('softpad',974,8),True);drumkit(S,seed=111,tone=200,tom=False)
    A1='f#5:8 e5:4 d5 | b4:8 d5:4 e5 | f#5:6 a5:2 g5:4 f#5 | e5:16'
    A2='f#5:8 e5:4 d5 | b4:8 d5:4 g5 | f#5:4 e5 d5 c#5 | b4:16'
    B1='d5:6 e5:2 f#5:8 | g5:6 f#5:2 e5:8 | f#5:4 a5 b5 a5 | f#5:12 r:4'
    B2='g5:4 f#5 e5 d5 | e5:4 d5 c#5 a4 | b4:4 c#5 d5 e5 | f#5:16'
    cA1=['Bm','G','D','A'];cA2=['Bm','G','Em','F#'];cB1=['G','A','D','Bm'];cB2=['Em','A','Bm','F#']
    pi=S.pat();pad3(S,pi,(3,1),cA1,'pad',26);bass(S,pi,2,cA1,'bass',38,'slow');arp(S,pi,1,cA1,'bell',24,'bell')
    pats=[]
    for m,c in ((A1,cA1),(A2,cA2),(B1,cB1),(B2,cB2)):
        p=S.pat();pats.append(p);mel(S,p,0,0,m,'lead',40);arp(S,p,1,c,'bell',22,'bell')
        pad3(S,p,(3,),c,'pad',22);bass(S,p,2,c,'bass',40,'slow')
        put_drums(S,p,0,['K.......h.......','........h...h...','K.......h.......','........h.h.h.h.'],volmul=0.6)
    S.order([pi]+pats);return S

def build_tower():
    S=Song('tower.it','CORPORATE LADDER',116,pans=[32,46,32,20,36,32])
    S.samp('lead',lead_sq(0.30),True);S.samp('pluck',make_pluck(3600,ratio=3.0,decay=14),False)
    S.samp('bass',make_loop('sawbass',731,6),True);S.samp('pad',make_loop('softpad',974,8),True);drumkit(S,seed=121,tone=180,crash=True)
    T1='c5:2 r eb5 r g5:4 f5:2 eb5 | d5:4 eb5:2 f5 g5:8 | ab5:2 g5 f5 eb5 d5:4 bb4 | b4:8 d5'
    T2='c5:2 r eb5 r g5:4 c6 | bb5:2 ab5 g5 f5 eb5:8 | f5:2 g5 ab5 bb5 c6:4 ab5 | g5:16'
    Q1='c6:2 c6 bb5 c6 g5:4 eb5 | f5:2 g5 ab5 g5 f5:4 d5 | eb5:2 f5 g5 c6 bb5:4 g5 | b5:4 d6 b5 g5'
    Q2='c6:2 c6 bb5 c6 eb6:4 d6 | c6:2 bb5 ab5 g5 ab5:4 c6 | d6:2 c6 bb5 ab5 g5:4 f5 | g5:16'
    cT1=['Cm','Ab','Bb','G'];cT2=['Cm','Eb','Fm','G'];cQ1=['Cm','Fm','Cm','G'];cQ2=['Cm','Ab','Bb','G']
    floors=[]
    for m,c,st in ((T1,cT1,'16'),(T2,cT2,'16'),(T1,cT1,'updown'),(T2,cT2,'updown')):
        p=S.pat();floors.append(p);mel(S,p,0,0,m,'lead',40);arp(S,p,1,c,'pluck',20,st)
        for bi,cc in enumerate(c):S.ev(p,3,bi*16,chord(cc)[0][1],20,'pad')
        bass(S,p,2,c,'bass',42,'drive');put_drums(S,p,0,['K...h...S...h...','K...h...S...h.h.','K...h...S...h...','K...h.K.S...TtTt'],volmul=0.7)
    S.fx(floors[0],0,'T',116);S.fx(floors[3],63,'B',0)
    boss=[]
    for m,c in ((Q1,cQ1),(Q2,cQ2),(Q1,cQ1),(Q2,cQ2)):
        p=S.pat();boss.append(p);mel(S,p,0,0,m,'lead',46)
        for bi,cc in enumerate(c):v,_=chord(cc);S.ev(p,3,bi*16,v[1],24,'pad');S.ev(p,1,bi*16,v[2],18,'pad')
        bass(S,p,2,c,'bass',48,'gallop');put_drums(S,p,0,['K.h.S.h.K.K.S.h.','K.h.S.h.K.h.S.hh','K.h.S.h.K.K.S.h.','K.h.S.S.S.S.TtTt'])
    S.fx(boss[0],0,'T',150);S.fx(boss[3],63,'B',4)
    pf,pidle=fanfare(S);S.fx(pidle,63,'B',9)
    S.order(floors+boss+[pf,pidle]);S.boss=4;S.win=8;return S

def build_past():
    """'Old Island': D dorian, a lilting 3-against-4 harp arpeggio under a flute-like lead; warm and a bit mysterious"""
    S=Song('past.it','OLD ISLAND',96,pans=[28,44,32,22,38,32])
    S.samp('lead',lead_vib('tri'),True);S.samp('harp',make_pluck(3600,ratio=2.0,decay=10),False)
    S.samp('bass',make_loop('tri',489,4),True);S.samp('pad',make_loop('softpad',974,8),True);drumkit(S,seed=131,tone=210,tom=True)
    A1='d5:6 e5:2 f5:4 a5 | g5:6 f5:2 e5:8 | c5:4 d5 e5 g5 | d5:16'
    A2='d5:6 e5:2 f5:4 a5 | b5:6 a5:2 g5:4 e5 | f5:4 e5 d5 c5 | d5:12 r:4'
    B1='a5:6 g5:2 f5:4 e5 | f5:6 g5:2 a5:8 | c6:4 b5 a5 g5 | a5:12 e5:4'
    B2='f5:4 g5 a5 c6 | b5:6 a5:2 g5:8 | f5:4 e5 c5 e5 | d5:16'
    cA1=['Dm','G','C','Dm'];cA2=['Dm','G','Am','Dm'];cB1=['F','C','Am','Em'];cB2=['F','G','C','Dm']
    pi=S.pat();pad3(S,pi,(3,),cA1,'pad',24);bass(S,pi,2,cA1,'bass',36,'slow');arp(S,pi,1,cA1,'harp',26,'updown')
    pats=[]
    for m,c in ((A1,cA1),(A2,cA2),(B1,cB1),(B2,cB2)):
        p=S.pat();pats.append(p);mel(S,p,0,0,m,'lead',40);arp(S,p,1,c,'harp',22,'updown')
        pad3(S,p,(3,),c,'pad',20);bass(S,p,2,c,'bass',38,'slow')
        put_drums(S,p,0,['K.......t.......','....h.......h...','K.......t.......','....h...t...h.h.'],volmul=0.55)
    S.order([pi]+pats);return S

def build_hollow():
    """'Roots of Winter': F# minor, a slow creeping bass and a bell motif under the hill; the boss part ('Eternal Winter')
    is faster with a driving bass, then its own victory fanfare"""
    S=Song('hollow.it','ROOTS OF WINTER',84,pans=[30,44,32,22,36,32])
    S.samp('lead',lead_vib('pulse',0.3),True);S.samp('bell',make_bell(6000),False)
    S.samp('bass',make_loop('sawbass',731,6),True);S.samp('pad',make_loop('softpad',974,8),True);drumkit(S,seed=141,tone=170,crash=True)
    R1='f#5:8 a5:4 g#5 | f#5:4 c#5:12 | d5:4 c#5 b4 d5 | c#5:16'
    R2='f#5:8 a5:4 b5 | c#6:4 a5:12 | b5:4 a5 g#5 f#5 | e#5:16'
    E1='f#5:2 f#5 a5 f#5 c#6:4 b5 | a5:2 f#5 d5 f#5 a5:4 d6 | c#6:2 b5 a5 g#5 a5:4 f#5 | e#5:4 g#5 c#6 e#5'
    E2='f#5:2 f#5 a5 f#5 c#6:4 e6 | d6:2 c#6 b5 a5 b5:4 d6 | c#6:2 b5 a5 g#5 f#5:4 e#5 | f#5:16'
    cR1=['F#m','F#m','D','C#'];cR2=['F#m','A','Bm','C#'];cE1=['F#m','D','A','C#'];cE2=['F#m','Bm','D','C#']
    halls=[]
    for m,c in ((R1,cR1),(R2,cR2),(R1,cR1),(R2,cR2)):
        p=S.pat();halls.append(p);mel(S,p,0,0,m,'lead',36);arp(S,p,1,c,'bell',20,'bell')
        pad3(S,p,(3,),c,'pad',22);bass(S,p,2,c,'bass',40,'slow')
        put_drums(S,p,0,['K...............','........t.......','K.......K.......','........t...t...'],volmul=0.6)
    S.fx(halls[0],0,'T',84);S.fx(halls[3],63,'B',0)
    boss=[]
    for m,c in ((E1,cE1),(E2,cE2),(E1,cE1),(E2,cE2)):
        p=S.pat();boss.append(p);mel(S,p,0,0,m,'lead',46)
        for bi,cc in enumerate(c):v,_=chord(cc);S.ev(p,3,bi*16,v[1],24,'pad');S.ev(p,1,bi*16,v[2],18,'pad')
        bass(S,p,2,c,'bass',48,'gallop');put_drums(S,p,0,['K.h.S.h.K.K.S.h.','K.h.S.h.K.h.S.hh','K.h.S.h.K.K.S.h.','K.h.S.S.S.S.TtTt'])
    S.fx(boss[0],0,'T',156);S.fx(boss[3],63,'B',4)
    pf,pidle=fanfare(S);S.fx(pidle,63,'B',9)
    S.order(halls+boss+[pf,pidle]);S.boss=4;S.win=8;return S

SONGS=[('title',build_title),('town',build_town),('world',build_world),('field',build_field),('dungeon',build_dungeon),
       ('battle',build_battle),('boss',build_boss),('future',build_future),('tower',build_tower),('past',build_past),('hollow',build_hollow)]

# --------------------------------------------------------------------------------------------------------------
# sound effects: short original synth blips, 8 kHz mono 16-bit WAV (snesbrr -> BRR; played at pitch 4 = 8 kHz)
SFX_RATE=8000
def sfx_wave(kind):
    sr=SFX_RATE;out=[]
    def tone(freqs,dur,shape='sq',decay=6.0,vol=1.0):
        n=int(sr*dur);ph=0.0
        for i in range(n):
            t=i/sr;f=freqs(t) if callable(freqs) else freqs;ph+=f/sr
            x={'sq':1.0 if (ph%1)<0.5 else -1.0,'tri':4*abs((ph%1)-0.5)-1,'sin':math.sin(2*math.pi*ph)}[shape]
            out.append(x*vol*math.exp(-t*decay))
    rng=random.Random(5)
    if kind=='move':tone(1320,0.035,'sq',30,0.5)
    elif kind=='confirm':tone(988,0.05,'sq',10,0.6);tone(1480,0.08,'sq',14,0.6)
    elif kind=='cancel':tone(660,0.05,'sq',10,0.6);tone(440,0.08,'sq',14,0.6)
    elif kind=='hit':
        n=int(sr*0.16)
        for i in range(n):
            t=i/sr;out.append((rng.uniform(-1,1)*0.8+0.6*math.sin(2*math.pi*(160-500*t)*t))*math.exp(-t*22))
    elif kind=='heal':
        for f in (784,988,1175,1568):tone(f,0.07,'tri',8,0.7)
    elif kind=='door':
        n=int(sr*0.22)
        for i in range(n):
            t=i/sr;out.append((0.7*math.sin(2*math.pi*(90+60*t)*t)+0.3*rng.uniform(-1,1))*math.exp(-t*10))
    elif kind=='chest':
        for f in (659,784,1047,1319):tone(f,0.045,'sq',6,0.5)
        tone(1568,0.12,'tri',10,0.7)
    elif kind=='levelup':
        for f in (523,659,784,1047,1319):tone(f,0.05,'sq',5,0.5)
        tone(1568,0.16,'tri',8,0.7)
    m=max(abs(x) for x in out) or 1
    return [x/m*0.9 for x in out]
SFX=['move','confirm','cancel','hit','heal','door','chest','levelup']

def main():
    print(f"{'module':10} {'title':20} {'tempo':>5} {'pats':>4} {'orders':>6} {'sec':>5} {'it bytes':>8} {'BRR est':>7}")
    meta={}
    for name,b in SONGS:
        S=b();data=S.build_it();(OUT/f'{name}.it').write_bytes(data)
        meta[name]=(getattr(S,'win',0),getattr(S,'lose',0),getattr(S,'boss',0))
        if '--wav' in sys.argv:(ROOT/'build').mkdir(exist_ok=True);S.render_wav(ROOT/f'build/{name}.wav')
        print(f'{name:10} {S.songname:20} {S.tempo:5} {len(S.patterns):4} {len(S.orders):6} {S.seconds():5.0f} {len(data):8} {S.brr_estimate():7}')
    for k in SFX:
        w=sfx_wave(k)
        with wave.open(str(OUT/f'sfx_{k}.wav'),'wb') as f:
            f.setnchannels(1);f.setsampwidth(2);f.setframerate(SFX_RATE)
            f.writeframes(b''.join(struct.pack('<h',int(x*30000)) for x in w))
    # effects module: one sample per sound effect (8-bit, 8 kHz), module 0 of every soundbank (spcLoadEffect / spcEffect)
    FX=Song('sfx.it','EFFECTS',125)
    for k in SFX:
        w=sfx_wave(k);FX.samp(k,(bytes(int(max(-127,min(127,x*120)))&255 for x in w),SFX_RATE),False)
    p0=FX.pat();FX.ev(p0,0,0,60,1,SFX[0]);FX.order([p0])
    (OUT/'sfx.it').write_bytes(FX.build_it())
    (OUT/'music.h').write_text('/* generated by tools/music.py */\n'+''.join(f'#define SONG_{n.upper()} {i}\n' for i,(n,_) in enumerate(SONGS))
        +f'#define NSONGS {len(SONGS)}\n#define BATTLE_WIN {meta["battle"][0]}\n#define BATTLE_LOSE {meta["battle"][1]}\n#define BOSS_WIN {meta["boss"][0]}\n'
        +f'#define TOWER_BOSS {meta["tower"][2]}\n#define TOWER_WIN {meta["tower"][0]}\n'
        +f'#define HOLLOW_BOSS {meta["hollow"][2]}\n#define HOLLOW_WIN {meta["hollow"][0]}\n'
        +''.join(f'#define SFX_{k.upper()} {i}\n' for i,k in enumerate(SFX))+f'#define NSFX {len(SFX)}\n')
    print('wrote',len(SONGS),'modules,',len(SFX),'sfx')
if __name__=='__main__':main()
