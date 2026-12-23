"""Runs the PRISMA searches on OpenAlex and PubMed, saves raw records, removes duplicates."""
import csv, datetime, json, os, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'exports')
S = {
 'R1': '"Monte Carlo" AND (WebGPU OR WebAssembly OR WebGL OR JavaScript OR "web browser") AND (radiation OR dose OR particle)',
 'R2': '"Monte Carlo" AND GPU AND dose AND (photon OR radiotherapy)',
 'R3': '"Monte Carlo" AND "dose engine" AND (validation OR benchmark OR "gamma index")',
 'R3b': '("Monte Carlo" AND ("gamma index" OR "gamma analysis") AND (noise OR "statistical uncertainty")) OR (Geant4 AND (benchmark OR benchmarking) AND (dose OR dosimetry)) OR ("Monte Carlo" AND "radiation transport" AND (reporting OR guideline OR guidelines))',
 'B3': '"Monte Carlo" AND dose AND ("kerma approximation" OR "charged particle equilibrium" OR "electronic equilibrium" OR "electronic disequilibrium" OR "secondary electron transport")',
 'R4a': 'WebGPU OR WGSL',
 'R4b': '"Monte Carlo" AND GPU AND ("single precision" OR "floating point" OR "mixed precision" OR "rounding error")',
 'R5': '("formal verification" OR "theorem prover" OR "proof assistant") AND (radiotherapy OR radiation OR GPU OR "scientific computing")',
 'R6': '("large language model" OR "large language models" OR "AI agent") AND (Geant4 OR "Monte Carlo simulation" OR "simulation code" OR "scientific code")',
 'R7': '("deep learning" OR "neural network") AND "Monte Carlo" AND dose AND (denoising OR surrogate OR "dose prediction")',
}
def get(u, tries=5):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'reference-check/1.0'}), timeout=40).read()
        except urllib.error.HTTPError as e:
            err = RuntimeError(f'HTTP {e.code}: {e.read()[:300]!r} for {u[:200]}')
            if e.code in (400, 401, 403): break
            time.sleep(2 * (i + 1))
        except Exception as e:
            err = e; time.sleep(2 * (i + 1))
    raise err
def cached(k, db):
    # a finished search is not run again, so the date and count stay those of the real search
    f = os.path.join(OUT, f'{db.lower()}_{k}.json')
    if not os.path.exists(f): return None
    recs = json.load(open(f, encoding='utf-8')); return k, db, len(recs), recs
def openalex(k):
    if c := cached(k, 'OpenAlex'): return c
    recs, page, total = [], 1, None
    while total is None or (page - 1) * 200 < total:
        q = urllib.parse.quote(f'title_and_abstract.search:{S[k]},from_publication_date:2018-01-01', safe=':,')
        r = json.loads(get(f'https://api.openalex.org/works?per-page=200&page={page}&select=id,doi,title,publication_year,type,authorships,primary_location,open_access,abstract_inverted_index&filter={q}'))
        total = r['meta']['count']
        for w in r['results']:
            inv = w.get('abstract_inverted_index') or {}
            ab = ' '.join(x for _, x in sorted((p, t) for t, ps in inv.items() for p in ps))
            src = ((w.get('primary_location') or {}).get('source') or {}).get('display_name') or ''
            recs.append(dict(search=k, db='OpenAlex', id=w['id'], doi=(w.get('doi') or '').replace('https://doi.org/', '').lower(), title=w.get('title') or '', year=w.get('publication_year') or '', type=w.get('type') or '',
                authors='; '.join(a['author']['display_name'] for a in w.get('authorships', [])[:6]), source=src, oa=(w.get('open_access') or {}).get('oa_status') or '', abstract=ab))
        page += 1; time.sleep(.3)
    return k, 'OpenAlex', total, recs
def pubmed(k):
    if c := cached(k, 'PubMed'): return c
    q = re.sub(r'"[^"]+"|\b(?!AND\b|OR\b)\w[\w-]*', lambda m: m.group(0) + '[tiab]', S[k]) + ' AND 2018:2026[dp]'
    b = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
    r = json.loads(get(b + 'esearch.fcgi?db=pubmed&retmode=json&retmax=2000&term=' + urllib.parse.quote(q)))['esearchresult']
    ids, recs = r['idlist'], []
    for i in range(0, len(ids), 150):
        time.sleep(.5)
        for a in ET.fromstring(get(b + 'efetch.fcgi?db=pubmed&retmode=xml&id=' + ','.join(ids[i:i+150]))).iter('PubmedArticle'):
            t = lambda p: ' '.join(' '.join(x.itertext()) for x in a.findall(p))
            doi = next((x.text for x in a.findall('PubmedData/ArticleIdList/ArticleId') if x.get('IdType') == 'doi'), '') or ''
            y = re.search(r'\d{4}', t('.//JournalIssue/PubDate') or '')
            recs.append(dict(search=k, db='PubMed', id='PMID:' + t('MedlineCitation/PMID'), doi=doi.lower(), title=t('.//ArticleTitle'), year=y.group(0) if y else '', type='article',
                authors='; '.join(((x.findtext('ForeName') or '') + ' ' + (x.findtext('LastName') or '')).strip() for x in a.findall('.//Author')[:6]), source=t('.//Journal/Title'), oa='', abstract=t('.//Abstract/AbstractText')))
    return k, 'PubMed', int(r['count']), recs
norm = lambda s: re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', s).lower())
def save(name, rows):
    with open(os.path.join(HERE, name), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    # one worker per database: each site gets one request at a time
    def run(f): return [f(k) for k in S]
    with ThreadPoolExecutor(2) as ex: a, b = ex.submit(run, openalex), ex.submit(run, pubmed); res = a.result() + b.result()
    allr = []; log = []
    for k, db, n, recs in res:
        json.dump(recs, open(os.path.join(OUT, f'{db.lower()}_{k}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        log.append(dict(search=k, database=db, date=str(datetime.date.today()), reported=n, retrieved=len(recs))); allr += recs
        print(k, db, 'reported', n, 'retrieved', len(recs))
    uniq, by_doi, by_title = [], {}, {}
    for r in allr:
        nt = norm(r['title']); u = by_doi.get(r['doi']) if r['doi'] else None
        if u is None and len(nt) > 25: u = by_title.get(nt)
        if u is None:
            u = dict(r, searches={r['search']}, dbs={r['db']}); uniq.append(u)
        else:
            u['searches'].add(r['search']); u['dbs'].add(r['db'])
            for f in ('abstract', 'doi', 'authors', 'source', 'oa'): u[f] = u[f] or r[f]
        if r['doi']: by_doi.setdefault(r['doi'], u)
        if len(nt) > 25: by_title.setdefault(nt, u)
    rows = [dict(n=i + 1, searches=' '.join(sorted(u['searches'])), databases=' '.join(sorted(u['dbs'])), year=u['year'], title=u['title'], authors=u['authors'], source=u['source'], type=u['type'], doi=u['doi'], id=u['id'], oa=u['oa'], abstract=u['abstract']) for i, u in enumerate(uniq)]
    save('search_log.csv', log); save('records_unique.csv', rows)
    print('all', len(allr), 'unique', len(rows), 'duplicates', len(allr) - len(rows), 'no abstract', sum(not r['abstract'] for r in rows))
    print('types', {t: sum(r['type'] == t for r in rows) for t in sorted({r['type'] for r in rows})})
