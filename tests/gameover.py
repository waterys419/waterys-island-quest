"""Game over -> retry from the last save (real input): a Lv 1 Mage walks alone to the Gull Captain and loses."""
import sys,os
sys.path.insert(0,os.path.dirname(__file__))
import play
from play import Player,define,log,MAPS
core=sys.argv[1] if len(sys.argv)>1 else 'snes9x'
P=Player(0,core);e=P.e
P.step(120);P.tap('start');P.step(20);P.tap('a');P.step(60)
OW=define('OW_PRESENT');COAST=define('COAST_ID')
P.go_map(OW,(2,26));P.walk((16,45));P.go_map(COAST,(16,44))
hp0=P.r('php');lv0=P.u8('lv',0)
P.walk((10,13))
for _ in range(200):
    if P.r('dlg') or P.r('mode')==4:break
    P.step(1)
if P.r('mode')!=4:P.talk_to(12,13)
P.finish_text();assert P.r('mode')==4,'gull fight'
res=P.fight(policy=lambda s,ml,pick:0)
assert res=='lose',res
assert P.r('mode')==7;P.shot('gameover.png');log('game over screen shown')
P.step(30);P.tap('a');P.step(90)
assert P.r('mode')==2 and P.mapid()==COAST,('retry',P.r('mode'),P.mapid())
assert P.r('php')==hp0 and P.u8('lv',0)==lv0 and not P.flag(define('F_GULLS'))
assert P.r('song')==3,'area music back'
log('GAMEOVER PASS: lost to the Gull Captain, GAME OVER, A = back at Coast G from the last save (HP',hp0,')')
