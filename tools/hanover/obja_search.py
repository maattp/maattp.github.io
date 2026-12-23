"""Search Objaverse (Sketchfab CC models) annotations by name. Streams metadata shards, keeps only hits."""
from datadir import DATA
import requests, gzip, json, re
from concurrent.futures import ThreadPoolExecutor
from geo import *
B = 'https://huggingface.co/datasets/allenai/objaverse/resolve/main/'
R = re.compile(r'\b(pickup|f-?150|silverado|sierra|dodge ram|ram 1500|sedan|civic|corolla|camry|suv|cr-?v|rav4|equinox|escape|explorer|minivan|caravan|odyssey|cessna|172|piper|school ?bus|tractor|john deere|combine|semi[- ]?truck|peterbilt|kenworth|freightliner|big rig|mustang|jeep|wrangler|tesla|hatchback|golf|subaru|impala|crown vic\w*|police car|ambulance|fire ?truck|motorcycle|harley|dump truck|delivery van|cargo van|transit|sprinter|quad ?bike|atv|farm|barn|silo)\b', re.I)
def shard(i):
    p = f'metadata/{i // 1000:03d}-{i % 1000:03d}.json.gz'
    for _ in range(3):
        try:
            d = json.loads(gzip.decompress(requests.get(B + p, timeout=60).content)); break
        except Exception as e: d = {}; err = e
    out = []
    for u, m in d.items():
        t = m.get('name', '')
        if R.search(t):
            f = m.get('faceCount') or 0
            out.append(dict(uid=u, name=t, faces=f, likes=m.get('likeCount'), views=m.get('viewCount'), lic=m.get('license'), user=(m.get('user') or {}).get('username'), tex=(m.get('archives') or {}).get('glb', {}).get('textureCount'), size=(m.get('archives') or {}).get('glb', {}).get('size'), url=m.get('viewerUrl'), thumb=((m.get('thumbnails') or {}).get('images') or [{}])[0].get('url')))
    return out
with ThreadPoolExecutor(12) as p: hits = sum(p.map(shard, range(160)), [])
json.dump(hits, open(f'{DATA}/obja/hits.json', 'w')); print(len(hits), 'hits')
