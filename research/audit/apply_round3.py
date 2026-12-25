"""Run once, 25 Dec 2026. Puts the corrections of the second check (C1 to C3) into the answers P1 to P7 and into six older findings."""
import csv, json, os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig')))
A = {f'P{i}': [json.loads(l) for l in open(f'prisma/fulltext/answers/P{i}.jsonl', encoding='utf-8') if l.strip()] for i in range(1, 8)}
F = rd('prisma/findings_full_text.csv'); n = o = 0
for c in ('C1', 'C2', 'C3'):
    for x in rd(f'audit/{c}.csv'):
        if x['verdict'] in ('right', 'disagree'): continue
        if x['id'].startswith('P'):
            b, k = x['id'].split('-'); r = A[b][int(k) - 1]; n += 1
        else:
            r = F[int(x['id'][1:]) - 1]; o += 1; r['audit'] = 'corrected on 25 Dec 2026: ' + x['problem']
        if x['better_finding']: r['finding'] = x['better_finding']
        if x['better_use']: r['use_for_us'] = x['better_use']
for b, L in A.items(): open(f'prisma/fulltext/answers/{b}.jsonl', 'w', encoding='utf-8', newline='\n').write(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in L))
with open('prisma/findings_full_text.csv', 'w', encoding='utf-8-sig', newline='') as f: w = csv.DictWriter(f, list(F[0])); w.writeheader(); w.writerows(F)
print(n, 'new findings and', o, 'older ones corrected')
