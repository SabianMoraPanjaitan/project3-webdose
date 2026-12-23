"""Joins the pulled facts with the paper details into evidence_table.csv."""
import csv, json, glob, sys, collections
sys.stdout.reconfigure(encoding='utf-8')
L = {r['n']: r for r in csv.DictReader(open('final_list.csv', encoding='utf-8-sig')) if r['final'] == 'keep'}
E = {}
for f in glob.glob('extraction/answers/E_*.jsonl'):
    for l in open(f, encoding='utf-8'):
        if l.strip(): r = json.loads(l); E[str(r['n'])] = r
assert set(E) == set(L), (len(E), len(L))
rows = sorted(({**{k: L[n][k] for k in ('question', 'year', 'title', 'authors', 'source', 'type', 'doi', 'oa', 'group')}, **e, 'n': n} for n, e in E.items()), key=lambda r: (-r['closeness'], r['question'], r['n']))
c = ['n', 'question', 'closeness', 'flag', 'year', 'title', 'what', 'tested_against', 'key_numbers', 'limits', 'use_for_us', 'authors', 'source', 'type', 'doi', 'oa', 'group']
with open('evidence_table.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, c); w.writeheader(); w.writerows(rows)
if __name__ == '__main__':
    print(len(rows), 'closeness', collections.Counter(r['closeness'] for r in rows), 'flag', collections.Counter(r['flag'] for r in rows))
    for q in ('R1', 'R2', 'R3', 'B3', 'R4', 'R5', 'R6', 'R7'):
        s = [r for r in rows if r['question'].split('/')[0] == q]; print(q, len(s), {k: sum(r['closeness'] == k for r in s) for k in (3, 2, 1)}, 'doubtful', sum(r['flag'] == 'doubtful' for r in s))
    for r in rows:
        if r['closeness'] == 3: print(f"\n[{r['n']}] {r['question']} {r['year']} {r['oa']} {r['flag']} {r['doi']}\n {r['title'][:130]}\n what: {r['what']}\n vs: {r['tested_against']}\n num: {r['key_numbers']}\n lim: {r['limits'][:200]}\n use: {r['use_for_us']}")
