"""Phase 7: the Past era (W3, Nov 20). Hand-made layouts for Village A, Old Forest B, Temple C (whole), Cove G and the
Deep Hollow E dungeon (E, B2 "Root Halls", B3 "Seed Chamber"). Imported by tools/world.py. All names are PLACEHOLDERS
[AUDREY NAMES THEM]. Map chars (see world.py TILES): p pine, , / . grass, s packed earth / sand, ~ water, R/H/D house,
O stone wall, _ stone floor, P pillar, Y altar, C counter (market stall), w wood planks (dock, ship deck), F rail,
G gate A / J gate B (frozen roots, or the Contract Door in Deep Hollow E), z stairs, E the sealed stone door (phase 6)."""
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
def tree(g,x,y,c='p'):rect(g,x,y,2,2,c)
def west_lane(g,floor):
    """exit pad (2,13) and a clear spawn lane (rows 12-14, x 1..5)"""
    rect(g,1,12,5,3,floor);g[13][2]='X'

def village():
    g=frame('p',',')
    for hx,hy in [(3,2),(12,2),(22,2),(3,19),(22,19)]:   # Elder Rowan's, Bram's kitchen, a cottage; two cottages south
        rect(g,hx,hy,7,2,'R');rect(g,hx,hy+2,7,1,'H');put(g,hx+3,hy+2,'D')
    rect(g,1,12,30,2,'s')                       # the village lane (packed earth)
    rect(g,15,5,2,20,'s')                       # north-south lane
    rect(g,6,5,1,7,'s');rect(g,25,5,1,7,'s')    # paths to the top doors
    rect(g,21,16,3,1,'C')                       # Fenna's market stall
    rect(g,11,22,3,2,'~')                       # the duck pond
    for x,y in [(1,7),(29,6),(1,16),(29,15),(10,8),(19,8),(20,24),(28,24)]:tree(g,x,y)
    for x,y in [(12,9),(19,18),(8,24),(27,9),(13,16),(4,9)]:put(g,x,y,'.')
    west_lane(g,'s')
    return rows(g)

def forest():
    rng=random.Random(7071)
    g=frame('T',',')
    for y in range(1,26,2):
        for x in range(1,30,2):
            if rng.random()<0.62:tree(g,x,y,'T')
    rect(g,1,12,30,3,',')                       # main lane (west -> the frozen spring)
    rect(g,3,3,26,2,',');rect(g,3,22,26,2,',')  # north / south lanes
    rect(g,3,3,2,21,',');rect(g,27,3,2,21,',')  # west / east lanes
    rect(g,11,5,2,7,',');rect(g,11,15,2,7,',')  # cross paths
    rect(g,18,5,11,9,'.')                       # the clearing by the spring (Thornhorn)
    rect(g,22,6,4,2,'~')                        # the spring pool
    for x,y in [(19,11),(27,5)]:tree(g,x,y,'T')
    west_lane(g,',')
    return rows(g)

def temple():
    g=frame('O','_')
    rect(g,1,12,30,15,'_')                      # outer court
    rect(g,1,11,30,1,'O');rect(g,14,11,4,1,'_') # the inner wall, the big doors (open)
    for x in (5,9,22,26):put(g,x,4,'P');put(g,x,8,'P')
    rect(g,15,2,2,2,'Y')                        # the sun altar
    for x in (4,8,23,27):put(g,x,16,'P');put(g,x,23,'P')
    rect(g,1,19,5,1,'O');rect(g,26,19,5,1,'O')  # low walls in the court
    west_lane(g,'_')
    return rows(g)

def cove():
    g=frame('p','s')
    for y in range(1,27):
        edge=19+int(2*__import__('math').sin(y/2.5))
        for x in range(edge,31):g[y][x]='~'
    rect(g,15,12,9,2,'w')                       # the dock
    rect(g,23,6,7,15,'w')                       # the white ship's deck
    rect(g,23,5,7,1,'F');rect(g,23,21,7,1,'F');rect(g,30,6,1,15,'F')   # rails
    rect(g,23,6,1,6,'F');rect(g,23,14,1,7,'F')  # rail with a gap for the gangway (rows 12-13)
    put(g,26,10,'P')                            # the mast
    for x,y in [(1,3),(1,20),(5,1),(9,25),(3,24),(13,1)]:tree(g,x,y)
    west_lane(g,'s')
    return rows(g)

def hollow():
    """Deep Hollow E (rebuilt): the west hall, the pillar hall, the SITE 0 room behind the sealed door (E, opens after
    VP Frostbyte) and, in it, the Contract Door (G) to the stairs down."""
    g=frame('O','O')
    rect(g,1,9,9,9,'_')                         # entrance hall
    rect(g,9,12,6,3,'_')                        # corridor
    rect(g,14,3,8,22,'_')                       # pillar hall
    for y in (6,11,16,21):put(g,15,y,'P');put(g,20,y,'P')
    rect(g,22,12,1,3,'_')
    for y in (12,13,14):put(g,22,y,'E')         # the sealed door (phase 6)
    rect(g,23,6,7,15,'_')                       # the SITE 0 room
    rect(g,25,2,4,4,'_');put(g,26,5,'G');put(g,27,5,'G')   # the Contract Door, stairs behind it
    rect(g,25,5,1,1,'O');rect(g,28,5,1,1,'O');put(g,27,2,'z')
    west_lane(g,'_')
    return rows(g)

def root_halls():
    """Hollow B2: the Riddle Stone (west) opens the roots to the east room (G); the Old Root Key there opens the roots
    before the stairs (J)."""
    g=frame('O','O')
    rect(g,10,19,12,7,'_');put(g,16,25,'z')     # arrival hall, stairs up
    rect(g,15,5,2,14,'_')                       # central corridor
    rect(g,2,10,8,8,'_');rect(g,9,14,6,2,'_')   # west room (the Riddle Stone)
    rect(g,22,9,8,9,'_');rect(g,17,14,5,2,'_')  # east room (the key), its corridor
    put(g,21,14,'G');put(g,21,15,'G')           # roots A (the riddle)
    rect(g,12,2,8,4,'_');put(g,15,5,'J');put(g,16,5,'J');put(g,16,2,'z')   # roots B (the key), stairs down
    for x,y in [(11,20),(20,20),(11,24),(20,24),(23,10),(28,10)]:put(g,x,y,'P')
    return rows(g)

def seed_chamber():
    """Hollow B3: arrival room with the save crystal, two side rooms, the long hall up to the Seed Chamber."""
    g=frame('O','O')
    rect(g,11,18,10,8,'_');put(g,16,25,'z')     # arrival room
    rect(g,15,10,2,9,'_')                       # the long hall
    rect(g,5,2,22,9,'_')                        # the Seed Chamber
    for x in (7,11,20,24):put(g,x,4,'P');put(g,x,8,'P')
    rect(g,2,13,7,5,'_');rect(g,8,14,7,2,'_')   # west room
    rect(g,23,13,7,5,'_');rect(g,17,14,6,2,'_') # east room
    return rows(g)
