"""Finner gamle bilder fra Vesterålen i Nasjonalbiblioteket. Bare bilder som er falt i det fri og åpne for alle. Lager bilder.json og kontaktark til gjennomsyn."""
import io, json, re, time, urllib.request, urllib.parse, collections
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageStat, ImageFilter
UA = {'User-Agent': 'BestemorMeny/1.0 (https://github.com/nacalai/bestemor-meny)'}
def last(u):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r: return r.read()
        except Exception as e: feil = e; time.sleep(2 * (i + 1))
    print('feil', u, feil); return None
SOK = ['sortland', 'sortlandssundet', 'sigerfjord', 'jennestad', 'stokmarknes', 'melbu', 'hadsel', 'andenes', 'bleik andøya', 'risøyhamn', 'dverberg', 'myre øksnes', 'nyksund', 'tinden øksnes', 'bø vesterålen', 'straumsjøen', 'vesterålen', 'trollfjorden', 'raftsundet', 'hurtigruten', 'harstad', 'svolvær', 'lødingen']
funn = {}
for q in SOK:
    for side in range(14):
        d = last(f'https://api.nb.no/catalog/v1/items?q={urllib.parse.quote(q)}&filter=mediatype:bilder&size=100&page={side}')
        if not d: break
        o = json.loads(d); it = o.get('_embedded', {}).get('items', [])
        for x in it:
            a, m = x.get('accessInfo', {}), x['metadata']; urn = m.get('identifiers', {}).get('urn', '')
            if not a.get('isPublicDomain') or a.get('accessAllowedFrom') != 'EVERYWHERE' or not urn: continue
            sted = [s for s in m.get('geographic', {}).get('placeString', '').split(';') if s]; tid = m.get('dateCreated') or m.get('originInfo', {}).get('issued') or ''
            aar = re.match(r'(1[89]\d\d)', tid); t = re.sub(r'\s+', ' ', m.get('title', '')).strip(' .')
            if sted and not {'Nordland', 'Troms', 'Harstad'} & set(sted): continue
            funn.setdefault(urn, dict(u=urn.replace('URN:NBN:no-nb_digifoto_', ''), q=q, t=t, s=sted, a=int(aar[1]) if aar else 0, f=[c for c in m.get('creators', []) if 'Flyveselskap' not in c][:1], fly='flyfoto' in t.lower()))
        if len(it) < 100: break
        time.sleep(.2)
print(len(funn), collections.Counter(v['q'] for v in funn.values()))
def kant(im):
    """Finner selve bildet inni den svarte eller hvite rammen rundt negativet."""
    g = im.convert('L').filter(ImageFilter.MedianFilter(3)); w, h = g.size; p = g.load()
    def jevn(v): s = sorted(v); return s[len(s) * 85 // 100] < 38 or s[len(s) * 15 // 100] > 236
    l, r, o, n = 0, w - 1, 0, h - 1
    for _ in range(2):
        while l < w * .2 and jevn([p[l, y] for y in range(o, n, 6)]): l += 2
        while r > w * .8 and jevn([p[r, y] for y in range(o, n, 6)]): r -= 2
        while o < h * .2 and jevn([p[x, o] for x in range(l, r, 6)]): o += 2
        while n > h * .8 and jevn([p[x, n] for x in range(l, r, 6)]): n -= 2
    m = int(w * .012); return l + m, o + m, r - m, n - m
def se(v):
    d = last(f"https://www.nb.no/services/image/resolver/URN:NBN:no-nb_digifoto_{v['u']}/full/600,/0/native.jpg")
    if not d: return None
    try: im = Image.open(io.BytesIO(d)).convert('RGB')
    except Exception: return None
    b = kant(im); c = im.crop(b); w, h = c.size
    if w < 300 or h < 200 or w / h < .95 or w / h > 2.1: return None
    g = c.convert('L'); st = ImageStat.Stat(g); skarp = ImageStat.Stat(g.filter(ImageFilter.FIND_EDGES)).mean[0]
    if st.stddev[0] < 30 or not 45 < st.mean[0] < 215 or skarp < 5: return None
    s = g.resize((9, 8)); px = list(s.getdata()); v['h'] = sum((px[r * 9 + k] > px[r * 9 + k + 1]) << (r * 8 + k) for r in range(8) for k in range(8))
    v['b'] = [round(b[0] / im.width, 3), round(b[1] / im.height, 3), round(b[2] / im.width, 3), round(b[3] / im.height, 3)]; v['p'] = round(st.stddev[0] / 10 + min(skarp, 25) / 5, 2); v['im'] = c.resize((240, int(240 * h / w))); return v
alle = list(funn.values()); fly = [v for v in alle if v['fly']]; import random; random.seed(1); random.shuffle(fly); bakke = [v for v in alle if not v['fly']]; print('bakke', len(bakke), 'fly', len(fly))
kval = bakke[:2600] + fly[:350]; gode = []
with ThreadPoolExecutor(6) as e:
    for v in e.map(se, kval):
        if v and all(bin(v['h'] ^ x['h']).count('1') > 7 for x in gode): gode.append(v)
print('gode', len(gode), collections.Counter(v['q'] for v in gode))
import os; os.makedirs('ut', exist_ok=True); PR = 60
for n in range(0, len(gode), PR):
    ark = Image.new('RGB', (10 * 200, 6 * 160), 'white'); t = ImageDraw.Draw(ark)
    for i, v in enumerate(gode[n:n + PR]): im = v['im'].copy(); im.thumbnail((194, 138)); x, y = i % 10 * 200, i // 10 * 160; ark.paste(im, (x + 2, y + 2)); t.text((x + 4, y + 143), f"{n + i} {v['a'] or ''} {v['t'][:22]}", fill='black')
    ark.save(f'ut/ark{n // PR:02d}.jpg', quality=72)
for v in gode: v.pop('im'); v.pop('h')
json.dump(gode, open('ut/bilder.json', 'w'), ensure_ascii=False, separators=(',', ':'))
