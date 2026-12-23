"""Second search: B6 (same code on different GPUs) plus the references and citers of our closest papers."""
import csv, datetime, json, os, re, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import run_search as rs
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(HERE)
rs.OUT = os.path.join(HERE, 'exports'); os.makedirs(rs.OUT, exist_ok=True)
rs.S = {
 'B6a': 'GPU AND (reproducibility OR reproducible OR "bitwise reproducible" OR "numerical consistency") AND ("floating point" OR "single precision" OR "rounding")',
 'B6b': '"Monte Carlo" AND GPU AND ("performance portability" OR "cross-platform" OR "different GPUs" OR "GPU vendors" OR OpenCL OR SYCL OR Kokkos OR alpaka) AND (radiation OR particle OR photon OR dose OR transport)',
 'B6c': '("shader compiler" OR "shader compilers" OR "graphics driver" OR "graphics drivers" OR "GPU compiler" OR "GPU compilers") AND (bug OR bugs OR testing OR correctness OR conformance)',
 'B6d': 'GPU AND ("numerical differences" OR "numerical inconsistencies" OR "numerical variability" OR "different results") AND (AMD OR NVIDIA OR Intel OR Apple OR vendor)',
}
def paged(flt, tag):
    f = os.path.join(rs.OUT, f'{tag}.json')
    if os.path.exists(f): return json.load(open(f, encoding='utf-8'))
    recs, page, total = [], 1, None
    while total is None or (page - 1) * 200 < total:
        r = json.loads(rs.get(f'https://api.openalex.org/works?per-page=200&page={page}&select=id,doi,title,publication_year,type,authorships,primary_location,open_access,abstract_inverted_index&filter={flt}'))
        total = r['meta']['count']
        for w in r['results']:
            inv = w.get('abstract_inverted_index') or {}
            ab = ' '.join(x for _, x in sorted((p, t) for t, ps in inv.items() for p in ps))
            src = ((w.get('primary_location') or {}).get('source') or {}).get('display_name') or ''
            recs.append(dict(search=tag, db='OpenAlex', id=w['id'], doi=(w.get('doi') or '').replace('https://doi.org/', '').lower(), title=w.get('title') or '', year=w.get('publication_year') or '', type=w.get('type') or '', authors='; '.join(a['author']['display_name'] for a in w.get('authorships', [])[:6]), source=src, oa=(w.get('open_access') or {}).get('oa_status') or '', abstract=ab))
        page += 1; time.sleep(.5)
    json.dump(recs, open(f, 'w', encoding='utf-8'), ensure_ascii=False); return recs
if __name__ == '__main__':
    allr, log = [], []
    for k in rs.S:
        for fn, db in ((rs.openalex, 'OpenAlex'), (rs.pubmed, 'PubMed')):
            _, _, n, recs = fn(k); json.dump(recs, open(os.path.join(rs.OUT, f'{db.lower()}_{k}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
            log.append(dict(search=k, database=db, date=str(datetime.date.today()), reported=n, retrieved=len(recs))); allr += recs; print(k, db, n, len(recs), flush=True)
    fin = {}
    for r in csv.DictReader(open(os.path.join(P, 'findings_full_text.csv'), encoding='utf-8-sig')): fin[r['doi'].lower()] = r['title']
    print(len(fin), 'full-text papers as seeds')
    for i, (doi, t) in enumerate(fin.items()):
        if not doi: print('no doi:', t); continue
        try: w = json.loads(rs.get('https://api.openalex.org/works/https://doi.org/' + urllib.parse.quote(doi, safe='/') + '?select=id,cited_by_count,referenced_works_count'))
        except Exception as e: print('NOT FOUND', doi, t[:60]); continue
        wid = w['id'].rsplit('/', 1)[1]
        for kind, tag in (('cited_by', 'REF'), ('cites', 'CIT')):
            recs = paged(f'{kind}:{wid},from_publication_date:2018-01-01', f'{tag}_{wid}')
            for r in recs: r['search'] = tag
            log.append(dict(search=f'{tag} {doi}', database='OpenAlex', date=str(datetime.date.today()), reported=len(recs), retrieved=len(recs))); allr += recs
        time.sleep(.5)
    old = list(csv.DictReader(open(os.path.join(P, 'records_unique.csv'), encoding='utf-8-sig')))
    od = {r['doi'] for r in old if r['doi']} | set(fin); ot = {rs.norm(r['title']) for r in old if len(rs.norm(r['title'])) > 25}
    uniq, bd, bt, seen = [], {}, {}, 0
    for r in allr:
        nt = rs.norm(r['title'])
        if (r['doi'] and r['doi'] in od) or (len(nt) > 25 and nt in ot): seen += 1; continue
        u = (bd.get(r['doi']) if r['doi'] else None) or (bt.get(nt) if len(nt) > 25 else None)
        if u is None: u = dict(r, searches={r['search']}); uniq.append(u)
        else:
            u['searches'].add(r['search'])
            for f in ('abstract', 'doi', 'authors', 'source', 'oa'): u[f] = u[f] or r[f]
        if r['doi']: bd.setdefault(r['doi'], u)
        if len(nt) > 25: bt.setdefault(nt, u)
    rows = [dict(n=f'S{i+1}', searches=' '.join(sorted(u['searches'])), year=u['year'], title=u['title'], authors=u['authors'], source=u['source'], type=u['type'], doi=u['doi'], id=u['id'], oa=u['oa'], abstract=u['abstract']) for i, u in enumerate(uniq)]
    rs.HERE = HERE; rs.save('search_log.csv', log); rs.save('records_new.csv', rows)
    import collections
    print('all', len(allr), 'already seen in round 1', seen, 'new unique', len(rows), 'no abstract', sum(not r['abstract'] for r in rows))
    print(collections.Counter(r['searches'] for r in rows).most_common(12))
