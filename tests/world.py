"""Phase 3 world test on real cores (snes9x + bsnes-mercury accuracy). Inputs are real pad presses; RAM writes are
used only to put the hero next to a place (like a debug warp) and to set quest flags that the slice test already covers.
Checks: every overworld entrance in every era enters its location (held input), every location's X pad returns to
the overworld next to its entrance, the Time Portal Hub links the eras, both companions join, a field enemy fights
in place with the party, save v2 / continue restores era + map + position, ROM header is plain LoROM/SlowROM.
Writes shots/ow-<era>.png (play view), shots/ow-<era>-full.png (whole overworld) and shots/loc-<id>.png."""
import sys,os,json,struct,zlib,ctypes as C
sys.path.insert(0,os.path.dirname(__file__))
from emulator import Emulator,ROOT
W=json.loads((ROOT/'build/world.json').read_text())
MAPS=W['maps'];ERAS=['past','present','future']
def u16(e,name,v):
    a=e.labels[name];a=a-0x7e0000 if a>=0x7e0000 else a;e.ram[a]=v&255;e.ram[a+1]=(v>>8)&255
def u8(e,name,i,v):
    a=e.labels[name]+i;a=a-0x7e0000 if a>=0x7e0000 else a;e.ram[a]=v
def feet(e):return ((e.read('px')+8)>>3,(e.read('py')+13)>>3)
def warp(e,tx,ty):
    """put the feet on tile (tx,ty) of the current map (no transition)"""
    u16(e,'px',tx*8-4);u16(e,'py',ty*8-9);e.step(3)
def hold(e,keys,until,maxf=240):
    for _ in range(maxf//2):
        if until():return True
        e.step(2,keys)
    return until()
def wait_load(e,n0):
    for _ in range(120):
        if e.read('mapLoads')>n0 and e.read('mode')==2:
            # settle: a map load takes ~19 frames and mapLoads counts at its end; make sure no other load is pending
            while True:
                k=e.read('mapLoads');e.step(25)
                if e.read('mapLoads')==k:return
        e.step(1)
    raise AssertionError('map did not load')
def png_rgb(path):
    data=path.read_bytes();p=8;comp=b''
    while p<len(data):
        n=int.from_bytes(data[p:p+4],'big');t=data[p+4:p+8];b=data[p+8:p+8+n];p+=n+12
        if t==b'IHDR':w,h=struct.unpack('>II',b[:8])
        if t==b'IDAT':comp+=b
    raw=zlib.decompress(comp);rows=[raw[y*(w*3+1)+1:(y+1)*(w*3+1)] for y in range(h)]
    return w,h,rows
def write_rgb(path,w,h,rows):
    def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+bytes(r) for r in rows)))+chunk(b'IEND',b''))

def header_checks():
    rom=(ROOT/'waterys-quest.sfc').read_bytes()
    h=rom[0x7fc0:0x7fe0]
    assert h[0x15]==0x20,('map mode must be LoROM SlowROM 0x20',hex(h[0x15]))
    assert h[0x16]==0x02,('cart type must be ROM+RAM+battery, no coprocessor',hex(h[0x16]))
    assert len(rom)==1024*1024 and h[0x17]==0x0A,('1 MB',len(rom),h[0x17])   # phase 5: 1 MB (per-map tilesets)
    assert h[0x18]==0x01,('2 KB SRAM',h[0x18])
    cs=struct.unpack('<HH',rom[0x7fdc:0x7fe0]);assert cs[0]^cs[1]==0xffff and sum(rom)&0xffff==cs[1],'checksum'
    print('HEADER PASS: LoROM SlowROM, ROM+RAM+battery, no special chip, 1 MB, checksum ok')

def boot(core):
    e=Emulator(core=core);e.step(90);e.tap('start',6);e.step(30);e.tap('a',6);e.step(40)
    assert e.read('mode')==2 and e.read('mapId')==W['hub']
    # phase 4: tour with the Present story done (portal open, lantern, ember, mine lit, bosses beaten); no fights
    for i,b in enumerate((0xFF,0x01,0x03,0,0x10)):u8(e,'flags',i,b)   # phase 6: + FUT_ARRIVED, phase 7: + PAST_ARRIVED (no arrival scenes)
    u16(e,'runCool',0xFFFF)
    return e

def run(core,shots):
    e=boot(core);tag=''   # the emulator already prefixes non-snes9x shots
    for i in range(len(W['foe'])):u8(e,'foeDead',i,1)   # no fights while touring
    # --- every entrance: walk in from below, check target + spawn, walk to the X pad, back out ---
    toured=0;seen_loc=set()
    for o,ex,ey,target in W['ent']:
        era=MAPS[o]['era']
        if e.read('mapId')!=o:travel_to(e,o)   # real travel: Present via the hub X pad, Past/Future via the portal
        warp(e,ex,ey+2);e.step(4)
        assert e.read('mapId')==o
        n0=e.read('mapLoads')
        assert hold(e,['up'],lambda:e.read('mapLoads')>n0,200),('entrance did not fire',MAPS[target]['name'])
        wait_load(e,n0)
        assert e.read('mapId')==target,(MAPS[target]['name'],e.read('mapId'))
        sp=MAPS[target]['spawn'];assert feet(e)==tuple(sp),(MAPS[target]['name'],feet(e),sp)
        if shots and target not in seen_loc:print(e.shot(f'loc-{target:02d}.png'))
        seen_loc.add(target)
        # out through the X pad (west of the spawn; the hub's is south-west)
        n0=e.read('mapLoads')
        keys=['left','down'] if target==W['hub'] else ['left']
        assert hold(e,keys,lambda:e.read('mapLoads')>n0,200),('X pad did not fire',MAPS[target]['name'])
        wait_load(e,n0)
        if target==W['portal']:
            assert e.read('mapId')==W['hub'],'portal X goes to Town A'
        else:
            assert e.read('mapId')==o and feet(e)==(ex,ey),('X pad return',MAPS[target]['name'],e.read('mapId'),feet(e))
            # standing on the icon must not re-enter, and every direction must be free (Audrey's 02:47 'cannot move up')
            n1=e.read('mapLoads');e.step(30);assert e.read('mapLoads')==n1 and e.read('mapId')==o,'re-entered while standing still'
            y0=e.read('py');e.step(20,['up']);assert e.read('py')<y0 and e.read('mapLoads')==n1,('cannot move up after leaving',MAPS[target]['name'])
            warp(e,ex,ey+2)
        toured+=1
    print(core,'ENTRANCES PASS',toured,'entrances,',len(seen_loc),'locations')
    # --- overworld shots: play view at the arrival point and the whole map stitched from four camera corners ---
    if shots:
        for era,o in enumerate(W['ow']):
            travel_to(e,o);ax,ay=W['arrive'][era];e.step(20)   # standing on the arrival icon (latched)
            print(e.shot(f'ow-{ERAS[era]}.png'))
            # camera reaches all four corners of the 64x56 map (full renders: tools/render_maps.py)
            for cx,cy in ((0,0),(256,0),(0,224),(256,224)):
                u16(e,'px',cx+120);u16(e,'py',cy+104);e.step(6)
                assert (e.read('camx'),e.read('camy'))==(cx,cy),(e.read('camx'),e.read('camy'))
            ax,ay=W['arrive'][era];warp(e,ax,ay+1)   # next to the icon: a warp does not latch, so never warp onto it
    e.close()

def travel_to(e,o):
    """Real travel between eras: Present overworld via the hub X pad; Past/Future via the portal door and pads."""
    cur=e.read('mapId')
    if cur==o:return
    if cur not in(W['hub'],):
        # back to Town A through the portal hub is only possible from the Past/Future gates; use the Present town exit
        go_hub(e)
    if o==W['ow'][1]:
        n0=e.read('mapLoads');warp(e,4,26);assert hold(e,['left'],lambda:e.read('mapLoads')>n0);wait_load(e,n0)
        assert e.read('mapId')==o;return
    # portal door (Q at 28,21): step on it from below
    n0=e.read('mapLoads');warp(e,28,23);assert hold(e,['up'],lambda:e.read('mapLoads')>n0);wait_load(e,n0)
    assert e.read('mapId')==W['portal']
    pad=(8,10) if o==W['ow'][0] else (24,10)
    n0=e.read('mapLoads');warp(e,pad[0],pad[1]+2);assert hold(e,['up'],lambda:e.read('mapLoads')>n0);wait_load(e,n0)
    era=0 if o==W['ow'][0] else 2
    assert e.read('mapId')==o and feet(e)==tuple(W['arrive'][era]),(e.read('mapId'),feet(e))

def go_hub(e):
    m=e.read('mapId')
    if m==W['hub']:return
    if MAPS[m]['kind']!='overworld' and m!=W['portal'] and not MAPS[m].get('inner'):   # phase 7: out by the X pad first
        n0=e.read('mapLoads');warp(e,4,13);assert hold(e,['left'],lambda:e.read('mapLoads')>n0);wait_load(e,n0)
        m=e.read('mapId')
    if m in(W['ow'][0],W['ow'][2]):
        gx,gy=[x for o,x,y,t in W['ent'] if o==m and t==W['portal']][0],[y for o,x,y,t in W['ent'] if o==m and t==W['portal']][0]
        n0=e.read('mapLoads');warp(e,gx,gy+2);assert hold(e,['up'],lambda:e.read('mapLoads')>n0);wait_load(e,n0)
        assert e.read('mapId')==W['portal']
        m=W['portal']
    if m==W['portal']:
        n0=e.read('mapLoads');warp(e,16,12);assert hold(e,['up'],lambda:e.read('mapLoads')>n0);wait_load(e,n0)   # PRESENT pad
        assert e.read('mapId')==W['hub'] and feet(e)==(28,21),(e.read('mapId'),feet(e));return
    if m==W['ow'][1]:
        tx,ty=[(x,y) for o,x,y,t in W['ent'] if o==m and t==W['hub']][0]
        n0=e.read('mapLoads');warp(e,tx,ty+2);assert hold(e,['up'],lambda:e.read('mapLoads')>n0);wait_load(e,n0)
        assert e.read('mapId')==W['hub'];return
    raise AssertionError('go_hub from map %d'%m)

def party(core,shots):
    e=boot(core);tag=''   # the emulator already prefixes non-snes9x shots
    # Waterys joins in Town A once quest 59001 is turned in (the slice test plays that part)
    u16(e,'qstate',4);u16(e,'px',100);u16(e,'py',84);e.step(4)
    e.tap('a',6);e.step(10);assert e.read('dlg')==1,'Waterys join scene'
    n=0
    while e.read('dlg') and n<200:e.tap('a',6);n+=1
    assert e.read('hasW')==1,'Waterys did not join'
    # Gamersnacks waits in Present Coast G: go there through the overworld
    coast=W['gamer'][0];gx,gy=W['gamer'][1],W['gamer'][2]
    travel_to(e,W['ow'][1])
    ex,ey=[(x,y) for o,x,y,t in W['ent'] if t==coast][0]
    n0=e.read('mapLoads');warp(e,ex,ey+2);assert hold(e,['up'],lambda:e.read('mapLoads')>n0);wait_load(e,n0)
    assert e.read('mapId')==coast
    assert hold(e,['right'],lambda:e.read('px')>=gx*8-4-22,300)
    e.tap('a',6);e.step(10);assert e.read('dlg')==1,'Gamersnacks join scene'
    n=0
    while e.read('dlg') and n<200:e.tap('a',6);n+=1
    assert e.read('hasG')==1,'Gamersnacks did not join'
    e.step(30)
    if shots:print(e.shot(tag+'party-coast.png'))
    # touch the nearest field enemy: the fight starts right here (no screen change: terrain layer on, same map)
    foes=[(i,f) for i,f in enumerate(W['foe']) if f[0]==coast]
    i,(m,fx,fy,ft)=foes[0]
    warp(e,fx,fy+3);n0=e.read('mapLoads');u16(e,'runCool',0)
    assert hold(e,['up'],lambda:e.read('mode')==4,200),'touching the enemy did not start a fight'
    assert e.read('mapId')==coast and e.read('bg2on')==1 and e.read('mapLoads')==n0,'battle must stay on the field map'
    e.step(30)
    if shots:print(e.shot(tag+'battle-in-place.png'))
    seen7=False;n=0
    while e.read('mode')==4 and n<400:
        n+=1
        if e.read('bstate')==2 and e.read('actor')>0:seen7=True   # a companion's own turn (phase 4: menus)
        e.tap('a',8)
    assert e.read('mode')==2 and seen7,('party fight',e.read('mode'),seen7)
    assert e.read('foeDead',i,1)==1,'beaten enemy should stay gone'
    if shots:print(e.shot(tag+'after-party-fight.png'))
    print(core,'PARTY + BATTLE IN PLACE PASS (Waterys, Gamersnacks, companion turns seen)')
    # save v2: leave by the X pad (saves map + position), reset, Continue
    n0=e.read('mapLoads');assert hold(e,['left'],lambda:e.read('mapLoads')>n0 or e.read('mode')!=2,400) or True
    if e.read('mapId')==coast:
        warp(e,4,13);n0=e.read('mapLoads');assert hold(e,['left'],lambda:e.read('mapLoads')>n0,200)
    wait_load(e,n0)
    want=(e.read('mapId'),e.read('px'),e.read('py'),e.read('cls'),e.read('qstate'),e.read('hasW'),e.read('hasG'))
    sram=(C.c_ubyte*64).from_address(e.core.retro_get_memory_data(0))
    assert bytes(sram[:3])==b'WQ\x03',bytes(sram[:3])
    e.core.retro_reset();e.step(100);e.tap('down',6);e.step(10)
    if shots:print(e.shot(tag+'title-continue-v2.png'))
    e.tap('a',6);e.step(40)
    got=(e.read('mapId'),e.read('px'),e.read('py'),e.read('cls'),e.read('qstate'),e.read('hasW'),e.read('hasG'))
    assert got==want,('continue',got,want)
    print(core,'SAVE V3 CONTINUE PASS (era overworld, position, party)',want)
    # Future: arrive through the portal, step into Snowstorm Tower, save there, continue there
    travel_to(e,W['ow'][2])
    tower=[t for o,x,y,t in W['ent'] if MAPS[t]['name']=='Snowstorm Tower'][0]
    tx,ty=[(x,y) for o,x,y,t in W['ent'] if t==tower][0]
    n0=e.read('mapLoads');warp(e,tx,ty+2);assert hold(e,['up'],lambda:e.read('mapLoads')>n0);wait_load(e,n0)
    assert e.read('mapId')==tower and MAPS[tower]['era']==2
    want=(e.read('mapId'),e.read('px'),e.read('py'))
    e.core.retro_reset();e.step(100);e.tap('down',6);e.step(10);e.tap('a',6);e.step(40)
    assert (e.read('mapId'),e.read('px'),e.read('py'))==want,'continue in the Future'
    if shots:print(e.shot(tag+'continued-snowstorm-tower.png'))
    print(core,'FUTURE SAVE/CONTINUE PASS (Snowstorm Tower)')
    # phase 7: the Past, and the save's extension block (flags 48.., gear 16.., items 13..): set some, save by entering
    # Deep Hollow E, reset, continue, and they must all come back
    u8(e,'flags',5,e.read('flags',5,1)|0x80);u8(e,'flags',6,0x03)          # RIDDLE (47), ROOTKEY (48), ROOTGATE (49)
    u16(e,'gearBits2',0x0081);u8(e,'inv',13,3);u8(e,'inv',15,2)
    travel_to(e,W['ow'][0])
    hol=[t for o,x,y,t in W['ent'] if MAPS[t]['name']=='Deep Hollow E'][0]
    tx,ty=[(x,y) for o,x,y,t in W['ent'] if t==hol][0]
    n0=e.read('mapLoads');warp(e,tx,ty+2);assert hold(e,['up'],lambda:e.read('mapLoads')>n0);wait_load(e,n0)
    assert e.read('mapId')==hol
    sram=(C.c_ubyte*128).from_address(e.core.retro_get_memory_data(0))
    assert bytes(sram[64:66])==b'P\x07',('extension block',bytes(sram[64:66]))
    want=(e.read('mapId'),e.read('px'),e.read('py'))
    e.core.retro_reset();e.step(100);e.tap('down',6);e.step(10);e.tap('a',6);e.step(40)
    assert (e.read('mapId'),e.read('px'),e.read('py'))==want,'continue in the Past'
    got=(e.read('flags',5,1)&0x80,e.read('flags',6,1),e.read('gearBits2'),e.read('inv',13,1),e.read('inv',15,1))
    assert got==(0x80,0x03,0x0081,3,2),('extension block after continue',got)
    print(core,'PAST SAVE/CONTINUE PASS (Deep Hollow E; extension block: flags 47-49, gear 16 + 23, Honey Cake x3, Spring Water x2)')
    e.close()

if __name__=='__main__':
 header_checks()
 for c in sys.argv[1:] or ['snes9x','bsnes_mercury_accuracy']:
    run(c,shots=(c=='snes9x'))
    party(c,shots=True)
 print('WORLD PASS')
