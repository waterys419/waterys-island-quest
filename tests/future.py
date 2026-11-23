"""Phase 6 'play it like a player' test for the Future: plays the Present (tests/play.py) to the Time Portal Hub, then
the whole Future story path with real pad input: Frozen Town A (Pip, Nell, Brindle, Dot, Gus, the loudspeaker, the
Hearth, the Warming Hut), the Frost Overseer (Forest B), the Season Golem + records (Ruins C), the HR Shade (Ice Cave D),
the keycard, Snowstorm Tower (gate, two switches, the password, the save crystal), VP Frostbyte in 2 phases, the sunny
town, and the opened door in the Past. Also checks the songs, the new skills, gear and items. (A save made in the tower
continuing is checked by tests/world.py; Audrey's real save by tests/audreysave.py.) No RAM writes. Usage: python3 tests/future.py [class 0-3] [core]"""
import sys,os
sys.path.insert(0,os.path.dirname(__file__))
import play
from play import Player,define,arr,log,MAPS,boss,W
F=lambda n:define('F_'+n)
SONG_FUTURE,SONG_TOWER,SONG_BOSS=7,8,6

def levels(P):return [P.u8('lv',m) for m in range(3)]
def grind_to(P,lv):
    """fight the field foes of this map until everyone is at least level lv (respawn by leaving and coming back)"""
    m=P.mapid()
    if min(levels(P))>=lv:return
    P.grind(m,lambda:min(levels(P))>=lv)
    log('  grinding on',MAPS[m]['name'],'-> levels',levels(P))
def skills(P,m):
    """battle menu skills of member m are rebuilt each fight; check the learn flags instead"""
    return {1:[P.flag(F('RECORDS')),P.flag(F('HRSHADE'))],2:[P.flag(F('OVERSEER')),P.flag(F('BRINDLE'))]}[m]
def leave_to_ow(P):
    m=P.mapid();ow=define('OW_FUTURE') if MAPS[m]['era']==2 else MAPS[m]['ow']
    P.go_map(MAPS[m]['ow'],tuple(MAPS[m].get('exit',[2,13])))
def enter(P,target):
    ent=tuple(MAPS[target]['ent']);P.walk((ent[0],ent[1]+1));P.go_map(target,ent)

def future(P):
    e=P.e
    FTOWN,FFOREST,FRUINS,FCAVE,TOWER,T2,T3,T4,HUT,FCOAST,HOLLOW=(define(n) for n in('FTOWN_ID','FFOREST_ID','FRUINS_ID','FCAVE_ID',
        'TOWER_ID','T2_ID','T3_ID','T4_ID','HUT_ID','FCOAST_ID','HOLLOW_ID'))
    OWF,OWP,PORTAL=define('OW_FUTURE'),define('OW_PAST'),W['portal']
    # Time Portal Hub -> the Future pad
    P.go_map(OWF,(24,10));P.finish_text()
    assert P.flag(F('FUT_ARRIVED')) and P.r('song')==SONG_FUTURE,('future arrival',P.r('song'));log('Future overworld: arrival scene, Future theme (song 7)')
    P.shot('future-arrive.png')
    enter(P,FTOWN);assert P.r('song')==SONG_FUTURE;log('Frozen Town A: Future theme')
    P.talk_to(8,6);assert P.flag(F('PIP_MET'));log('Pip: the resistance, the Heat Coil quest')
    P.shot('future-town.png')
    P.talk_to(21,15);P.talk_to(27,10);P.talk_to(19,10);P.talk_to(19,10);P.talk_to(10,21);P.talk_to(13,15)
    log('Dot, Gus, the loudspeaker (x2), Brindle (cold forge), the cold Hearth: all answer')
    g=P.r('gold');P.talk_to(17,6,choices=[1]);assert P.r('ui')==4,'Nell supplies';P.shot('future-nell.png')
    P.tap('a');P.finish_text(choices=[0]);P.tap('b');P.finish_text()
    assert P.u8('inv',10)>=1 and P.r('gold')==g-20,('bought cocoa',P.u8('inv',10),g,P.r('gold'));log('Nell: bought a Hot Cocoa (20 gold)')
    P.walk((25,5));P.face('up');P.tap('a');P.step(40);assert P.mapid()==HUT,'warming hut door'
    P.talk_to(16,10,choices=[0]);log('Warming Hut: Tilly rests the party (free, saved)')
    P.go_map(FTOWN,[(15,19),(16,19)])
    # ---- quest 1: Frozen Forest B, the Frost Overseer
    leave_to_ow(P);enter(P,FFOREST)
    P.talk_to(28,22);P.talk_to(28,4);log('Frozen Forest B: 2 chests; items',[P.u8('inv',i) for i in (10,11,12)],'gold',P.r('gold'))
    grind_to(P,7)
    boss(P,(21,13),'OVERSEER','future-overseer.png')
    log('Frost Overseer beaten (boss music); Heat Coil; Family Size learned; levels',levels(P))
    leave_to_ow(P);enter(P,FTOWN)
    P.talk_to(13,15);assert P.flag(F('HEARTH'));log('the Hearth is lit')
    P.talk_to(10,21);assert P.flag(F('BRINDLE')) and (P.r('gearBits')>>13)&1;log('Brindle: Fleece Headband + Mega Crunch')
    P.talk_to(8,6);log('Pip: the records quest')
    # ---- quest 2: Buried Ruins C, the Season Golem, the records
    leave_to_ow(P);enter(P,FRUINS);grind_to(P,8)
    boss(P,(16,13),'GOLEM','future-golem.png')
    P.talk_to(27,13);assert P.flag(F('RECORDS'));log('Season Golem beaten, paywall open, records read: Holy Flare learned')
    P.talk_to(28,8);P.talk_to(28,18)
    # ---- quest 3: Ice Cave D, the HR Shade, the Executive Keycard
    leave_to_ow(P);enter(P,FCAVE);P.talk_to(8,16,choices=[0])
    P.talk_to(12,3);P.talk_to(19,24);P.talk_to(3,10);log('Ice Cave D: save crystal, 3 chests; gear',bin(P.r('gearBits')))
    grind_to(P,9)
    boss(P,(24,13),'HRSHADE','future-hrshade.png');log('HR Shade beaten: keycard, Spring Rain; levels',levels(P))
    # ---- back to Pip, gear from Nell
    leave_to_ow(P);enter(P,FTOWN)
    c0,r0=P.u8('inv',10),P.u8('inv',12);P.talk_to(8,6);assert P.flag(F('PIP_CARD')) and P.u8('inv',12)>=r0+2;log('Pip: keycard shown, supplies')
    if P.r('gold')>=140:
        P.talk_to(17,6,choices=[0]);P.tap('a');P.finish_text(choices=[0]);P.tap('b');P.finish_text()
        log('Nell: gear shop, Plasma Edge bought:',bool((P.r('gearBits')>>8)&1),'gold',P.r('gold'))
    # ---- optional: Frozen Coast G (Wade)
    leave_to_ow(P);enter(P,FCOAST);P.talk_to(14,9);P.talk_to(6,24)
    assert P.flag(F('WADE')) and (P.r('gearBits')>>11)&1;log('Frozen Coast G: Wade gives soup, Snow Cloak chest')
    # ---- Snowstorm Tower
    leave_to_ow(P);enter(P,TOWER);assert P.r('song')==SONG_TOWER;log('Snowstorm Tower 1F: tower theme (song 8)')
    P.talk_to(10,8);P.walk((15,6));P.face('up');P.tap('a');P.finish_text();assert P.flag(F('GATE1')),'keycard gate'
    P.talk_to(28,25);log('1F: desk bot, keycard gate open, chest')
    grind_to(P,10)
    P.shot('future-tower1.png')
    P.go_map(T2,(16,2))
    P.talk_to(3,7);assert P.flag(F('SW_A'));P.talk_to(9,20);P.talk_to(3,24)
    P.talk_to(28,8);assert P.flag(F('SW_B'));P.talk_to(29,25);log('2F: switch A, the note, switch B, 2 chests')
    P.shot('future-tower2.png')
    P.go_map(T3,(16,2))
    P.talk_to(13,7,choices=[0]);assert not P.flag(F('PASSWORD')),'wrong password must fail'
    P.talk_to(13,7,choices=[1]);assert P.flag(F('PASSWORD'));log('3F: wrong password refused, SYNERGY accepted')
    P.talk_to(8,3,choices=[0]);P.talk_to(25,3);P.talk_to(3,24);log('3F: save crystal, 2 chests; gear',bin(P.r('gearBits')))
    P.go_map(T4,(16,2))
    # VP Frostbyte: intro, fight (phase 1 + the Q4 Mech), after scenes, back to town
    nf=P.fights
    P.walk((16,9))   # the intro + fight may start on the way (walk() fights it)
    for _ in range(80):
        if P.r('dlg') or P.r('mode')==4 or P.flag(F('EXEC')):break
        P.step(1)
    P.finish_text()
    if P.r('mode')==4:
        P.step(30);P.shot('future-exec.png');res=P.fight();assert res=='win',('VP Frostbyte',res)
    assert P.fights>nf,'exec fight happened'
    assert P.fightSongs[-1][1]==SONG_TOWER and P.fightSongs[-1][2]==define('T_EXEC'),P.fightSongs[-1]
    for _ in range(200):
        if P.mapid()==FTOWN and P.r('mode')==2 and not P.busy():break
        if P.busy():P.finish_text()
        P.step(2)
    assert P.mapid()==FTOWN and P.flag(F('EXEC')),('after the boss',P.mapid())
    log('VP Frostbyte + Frostbyte EX beaten (tower boss music); back in a sunny Frozen Town A; levels',levels(P))
    P.shot('future-sunny.png')
    P.talk_to(8,6);P.talk_to(21,15);P.talk_to(19,10);log('Pip, Dot, the speaker: after-the-boss lines')
    # ---- the Past: the sealed door in Deep Hollow E is open
    leave_to_ow(P);P.walk((34,42));P.go_map(PORTAL,(34,41))
    P.go_map(OWP,(8,10));enter(P,HOLLOW)
    P.talk_to(27,13);assert P.flag(F('SITE0'));log('the Past: Deep Hollow E door open, SITE 0 carving found')
    P.shot('future-site0.png')
    P.tap('start');P.step(4);P.shot('future-menu.png');goal=bytes(P.u8('g1',i) for i in range(24)).split(b'\0')[0];P.tap('b')
    assert goal.startswith(b'Ask about SITE 0'),goal;log('Start menu goal:',goal.decode())   # phase 7: the Past story is next
    return P

def main():
    cls=int(sys.argv[1]) if len(sys.argv)>1 else 1
    core=sys.argv[2] if len(sys.argv)>2 else 'snes9x'
    P=play.present(cls,core)
    log('Present done; into the Future. levels',levels(P),'gold',P.r('gold'))
    P.fights=0;P.hpLog=[]
    future(P)
    log('lowest party HP per fight (first foe type, HP):',P.hpLog)
    log('fights',P.fights,'max song load frames',P.maxload,'gold',P.r('gold'),'frames',P.e.frame,'(%d min of play at 60 fps)'%(P.e.frame/3600))
    log('FUTURE PASS: the Future story path is playable from the portal to the Past door')

if __name__=='__main__':main()
