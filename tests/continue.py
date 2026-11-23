"""Save/Continue test: inject a valid SRAM record (what a cartridge would hold), boot, Continue."""
import sys,os,ctypes as C
sys.path.insert(0,os.path.dirname(__file__))
from emulator import Emulator
e=Emulator()
sram=(C.c_ubyte*8).from_address(e.core.retro_get_memory_data(0))
rec=[ord('W'),ord('Q'),1,2,2,1|2|(1<<2),0];rec.append(0)
s=0
for b in rec[:7]:s^=b
rec[7]=s
for i,b in enumerate(rec):sram[i]=b
e.core.retro_reset();e.step(100)
e.tap('down',6);e.step(10);e.shot('20-title-continue.png');e.tap('a',6);e.step(30)
assert e.read('mode')==2 and e.read('cls')==2 and e.read('qstate')==2 and e.read('gateOpen')==1 and e.read('foeDown')==1 and e.read('coat')==1,[e.read(n) for n in ('mode','cls','qstate','gateOpen','foeDown','coat')]
e.shot('21-continued.png');print('CONTINUE PASS')
# corrupt record -> no Continue
sram[7]^=0xff;e.core.retro_reset();e.step(100);e.tap('down',6);e.tap('a',6);e.step(20)
assert e.read('mode')==1,e.read('mode');print('CORRUPT SAVE IGNORED PASS')
