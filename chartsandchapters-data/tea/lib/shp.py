"""Minimal readers for ESRI shapefile polylines/polygons and dBASE attribute tables (no dependencies)."""
import struct


def read_dbf(path):
    with open(path, 'rb') as f:
        data = f.read()
    n, hlen, rlen = struct.unpack('<IHH', data[4:12])
    fields, pos = [], 32
    while data[pos] != 0x0D:
        name = data[pos:pos + 11].split(b'\0')[0].decode('latin-1')
        ftype, flen = chr(data[pos + 11]), data[pos + 16]
        fields.append((name, ftype, flen))
        pos += 32
    rows, off = [], hlen
    for _ in range(n):
        rec, p = data[off:off + rlen], 1
        row = {}
        for name, ftype, flen in fields:
            row[name] = rec[p:p + flen].replace(b'\0', b' ').decode('utf-8', 'replace').strip()
            p += flen
        rows.append(row)
        off += rlen
    return rows


def read_shp_parts(path):
    """Return a list of records; each record is a list of parts; each part a list of (lon, lat)."""
    with open(path, 'rb') as f:
        data = f.read()
    pos, out = 100, []
    while pos < len(data):
        _, clen = struct.unpack('>II', data[pos:pos + 8])
        rec = data[pos + 8:pos + 8 + clen * 2]
        pos += 8 + clen * 2
        stype = struct.unpack('<i', rec[:4])[0]
        if stype not in (3, 5):
            out.append([])
            continue
        nparts, npts = struct.unpack('<ii', rec[36:44])
        parts = list(struct.unpack('<%di' % nparts, rec[44:44 + 4 * nparts])) + [npts]
        p0 = 44 + 4 * nparts
        pts = struct.unpack('<%dd' % (2 * npts), rec[p0:p0 + 16 * npts])
        xy = list(zip(pts[0::2], pts[1::2]))
        out.append([xy[parts[i]:parts[i + 1]] for i in range(nparts)])
    return out
