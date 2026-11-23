"""Phase 5 screenshot tour: one shot of every map (spawn / arrival view), a dialogue box, the Start menu, a battle and
the title. Usage: python3 tests/tour.py TAG [core]  -> shots/phase5/TAG-*.png. Read-only except walk.py's warp loader."""
import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from emulator import ROOT
import walk,play
TAG=sys.argv[1] if len(sys.argv)>1 else 'after'
core=sys.argv[2] if len(sys.argv)>2 else 'snes9x'
(ROOT/'shots/phase5').mkdir(parents=True,exist_ok=True)
P=play.Player(1,core);e=P.e
if core!='snes9x':TAG+='-bsnes';e.core_name='snes9x'   # shots/phase5/TAG-bsnes-*.png
def shot(n):e.shot(f'phase5/{TAG}-{n}.png')
# title
P.step(140);shot('00-title')
P.tap('start');P.step(30);shot('01-class-select')
P.tap('right');P.tap('a');P.step(90)
# dialogue: Pip in Town A (first box and the next page)
P.walk((11,24));P.face('up');P.tap('a');P.step(20);shot('02-dialogue');P.finish_text()
P.walk((13,10));P.face('up');P.tap('a');P.step(20);shot('03-dialogue-waterys');P.finish_text()
P.tap('start');P.step(20);shot('04-menu');P.tap('b');P.step(10)
# a battle in Forest B: shots taken when the first fight starts
_fight=P.fight;_shots=[0]
def fight_shot(policy=None):
    if not _shots[0]:
        _shots[0]=1;P.step(60);shot('05-battle');P.tap('a');P.step(10);shot('06-battle-menu');P.tap('b');P.step(10)
    return _fight(policy)
P.fight=fight_shot
P.go_map(play.W['grove'],(31,13))
P.walk((14,8));P.face('right');P.tap('a');P.finish_text()
foes=[f for f in play.FOES if f[0]==play.W['grove']]
for f in foes[:2]:
    if _shots[0]:break
    P.walk(set(((f[1]+dx,f[2]) for dx in(-2,-1,0,1))),fights=True)
    for _ in range(90):
        if P.r('mode')==4:break
        P.step(1)
    if P.r('mode')==4:P.fight();P.finish_text()
# every map: warp to its spawn / arrival point
order=[0,4,1,2,17,14,16,15,26,25,6,3,7,8,9,10,11,12,13,5,18,19,20,21,22,23,24]
for i in order:
    m=play.MAPS[i]
    if m['kind']=='overworld':ax,ay=play.W['arrive'][m['era']];x,y=ax*8-4,ay*8-9
    else:sx,sy=m.get('spawn',[4,13]);x,y=sx*8-4,sy*8-9
    walk.load(e,i,x,y);e.step(40)
    shot('%02d-map-%s'%(10+order.index(i),m['name'].replace(' ','_').replace('(','').replace(')','')))
print('tour done',TAG,core)
