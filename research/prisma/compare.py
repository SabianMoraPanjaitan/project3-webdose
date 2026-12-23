"""Joins the two screeners' answers, checks them, and reports agreement."""
import csv, glob, collections, sys, os
sys.stdout.reconfigure(encoding='utf-8')
R = {r['n']: r for r in csv.DictReader(open('records_unique.csv', encoding='utf-8-sig'))}
ans = {'A': {}, 'B': {}}
for s in 'AB':
    for f in sorted(glob.glob(f'screening/answers/{s}_*.csv')):
        for r in csv.DictReader(open(f, encoding='utf-8-sig')):
            n = r['n'].strip(); assert n not in ans[s], (f, n)
            d = r['decision'].strip().lower(); assert d in ('keep', 'drop', 'unsure'), (f, n, d)
            ans[s][n] = (d, (r['question'] or '').strip(), (r['reason'] or '').strip())
    assert set(ans[s]) == set(R), s
P = collections.Counter((ans['A'][n][0], ans['B'][n][0]) for n in R); N = len(R)
print('pairs (A,B):', dict(P))
po = sum(v for (a, b), v in P.items() if a == b) / N
pe = sum(sum(v for (a, _), v in P.items() if a == c) * sum(v for (_, b), v in P.items() if b == c) for c in ('keep', 'drop', 'unsure')) / N**2
print(f'same answer {po:.1%}, kappa {(po-pe)/(1-pe):.2f}')
q = lambda n: '/'.join(sorted({ans[s][n][1] for s in 'AB'} - {''}))
rows = []
for n, r in R.items():
    a, b = ans['A'][n], ans['B'][n]
    st = 'keep' if a[0] == b[0] == 'keep' else 'drop' if a[0] == b[0] == 'drop' else 'decide'
    rows.append(dict(n=n, status=st, question=q(n), A=a[0], B=b[0], reason_A=a[2], reason_B=b[2], **{k: r[k] for k in ('year', 'title', 'authors', 'source', 'type', 'doi', 'id', 'oa', 'searches', 'abstract')}))
with open('screening_result.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print('status', collections.Counter(r['status'] for r in rows))
print('kept per question', collections.Counter(r['question'] for r in rows if r['status'] == 'keep').most_common())
D = [r for r in rows if r['status'] == 'decide']
print('to decide by type', collections.Counter(r['type'] for r in D).most_common(8), 'no abstract', sum(not r['abstract'] for r in D))
print('to decide per question', collections.Counter(r['question'] for r in D).most_common(14))
