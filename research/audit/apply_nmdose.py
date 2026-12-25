"""Run once, 25 Dec 2026. Puts the second check of the NMdose findings (C4.csv) into the table, F2190 to F2198, and adds the three missing ones."""
import csv, json, os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig')))
F = rd('prisma/findings_full_text.csv'); base = [i for i, x in enumerate(F) if x['n'] == 'T1']; assert len(base) == 9
EXTRA = {'NEW-1': ('R3', '2.1 and 4.1', 'The main lines are the 208.4 and 113.0 keV gammas'), 'NEW-2': ('R3', '3.1', 'With Penelope physics, the reference changed by at most 0.6%'), 'NEW-3': ('R3', '2.3', 'A script wrote its geometry from the configuration that NMdose ran')}
for x in rd('audit/C4.csv'):
    if x['id'].startswith('T1-'):
        r = F[base[int(x['id'][3:]) - 1]]; r['audit'] = 'checked against the paper'
        if x['verdict'] != 'right':
            r['finding'] = x['better_finding'] or r['finding']; r['use_for_us'] = x['better_use'] or r['use_for_us']
    elif x['id'] in EXTRA:
        q, w, t = EXTRA[x['id']]; o = F[base[0]]
        F.append({**{k: '' for k in o}, 'question': q, 'finding': x['better_finding'], 'use_for_us': x['better_use'], 'where': w, 'quote': t, 'year': o['year'], 'title': o['title'], 'doi': o['doi'], 'n': 'T1', 'audit': 'checked against the paper'})
with open('prisma/findings_full_text.csv', 'w', encoding='utf-8-sig', newline='') as f: w = csv.DictWriter(f, list(F[0])); w.writeheader(); w.writerows(F)
with open('prisma/fulltext/answers/T1.jsonl', 'w', encoding='utf-8', newline='\n') as f:
    for x in F:
        if x['n'] == 'T1': f.write(json.dumps({k: x[k] for k in ('n', 'question', 'finding', 'where', 'quote', 'use_for_us')}, ensure_ascii=False) + '\n')
print(len(F), 'findings')
