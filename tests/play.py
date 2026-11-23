"""Phase 4 'play it like a player' test: a scripted player walks (path-finding over the real map data, real pad input),
talks, shops, fights every battle with the menus, and plays the whole Present story path to the time portal.
No RAM writes except reading state. Usage: python3 tests/play.py [class 0-3] [core]  (default warrior, snes9x).
Writes shots/play-*.png and prints a log of what was checked."""
import sys,os,json,collections,time
sys.path.insert(0,os.path.dirname(__file__))
from emulator import Emulator,ROOT
W=json.loads((ROOT/'build/world.json').read_text())
MAPS=W['maps'];TILES=W['tiles']
H=(ROOT/'src/world.h').read_text()
def define(name):
    for l in H.splitlines():
        if l.startswith('#define '+name+' '):return int(l.split()[2])
    raise KeyError(name)
def arr(name):
    for l in H.splitlines():
        if (' '+name+'[') in l and '={' in l and l.startswith(('u8','u16')):return [int(v) for v in l.split('={')[1].rstrip('};').split(',')]
    raise KeyError(name)
NPCS=list(zip(arr('npcMap'),arr('npcX'),arr('npcY'),arr('npcId')))
CHESTS=list(zip(arr('chestMap'),arr('chestX'),arr('chestY')))
BOSS=list(zip(arr('bossMap'),arr('bossX'),arr('bossY'),arr('bossFlag')))
FOES=list(zip(arr('foeMap'),arr('foeX'),arr('foeY')))
LOG=[];T0=time.time()
def log(*a):
    s=' '.join(str(x) for x in a);LOG.append(s);print(f'[{time.time()-T0:6.0f}s]',s,flush=True)
class Player:
    def __init__(s,cls=1,core='snes9x'):
        global LAST;LAST=s
        s.e=Emulator(core=core);s.cls=cls;s.fights=0;s.maxload=0
    # ---------------- state ----------------
    def r(s,n,o=0,size=2):return s.e.read(n,o,size)
    def u8(s,n,i):return s.e.read(n,i,1)
    def flag(s,f):return (s.u8('flags',f>>3)>>(f&7))&1
    def feet(s):return ((s.r('px')+8)>>3,(s.r('py')+13)>>3)
    def mapid(s):return s.r('mapId')
    def step(s,n=1,keys=()):
        s.e.step(n,keys);s.maxload=max(s.maxload,s.r('songLoadFrames'))
    def tap(s,k,n=4):s.step(n,[k]);s.step(n)
    def busy(s):return s.r('dlg') or s.r('ui') or s.r('mode')!=2
    # ---------------- dialogue / menus ----------------
    def finish_text(s,limit=400,choices=None):
        """press A through dialogue boxes; choices: list of option indexes for the menus that come up, in order"""
        choices=list(choices or [])
        for _ in range(limit):
            if s.r('mode')==4:return
            if s.r('mode')==5 or s.r('mode')==6:return
            if s.r('dlg'):s.tap('a');continue
            if s.r('ui')==2:
                want=choices.pop(0) if choices else s.u8('chN',s.r('choiceId'))-1
                while s.r('choiceSel')<want:s.tap('down')
                while s.r('choiceSel')>want:s.tap('up')
                s.tap('a');continue
            return
        raise AssertionError('dialogue did not end')
    # ---------------- battles ----------------
    def fight(s,policy=None):
        """fight with the battle menus until the fight ends; returns 'win' / 'lose' / 'run'"""
        s.fights+=1;n=0;s.step(50)   # the battle song loads inside the frame loop (v7 music: ~31-39 frames): let it settle
        s.fightSongs=getattr(s,'fightSongs',[]);s.fightSongs.append((s.mapid(),s.r('song'),s.u8('eT',0)))
        s.lowest=999;s.warned=False;s.trace=[]
        s.hpLog=getattr(s,'hpLog',[])
        while s.r('mode')==4:
            s.lowest=min(s.lowest,min(s.r('php',2*m) for m in range(3) if m==0 or (m==1 and s.r('hasW')) or (m==2 and s.r('hasG'))))
            n+=1
            if n>=6000:
                s.shot('play-stuck.png')
                raise AssertionError(('battle did not end',s.r('bstate'),s.r('actor'),s.r('menuSel'),[s.u8('menuList',i) for i in range(s.r('menuN'))],
                    [s.r('eHp',2*i) for i in range(3)],[s.u8('eT',i) for i in range(3)],s.r('ne'),[s.r('php',2*m) for m in range(3)],[s.r('pen',2*m) for m in range(3)],
                    bytes(s.u8('msg1',i) for i in range(28)),bytes(s.u8('msg2',i) for i in range(28))))
            b=s.r('bstate')
            if b==2 and not getattr(s,'_shot_%d'%s.u8('eT',0),0):
                setattr(s,'_shot_%d'%s.u8('eT',0),1);s.shot('play-battle-%02d.png'%s.u8('eT',0))
            if b==2:
                actor=s.r('actor');ml=[s.u8('menuList',i) for i in range(s.r('menuN'))]
                hp=[s.r('php',2*m) for m in range(3)];mx=[s.mhp(m) for m in range(3)]
                inp=[m==0 or (m==1 and s.r('hasW')) or (m==2 and s.r('hasG')) for m in range(3)]
                low=[m for m in range(3) if inp[m] and hp[m] and hp[m]*100<mx[m]*45]
                down=[m for m in range(3) if inp[m] and not hp[m]]
                en=s.r('pen',2*actor);pick=0
                heals=[i for i,k in enumerate(ml) if k<100 and SKKIND[k] in (1,5,8,10) and SKCOST[k]<=en]
                # phase 7 (tests/past.py sets s.smart): after a boss warns "Guard!", Waterys casts Sanctuary, the others Guard
                if getattr(s,'smart',False) and s.warned and not down and not (low and heals):
                    sanc=[i for i,k in enumerate(ml) if k<100 and SKKIND[k]==11 and SKCOST[k]<=en]
                    grd=[i for i,k in enumerate(ml) if k<100 and SKKIND[k]==9]
                    if sanc or grd:
                        pick=(sanc or grd)[0]
                        while s.r('menuSel')!=pick:s.tap('down' if s.r('menuSel')<pick else 'up')
                        s.tap('a');s.guards=getattr(s,'guards',0)+1;continue
                rain=[i for i,k in enumerate(ml) if k<100 and SKKIND[k]==10 and SKCOST[k]<=en]
                s.want_reboot=False
                if down and rain:pick=rain[0]
                elif down and s.u8('inv',12) and ml.count(100):pick=ml.index(100);s.want_reboot=True
                elif low and heals:pick=heals[0]
                elif low and (s.u8('inv',1) or s.u8('inv',10) or s.u8('inv',13)) and ml.count(100):pick=ml.index(100);s.want_item=True
                else:
                    atk=[i for i,k in enumerate(ml) if k<100 and SKKIND[k] in (0,3,7) and SKCOST[k]<=en]
                    atk.sort(key=lambda i:-SKPOW[ml[i]]);pick=atk[0] if atk else 0
                if policy:pick=policy(s,ml,pick)
                while s.r('menuSel')!=pick:
                    cur=s.r('menuSel');s.tap('down' if cur<pick else 'up')
                s.tap('a')
                if s.r('bstate')==5:   # item list: Reboot Kit (12) for a fallen ally, else Hot Cocoa (10) / Tea Leaf (1)
                    ids=[s.u8('itemIds',i) for i in range(s.r('itemN'))]
                    want=[12] if s.want_reboot else [13,10,1]
                    k=next((ids.index(w) for w in want if w in ids),0)
                    while s.r('itemSel')<k:s.tap('down')
                    s.tap('a')
                if s.r('bstate')==4:   # ally target: the lowest
                    if low:
                        tgt=low[0]
                        for _ in range(4):
                            if s.r('tgtSel')==tgt:break
                            s.tap('down')
                    s.tap('a')
                if s.r('bstate')==3:s.tap('a')
                continue
            if b in(3,4,5):s.tap('a');continue
            if b in(6,7,8,9):
                m2=bytes(s.u8('msg2',i) for i in range(28)).split(b'\0')[0];m1=bytes(s.u8('msg1',i) for i in range(28)).split(b'\0')[0]
                if not s.trace or s.trace[-1]!=(m1,m2):s.trace.append((m1,m2,[s.r('php',2*k) for k in range(3)]))
                if b'Guard' in m2:s.warned=True
                elif b'party' in m2 or b'everyone' in m2:s.warned=False
                s.tap('a')
                if s.r('mode')==7:
                    for t in s.trace[-40:]:print('   trace',t)
                    return 'lose'
                continue
            s.step(2)
        s.hpLog.append((s.u8('eT',0),s.lowest))
        s.step(55)   # back to the field: the area song reloads (up to ~39 frames), flags are set after it
        return 'win' if s.r('mode')==2 else ('lose' if s.r('mode')==7 else '?')
    def mhp(s,m):
        k=s.cls if m==0 else (4 if m==1 else 5);lv=s.u8('lv',m)
        return BASEHP[k]+GRHP[k]*(lv-1)//2
    # ---------------- walking ----------------
    def grid(s,m):
        rows=MAPS[m]['rows'];solid=set()
        for y,row in enumerate(rows):
            for x,c in enumerate(row):
                if TILES[c][1] or c=='V':
                    if c=='V' and s.r('gateOpen'):continue
                    if c=='W' and s.flag(define('F_MELTED')):continue
                    if c in 'GJE' and s.gate_open(m,c):continue
                    solid.add((x,y))
        for n in NPCS:
            if n[0]==m:solid.add((n[1],n[2]))
        for c in CHESTS:
            if c[0]==m:solid.add((c[1],c[2]))
        return rows,solid
    def gate_open(s,m,c):
        f=arr('gateA')[m] if c=='G' else (arr('gateB')[m] if c=='J' else define('F_EXEC'))
        return f<255 and s.flag(f)
    def path(s,goal,avoid=()):
        m=s.mapid();rows,solid=s.grid(m);w,h=len(rows[0]),len(rows)
        start=s.feet();goals={goal} if isinstance(goal,tuple) else set(goal)
        prev={start:None};q=collections.deque([start])
        trig=set('XQabcZz12345678')
        while q:
            p=q.popleft()
            if p in goals:
                out=[]
                while p!=start:out.append(p);p=prev[p]
                return out[::-1]
            for d in((1,0),(-1,0),(0,1),(0,-1)):
                n=(p[0]+d[0],p[1]+d[1])
                if not(0<=n[0]<w and 0<=n[1]<h) or n in solid or n in prev or n in avoid:continue
                if rows[n[1]][n[0]] in trig and n not in goals:continue   # never step on a door by accident
                prev[n]=p;q.append(n)
        raise AssertionError(('no path',MAPS[m]['name'],start,goal))
    def walk(s,goal,avoid=(),fights=True,maxsteps=2000):
        """walk to a feet tile (or any of a set); fights that start on the way are fought"""
        m0=s.mapid();tries=0
        while True:
            tries+=1;assert tries<40,('walk stuck',MAPS[m0]['name'],s.feet(),goal)
            if s.r('mode')==4:
                assert fights,'unexpected fight';res=s.fight();assert res=='win',('lost a fight on the way',res)
                continue
            if s.busy():s.finish_text();continue
            if s.mapid()!=m0:return
            p=s.path(goal,avoid)
            if not p:return
            ok=True
            for tx,ty in p:
                tgt=(tx*8-4,ty*8-9)
                for axis in(0,1):
                    for _ in range(40):
                        if s.r('mode')!=2 or s.busy() or s.mapid()!=m0:ok=False;break
                        cur=(s.r('px'),s.r('py'))
                        if cur[axis]==tgt[axis]:break
                        k=('right' if tgt[0]>cur[0] else 'left') if axis==0 else ('down' if tgt[1]>cur[1] else 'up')
                        s.step(1,[k])
                    if not ok:break
                if not ok:break
                if s.feet()!=(tx,ty):ok=False;break
            s.step(1)
            if ok and (s.feet()==goal if isinstance(goal,tuple) else s.feet() in goal):return
    def face(s,d):s.tap(d,1)
    def talk_to(s,tx,ty,choices=None):
        """walk next to a thing at tile (tx,ty) and press A facing it"""
        rows,solid=s.grid(s.mapid())
        cands={(tx,ty+1):'up',(tx,ty-1):'down',(tx-1,ty):'right',(tx+1,ty):'left'}
        free=[c for c in cands if c not in solid]
        s.walk(free)
        s.face(cands[s.feet()]) if s.feet() in cands else None
        s.tap('a');s.finish_text(choices=choices)
    def go_map(s,m,goal,push=None):
        s.walk(goal)
        if push:
            for _ in range(30):
                if s.mapid()==m:break
                s.step(1,[push])
        for _ in range(120):
            if s.mapid()==m and s.r('mode')==2 and not s.r('dlg'):break
            if s.r('dlg'):s.finish_text();continue
            s.step(2)
        s.step(60);assert s.mapid()==m,('expected map',MAPS[m]['name'],'got',MAPS[s.mapid()]['name'])
    def grind(s,m,until):
        """fight the field enemies of this map until until() is true"""
        for _ in range(30):
            if until():return
            foes=[f for f in FOES if f[0]==m]
            for f in foes:
                if until():return
                s.walk(set(((f[1]+dx,f[2]) for dx in(-2,-1,0,1))),fights=True)
                for _ in range(60):
                    if s.r('mode')==4:break
                    s.step(1)
                if s.r('mode')==4:assert s.fight()=='win'
            # leave and come back so they respawn
            s.reenter()
    def reenter(s):
        m=s.mapid();ow=MAPS[m]['ow']
        if MAPS[m]['kind'] in('house','overworld','office') or MAPS[m].get('inner'):return
        ex=MAPS[m].get('exit',[2,13]);s.go_map(ow,tuple(ex));ent=tuple(MAPS[m]['ent'])
        # step off the icon and back on
        s.walk((ent[0],ent[1]+1));s.go_map(m,ent)
    def shot(s,name):s.e.shot(name)

D=(ROOT/'src/data.h').read_text()
def carr(name):
    for l in D.splitlines():
        if l.startswith('u8 '+name+'['):return [int(v) for v in l.split('{')[1].split('}')[0].split(',')]
    raise KeyError(name)
SKKIND=carr('skKind');SKCOST=carr('skCost');SKPOW=carr('skPow');BASEHP=carr('baseHp');GRHP=carr('grHp')

def boss(P,goal,flagname,shot=None):
    """walk up to a mini-boss / boss; the intro scene and the fight may start on the way"""
    f=define('F_'+flagname)
    P.walk(goal)
    for _ in range(80):
        if P.r('dlg') or P.r('mode')==4 or P.flag(f):break
        P.step(1)
    P.finish_text()
    if P.r('mode')==4:
        P.step(30)
        if shot:P.shot(shot)
        res=P.fight();assert res=='win',(flagname,res)
    P.finish_text();P.step(20)
    assert P.flag(f),(flagname,'not beaten',P.mapid(),P.feet(),P.r('mode'))
    assert any(sg==6 for (_m,sg,_t) in P.fightSongs if _m==P.mapid()),('boss music',flagname,P.fightSongs[-3:])

def present(cls,core):
    """play the Present from the title to the Time Portal Hub; returns the Player (phase 6: tests/future.py goes on)"""
    P=Player(cls,core);e=P.e
    HUB,GROVE,RUINS=W['hub'],W['grove'],W['ruins'];OW=define('OW_PRESENT');HOUSE=define('HOUSE_ID')
    CAVE,SHRINE,MINE,DEPTHS,COAST=(define(n) for n in('CAVE_ID','SHRINE_ID','MINE_ID','DEPTHS_ID','COAST_ID'))
    PORTAL=W['portal']
    F=lambda n:define('F_'+n)
    # title -> class -> Town A
    P.step(120);assert P.r('mode')==0 and P.r('song')==0 and e.audio_peak>1000,'title music';log('title: music plays (peak',e.audio_peak,')')
    P.tap('start');P.step(20)
    for _ in range(cls):P.tap('right')
    P.tap('a');P.step(60);assert P.mapid()==HUB and P.r('song')==1;log('new game as class',cls,': Town A, town song')
    # Pip hint + Tuck + sign: everything visible reacts
    P.talk_to(11,23);log('Pip: hint box shown')
    P.talk_to(25,6);log('Town A sign read')
    P.talk_to(20,11);assert P.flag(F('TUCK'));log('Tuck: mine quest given')
    # slice quest 59001
    P.walk((13,10));P.face('up');P.tap('a');P.finish_text();assert P.r('qstate')==1;log('Waterys: quest 59001 started')
    P.go_map(GROVE,(31,13))
    P.walk((14,8));P.face('right');P.tap('a');P.finish_text();assert P.r('gateOpen');log('Forest B: vine gate opened by the class')
    P.walk((24,13))
    for _ in range(60):
        if P.r('mode')==4:break
        P.step(1)
    if P.r('mode')==4:assert P.fight()=='win'
    P.walk((24,13))
    assert P.r('foeDown'),'quest mossling';log('Forest B: quest Mossling beaten, fights:',P.fights,'Lv',P.u8('lv',0))
    P.talk_to(5,17);P.talk_to(28,16);log('Forest B: 2 chests opened; gold',P.r('gold'),'gear',bin(P.r('gearBits')))
    P.walk((29,10))
    for _ in range(60):
        if P.r('dlg'):break
        P.step(1)
    P.finish_text();assert P.r('qstate')==2;log('Forest B: clue -> Ruins C')
    P.go_map(RUINS,(31,10))
    P.walk((25,10));P.finish_text();assert P.r('qstate')==3;log('Ruins C: finale seen')
    P.talk_to(8,21,choices=[0]);assert P.flag(F('SUNDER'));log('Ruins C: Deified taught Sunder')
    P.talk_to(28,22);log('Ruins C: chest, gold',P.r('gold'))
    P.go_map(GROVE,(1,10),'left');P.go_map(HUB,(1,10),'left')
    P.walk((13,10));P.face('up');P.tap('a');P.finish_text()
    assert P.r('mode')==5;P.tap('a');P.step(10);P.finish_text()
    for _ in range(100):
        if P.r('mode')==6:break
        P.step(2)
    P.tap('start');P.step(10);assert P.r('mode')==2 and P.r('qstate')==4
    P.walk((13,10));P.face('up');P.tap('a');P.finish_text();assert P.r('hasW');log('Waterys joined at Lv',P.u8('lv',1))
    P.shot('play-town-party.png')
    # Meril's shop and Mabel's Tea House
    g=P.r('gold');P.talk_to(9,16,choices=[0]);assert P.r('ui')==4,'shell shop open';P.shot('play-meril.png')
    P.tap('a');P.finish_text(choices=[0]);
    if g>=12:assert P.u8('inv',4)==1,'bought a shell'
    P.tap('b');P.finish_text();log('Meril: shell shop (bought',P.u8('inv',4),'Intellect Shell), gold',P.r('gold'))
    P.walk((5,5));P.face('up');P.tap('a');P.step(40);assert P.mapid()==HOUSE,'tea house door';log('Tea House door enters')
    P.talk_to(16,10,choices=[0]);log('Mabel: rest (HP full, saved)')
    P.go_map(HUB,[(15,19),(16,19)])
    # Start menu
    P.tap('start');assert P.r('ui')==3;P.shot('play-menu.png');P.tap('b');log('Start menu: party, goal, items, save')
    # out to the overworld, Coast G: the gulls and Gamersnacks
    P.go_map(OW,(2,26));log('overworld: world song',P.r('song'))
    P.walk((16,45));P.go_map(COAST,(16,44));assert P.r('song')==3
    P.talk_to(4,24);P.talk_to(8,3)
    P.walk((10,13))
    for _ in range(100):
        if P.r('dlg') or P.r('mode')==4:break
        P.step(1)
    if not P.flag(F('GULLS')) and P.r('mode')!=4:P.talk_to(12,13)
    P.finish_text()
    if P.r('mode')==4:P.shot('play-gulls.png');res=P.fight();assert res=='win',res;P.finish_text()
    assert P.flag(F('GULLS')) and P.r('hasG'),('gulls',P.flag(F('GULLS')),P.r('hasG'),P.mapid(),P.feet(),P.r('mode'),P.r('dlg'),P.r('ui'),P.fightSongs,P.r('px'),P.r('py'));assert (COAST,6,define('T_CAPTAIN')) in P.fightSongs,('boss music',P.fightSongs);log('Coast G: Gull Captain beaten, Gamersnacks joined. Lv',[P.u8('lv',m) for m in range(3)])
    P.shot('play-coast-party.png')
    # Cave D: King Bat + lantern
    P.go_map(OW,(2,13));P.walk((14,18));P.go_map(CAVE,(14,17))
    P.walk((16,13));boss(P,(16,11),'KINGBAT','play-kingbat.png')
    P.talk_to(16,4);assert P.flag(F('LANTERN'));log('Cave D: King Bat beaten, lantern found')
    P.talk_to(28,16);P.talk_to(13,23);log('Cave D: chests, gear',bin(P.r('gearBits')))
    # Shrine F: Akhir, Warden, ember
    P.go_map(OW,(2,13));P.walk((32,12));P.go_map(SHRINE,(32,11))
    P.talk_to(5,9,choices=[1,1]);log('Shrine F: Akhir taught Kind Light (W:',P.flag(F('KIND_W')),')')
    P.talk_to(5,9,choices=[2]);log('Shrine F: Akhir shared wisdom')
    P.talk_to(5,9,choices=[0]);log('Shrine F: Akhir healed the party')
    boss(P,(16,14),'WARDEN','play-warden.png')
    P.walk((15,10));P.face('up');P.tap('a');P.finish_text();assert P.flag(F('EMBER'));log('Shrine F: Warden beaten, Warm Ember taken')
    P.talk_to(21,20);P.talk_to(10,6)
    # Mine E: ice wall, ladder, Drill Foreman
    P.go_map(OW,(2,13));P.walk((51,15));P.go_map(MINE,(51,14));P.finish_text()
    assert P.flag(F('MINE_LIT'));log('Mine E: lantern lights the mine; dungeon song',P.r('song'))
    P.walk((16,11));P.face('up');P.tap('a');P.finish_text();assert P.flag(F('MELTED'));log('Mine E: ice wall melted with the ember')
    P.talk_to(28,11);P.talk_to(13,23)
    P.talk_to(6,11,choices=[0]);log('Mine E: save crystal')
    P.go_map(DEPTHS,(16,4));P.finish_text()
    lvs=[P.u8('lv',m) for m in range(3)];log('Depths: party levels',lvs)
    if min(lvs)<5:
        P.go_map(MINE,(2,13));P.grind(MINE,lambda:min(P.u8('lv',m) for m in range(3))>=5);P.go_map(DEPTHS,(16,4))
    P.talk_to(5,8,choices=[0])
    boss(P,(18,14),'FOREMAN','play-foreman.png')
    log('Depths: Drill Foreman beaten; memo + Time Crystal; levels',[P.u8('lv',m) for m in range(3)])
    # back to town: Tuck, the portal
    P.go_map(MINE,(2,13));P.go_map(OW,(2,13));P.walk((24,31));P.go_map(HUB,(24,30))
    P.talk_to(20,11);log('Tuck: thanks')
    P.walk((28,21));seen={P.r('song')};P.finish_text();
    for _ in range(100):
        seen.add(P.r('song'))
        if P.mapid()==PORTAL:break
        if P.r('dlg'):P.finish_text()
        P.step(2)
    assert P.mapid()==PORTAL and P.flag(F('PORTAL'));log('Town A: portal opened -> Time Portal Hub')
    SONG_EPIC=int([l for l in (ROOT/'src/music/music.h').read_text().splitlines() if l.startswith('#define SONG_EPIC ')][0].split()[2])
    assert SONG_EPIC in seen,('time-portal reveal theme',seen);P.step(30)
    assert P.r('song')==arr('mapSong')[PORTAL],('portal hub song after the reveal',P.r('song'));log('portal reveal theme (song',SONG_EPIC,') then the hub song',P.r('song'))
    P.shot('play-portal.png')
    log('lowest party HP per fight (first foe type, HP):',P.hpLog)
    log('fights',P.fights,'max song load frames',P.maxload,'sfx played',P.r('sfxCount'),'gold',P.r('gold'),'frames',e.frame)
    return P

def main():
    cls=int(sys.argv[1]) if len(sys.argv)>1 else 1
    core=sys.argv[2] if len(sys.argv)>2 else 'snes9x'
    present(cls,core)
    log('PLAY PASS: the Present story path is playable start to portal')

if __name__=='__main__':main()
