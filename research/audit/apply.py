"""python audit/apply.py : puts the audit results in the findings table. Safe to run again.
Writes audit/AUDIT.csv (old text, new text, problem), corrects `finding` in prisma/findings_full_text.csv and fills its column `audit`.
A corrected text is only used if all its numbers are in the paper, the old finding or the auditor's explanation."""
import csv, glob, os, re, sys, collections
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.stdout.reconfigure(encoding='utf-8')
rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig')))
P = 'prisma/findings_full_text.csv'; F = rd(P); num = lambda t: set(re.findall(r'\d+(?:\.\d+)?', re.sub(r'(?<=\d)[, ](?=\d{3})', '', t)))
own = {x['id']: f[-12:-9] for f in glob.glob('audit/V??_todo.csv') for x in rd(f)}
old = {x['id']: x for x in rd('audit/AUDIT.csv')} if os.path.exists('audit/AUDIT.csv') else {}
A = {}
for f in sorted(glob.glob('audit/V??.csv')):
    for x in rd(f):
        if own.get(x['id']) == f[-7:-4] or x['id'] not in A: A[x['id']] = x
out, held = [], []
for i, x in enumerate(F, 1):
    k = f'F{i:03d}'; x.setdefault('audit', '')
    if k not in A or k not in own: continue
    a = A[k]; was = old.get(k, {}).get('old_finding') or x['finding']; v = a['verdict'].strip(); new = a['better_finding'].strip(); used = 'no'
    if v != 'right' and new and new != was:
        t = 'cudacoq' if x['n'] == '1109' else x['n']
        miss = num(new) - num(open(f'prisma/fulltext/text/{t}.txt', encoding='utf-8', errors='replace').read() + ' ' + was + ' ' + a['problem'])
        if miss: held.append((k, sorted(miss)))
        else: x['finding'] = new; used = 'yes'
    x['audit'] = 'checked against the paper' if v == 'right' else f"{v}: {a['problem'].strip()}"
    out.append({'id': k, 'paper': x['n'], 'list': own[k], 'verdict': v, 'problem': a['problem'], 'old_finding': was, 'new_finding': x['finding'] if used == 'yes' else '', 'place': a['place']})
with open('audit/AUDIT.csv', 'w', encoding='utf-8-sig', newline='') as g: w = csv.DictWriter(g, list(out[0])); w.writeheader(); w.writerows(out)
with open(P, 'w', encoding='utf-8-sig', newline='') as g: w = csv.DictWriter(g, list(F[0])); w.writeheader(); w.writerows(F)
print(len(out), 'of', len(own), 'audited', dict(collections.Counter(x['verdict'] for x in out))); print('text corrected:', sum(bool(x['new_finding']) for x in out)); print('held back, number not found:', held)
