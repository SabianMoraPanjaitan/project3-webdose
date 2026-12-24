"""Put the fixes of the last pass (last_<DOC>.csv) into the documents. Run once.
SKIP: fixes for R3 that the R2 checker proposed too. The R3 checker's version is used."""
import csv, os, re
SKIP = {('R2', 1), ('R2', 2), ('R2', 3)}
PRIV = [('](../project3.md)', '](../project3.md)')]
n = 0; bad = []
for d in ('KEY_POINTS', 'R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'R8', 'B3', 'B6'):
    s = open(d+'.md', encoding='utf-8').read()
    for i, x in enumerate(csv.DictReader(open(f'audit/last_{d}.csv', encoding='utf-8-sig'))):
        if x['verdict'] == 'ok' or (d, i) in SKIP: continue
        a, b = x['fix_old'], x['fix_new']
        b = re.sub(r'\[`?project3\.md`?\]\([^)]*\)', 'our project plan', b)
        b = b.replace('it is only in `B1_REVIEW.md`', 'it was only in an earlier note').replace('from `B1_REVIEW.md`', 'from an earlier note').replace('in `B1_REVIEW.md`', 'in an earlier note of ours').replace('`project3.md`', 'our project plan')
        if s.count(a) != 1: bad.append((d, i, s.count(a), a[:90])); continue
        s = s.replace(a, b); n += 1
    open(d+'.md', 'w', encoding='utf-8', newline='\n').write(s)
print(n, 'fixes in,', len(bad), 'not possible'); [print(b) for b in bad]
