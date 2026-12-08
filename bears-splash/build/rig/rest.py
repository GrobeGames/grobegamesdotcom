import sys, json, numpy as np
from PIL import Image
P = sys.argv[1]; skip = sys.argv[3].split(',') if len(sys.argv) > 3 else []
man = json.load(open(P + '/rig.json'))
W, H = man['canvas']
out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
for p in man['parts']:
    if p.get('mask') or any(p['name'].startswith(s) or p['name'].endswith(s) for s in skip if s): continue
    out.alpha_composite(Image.open(f"{P}/{p['name']}.png"), (p['x'], p['y']))
out.save(sys.argv[2])
