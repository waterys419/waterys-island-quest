"""Original indexed pixel art; PNG sources -> SNES planar 4bpp. No dependencies."""
from pathlib import Path
import struct,zlib
ROOT=Path(__file__).resolve().parents[1]
PAL=['101329','242844','66658c','eee6c4','ffc46b','ed7766','579fc2','7bdbca','9db87a','865e68','c6a28a','394769','3f7a4a','fff9e9','bd485d','b695cd']
FONT={
'A':'0E11111F111111','B':'1E11111E11111E','C':'0F10101010100F','D':'1E11111111111E','E':'1F10101E10101F','F':'1F10101E101010','G':'0F10101311110F','H':'1111111F111111','I':'0E04040404040E','J':'0702020212120C','K':'11121418141211','L':'1010101010101F','M':'111B1515111111','N':'11191513111111','O':'0E11111111110E','P':'1E11111E101010','Q':'0E11111115120D','R':'1E11111E141211','S':'0F10100E01011E','T':'1F040404040404','U':'1111111111110E','V':'11111111110A04','W':'11111115151B11','X':'11110A040A1111','Y':'11110A04040404','Z':'1F01020408101F',
'0':'0E11131519110E','1':'040C040404040E','2':'0E11010204081F','3':'1E01010601011E','4':'02060A121F0202','5':'1F101E0101110E','6':'0E10101E11110E','7':'1F010204080808','8':'0E11110E11110E','9':'0E11110F01010E',
'.':'00000000000C0C',',':'000000000C0C08',':':'000C0C000C0C00',';':'000C0C000C0C08','!':'04040404040004','?':'0E110102040004','-':'0000001F000000','+':'0004041F040400','/':'01010204081010','>':'10080402040810','<':'01020408040201','=':'00001F001F0000','(':'02040808080402',')':'08040202020408',"'":'04040400000000','%':'19190204081313','_':'0000000000001F','[':'0E08080808080E',']':'0E02020202020E','*':'00150E1F0E1500','#':'0A1F0A0A1F0A00','|':'04040404040404',' ':'00000000000000'}

def png(path,w,h,data):
 def chunk(tag,b):return struct.pack('>I',len(b))+tag+b+struct.pack('>I',zlib.crc32(tag+b)&0xffffffff)
 palette=b''.join(bytes.fromhex(c) for c in PAL)
 raw=b''.join(b'\0'+bytes(data[y*w:(y+1)*w]) for y in range(h))
 path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,3,0,0,0))+chunk(b'PLTE',palette)+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))

def convert(path,out):
 data=path.read_bytes();p=8;compressed=b'';palette=b''
 while p<len(data):
  n=int.from_bytes(data[p:p+4],'big');tag=data[p+4:p+8];b=data[p+8:p+8+n];p+=n+12
  if tag==b'IHDR':w,h,depth,kind,*_=struct.unpack('>IIBBBBB',b);assert(depth,kind)==(8,3)
  if tag==b'IDAT':compressed+=b
  if tag==b'PLTE':palette=b
 raw=zlib.decompress(compressed);pixels=[]
 for y in range(h):assert raw[y*(w+1)]==0;pixels.extend(raw[y*(w+1)+1:(y+1)*(w+1)])
 tiles=bytearray()
 for ty in range(h//8):
  for tx in range(w//8):
   for pair in (0,2):
    for y in range(8):
     for bit in (pair,pair+1):
      tiles.append(sum(((pixels[(ty*8+y)*w+tx*8+x]>>bit)&1)<<(7-x) for x in range(8)))
 out.with_suffix('.pic').write_bytes(tiles)
 out.with_suffix('.pal').write_bytes(b''.join(struct.pack('<H',(palette[i]>>3)|((palette[i+1]>>3)<<5)|((palette[i+2]>>3)<<10)) for i in range(0,len(palette),3)))

class Art:
 def __init__(self,w,h):self.w=w;self.h=h;self.p=[0]*(w*h)
 def rect(self,x,y,w,h,c):
  for yy in range(max(0,y),min(self.h,y+h)):
   for xx in range(max(0,x),min(self.w,x+w)):self.p[yy*self.w+xx]=c
 def dot(self,x,y,c):self.rect(x,y,1,1,c)
 def tile(self,t,rows):
  x=t%16*8;y=t//16*8
  for yy,row in enumerate(rows):
   for xx,v in enumerate(row):self.dot(x+xx,y+yy,int(v,16))
 def save(self,name):
  path=ROOT/'src/art'/f'{name}.png';png(path,self.w,self.h,self.p);convert(path,ROOT/'build'/name)

LOWER={
'a':'00,00,0E,01,0F,11,0F','b':'10,10,1E,11,11,11,1E','c':'00,00,0E,10,10,11,0E','d':'01,01,0F,11,11,11,0F',
'e':'00,00,0E,11,1F,10,0E','f':'06,08,1E,08,08,08,08','g':'00,0F,11,11,0F,01,0E','h':'10,10,1E,11,11,11,11',
'i':'04,00,0C,04,04,04,0E','j':'02,00,06,02,02,12,0C','k':'10,10,12,14,18,14,12','l':'0C,04,04,04,04,04,0E',
'm':'00,00,1A,15,15,15,15','n':'00,00,1E,11,11,11,11','o':'00,00,0E,11,11,11,0E','p':'00,00,1E,11,11,1E,10',
'q':'00,00,0F,11,11,0F,01','r':'00,00,16,18,10,10,10','s':'00,00,0F,10,0E,01,1E','t':'08,08,1E,08,08,09,06',
'u':'00,00,11,11,11,11,0F','v':'00,00,11,11,11,0A,04','w':'00,00,11,11,15,15,0A','x':'00,00,11,0A,04,0A,11',
'y':'00,00,11,11,0F,01,0E','z':'00,00,1F,02,04,08,1F'}
for _k,_v in LOWER.items():FONT[_k]=_v.replace(',','')
TILES={
144:['88888888','88c88888','88888888','88888c88','88888888','c8888888','88888878','88888888'],
145:['88888888','88888888','88d88888','8d4d8888','88d88c88','88888888','888888d8','8888d4d8'],
146:['8cccccc8','cc8cc8cc','c8cccc8c','cccc8ccc','c8cccc8c','8cc99cc8','88899888','88899888'],
147:['66666666','67766666','66666776','66666666','66776666','66666667','67666666','66666666'],
148:['aaaaaaaa','aa3aaaaa','aaaaaa9a','a9aaaaaa','aaaaa3aa','aaaaaaaa','a3aaaa9a','aaaaaaaa'],
149:['33333a33','aaaaaaaa','3a333333','aaaaaaaa','33333a33','aaaaaaaa','3a333333','aaaaaaaa'],
150:['eeeeeeee','e5e5e5e5','55555555','eeeeeeee','e5e5e5e5','55555555','eeeeeeee','99999999'],
151:['33333333','39999993','39999993','39499993','39999993','39999993','39999993','39999993'],
152:['33333333','3a333333','33333a33','33333333','333a3333','33333333','a3333333','33333a33'],
153:['2dddddd2','2d3333d2','2d3333d2','2d3333d2','2d3333d2','2d3333d2','2d3333d2','2dddddd2'],
154:['c8c8c8c8','8cc8c8cc','c8c8c4c8','8c8cc8c8','c8c8c8c8','cc8c8c8c','8c8c4c8c','c8c8c8c8'],
155:['22222222','2b222222','22222b22','22222222','2222b222','222222b2','2b222222','22222222'],
156:['88888888','99888899','99999999','99888899','99888899','99999999','99888899','88888888'],
157:['22222221','22222221','22222221','11111111','22221222','22221222','22221222','11111111'],
158:['88888888','88888888','8c8c8c8c','88888888','88888888','88c88c88','88888888','88888888'],
# ---- phase 3: overworld terrain, era tiles, entrance icons (original) ----
384:['8889d888','889dd988','89dd9998','8999a998','999a9a99','99a99999','9a999a99','99999999'],  # M mountain
385:['dddddddd','dd7ddddd','ddddd7dd','dddddddd','d7dddddd','dddd7ddd','dddddddd','ddddddd7'],  # n snow
386:['ddd7dddd','dd777ddd','d77d77dd','777d777d','dd777ddd','d77d77dd','ddd99ddd','ddd99ddd'],  # f frozen tree
387:['77777777','7d777777','77777d77','77777777','777d7777','77777777','7777777d','77777777'],  # I ice sea
388:['22222222','2bbbbbb2','22222222','22222222','22222222','2bbbbbb2','22222222','22222222'],  # m metal road
389:['bbbbbbbb','b2b2b2b2','bbbbbbbb','2b2b2b2b','bbbbbbbb','b2b2b2b2','bbbbbbbb','22222222'],  # L metal/ice wall
390:['888c8888','88ccc888','8ccccc88','88ccc888','8ccccc88','ccccccc8','8889c888','8889c888'],  # p pine
391:['aaaaaaaa','a444444a','a4aaaa4a','a4a44a4a','a4a44a4a','a4aaaa4a','a444444a','aaaaaaaa'],  # X exit pad
392:['3ffff3f3','ff1111ff','f11ff11f','f1f11f1f','f1f11f1f','f11ff11f','ff1111ff','3ffff3f3'],  # Q portal door
393:['33333333','38888883','38cccc83','38c33c83','38c33c83','38cccc83','38888883','33333333'],  # a pad: past
394:['33333333','34444443','345555433'[:8],'34533543','34533543','34555543','34444443','33333333'],  # b pad: present
395:['33333333','36666663','36777763','36733763','36733763','36777763','36666663','33333333'],  # c pad: future
396:['aaa55aaa','aa5555aa','a555555a','aa3333aa','aa3993aa','aa3993aa','aaaaaaaa','aaaaaaaa'],  # 1 town
397:['aa9999aa','a999999a','99000099','99000099','99000099','99000099','aaaaaaaa','aaaaaaaa'],  # 2 dungeon
398:['acaaacaa','cccacccа'[:8].replace('а','a'),'acaaacaa','a9aaa9aa','aaaaaaaa','aa3333aa','aaaaaaaa','aaaaaaaa'],  # 3 forest
399:['aaaaaaaa','a3aaaaaa','a33a3aaa','a33a33aa','a33a33aa','a33a33aa','33333333','aaaaaaaa'],  # 4 ruins
400:['aaa44aaa','aa4444aa','a444444a','aa3aa3aa','aa3aa3aa','aa3aa3aa','a333333a','aaaaaaaa'],  # 5 shrine
401:['aaaa9aaa','aaa99aaa','aa999aaa','aaaa9aaa','99999999','69999996','66666666','66666666'],  # 6 coast
402:['afffffaa','f1111faa','f1ff1faa','f1ff1faa','f1ff1faa','f1ff1faa','afaafaaa','aaaaaaaa'],  # 7 time gate
403:['aa2bb2aa','aa2bb2aa','a22bb22a','a2b77b2a','a2bbbb2a','a2b77b2a','a2bbbb2a','aaaaaaaa'],  # 8 Snowstorm tower
404:['dddddddd','dd2ddddd','ddd2dddd','dddd22dd','dddddd2d','d2dddddd','dd2ddddd','dddddddd'],  # k cracked snow
405:['2dddddd2','2d7777d2','2d7777d2','2d7777d2','2d7777d2','2d7777d2','2d7777d2','2dddddd2'],  # K frozen pillar
}
def main():
 a=Art(128,256)
 for ch,bits in FONT.items():
  t=ord(ch);x=t%16*8;y=t//16*8
  for yy in range(7):
   v=int(bits[yy*2:yy*2+2],16)
   for xx in range(5):
    if v&(16>>xx):a.dot(x+xx+1,y+yy,13)
 for c in range(16):a.rect(c*8,64,8,8,c)
 # phase 3: opaque copy of the font at tile 384+char (chars 32..127 -> tiles 416..511), panel colour 1 behind the
 # letters, for text drawn over the terrain layer (field dialogue, battle panels)
 for ch,bits in FONT.items():
  t=384+ord(ch);x=t%16*8;y=t//16*8
  if t<416 or t>511:continue
  a.rect(x,y,8,8,1)
  for yy in range(7):
   v=int(bits[yy*2:yy*2+2],16)
   for xx in range(5):
    if v&(16>>xx):a.dot(x+xx+1,y+yy,13)
 for t,rows in TILES.items():a.tile(t,rows)
 def logo(text,scale,h,base_t,yo):
  lg=Art(256,h);step=6*scale+scale;x0=(256-len(text)*step)//2
  for i,ch in enumerate(text):
   bits=FONT[ch]
   for yy in range(7):
    v=int(bits[yy*2:yy*2+2],16)
    for xx in range(5):
     if v&(16>>xx):
      x=x0+i*step+xx*scale;y=yo+yy*scale
      lg.rect(x+scale,y+scale,scale,scale,11);lg.rect(x,y,scale,scale,4 if yy<3 else 5)
  for ty in range(h//8):
   for tx in range(32):
    t=base_t+ty*32+tx
    for yy in range(8):
     for xx in range(8):a.dot((t%16)*8+xx,(t//16)*8+yy,lg.p[(ty*8+yy)*256+tx*8+xx])
 logo("WATERYS ISLAND",2,16,160,0)
 logo("QUEST",4,40,224,3)
 a.save('tiles')
 s=Art(128,128)
 # --- heroes: drawn on a 16-unit grid, scale k (1=16px small, 2=32px large) ---
 def R(ox,oy,k,x,y,w,h,c):s.rect(ox+x*k,oy+y*k,w*k,h*k,c)
 def hero(ox,oy,k,cls):
  hair=[9,9,9,13][cls];body=[6,5,12,13][cls]
  R(ox,oy,k,5,4,6,4,10);R(ox,oy,k,4,3,8,2,hair);R(ox,oy,k,6,5,1,1,0);R(ox,oy,k,9,5,1,1,0)
  R(ox,oy,k,4,8,8,5,body);R(ox,oy,k,3,8,1,4,10);R(ox,oy,k,12,8,1,4,10);R(ox,oy,k,5,13,2,3,11);R(ox,oy,k,9,13,2,3,11)
  if cls==0:R(ox,oy,k,4,2,8,2,15);R(ox,oy,k,6,0,4,2,15);R(ox,oy,k,7,8,2,5,4)
  if cls==1:R(ox,oy,k,4,2,8,3,2);R(ox,oy,k,7,0,2,2,14);R(ox,oy,k,13,5,1,7,13);R(ox,oy,k,12,11,3,1,4)
  if cls==2:R(ox,oy,k,4,2,8,3,12);R(ox,oy,k,3,5,2,3,12);R(ox,oy,k,11,5,2,3,12);R(ox,oy,k,13,9,1,3,13)
  if cls==3:R(ox,oy,k,5,0,6,1,4);R(ox,oy,k,7,8,2,5,4);R(ox,oy,k,13,3,1,10,4)
 for i in range(4):hero(i*16,0,1,i)
 def npc(ox,oy,k):  # placeholder priestess, [AUDREY DECIDES] real look
  R(ox,oy,k,5,4,6,4,10);R(ox,oy,k,4,2,8,3,9);R(ox,oy,k,6,5,1,1,0);R(ox,oy,k,9,5,1,1,0)
  R(ox,oy,k,3,8,10,8,15);R(ox,oy,k,7,8,2,8,4);R(ox,oy,k,4,0,8,1,4);R(ox,oy,k,13,2,1,13,4);R(ox,oy,k,12,1,3,2,13)
 npc(64,0,1)
 def dog(ox,oy,k,coat=9,ear=12):
  R(ox,oy,k,2,6,9,5,coat);R(ox,oy,k,10,3,5,5,coat);R(ox,oy,k,11,2,2,3,ear);R(ox,oy,k,14,5,2,3,13);R(ox,oy,k,15,5,1,1,0)
  R(ox,oy,k,1,4,2,3,coat);R(ox,oy,k,3,11,2,4,coat);R(ox,oy,k,8,11,2,4,coat);R(ox,oy,k,12,5,1,1,0);R(ox,oy,k,4,7,4,2,3)
 dog(80,0,1);dog(0,96,1,13,10);dog(16,96,1,4,9)
 def dwarf(ox,oy,k):  # placeholder stout dwarf, Coldmountain's finale form
  R(ox,oy,k,3,7,10,6,5);R(ox,oy,k,4,2,8,6,10);R(ox,oy,k,3,2,10,2,9);R(ox,oy,k,4,7,8,5,9);R(ox,oy,k,6,5,1,1,0);R(ox,oy,k,9,5,1,1,0)
  R(ox,oy,k,5,13,3,3,11);R(ox,oy,k,8,13,3,3,11);R(ox,oy,k,7,6,2,1,5);R(ox,oy,k,4,10,8,3,5);R(ox,oy,k,7,10,2,2,4)
 dwarf(96,0,1)
 def draz(ox,oy,k,cloak,glow):  # placeholder cloaked figures, [AUDREY DECIDES] real looks
  R(ox,oy,k,4,2,8,13,cloak);R(ox,oy,k,5,1,6,2,cloak);R(ox,oy,k,5,4,6,3,0);R(ox,oy,k,6,5,1,1,glow);R(ox,oy,k,9,5,1,1,glow)
  R(ox,oy,k,3,10,10,5,cloak);R(ox,oy,k,5,14,2,2,11);R(ox,oy,k,9,14,2,2,11);R(ox,oy,k,7,8,2,6,2)
 draz(112,0,1,11,4);draz(0,16,1,1,14)
 def moss(ox,oy,k):
  R(ox,oy,k,3,5,10,9,8);R(ox,oy,k,2,8,12,5,8);R(ox,oy,k,4,3,8,3,12);R(ox,oy,k,3,5,3,2,12);R(ox,oy,k,10,4,3,2,12)
  R(ox,oy,k,5,8,2,3,13);R(ox,oy,k,9,8,2,3,13);R(ox,oy,k,6,9,1,2,0);R(ox,oy,k,10,9,1,2,0);R(ox,oy,k,5,12,6,1,12);R(ox,oy,k,4,14,2,2,12);R(ox,oy,k,10,14,2,2,12)
 moss(16,16,1)
 # sparkle, cursor arrow, heart, sign, exit arrow
 for t,(x,y,w,h) in enumerate([(7,2,2,12),(2,7,12,2),(5,5,6,6)]):s.rect(32+x,16+y,w,h,4 if t<2 else 13)
 s.rect(48+3,16+3,3,9,13);s.rect(48+3,16+6,8,3,13);s.rect(48+3,16+3,5,1,13)
 s.rect(64+2,16+3,5,4,5);s.rect(64+9,16+3,5,4,5);s.rect(64+3,16+7,10,3,5);s.rect(64+5,16+10,6,2,5);s.rect(64+7,16+12,2,1,5)
 s.rect(80+2,16+2,12,7,9);s.rect(80+3,16+3,10,5,10);s.rect(80+7,16+9,2,6,9)
 s.rect(96+7,16+2,2,10,4);s.rect(96+3,16+7,10,2,4);s.rect(96+4,16+5,8,2,4);s.rect(96+6,16+3,4,2,4)
 # large 32x32 battle sprites (atlas y=32/64): heroes x=0,32,64,96 ; mossling and dog on y=64
 for i in range(4):hero(i*32,32,2,i)
 moss(0,64,2);dog(32,64,2);dwarf(64,64,2)
 # ---- phase 3 sprites (16x16, atlas row y=96): Gamersnacks placeholder, four enemies ----
 def gamer(ox,oy,k):   # Gamersnacks: sturdy fighter, placeholder look [AUDREY DECIDES]
  R(ox,oy,k,5,3,6,5,10);R(ox,oy,k,4,2,8,2,11);R(ox,oy,k,6,5,1,1,0);R(ox,oy,k,9,5,1,1,0)
  R(ox,oy,k,3,8,10,5,5);R(ox,oy,k,2,8,1,4,10);R(ox,oy,k,13,8,1,4,10);R(ox,oy,k,5,13,2,3,11);R(ox,oy,k,9,13,2,3,11)
  R(ox,oy,k,6,9,4,2,4);R(ox,oy,k,13,6,2,6,9);R(ox,oy,k,12,5,4,2,4)
 gamer(32,96,1)
 def bat(ox,oy,k):
  R(ox,oy,k,5,5,6,6,1);R(ox,oy,k,1,4,4,3,1);R(ox,oy,k,11,4,4,3,1);R(ox,oy,k,0,6,2,3,1);R(ox,oy,k,14,6,2,3,1)
  R(ox,oy,k,6,7,1,1,4);R(ox,oy,k,9,7,1,1,4);R(ox,oy,k,7,10,2,1,13);R(ox,oy,k,5,4,1,2,1);R(ox,oy,k,10,4,1,2,1)
 bat(64,96,1)
 def crab(ox,oy,k):
  R(ox,oy,k,3,7,10,5,14);R(ox,oy,k,4,6,8,1,14);R(ox,oy,k,1,3,3,3,14);R(ox,oy,k,12,3,3,3,14);R(ox,oy,k,2,6,1,2,14);R(ox,oy,k,13,6,1,2,14)
  R(ox,oy,k,6,5,1,2,13);R(ox,oy,k,9,5,1,2,13);R(ox,oy,k,3,12,1,2,5);R(ox,oy,k,6,12,1,2,5);R(ox,oy,k,9,12,1,2,5);R(ox,oy,k,12,12,1,2,5)
 crab(80,96,1)
 def drone(ox,oy,k):
  R(ox,oy,k,4,5,8,7,2);R(ox,oy,k,5,6,6,5,13);R(ox,oy,k,7,7,2,2,6);R(ox,oy,k,1,3,5,1,11);R(ox,oy,k,10,3,5,1,11);R(ox,oy,k,3,4,1,2,11);R(ox,oy,k,12,4,1,2,11)
  R(ox,oy,k,6,12,1,3,11);R(ox,oy,k,9,12,1,3,11);R(ox,oy,k,5,14,6,1,7)
 drone(96,96,1)
 def intern(ox,oy,k):  # Snowstorm Intern: suit, lanyard, coffee
  R(ox,oy,k,5,3,6,5,10);R(ox,oy,k,4,2,8,2,9);R(ox,oy,k,6,5,1,1,0);R(ox,oy,k,9,5,1,1,0)
  R(ox,oy,k,4,8,8,5,11);R(ox,oy,k,7,8,2,4,13);R(ox,oy,k,7,9,2,1,6);R(ox,oy,k,3,8,1,4,10);R(ox,oy,k,12,8,1,4,10)
  R(ox,oy,k,13,9,2,3,3);R(ox,oy,k,5,13,2,3,0);R(ox,oy,k,9,13,2,3,0)
 intern(112,96,1)
 s.save('sprites')
 print('Original PNG atlases converted to 4bpp tiles.')
if __name__=='__main__':main()
