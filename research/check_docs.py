"""Checks the research documents: links and anchors work, quotes are really in the paper texts,
and every number in a hand-written line with a citation also appears in the cited finding or abstract."""
import csv, re, os, sys, unicodedata
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding='utf-8')
rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig'))); bad = []; look = []
sq = lambda t: re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKC', re.sub(r'-\s*\n\s*', '', t)).lower())
F = rd('prisma/findings_full_text.csv'); T = {}
for i, x in enumerate(F, 1):
    k = 'cudacoq' if x['n'] == '1109' else x['n']
    if k not in T: T[k] = sq(open(f'prisma/fulltext/text/{k}.txt', encoding='utf-8', errors='replace').read())
    if sq(x['quote']) not in T[k]: bad.append(f"quote of F{i:03d} not in text {k}")
E = {x['doi']: x for p in ('prisma/evidence_table.csv', 'prisma/round2/evidence_round2.csv') for x in rd(p) if x['doi']}
docs = [f for f in sorted(os.listdir('.')) if f.endswith('.md')]; S = {d: open(d, encoding='utf-8').read() for d in docs}; links = 0
if os.path.exists('../METHODOLOGY.md'): docs.append('METHODOLOGY.md'); S['METHODOLOGY.md'] = open('../METHODOLOGY.md', encoding='utf-8').read().replace('](research/', '](').replace('](B1_TEST.md', '](../B1_TEST.md')
num = lambda t: set(re.findall(r'\d+(?:\.\d+)?', re.sub(r'(?<=\d),(?=\d{3})', '', t)))
for d, s in S.items():
    if '{{' in s: bad.append(f'{d}: citation not filled in')
    for u in re.findall(r'\]\(([^)\s]+)\)', s):
        links += 1
        if u.startswith('http'): continue
        p, _, a = u.partition('#')
        if p and not os.path.exists(p): bad.append(f'{d}: broken link {u}')
        elif a and f'id="{a}"' not in S.get(p or d, ''): bad.append(f'{d}: missing anchor {u}')
    hand = re.sub(r'<!-- AUTO.*?<!-- END -->', '', s, flags=re.S)
    for l in hand.split('\n'):
        ids = [int(x) for x in re.findall(r'#f(\d{3,4})\)', l)]; ab = [E[u] for u in re.findall(r'\]\(https://doi\.org/([^)]+)\)', l) if u in E]
        if not ids and not ab: continue
        src = ' '.join(F[i - 1]['finding'] + ' ' + F[i - 1]['quote'] + ' ' + F[i - 1]['use_for_us'] + ' ' + F[i-1]['title'] for i in ids) + ' '.join(' '.join(x.values()) for x in ab)
        miss = num(re.sub(r'\[[^\]]*\]\([^)]*\)', '', l)) - num(src)
        if miss: look.append(f"{d}: {sorted(miss)} not in the cited source | {re.sub(r'\]\([^)]*\)', ']', l)[:230]}")
print(f'{len(docs)} documents, {links} links, {len(F)} quotes checked, {len(bad)} errors'); print('\n'.join(bad))
print(f'\n{len(look)} lines with a number to look at by hand:'); print('\n'.join(look)); sys.exit(bool(bad))
