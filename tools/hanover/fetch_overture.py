"""Building footprints from Overture (OSM + Microsoft ML) for the farms OSM lacks."""
import duckdb, requests, re, json
from geo import *
rel = sorted(re.findall(r'<Prefix>release/([^/]+)/</Prefix>', requests.get('https://overturemaps-us-west-2.s3.amazonaws.com/?prefix=release/&delimiter=/', timeout=30).text))[-1]; print(rel, flush=True)
a, b = w2ll(-HALF, HALF), w2ll(HALF, -HALF)
c = duckdb.connect(); c.execute("install httpfs;load httpfs;install spatial;load spatial;set s3_region='us-west-2';")
q = c.execute(f"select id, ST_AsGeoJSON(geometry), height, num_floors, class, sources[1].dataset from read_parquet('s3://overturemaps-us-west-2/release/{rel}/theme=buildings/type=building/*', hive_partitioning=1) where bbox.xmin between {a[0]-.01} and {b[0]+.01} and bbox.ymin between {a[1]-.01} and {b[1]+.01}").fetchall()
json.dump([dict(id=r[0], g=json.loads(r[1]), h=r[2], f=r[3], c=r[4], s=r[5]) for r in q], open(f'{RAW}/overture.json', 'w'))
from collections import Counter; print(len(q), Counter(r[5] for r in q))
