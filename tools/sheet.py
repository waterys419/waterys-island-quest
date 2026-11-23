#!/usr/bin/env python3
"""Contact sheet of emulator PNGs (8-bit RGB, filter 0, as tests/emulator.py writes them). No dependencies.
Usage: sheet.py OUT.png COLS SCALE IN1.png IN2.png ..."""
import sys,struct,zlib
def read(p):
    d=open(p,'rb').read();i=8;idat=b'';w=h=0
    while i<len(d):
        n=struct.unpack('>I',d[i:i+4])[0];t=d[i+4:i+8];b=d[i+8:i+8+n];i+=12+n
        if t==b'IHDR':w,h=struct.unpack('>II',b[:8])
        if t==b'IDAT':idat+=b
    raw=zlib.decompress(idat);rows=[]
    for y in range(h):
        r=raw[y*(w*3+1):(y+1)*(w*3+1)];assert r[0]==0,'filter';rows.append(bytes(r[1:]))
    return w,h,rows
def main():
    out,cols,sc=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);ims=[read(p) for p in sys.argv[4:]]
    w,h=ims[0][0],ims[0][1];W=w*sc+4;Hh=h*sc+4;n=len(ims);r=(n+cols-1)//cols
    canvas=[bytearray(b'\x20\x20\x20'*(W*cols)) for _ in range(Hh*r)]
    for k,(iw,ih,rows) in enumerate(ims):
        ox=(k%cols)*W+2;oy=(k//cols)*Hh+2
        for y in range(min(ih,h)*sc):
            src=rows[y//sc];line=canvas[oy+y]
            for x in range(min(iw,w)*sc):
                j=(x//sc)*3;line[(ox+x)*3:(ox+x)*3+3]=src[j:j+3]
    def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
    open(out,'wb').write(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',W*cols,Hh*r,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+bytes(l) for l in canvas)))+chunk(b'IEND',b''))
main()
