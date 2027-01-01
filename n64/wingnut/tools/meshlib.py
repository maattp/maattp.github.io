"""Mesh container shared by the car and track generators.

A mesh is a list of parts (one per material); each part is a list of RSP-sized
batches: <= MAXV vertices plus triangle strips that fit in the free end of the
Tiny3D vertex cache. Everything is big endian and pointer-free, so the game
loads the file with one DMA and only patches the index buffers.
"""
import struct
import numpy as np

MAXV = 58                      # vertices per batch
MAXI = ((70 - MAXV) * 36 - 24) // 2   # strip indices that fit after them


def pack_normal(n):
    l = (n[0]**2 + n[1]**2 + n[2]**2) ** .5 or 1
    c = lambda v, m, lo, hi: max(lo, min(hi, int(round(v / l * m))))
    x, y, z = c(n[0], 15.5, -16, 15), c(n[1], 31.5, -32, 31), c(n[2], 15.5, -16, 15)
    return ((x & 31) << 11) | ((y & 63) << 5) | (z & 31)


def s16(v):
    return max(-32768, min(32767, int(round(v))))


def u8(v):
    return max(0, min(255, int(round(v))))


class Part:
    """Triangles of one material. Vertices are (pos3, uv2 in texels, rgba, normal3)."""

    def __init__(self, mat):
        self.mat = mat
        self.verts, self.index, self.tris = [], {}, []

    def v(self, p, uv=(0, 0), c=(255, 255, 255, 255), n=(0, 1, 0)):
        key = (s16(p[0]), s16(p[1]), s16(p[2]), s16(uv[0] * 32), s16(uv[1] * 32),
               u8(c[0]), u8(c[1]), u8(c[2]), u8(c[3]), pack_normal(n))
        i = self.index.get(key)
        if i is None:
            i = self.index[key] = len(self.verts)
            self.verts.append(key)
        return i

    def tri(self, a, b, c):
        va, vb, vc = self.verts[a][:3], self.verts[b][:3], self.verts[c][:3]
        if len({va, vb, vc}) == 3:
            self.tris.append((a, b, c))

    def quad(self, a, b, c, d):
        self.tri(a, b, c)
        self.tri(a, c, d)


def stripify(tris):
    """Greedy strips; returns a flat list with bit 15 marking restarts."""
    edges = {}
    for t, (a, b, c) in enumerate(tris):
        for e in ((a, b), (b, c), (c, a)):
            edges.setdefault(e, []).append(t)
    used = [False] * len(tris)

    def walk(t, rot, commit):
        a, b, c = tris[t]
        s = [(a, b, c), (b, c, a), (c, a, b)][rot]
        s = list(s)
        seen = {t}
        while True:
            n = len(s)
            # next triangle must contain the last edge in the direction that keeps winding
            e = (s[-1], s[-2]) if n % 2 == 1 else (s[-2], s[-1])
            nxt = next((k for k in edges.get(e, ()) if not used[k] and k not in seen), None)
            if nxt is None:
                break
            o = [v for v in tris[nxt] if v not in e]
            if len(o) != 1:
                break
            s.append(o[0])
            seen.add(nxt)
        if commit:
            for k in seen:
                used[k] = True
        return s

    out = []
    for t in range(len(tris)):
        if used[t]:
            continue
        best = max(range(3), key=lambda r: len(walk(t, r, False)))
        out.append(walk(t, best, True))
    return out


def batches(part):
    """Split a part into (vertices, [index buffers])."""
    res = []
    cur, local = [], {}

    def flush():
        if not cur:
            return
        inv = [None] * len(local)
        for g, l in local.items():
            inv[l] = part.verts[g]
        strips = stripify([tuple(local[i] for i in t) for t in cur])
        bufs, buf = [], []
        for s in strips:
            while True:
                room = MAXI - len(buf)
                if len(s) <= room:
                    buf += [s[0] | 0x8000 if buf else s[0]] + s[1:]
                    break
                if room >= 12:                # cut long strips on an even boundary
                    k = room & ~1
                    buf += [s[0] | 0x8000 if buf else s[0]] + s[1:k]
                    s = s[k - 2:]
                bufs.append(buf)
                buf = []
        if buf:
            bufs.append(buf)
        res.append((inv, bufs))
        cur.clear()
        local.clear()

    for t in part.tris:
        new = [i for i in t if i not in local]
        if len(local) + len(new) > MAXV:
            flush()
            new = list(t)
        for i in new:
            local.setdefault(i, len(local))
        cur.append(t)
    flush()
    return res


class Blob:
    """Accumulates vertex/index data and the part tables that point at it."""

    def __init__(self):
        self.data = bytearray()
        self.tris = 0
        self.nverts = 0

    def align(self, n=8):
        while len(self.data) % n:
            self.data.append(0)

    def add(self, b, n=8):
        self.align(n)
        o = len(self.data)
        self.data += b
        return o

    def part(self, part):
        """-> (mat, nbatches, table offset). Offsets are relative to the blob."""
        tab = b''
        n = 0
        for verts, bufs in batches(part):
            self.nverts += len(verts)
            vs = list(verts)
            if len(vs) & 1:
                vs.append(vs[-1])
            vb = b''
            for i in range(0, len(vs), 2):
                a, b = vs[i], vs[i + 1]
                vb += struct.pack('>3hH3hH4B4B2h2h', *a[:3], a[9], *b[:3], b[9],
                                  *a[5:9], *b[5:9], *a[3:5], *b[3:5])
            vo = self.add(vb, 16)
            for k, buf in enumerate(bufs):
                io = self.add(struct.pack('>%dH' % len(buf), *buf), 8)
                last = k == len(bufs) - 1
                tab += struct.pack('>IIBBHI', vo, io, len(vs) if k == 0 else 0, last, len(buf), 0)
                n += 1
        self.tris += len(part.tris)
        return part.mat, n, self.add(tab, 8)
