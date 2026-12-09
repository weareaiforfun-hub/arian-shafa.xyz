#!/usr/bin/env python3
"""List or extract single members of a remote ZIP file with HTTP range requests (via curl).

Lets us pull a few small netCDF files out of the 0.9-9 GB AR6 zips on Zenodo without
downloading the whole archive.

  python3 -I zipremote.py list URL [FILTER]        -> name, compressed size, size
  python3 -I zipremote.py get URL MEMBER OUTFILE   -> extract one member
"""
import struct
import subprocess
import sys
import zlib
import json
import os

CACHE = os.environ.get('ZIPREMOTE_CACHE', '')


def rng(url, start, end):
    """Bytes [start, end] inclusive."""
    out = subprocess.run(['curl', '-sSfL', '--retry', '4', '-r', f'{start}-{end}', url], check=True, capture_output=True).stdout
    if len(out) != end - start + 1:
        raise IOError(f'short read {len(out)} != {end - start + 1}')
    return out


def size_of(url):
    hdr = subprocess.run(['curl', '-sSfL', '-r', '0-0', '-D', '-', '-o', '/dev/null', url], check=True, capture_output=True, text=True).stdout
    for line in hdr.splitlines():
        if line.lower().startswith('content-range:'):
            return int(line.split('/')[-1])
    raise IOError('no content-range')


def central_directory(url):
    if CACHE and os.path.exists(CACHE):
        return json.load(open(CACHE))
    total = size_of(url)
    tail_len = min(total, 1 << 17)
    tail = rng(url, total - tail_len, total - 1)
    i = tail.rfind(b'PK\x05\x06')
    if i < 0:
        raise IOError('no EOCD')
    (_, _, _, _, n, cd_size, cd_off, _) = struct.unpack('<IHHHHIIH', tail[i:i + 22])
    j = tail.rfind(b'PK\x06\x07', 0, i)
    if j >= 0:  # ZIP64 locator
        (_, _, z64_off, _) = struct.unpack('<IIQI', tail[j:j + 20])
        z = rng(url, z64_off, z64_off + 55)
        (_, _, _, _, _, _, n, _, cd_size, cd_off) = struct.unpack('<IQHHIIQQQQ', z)
    cd = rng(url, cd_off, cd_off + cd_size - 1)
    entries = []
    p = 0
    while p < len(cd) and cd[p:p + 4] == b'PK\x01\x02':
        (_, _, _, _, method, _, _, crc, csize, usize, nlen, xlen, clen, _, _, _, loff) = struct.unpack('<IHHHHHHIIIHHHHHII', cd[p:p + 46])
        name = cd[p + 46:p + 46 + nlen].decode('utf-8', 'replace')
        extra = cd[p + 46 + nlen:p + 46 + nlen + xlen]
        q = 0
        while q + 4 <= len(extra):
            hid, hl = struct.unpack('<HH', extra[q:q + 4])
            body = extra[q + 4:q + 4 + hl]
            if hid == 1:
                k = 0
                if usize == 0xFFFFFFFF:
                    usize = struct.unpack('<Q', body[k:k + 8])[0]; k += 8
                if csize == 0xFFFFFFFF:
                    csize = struct.unpack('<Q', body[k:k + 8])[0]; k += 8
                if loff == 0xFFFFFFFF:
                    loff = struct.unpack('<Q', body[k:k + 8])[0]; k += 8
            q += 4 + hl
        entries.append({'name': name, 'method': method, 'csize': csize, 'usize': usize, 'off': loff, 'crc': crc})
        p += 46 + nlen + xlen + clen
    if CACHE:
        json.dump(entries, open(CACHE, 'w'))
    return entries


def extract(url, entry, outfile):
    h = rng(url, entry['off'], entry['off'] + 29)
    (_, _, _, method, _, _, _, _, _, nlen, xlen) = struct.unpack('<IHHHHHIIIHH', h)
    start = entry['off'] + 30 + nlen + xlen
    data = rng(url, start, start + entry['csize'] - 1) if entry['csize'] else b''
    if method == 8:
        data = zlib.decompressobj(-15).decompress(data)
    elif method != 0:
        raise IOError(f'unsupported method {method}')
    if zlib.crc32(data) & 0xFFFFFFFF != entry['crc']:
        raise IOError('CRC mismatch')
    with open(outfile, 'wb') as f:
        f.write(data)
    return len(data)


if __name__ == '__main__':
    cmd, url = sys.argv[1], sys.argv[2]
    cd = central_directory(url)
    if cmd == 'list':
        flt = sys.argv[3] if len(sys.argv) > 3 else ''
        for e in cd:
            if flt in e['name']:
                print(e['name'], e['csize'], e['usize'], sep='\t')
    elif cmd == 'get':
        e = next(x for x in cd if x['name'] == sys.argv[3])
        print(extract(url, e, sys.argv[4]), 'bytes ->', sys.argv[4])
