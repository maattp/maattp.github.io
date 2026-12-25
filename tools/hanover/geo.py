"""Shared frame for the Hanover import.

World frame: metres, x east, z SOUTH, origin at ORIGIN (UTM 17N, NAD83(CSRS)).
The map runs from -WEST (west) to EAST in x and from -HALF (north) to SOUTH in z; rasters start in the north-west corner
and have (WEST + EAST) / cell columns and SIZEZ / cell rows. The first map was the square of side SIZE round the origin; the strip south of z = HALF was added later (south.py), the one east of x = HALF after that (east.py), the one west of x = -HALF last (west.py).
"""
from datadir import DATA
import os
from pyproj import Transformer
CRS = 'EPSG:2958'
LAT0, LON0 = 44.1517, -81.0286           # 10th Street, downtown Hanover
_f = Transformer.from_crs('EPSG:4326', CRS, always_xy=True)
_i = Transformer.from_crs(CRS, 'EPSG:4326', always_xy=True)
_e, _n = _f.transform(LON0, LAT0)
E0, N0 = round(_e), round(_n)
HALF = 11264                              # 22 tiles of 1024 m
SIZE = 2 * HALF
SOUTH = 14336                             # the south edge: 3 tiles further out than the others
SIZEZ = HALF + SOUTH
EAST = 19456                              # the east edge: 8 tiles further out, with Durham
SIZEX = HALF + EAST
WEST = 16384                              # the west edge, x = -WEST: 5 tiles further out than the first map, with Formosa (west.py). SIZEX does not count them
BOUNDS = (E0 - HALF, N0 - HALF, E0 + HALF, N0 + HALF)
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(DATA, 'raw')
APP = os.path.join(HERE, '..', '..', 'apps', 'hanover')
OUT = os.path.join(APP, 'data')
MID = os.path.join(DATA, 'mid')
SHIFT = SIZEZ - SIZE                      # 3072 m
# The old builders know only squares round an origin. FRAME moves and sizes that square, and they cover a strip without knowing about it (south.py, east.py join the results). A point of the frame lies at its own x, z + MOVE on the map
FRAME = os.environ.get('FRAME', ''); MOVE = {'': (0, 0), 'south': (0, SHIFT), 'east': (6656, 1536), 'west': (-3584, 1536)}[FRAME]
if FRAME:
    if FRAME in ('east', 'west'): HALF = 12800; SIZE = 2 * HALF
    E0 += MOVE[0]; N0 -= MOVE[1]; BOUNDS = (E0 - HALF, N0 - HALF, E0 + HALF, N0 + HALF); RAW, OUT, MID = (os.path.join(DATA, FRAME, d) for d in ('raw', 'out', 'mid'))

def ll2w(lon, lat):
    e, n = _f.transform(lon, lat)
    return e - E0, N0 - n

def w2ll(x, z):
    return _i.transform(x + E0, N0 - z)
