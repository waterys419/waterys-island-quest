"""Phase 7 'play it like a player' test for the Past: plays the Present (tests/play.py) and the Future (tests/future.py),
then the whole Past story path with real pad input: Village A (Elder Rowan, Fenna's stall, Moss's fire, Bram, Wren,
Tamsin, the stone dog), the three Pact Shards (Thornhorn in Old Forest B, First Mate Grudge at Cove G, the Frost Wraith in
Temple C), the ship's log, the stance carving (Dawn Strike), the First Contract, Deep Hollow E (the Contract Door), B2 (the
Riddle Stone: a wrong answer first, the Old Root Key), B3 (save crystal, Founder Frost in 2 phases), the ending in Village A
and the "to be continued" card. Also checks the songs, the new skills, gear and items. No RAM writes.
Usage: python3 tests/past.py [class 0-3] [core]"""
import sys,os
sys.path.insert(0,os.path.dirname(__file__))
import play,future
from play import define,log,MAPS,boss,arr
from future import levels,grind_to,leave_to_ow,enter
F=lambda n:define('F_'+n)
SONG_PAST,SONG_HOLLOW,SONG_BOSS=9,10,6

def goal_text(P):
    P.tap('start');P.step(4);g=bytes(P.u8('g1',i) for i in range(28)).split(b'\0')[0];P.tap('b');P.step(4);return g.decode()

def past(P):
    VIL,FOR,TEM,COVE,HOL,B2,B3=(define(n) for n in('VILLAGE_ID','PFOREST_ID','TEMPLE_ID','PCOVE_ID','HOLLOW_ID','B2_ID','B3_ID'))
    OWP=define('OW_PAST')
    assert P.mapid()==HOL and P.flag(F('SITE0')),'the Future test ends at the SITE 0 carving'
    P.smart=True;P.guards=0   # a player who Guards (or casts Sanctuary) when a boss says "Guard!"
    # ---- Village A
    leave_to_ow(P);assert P.r('song')==SONG_PAST,('Past overworld song',P.r('song'));log('Past overworld: "Old Island" (song 9)')
    enter(P,VIL);assert P.r('song')==SONG_PAST;log('Village A: Past theme')
    P.talk_to(8,7);assert P.flag(F('ROWAN_MET'));log('Elder Rowan: the first deal, the three Pact Shards')
    P.shot('past-village.png')
    g=P.r('gold');P.talk_to(22,15,choices=[1]);assert P.r('ui')==4,'Fenna supplies';P.shot('past-fenna.png')
    P.tap('a');P.finish_text(choices=[0]);P.tap('b');P.finish_text()
    assert P.u8('inv',13)>=1 and P.r('gold')==g-32,('bought a Honey Cake',P.u8('inv',13),g,P.r('gold'));log("Fenna's Stall: bought a Honey Cake (32 gold)")
    P.talk_to(5,16,choices=[0]);assert P.flag(F('MOSS_MET'));log("Moss's fire: rest (free, saved)")
    for t in ((18,6),(18,20),(26,15),(28,9),(9,16)):P.talk_to(*t)
    log('Bram (no berries yet), Wren, Tamsin, the stone dog (THE WANDERER), the fire pit: all answer')
    P.talk_to(13,17,choices=[0]);log('Village A save crystal')
    # ---- shard 1: Old Forest B, Thornhorn
    leave_to_ow(P);enter(P,FOR)
    P.talk_to(7,22);P.talk_to(24,8);P.talk_to(28,22);P.talk_to(4,4)
    assert (P.r('gearBits2')>>5)&1,'Boar Hide Vest';log('Old Forest B: pawprints, the frozen spring, 2 chests (Honey Cakes, Boar Hide Vest)')
    grind_to(P,12)
    boss(P,(22,14),'THORNHORN','past-thornhorn.png');P.finish_text()
    log('Thornhorn beaten (boss music): Pact Shard 1, Boulder Bash; levels',levels(P))
    P.talk_to(24,8);log('the spring flows again')
    leave_to_ow(P);enter(P,VIL);P.talk_to(18,6);assert P.flag(F('BRAM'));log('Bram: Picnic Feast for Gamersnacks')
    # ---- shard 2: Cove G, First Mate Grudge, the ship's log
    leave_to_ow(P);enter(P,COVE);P.talk_to(4,4);P.talk_to(28,18);assert (P.r('gearBits2')>>4)&1,'Old Chip Pouch'
    grind_to(P,13)
    boss(P,(25,17),'GRUDGE','past-grudge.png');P.finish_text()
    P.talk_to(28,9);assert P.flag(F('LOG'));log('First Mate Grudge beaten: Pact Shard 2; the ship\'s log: Snowstorm DAY 1, the time door; levels',levels(P))
    # ---- shard 3: Temple C, the Frost Wraith, Dawn Strike
    leave_to_ow(P);enter(P,TEM)
    P.talk_to(16,14);assert P.flag(F('KEEPER_MET'))
    P.talk_to(3,21);dawn=P.flag(F('DAWN'));log('Keeper Ysolde; the stance carving: Dawn Strike learned:',bool(dawn))
    P.talk_to(28,14,choices=[0]);P.talk_to(28,25);P.talk_to(11,25);assert (P.r('gearBits2')>>3)&1,'Woven Shawl'
    grind_to(P,14)
    boss(P,(16,9),'WRAITH','past-wraith.png');P.finish_text()
    P.walk((16,4));P.face('up');P.tap('a');P.finish_text()
    log('Frost Wraith beaten: Pact Shard 3, Sanctuary; the sun flame burns; levels',levels(P))
    P.talk_to(16,14)
    # ---- the First Contract
    leave_to_ow(P);enter(P,VIL);P.talk_to(8,7);assert P.flag(F('CONTRACT'));log('Elder Rowan: the First Contract')
    if P.r('gold')>=260:
        P.talk_to(22,15,choices=[0]);P.tap('a');P.finish_text(choices=[0]);P.tap('b');P.finish_text()
        log("Fenna: Sunsteel Sword bought:",bool(P.r('gearBits2')&1),'gold',P.r('gold'))
    # ---- Deep Hollow E: the Contract Door
    leave_to_ow(P);enter(P,HOL);grind_to(P,15);P.talk_to(19,4)
    P.walk((26,6));P.face('up');P.tap('a');P.finish_text();assert P.flag(F('CDOOR')),'the Contract Door'
    log('Deep Hollow E: the Contract Door opens with the First Contract');P.shot('past-hollow.png')
    P.go_map(B2,(27,2));assert P.r('song')==SONG_HOLLOW,('hollow song',P.r('song'))
    # ---- B2: the Root Halls
    P.talk_to(5,11,choices=[0]);assert not P.flag(F('RIDDLE')),'a wrong answer must not open the roots'
    P.talk_to(5,11,choices=[1]);assert P.flag(F('RIDDLE'));log('B2: the Riddle Stone: wrong answer refused, "A Frost Seed" accepted')
    P.talk_to(26,11);assert P.flag(F('ROOTKEY'));P.talk_to(3,17);P.talk_to(28,17)
    P.walk((16,6));P.face('up');P.tap('a');P.finish_text();assert P.flag(F('ROOTGATE'));log('B2: the Old Root Key opens the roots by the stairs')
    P.shot('past-b2.png')
    P.go_map(B3,(16,2))
    # ---- B3: the Seed Chamber
    P.talk_to(13,20,choices=[0]);P.talk_to(3,15);P.talk_to(28,15);assert (P.r('gearBits2')>>7)&1,'First Light'
    log('B3: save crystal, 2 chests; gear bits',bin(P.r('gearBits')),bin(P.r('gearBits2')),'levels',levels(P))
    nf=P.fights
    P.walk((16,8))   # the intro + fight may start on the way (walk() fights it)
    for _ in range(80):
        if P.r('dlg') or P.r('mode')==4 or P.flag(F('FOUNDER')):break
        P.step(1)
    P.finish_text()
    if P.r('mode')==4:
        P.step(30);P.shot('past-founder.png');res=P.fight();assert res=='win',('Founder Frost',res)
    assert P.fights>nf,'the Founder fight happened'
    assert P.fightSongs[-1][1]==SONG_HOLLOW and P.fightSongs[-1][2]==define('T_FOUNDER'),P.fightSongs[-1]
    for _ in range(300):
        if P.r('mode')==8:break
        if P.busy():P.finish_text()
        P.step(2)
    assert P.r('mode')==8 and P.flag(F('PAST_END')) and P.flag(F('FOUNDER')),('the card',P.r('mode'))
    P.step(50);assert P.r('song')==11,('finale theme on the card',P.r('song'));P.shot('past-card.png');log('Founder Frost + the Winter Root beaten (hollow boss music); the ending in Village A; TO BE CONTINUED card')
    P.tap('start');P.step(20);assert P.r('mode')==2 and P.mapid()==VIL,('back to playing',P.r('mode'),P.mapid())
    P.step(40);assert P.r('song')==SONG_PAST,('Village A song after the card',P.r('song'))
    P.shot('past-sunrise.png')
    P.talk_to(8,7);P.talk_to(18,20);log('Rowan, Wren: after-the-ending lines')
    g=goal_text(P);assert g.startswith('To be continued'),g;log('Start menu goal:',g)
    assert all(P.flag(F(n)) for n in ('THORNHORN','BRAM','WRAITH')),'skills learned'
    return P

def main():
    cls=int(sys.argv[1]) if len(sys.argv)>1 else 1
    core=sys.argv[2] if len(sys.argv)>2 else 'snes9x'
    P=play.present(cls,core)
    P.fights=0;P.hpLog=[]
    future.future(P)
    log('Future done; into the Past. levels',levels(P),'gold',P.r('gold'))
    P.fights=0;P.hpLog=[];f0=P.e.frame
    past(P)
    log('lowest party HP per fight (first foe type, HP):',P.hpLog)
    log('fights',P.fights,'guards on warnings',P.guards,'gold',P.r('gold'),'levels',levels(P),'Past frames',P.e.frame-f0,'(%d min of play at 60 fps)'%((P.e.frame-f0)/3600))
    log('PAST PASS: the Past story path is playable from the SITE 0 carving to the "to be continued" card')

if __name__=='__main__':main()
