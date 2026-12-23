"""Adds Claude's suggestion to the records the two screeners did not settle. Sabian decides."""
import csv, json, sys, os, time, re, urllib.request, urllib.parse, collections
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding='utf-8')
S = lambda t: set(t.split())
KEEP = S('505 225 304 307 363 338 423 277 769 875 614 744 958 667 906 158 295 309 676 1439 1462 1490 1680 1705 1831 1845 630 564 570 1240 1164 1101 1108 1184 1686 1645 1725 1515 1638 1482 91 397')
MACHINE = S('280 229 366 396 264 253 180 341 265 299 276 545 135 61 413')          # one machine or setup compared with measurement
NOABS_DROP = S('485 487 435 390 374 411 563 580 576 594 625 629 637 647 649 831 1016 1167 595 1221 513 471 1494 204 262 275')
A = list(csv.DictReader(open('screening_result.csv', encoding='utf-8-sig')))
D = [r for r in A if r['status'] == 'decide']
look = [r for r in D if not r['abstract'] and r['n'] not in NOABS_DROP]
cache = 'exports/found_abstracts.json'; F = json.load(open(cache, encoding='utf-8')) if os.path.exists(cache) else {}
def get(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'literature-screening-script'}), timeout=20))
def one(r):
    d = r['doi'].lower().replace('https://doi.org/', '')
    if not d or F.get(r['n']): return
    for name, url, pick in (('crossref', 'https://api.crossref.org/works/' + urllib.parse.quote(d), lambda j: j['message'].get('abstract')),
                            ('europepmc', 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&resultType=core&query=' + urllib.parse.quote(f'DOI:"{d}"'), lambda j: next((x.get('abstractText') for x in j['resultList']['result']), None))):
        try:
            t = pick(get(url))
            if t: F[r['n']] = dict(source=name, text=re.sub(r'<[^>]+>', ' ', t).strip()); return
        except Exception as e: err[name + ' ' + str(e)[:40]] += 1
err = collections.Counter()
with ThreadPoolExecutor(3) as ex: list(ex.map(one, look))
json.dump(F, open(cache, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for r in D:
    n = r['n']
    if n in KEEP: s, w = 'keep', 'fits the rules'
    elif n in MACHINE: s, w = 'drop', 'checks one machine or setup, not the dose code itself'
    elif not r['abstract'] and n not in NOABS_DROP: s, w = ('drop', 'does not fit the rules closely enough') if n in F else ('get abstract', 'title could fit but no abstract found')
    elif not r['abstract']: s, w = 'drop', 'no abstract and title does not fit well enough'
    else: s, w = 'drop', 'does not fit the rules closely enough'
    r['suggestion'], r['why'] = s, w
    if n in F: r['abstract'] = F[n]['text']
with open('to_decide.csv', 'w', encoding='utf-8-sig', newline='') as f:
    c = ['n', 'question', 'suggestion', 'why', 'year', 'title', 'A', 'B', 'reason_A', 'reason_B', 'type', 'doi', 'oa', 'abstract']
    w = csv.DictWriter(f, c, extrasaction='ignore'); w.writeheader(); w.writerows(sorted(D, key=lambda r: (r['suggestion'], r['question'])))
print(len(D), collections.Counter(r['suggestion'] for r in D)); print('looked up', len(look), 'errors', dict(err))
have = {r['n'] for r in D}; print('ids not in list', (KEEP | MACHINE | NOABS_DROP) - have)
for r in D:
    if r['suggestion'] == 'read': print('\n##', r['n'], r['question'], r['title'][:110], '\n', r['abstract'][:420])
import random
drops = sorted((r for r in A if r['status'] == 'drop'), key=lambda r: int(r['n']))
pick = random.Random(20261223).sample(drops, round(len(drops) * .1))
with open('drop_check_10pct.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, ['n', 'year', 'title', 'reason_A', 'reason_B', 'type', 'doi', 'abstract'], extrasaction='ignore'); w.writeheader(); w.writerows(pick)
print('random check', len(pick)); [print(r['n'], r['title'][:88], '|', r['reason_A'][:38]) for r in pick]
print('\nSTILL NO ABSTRACT')
