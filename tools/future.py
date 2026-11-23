"""Phase 6: the Future era (W3, Nov 20). Hand-made layouts for the Future locations, the Snowstorm Tower floors, the
Warming Hut, and the Past's sealed door. Imported by tools/world.py. All names are PLACEHOLDERS [AUDREY NAMES THEM].
Map chars (see world.py TILES): L metal wall/fence, n/k snow, m metal floor, y office carpet, f frost tree, I ice,
O stone wall, _ stone floor, K frozen pillar, C counter/table, d desk, S server rack / filing cabinet,
G gate A / J gate B (laser barriers or paywall, open by a story flag), z stairs, E the Past's sealed stone door."""
import random
W,H=32,28
def frame(wall,floor):
    g=[[floor]*W for _ in range(H)]
    for x in range(W):g[0][x]=g[H-1][x]=wall
    for y in range(H):g[y][0]=g[y][W-1]=wall
    return g
def put(g,x,y,c):g[y][x]=c
def rect(g,x,y,w,h,c):
    for yy in range(y,y+h):
        for xx in range(x,x+w):g[yy][xx]=c
def rows(g):return [''.join(r) for r in g]
def tree(g,x,y,c='f'):rect(g,x,y,2,2,c)
def west_lane(g,floor):
    """exit pad (2,13) and a clear spawn lane (rows 12-14, x 1..5)"""
    rect(g,1,12,5,3,floor);g[13][2]='X'

def town():
    g=frame('L','n')
    for hx,hy in [(3,2),(12,2),(22,2),(3,18),(22,18)]:
        rect(g,hx,hy,7,2,'R');rect(g,hx,hy+2,7,1,'H');put(g,hx+3,hy+2,'D')
    rect(g,1,12,30,2,'m')                       # main road, west gate to east
    rect(g,15,5,2,20,'m')                       # north-south road
    rect(g,6,5,1,7,'m');rect(g,25,5,1,7,'m')    # paths to the top doors
    for x,y in [(1,6),(29,6),(1,16),(29,15),(9,9),(21,8),(11,24),(1,24)]:tree(g,x,y)
    rect(g,18,21,4,3,'I')                       # frozen pond
    for x,y in [(12,9),(19,17),(27,22)]:put(g,x,y,'k')
    west_lane(g,'m')
    return rows(g)

def hut(house):
    """the Warming Hut: the Tea House layout (wood floor, counter, exit pads at the bottom)"""
    return list(house)

def forest():
    rng=random.Random(6061)
    g=frame('f','n')
    for y in range(1,26,2):
        for x in range(1,30,2):
            if rng.random()<0.6:tree(g,x,y)
    rect(g,1,12,30,3,'n')                       # main lane (west -> clearing)
    rect(g,3,3,26,2,'n');rect(g,3,22,26,2,'n')  # north / south lanes
    rect(g,3,3,2,21,'n');rect(g,27,3,2,21,'n')  # west / east lanes
    rect(g,11,5,2,7,'n');rect(g,11,15,2,7,'n')  # cross paths
    rect(g,18,7,11,13,'k')                      # the clearing (the Overseer's patrol)
    rect(g,21,8,3,2,'I');rect(g,25,17,2,2,'I')  # frozen puddles
    for x,y in [(19,8),(27,18)]:tree(g,x,y)
    west_lane(g,'n')
    return rows(g)

def ruins():
    g=frame('O','n');rect(g,2,2,28,24,'k')
    for x in (5,9,13,17):put(g,x,4,'K');put(g,x,22,'K')
    for x,y in [(9,9),(13,17),(6,17),(16,10)]:put(g,x,y,'K')
    # the sealed archive (east): stone walls, a paywall gate (G), stone floor inside
    rect(g,21,6,10,1,'O');rect(g,21,20,10,1,'O');rect(g,21,6,1,15,'O')
    rect(g,22,7,8,13,'_')
    for y in (12,13,14):put(g,21,y,'G')
    for x,y in [(23,8),(23,18)]:put(g,x,y,'K')
    west_lane(g,'k')
    return rows(g)

def cave():
    g=frame('O','O')
    for rx,ry,rw,rh in [(2,9,8,9),(11,2,10,7),(11,19,10,7)]:rect(g,rx,ry,rw,rh,'n')
    rect(g,23,8,7,11,'m')                       # HR cold storage (metal floor)
    rect(g,9,12,14,3,'n');rect(g,14,8,3,11,'n') # corridors
    for x,y in [(3,9),(8,17),(11,2),(20,2),(11,25),(20,25),(13,7),(18,20)]:put(g,x,y,'I')
    rect(g,6,9,2,1,'I');rect(g,18,4,2,2,'I');rect(g,12,22,2,2,'I')
    rect(g,27,8,3,1,'S');rect(g,27,18,3,1,'S');put(g,29,11,'S');put(g,29,15,'S')   # frozen filing cabinets
    west_lane(g,'n')
    return rows(g)

def tower1():
    g=frame('L','L')
    rect(g,1,6,30,21,'m');rect(g,10,1,12,4,'m')
    put(g,15,5,'G');put(g,16,5,'G');put(g,16,2,'z')
    rect(g,7,9,7,1,'C')                         # reception counter (the desk bot stands behind it)
    for x,y in [(4,8),(27,8),(4,23),(27,23),(11,2),(20,2)]:put(g,x,y,'K')
    rect(g,8,17,2,1,'d');rect(g,22,17,2,1,'d')
    west_lane(g,'m')
    return rows(g)

def tower2():
    g=frame('L','y')
    rect(g,1,5,30,1,'L');put(g,15,5,'J');put(g,16,5,'J');put(g,16,2,'z')
    rect(g,22,6,1,21,'L');put(g,22,15,'G');put(g,22,16,'G')
    for y in (9,13,19,23):                      # cubicle desks (west wing), lanes in between
        rect(g,3,y,4,1,'d');rect(g,10,y,4,1,'d')
    rect(g,17,9,3,1,'d');rect(g,17,19,3,1,'d')
    for y in (10,20):rect(g,25,y,3,1,'d')       # east wing desks
    put(g,16,25,'z')
    for x,y in [(2,2),(29,2)]:put(g,x,y,'K')
    return rows(g)

def tower3():
    g=frame('L','m')
    rect(g,1,5,30,1,'L');put(g,15,5,'G');put(g,16,5,'G');put(g,16,2,'z')
    for y in (9,14,19):rect(g,3,y,8,1,'S');rect(g,21,y,8,1,'S')   # server racks
    put(g,16,25,'z')
    for x,y in [(12,9),(19,9),(12,19),(19,19)]:put(g,x,y,'K')
    return rows(g)

def tower4():
    g=frame('L','y')
    rect(g,13,10,6,9,'C')                       # the long boardroom table
    for x,y in [(3,4),(28,4),(3,23),(28,23),(9,2),(22,2)]:put(g,x,y,'K')
    rect(g,10,1,12,1,'S')                       # a wall of trophies / screens
    put(g,16,25,'z')
    return rows(g)

def seal_hollow(rows_):
    """the Past's Deep Hollow E: a sealed stone door (E) across the corridor to the east room"""
    g=[list(r) for r in rows_]
    for y in (12,13,14):g[y][22]='E'
    return [''.join(r) for r in g]
