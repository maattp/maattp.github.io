"""Shared frame for the Hanover import.

World frame: metres, x east, z SOUTH, origin at ORIGIN (UTM 17N, NAD83(CSRS)).
The map runs from -HALF to HALF in x and from -HALF (north) to SOUTH in z; rasters start in the north-west corner
and have SIZE / cell columns and SIZEZ / cell rows. The strip south of z = HALF was added later (south.py).
"""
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
BOUNDS = (E0 - HALF, N0 - HALF, E0 + HALF, N0 + HALF)
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, 'data', 'raw')
APP = os.path.join(HERE, '..', '..', 'apps', 'hanover')
OUT = os.path.join(APP, 'data')
MID = os.path.join(HERE, 'data', 'mid')
SHIFT = SIZEZ - SIZE                      # 3072 m
if os.environ.get('FRAME') == 'south':    # the same square moved SHIFT metres south: every builder then covers the strip without knowing about it (south.py joins the results). Here z = true z - SHIFT
    N0 -= SHIFT; BOUNDS = (E0 - HALF, N0 - HALF, E0 + HALF, N0 + HALF); RAW, OUT, MID = (os.path.join(HERE, 'data', 'south', d) for d in ('raw', 'out', 'mid'))

def ll2w(lon, lat):
    e, n = _f.transform(lon, lat)
    return e - E0, N0 - n

def w2ll(x, z):
    return _i.transform(x + E0, N0 - z)
