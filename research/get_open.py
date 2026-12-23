"""python get_open.py R3 R4 B6 R2 : downloads the open papers of these questions, checks the title, saves the text. Can be stopped and started again.
One request at a time per website. A website that refuses scripts (401, 403, 429) three times is left alone. Results: open_downloads.csv"""
import csv, json, os, re, shutil, subprocess, sys, tempfile, threading, time, html, unicodedata, urllib.parse, urllib.request, urllib.error, collections
from concurrent.futures import ThreadPoolExecutor
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding='utf-8')
TXT = 'prisma/fulltext/text/'; LOG = 'open_downloads.csv'; UA = {'User-Agent': 'research-reader/1.0'}
R = [x for x in csv.DictReader(open('reading_list.csv', encoding='utf-8-sig')) if x['status'] == 'open' and x['document'] in sys.argv[1:]]
R.sort(key=lambda x: (sys.argv.index(x['document']), x['id']))
done = {x['id']: x for x in csv.DictReader(open(LOG, encoding='utf-8-sig'))} if os.path.exists(LOG) else {}
R = [x for x in R if done.get(x['id'], {}).get('result') != 'ok']
lock = threading.Lock(); hosts = collections.defaultdict(threading.Lock); last = {}; refused = collections.Counter()
def get(u, t=20):
    h = urllib.parse.urlparse(u).netloc
    with lock: L = hosts[h]
    with L:
        if refused[h] >= 3: raise RuntimeError(h + ' refuses scripts, skipped')
        w = (3.2 if 'arxiv.org' in h else 1.0) - (time.time() - last.get(h, 0))
        if w > 0: time.sleep(w)
        try:
            b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t).read(60_000_000); refused[h] = 0; return b
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429): refused[h] += 1
            raise RuntimeError(f'{h} {e.code}')
        except Exception as e: raise RuntimeError(f'{h} {str(e)[:60]}')
        finally: last[h] = time.time()
norm = lambda s: re.findall(r'[a-z0-9]{3,}', unicodedata.normalize('NFKD', html.unescape(s)).lower())
def title_ok(title, text):
    a = set(norm(title)); b = ' '.join(text.split())[:9000]; s = set(norm(b)); j = re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', b).lower())
    return sum(w in s or w in j for w in a) / max(1, len(a)) >= .8
def totext(b, kind):
    if kind == 'pdf':
        d = tempfile.mkdtemp(); p = os.path.join(d, 'a.pdf')   # this pdftotext can't read from memory
        try:
            open(p, 'wb').write(b); r = subprocess.run(['pdftotext', '-enc', 'UTF-8', p, '-'], capture_output=True, timeout=90); return r.stdout.decode('utf-8', 'replace')
        finally: shutil.rmtree(d, ignore_errors=True)
    if kind == 'xml':
        t = b.decode('utf-8', 'replace'); t = re.sub(r'<ref-list.*?</ref-list>', ' ', t, flags=re.S); t = re.sub(r'</(p|title|sec|tr|caption|article-title)>', '\n', t); return html.unescape(re.sub(r'<[^>]+>', ' ', t))
    return b.decode('utf-8', 'replace')
def sources(x, W):
    d = x['doi'].lower(); m = re.match(r'10\.48550/arxiv\.(.+)', d)
    if m: yield 'pdf', 'https://arxiv.org/pdf/' + m[1]
    if d.startswith('10.5281/zenodo.'): yield 'zen', d.split('zenodo.')[1]
    for l in W.get(d, []):
        u = l.get('pdf_url'); p = l.get('landing_page_url') or ''; a = re.search(r'arxiv\.org/(?:abs|pdf)/([\w.\-/]+)', (u or '') + ' ' + p)
        if a: yield 'pdf', 'https://arxiv.org/pdf/' + a[1].removesuffix('.pdf')
        elif u: yield 'pdf', u
    if d and not m and not d.startswith('10.5281'): yield 'epmc', d   # last: slow, and everybody waits in line for it
def one(x, W):
    n = x['id'].split('-', 1)[1]; why = []; seen = set()
    if os.path.exists(TXT + n + '.txt'): return dict(id=x['id'], result='ok', source='already there', words=len(open(TXT + n + '.txt', encoding='utf-8', errors='ignore').read().split()), note='')
    for k, u in sources(x, W):
        if u in seen: continue
        seen.add(u)
        try:
            kind = 'pdf'
            if k == 'zen':
                fs = json.loads(get('https://zenodo.org/api/records/' + u))['files']; c = [f for f in fs if f['key'].lower().endswith('.pdf')] or [f for f in fs if f['key'].lower().endswith(('.md', '.txt', '.tex'))]
                if not c: why.append('zenodo: no readable file'); continue
                f = max(c, key=lambda f: f['size']); kind = f['key'].rsplit('.', 1)[1].lower(); b = get(f['links']['self'])
            elif k == 'epmc':
                r = json.loads(get('https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&query=' + urllib.parse.quote(f'DOI:"{u}"')))['resultList']['result']
                i = next((y['pmcid'] for y in r if y.get('pmcid')), None)
                if not i: continue
                b = get(f'https://www.ebi.ac.uk/europepmc/webservices/rest/{i}/fullTextXML'); kind = 'xml'
            else: b = get(u)
            if kind == 'pdf' and b[:1024].find(b'%PDF') < 0: why.append('not a PDF: ' + urllib.parse.urlparse(u).netloc); continue
            t = totext(b, kind); w = len(t.split())
            if w < 800: why.append(f'only {w} words'); continue
            if not title_ok(x['title'], t): why.append('title does not match: ' + (u if k != 'zen' else 'zenodo')); continue
            open(f'papers/{x["id"]}.{kind}', 'wb').write(b); open(TXT + n + '.txt', 'w', encoding='utf-8').write(t)
            return dict(id=x['id'], result='ok', source=kind + ' ' + (urllib.parse.urlparse(u).netloc or k), words=w, note='')
        except Exception as e: why.append(str(e)[:110])
    return dict(id=x['id'], result='failed', source='', words='', note='; '.join(dict.fromkeys(why))[:400] or 'no file listed')
W = {}; ds = [x['doi'] for x in R if x['doi']]
for i in range(0, len(ds), 40):
    q = '|'.join(urllib.parse.quote(d, safe='/.()-:;') for d in ds[i:i + 40])
    try:
        for w in json.loads(get(f'https://api.openalex.org/works?per-page=50&select=doi,locations&filter=doi:{q}'))['results']: W[w['doi'].split('doi.org/')[1].lower()] = w['locations']
    except Exception as e: print('OpenAlex', e)
print(len(R), 'to do,', len(W), 'found in OpenAlex', flush=True)
def job(x):
    try: r = one(x, W)
    except Exception as e: r = dict(id=x['id'], result='failed', source='', words='', note=str(e)[:200])
    with lock:
        done[x['id']] = r
        with open(LOG, 'w', encoding='utf-8-sig', newline='') as f: w = csv.DictWriter(f, ['id', 'result', 'source', 'words', 'note']); w.writeheader(); w.writerows(done.values())
with ThreadPoolExecutor(24) as p: list(p.map(job, R))
c = collections.Counter((x['document'], done[x['id']]['result']) for x in R); print(dict(c))
