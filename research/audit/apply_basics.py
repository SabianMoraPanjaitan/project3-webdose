"""python audit/apply_basics.py : puts the audit of R8 (G findings) in prisma/findings_basics.csv. Safe to run again.
Writes audit/AUDIT_R8.csv (old text, new text, problem). A corrected text is only used if all its numbers are in the source, the old finding or the auditor's explanation."""
import csv, glob, os, re, sys, collections
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.stdout.reconfigure(encoding='utf-8')
rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig')))
P = 'prisma/findings_basics.csv'; F = rd(P); num = lambda t: set(re.findall(r'\d+(?:\.\d+)?', re.sub(r'(?<=\d)[, ](?=\d{3})', '', t)))
old = {x['id']: x for x in rd('audit/AUDIT_R8.csv')} if os.path.exists('audit/AUDIT_R8.csv') else {}
A = {}; twice = []
for f in sorted(glob.glob('audit/G?.csv')):
    own = {x['id'] for x in rd(f[:-4] + '_todo.csv')}
    for x in rd(f):
        if x['id'] not in own: twice.append((f, x['id'])); continue
        A[x['id']] = x
out, held = [], []
for x in F:
    x.setdefault('audit', ''); a = A.get(x['id'])
    if not a: continue
    was = old.get(x['id'], {}).get('old_finding') or x['finding']; v = a['verdict'].strip(); new = a['better_finding'].strip(); used = False
    if v != 'right' and new and new != was:
        miss = num(new) - num(open(f"prisma/fulltext/text/{x['source']}.txt", encoding='utf-8', errors='replace').read() + ' ' + was + ' ' + a['problem'])
        if miss: held.append((x['id'], sorted(miss)))
        else: x['finding'] = new; used = True
    x['audit'] = 'checked against the source' if v == 'right' else f"{v}: {a['problem'].strip()}"
    out.append({'id': x['id'], 'source': x['source'], 'verdict': v, 'problem': a['problem'], 'old_finding': was, 'new_finding': x['finding'] if used else '', 'place': a['place']})
for p, r in (('audit/AUDIT_R8.csv', out), (P, F)):
    with open(p, 'w', encoding='utf-8-sig', newline='') as g: w = csv.DictWriter(g, list(r[0])); w.writeheader(); w.writerows(r)
print(len(out), 'of', len(F), dict(collections.Counter(x['verdict'] for x in out))); print('corrected:', sum(bool(x['new_finding']) for x in out), '| held back:', held, '| rows in the wrong file:', twice)
