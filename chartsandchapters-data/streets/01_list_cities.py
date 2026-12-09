"""Parse the EqualStreetNames README city table into cities.json (name, flag-country, repo, website)."""
import json, re, sys
src, out = sys.argv[1], sys.argv[2]
FLAG = {}
def flag_to_iso(f):
    pts = [ord(c) - 0x1F1E6 + 65 for c in f if 0x1F1E6 <= ord(c) <= 0x1F1FF]
    return ''.join(chr(p) for p in pts)
rows = []
for line in open(src, encoding='utf-8'):
    if not line.startswith('|') or 'github.com/EqualStreetNames/equalstreetnames-' not in line:
        continue
    cells = [c.strip() for c in line.strip().strip('|').split('|')]
    m = re.match(r'(\S+)\s+\[([^\]]+)\]\(([^)]*)\)', cells[0])
    repo = re.search(r'github\.com/EqualStreetNames/(equalstreetnames-[A-Za-z0-9_.-]+)', cells[1]).group(1)
    rows.append({'flag_iso': flag_to_iso(m.group(1)), 'city': m.group(2), 'site': m.group(3), 'repo': repo})
json.dump(rows, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(rows), 'cities')
