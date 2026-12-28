"""Lager nrk.tsv: alt som kan ses på NRK TV, og podkastene, så nettbrettet kan foreslå mens hun skriver. Åpne data fra NRK, ingen nøkler."""
import json, re, math, time, urllib.request, collections
API = 'https://psapi.nrk.no'
def hent(sti):
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + sti, headers={'User-Agent': 'BestemorMeny/1.0 (https://github.com/nacalai/bestemor-meny)'}), timeout=60) as r: return r.read().decode()
        except Exception as e: print(sti, e); time.sleep(5 * (i + 1))
    raise SystemExit('NRK svarte ikke: ' + sti)
STYGT = re.compile(r'(?i)\b(sex|porno|voldtekt|seriemorder|onani|orgasme|dildo)')
def ren(s): return re.sub(r'\s+', ' ', s or '').strip()
framme = collections.Counter()
for s in json.loads(hent('/tv/pages'))['pageListItems']:
    for i in set(re.findall(r'"([A-Za-z0-9_-]{4,})"', hent('/tv/pages/' + s['id']))): framme[i] += 1
    time.sleep(.3)
rader, typer = {}, collections.Counter()
for medium in ('tv', 'radio'):
    for b in json.loads(hent(f'/medium/{medium}/letters')):
        for x in json.loads(hent(f'/medium/{medium}/letters/' + urllib.request.quote(b['id'].lower()) + '/indexelements')):
            typer[medium, x.get('type')] += 1; t, i = ren(x.get('title')).strip('"'), x.get('id')
            slag = {('tv', 'series'): 'serie', ('tv', 'programme'): 'program', ('radio', 'series'): 'podkast'}.get((medium, x.get('type')))
            if not slag or not i or len(t) < 2 or not x.get('hasOndemandRights', True) or STYGT.search(t) or t.startswith('TRAILER'): continue
            if medium == 'radio': i = 's~' + i  # gammel radioserie, ikke podkast
            om = ren(x.get('description')); om = om if len(om) <= 110 else om[:107].rsplit(' ', 1)[0] + ' …'
            w = sorted((x.get('image') or {}).get('webImages') or [], key=lambda w: w['pixelWidth']); bilde = next((v['imageUrl'] for v in w if v['pixelWidth'] >= 300), '').replace('https://gfx.nrk.no/', '')
            les = {'serie': 4.0, 'program': 3.0, 'podkast': 2.9}[slag] + (1.2 + .3 * min(4, framme[i]) if framme[i] else 0) - (1.5 if re.search(r'(?i)tegnspr|synstolk', t) else 0)
            rader[slag, i] = '\t'.join((t.replace('\t', ' '), om, bilde, f'{les:.2f}', '', slag, i))
        time.sleep(.3)
# Podkastene står ikke i bokstavlista. De finnes på sidene i NRK Radio.
pod = collections.Counter()
for s in json.loads(hent('/radio/pages'))['pages']:
    for i in set(re.findall(r'/podcasts?/([A-Za-z0-9_-]+)', hent('/radio/pages/' + s['id']))): pod[i] += 1
    time.sleep(.2)
for i, n in pod.items():
    try: x = json.load(urllib.request.urlopen(urllib.request.Request(API + '/radio/catalog/podcast/' + i, headers={'User-Agent': 'BestemorMeny/1.0'}), timeout=30))['series']
    except Exception as e: print('podkast', i, e); continue
    t, om = ren(x['titles'].get('title')), ren(x['titles'].get('subtitle')); w = sorted(x.get('image') or [], key=lambda w: w['width']); bilde = next((v['url'] for v in w if v['width'] >= 300), '').replace('https://gfx.nrk.no/', '')
    if len(t) > 1 and not STYGT.search(t): rader['podkast', i] = '\t'.join((t, om[:110], bilde, f'{3.6 + .3 * min(4, n):.2f}', '', 'podkast', i))
    time.sleep(.15)
print('podkaster', len(pod)); print(typer, len(rader), 'framhevet', len(framme))
if len(rader) < 5000: raise SystemExit('For få programmer, beholder den gamle lista')
open('nrk.tsv', 'w', encoding='utf-8').write('\n'.join(rader.values()) + '\n')
