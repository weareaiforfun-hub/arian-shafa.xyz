"""Tiny JSON-stat 2.0 reader for Eurostat API responses."""
import json


def read(path):
    d = json.load(open(path))
    ids, size = d['id'], d['size']
    inv = {k: {i: v for v, i in d['dimension'][k]['category']['index'].items()} for k in ids}
    out = {}
    for flat, v in d['value'].items():
        flat = int(flat)
        coords = []
        for s in reversed(size):
            coords.append(flat % s)
            flat //= s
        coords.reverse()
        out[tuple(inv[k][coords[i]] for i, k in enumerate(ids))] = v
    return ids, out, d


if __name__ == '__main__':
    import sys
    ids, out, d = read(sys.argv[1])
    print(ids, len(out))
