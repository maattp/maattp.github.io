"""Shared frame for the Hanover import.

World frame: metres, x east, z SOUTH, origin at ORIGIN (UTM 17N, NAD83(CSRS)).
The map is a square of side SIZE centred on the origin; it contains the 10 km circle.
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
BOUNDS = (E0 - HALF, N0 - HALF, E0 + HALF, N0 + HALF)
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, 'data', 'raw')
APP = os.path.join(HERE, '..', '..', 'apps', 'hanover')
OUT = os.path.join(APP, 'data')

def ll2w(lon, lat):
    e, n = _f.transform(lon, lat)
    return e - E0, N0 - n

def w2ll(x, z):
    return _i.transform(x + E0, N0 - z)
