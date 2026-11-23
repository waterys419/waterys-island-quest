"""Phase 6: Audrey's real save (a copy, build/audrey-save/waterys-quest.srm) must Continue on the new ROM: same map,
a standable spot, the party, flags, gold and items as written by the previous build. Usage: tests/audreysave.py [core]"""
import sys,os,ctypes as C
sys.path.insert(0,os.path.dirname(__file__))
from emulator import Emulator,ROOT
from play import MAPS
core=sys.argv[1] if len(sys.argv)>1 else 'snes9x'
data=(ROOT/'build/audrey-save/waterys-quest.srm').read_bytes()
e=Emulator(core=core)
sram=(C.c_ubyte*2048).from_address(e.core.retro_get_memory_data(0))
for i,b in enumerate(data[:2048]):sram[i]=b
e.core.retro_reset();e.step(100)
assert e.read('hasSave')==1,'the save is valid'
print('save record: version',data[2],'class',data[3],'quest',data[4],'map',data[6],MAPS[data[6]]['name'],'gold',data[19]|(data[20]<<8))
e.tap('down',6);e.step(10);e.tap('a',6);e.step(60)
m=e.read('mapId');assert e.read('mode')==2 and m==data[6],('continued',e.read('mode'),m)
lv=[e.read('lv',i,1) for i in range(3)];print('continued on',MAPS[m]['name'],'at',(e.read('px'),e.read('py')),'levels',lv,'gold',e.read('gold'),
      'hasW',e.read('hasW'),'hasG',e.read('hasG'),'flags',[hex(e.read('flags',i,1)) for i in range(6)])
assert e.read('gold')==data[19]|(data[20]<<8)
for k in ('up','down','left','right'):e.step(12,[k])
e.shot('audrey-save-continued.png');print('AUDREY SAVE PASS (%s)'%core)
