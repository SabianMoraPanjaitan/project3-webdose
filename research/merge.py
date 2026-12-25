"""python merge.py I01 I02 : adds checked reading batches to findings_full_text.csv. Only batches where check.py says PASS. A batch can't be added twice.
python merge.py --more P1 : adds extra findings from papers that are already in the table (a second, complete read)."""
import csv, json, subprocess, sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding='utf-8')
rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig')))
P = 'prisma/findings_full_text.csv'; F = rd(P); K = list(F[0]); have = {x['n'] for x in F}; start = len(F)
M = {x['n']: x for p in ('prisma/evidence_table.csv', 'prisma/round2/evidence_round2.csv', 'prisma/round3/sources.csv') for x in rd(p)}
for x in F: M.setdefault(x['n'], x)
more = '--more' in sys.argv; old = {x['quote'] for x in F}
for b in [a for a in sys.argv[1:] if a != '--more']:
    r = subprocess.run([sys.executable, 'prisma/fulltext/check.py', b], capture_output=True, text=True, encoding='utf-8').stdout
    if not r.startswith('PASS'): print(b, 'NOT ADDED:', r[:600]); continue
    L = [json.loads(l) for l in open(f'prisma/fulltext/answers/{b}.jsonl', encoding='utf-8') if l.strip()]; ns = {str(x['n']) for x in L}
    if more and (ns - have or old & {x['quote'] for x in L}): print(b, 'NOT ADDED: new paper or a quote we already have'); continue
    if ns & have and not more: print(b, 'NOT ADDED, already in the table:', sorted(ns & have)); continue
    bad = [n for n in ns if n not in M] + [x['question'] for x in L if x['question'] not in 'R1 R2 R3 R4 R5 R6 R7 B1 B2 B3 B4 B5 B6 B7'.split()]
    if bad: print(b, 'NOT ADDED, unknown:', bad); continue
    for x in L: m = M[str(x['n'])]; F.append({**{k: x.get(k, '') for k in K}, 'n': str(x['n']), 'year': m['year'], 'title': m['title'], 'doi': m['doi']})
    have |= ns; print(b, 'added', len(L), 'findings from', len(ns), 'papers')
with open(P, 'w', encoding='utf-8-sig', newline='') as f: w = csv.DictWriter(f, K); w.writeheader(); w.writerows(F)
print(f'F{start + 1:03d} to F{len(F):03d},', len(have), 'papers')
