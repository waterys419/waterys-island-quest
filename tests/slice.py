"""Playthrough of the vertical slice on real Snes9x. RAM is read to choose inputs; no state is patched."""
import sys,os
sys.path.insert(0,'tests')
from emulator import Emulator
CLS=int(os.environ.get('CLS','0'));PFX=os.environ.get('PFX','')
e=Emulator(core=os.environ.get('SNES_CORE','snes9x'))
def sg(n):v=e.read(n);return v-65536 if v>=32768 else v
def shot(n):print(e.shot(PFX+n))
def talk():
 n=0
 while e.read('dlg') and n<400:e.tap('a',6);n+=1
 e.step(10)
def walk(axis_target,key_pos,key_neg,var,tol=2,maxn=400):
 for _ in range(maxn):
  v=e.read(var)
  if abs(v-axis_target)<=tol:break
  e.step(2,[key_pos if v<axis_target else key_neg])
 e.step(2)
e.step(90);shot('01-title.png');assert e.read('mode')==0
e.tap('start',6);e.step(30);assert e.read('mode')==1;
for _ in range(CLS):e.tap('right',6)
e.step(20);shot('02-class-select.png');e.tap('a',6);e.step(30)
assert e.read('mode')==2 and e.read('cls')==CLS,(e.read('mode'),e.read('cls'))
shot('03-hub.png')
# walk to Waterys (96,64) from (120,200)
walk(100,'right','left','px');walk(84,'down','up','py');e.step(10)
e.tap('a',6);e.step(20);assert e.read('dlg')==1;shot('04-dialogue.png');talk()
assert e.read('qstate')==1,e.read('qstate');shot('05-hub-with-dog.png')
# east exit along the path row y=~104
walk(104,'down','up','py');
for _ in range(300):
 if e.read('mapId')==1:break
 e.step(2,['right'])
assert e.read('mapId')==1;e.step(10);shot('06-grove.png')
# to the vine gate (x~118,y~64+) : stand near (118,72)
walk(100,'right','left','px');walk(80,'down','up','py')
for _ in range(100):
 e.step(2,['right']);
 if e.read('px')>=100:break
e.tap('a',6);e.step(10);
if not e.read('dlg'):
 walk(104,'right','left','px');e.tap('a',6);e.step(10)
assert e.read('dlg')==1;shot('07-class-gate.png');talk();assert e.read('gateOpen')==1
# go to the mossling at (190,100)
walk(190,'right','left','px',tol=2);walk(98,'down','up','py',tol=2)
for _ in range(200):
 if e.read('mode')==4:break
 e.step(2,['right'])
assert e.read('mode')==4,e.read('mode');e.step(60);shot('08-battle-start.png');e.tap('a',6)
n=0
while e.read('mode')==4 and n<300:
 n+=1
 if e.read('bstate')==0:
  if n%25==0:shot('09-battle-menu.png')
  sel=e.read('sel');
  # prefer strongest affordable: ability 3 (index) if mp enough, else 0
  mp=e.read('mp');cost=[0,2,3,5,0,1,2,2,0,3,2,2,0,3,2,3];
  want=3 if (cls:=CLS)==0 and mp>=5 else (3 if CLS==3 and mp>=3 else (1 if CLS==2 and mp>=3 else 0))
  while e.read('sel')<want:e.tap('down',4)
  while e.read('sel')>want:e.tap('up',4)
  e.tap('a',6)
 else:
  if e.read('bstate')==3 and 'x' not in globals():globals()['x']=1;shot('10-battle-hit.png')
  e.tap('a',8)
assert e.read('mode')==2 and e.read('foeDown')==1,(e.read('mode'),e.read('foeDown'))
e.step(20);shot('11-after-fight.png')
# viewpoint at x>200,y<100
walk(214,'right','left','px');walk(84,'down','up','py')
for _ in range(100):
 if e.read('dlg'):break
 e.step(2,['right'])
assert e.read('dlg')==1;shot('12-grove-clue.png');talk();assert e.read('qstate')==2
# to the ruins: east exit row y=~80..88
walk(80,'down','up','py')
for _ in range(300):
 if e.read('mapId')==2:break
 e.step(2,['right'])
assert e.read('mapId')==2;e.step(10)
walk(80,'down','up','py')
for _ in range(100):
 if e.read('dlg'):break
 e.step(2,['right'])
shot('13-ruins-arrive.png');talk()
for _ in range(100):
 if e.read('dlg'):break
 e.step(2,['right'])
assert e.read('dlg')==1;e.step(60);shot('14-finale.png');
talk();assert e.read('qstate')==3,e.read('qstate');shot('15-finale-after.png')
# back west and to Waterys
for _ in range(300):
 if e.read('mapId')==1:break
 e.step(2,['left'])
for _ in range(300):
 if e.read('mapId')==0:break
 e.step(2,['left'])
assert e.read('mapId')==0,e.read('mapId')
walk(100,'right','left','px');walk(78,'down','up','py');
for _ in range(60):
 e.tap('a',6)
 if e.read('dlg'):break
 walk(98,'right','left','px')
assert e.read('dlg')==1;shot('16-turnin.png');talk()
assert e.read('mode')==5,e.read('mode');shot('17-reward.png')
e.tap('down',6);e.tap('a',6);e.step(20);assert e.read('qstate')==4;shot('18-end-dialogue.png');talk();e.step(20);shot('19-end-card.png')
assert e.read('mode')==6
sav=bytes(e.core.retro_get_memory_data(0) and (__import__('ctypes').c_ubyte*8).from_address(e.core.retro_get_memory_data(0)))
print('SRAM',list(sav))
print('SLICE PASS class',CLS,'frames',e.frame)
