"""Fills the tables in R1..R7, B3 and B6 from the saved data, and checks every citation.

python build_docs.py          rebuild tables, turn new citations into links, write reading_list.csv
How to cite in a document:
  {{171|less than 0.3%}}  the finding of paper 171 that contains that text (must match exactly one)
  {{abs:2-S78}}           a paper from round 2 we only know from its abstract
"""
import csv, html, re, sys, os, collections
H = os.path.dirname(os.path.abspath(__file__)); os.chdir(H); sys.stdout.reconfigure(encoding='utf-8')
rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig')))
nt = lambda t: re.sub(r'[^a-z0-9]', '', t.lower())
cell = lambda t: re.sub(r'\s+', ' ', t or '').replace('|', '/').strip()
link = lambda d: d if d.startswith('http') else 'https://doi.org/' + d
DOCS = ['R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'B3', 'B6']
HOME = {q: q for q in DOCS} | {'B1': 'R3', 'B2': 'R2', 'B4': 'R4', 'B5': 'R6', 'B7': 'R7'}   # where findings for a building question live
SEARCH = {'R1': ['R1'], 'R2': ['R2'], 'R3': ['R3', 'R3b'], 'B3': ['B3'], 'R4': ['R4a', 'R4b'], 'R5': ['R5'], 'R6': ['R6'], 'R7': ['R7'], 'B6': ['B6a', 'B6b', 'B6c', 'B6d']}
NAME = {'171': 'ARCHER-NM 2022', '1871': 'Gamma noise 2020', '1874': 'RECORDS 2018', '212': 'G4-Med 2025', '347': 'TOPAS optical 2026', '41': 'ARCHER-RT 2020', '43': 'GAPMC 2026',
 '506': 'Kerma slabs 2020', '552': 'Kerma calc 2019', 'gpet': 'gPET 2019', 'mcgpupet': 'MCGPU-PET 2024', '1': 'WebGPU Geant4-DNA 2026', '1003': 'Mobile GPU neutrons 2022', '145': 'GPU vs CPU protons 2021',
 '53': 'THUBrachy 2021', '702': 'WebGPU SAR-ADC 2026', 'mcgpu': 'MC-GPU 2021', '913': 'Same Answer 2026', '1046': 'TensorLean 2026', '1052': 'EPICS 2018', '1055': 'LeanBET 2026', '1145': 'LeanLJ 2025',
 '1149': 'VeriTile 2026', '1229': 'Practical Verification 2018', '1401': 'FEA with LLMs 2026', '1428': 'Silicon detector LLM 2026', '1495': 'LASSI-Verify 2026', '1501': 'Local agent 2026', '1503': 'Weather GPU port 2026',
 '1511': 'Wrong Physics 2026', '1629': 'Certificate porting 2026', '1669': 'Kaizen 2026', '1694': 'Verified Numerics 2026', '1717': 'Factory simulation 2026', '582': 'SafeRace 2025', '747': 'MC Mutants 2023',
 '1746': 'DeepSMCP 2025', '1753': 'Multichannel denoiser 2022', '64': 'Dual-path denoiser 2025', '1109': 'CUDA au Coq 2019',
 'S1424': 'Voxel size and noise 2020', 'S1234': 'AI review of 100 repos 2026', 'S78': 'One digest note 2026 (unreviewed)', 'S48': 'Bitwise protocol 2026 (not a paper)', 'S335': 'KCert 2026', 'S70': 'Tensor Core bits 2026',
 'S46': 'Cross-GPU inference 2026', 'S41': 'bfloat16 note 2026 (unreviewed)', 'S33': 'Integer inference 2026', 'S1': 'Reproducible meshes 2024', 'S3': 'Float order 2024', 'S350': 'NVIDIA vs AMD 2024',
 '317': 'Acuros CTD 2018', 'S382': 'TG-218 2018', 'S836': 'Brain PET/MRI scatter 2019', 'S856': 'gPET abstract 2019', 'S71': 'Nexus 2026', 'S1052': 'Kuiper 2026', 'S1118': 'atoms 2026', '1448': 'Drug model code 2026', '1456': 'Psychometric simulations 2026'}
F = rd('prisma/findings_full_text.csv')
for i, x in enumerate(F, 1): x['id'] = f'F{i:03d}'; x['doc'] = HOME[x['question']]
assert set(NAME) <= {x['n'] for x in F}, set(NAME) - {x['n'] for x in F}
for x in F:   # papers without a hand-made short name get the start of their title
    if x['n'] not in NAME:
        w = html.unescape(re.sub(r'<[^>]+>', '', x['title'])).replace('[', '(').replace(']', ')').split(); k = 5; NAME[x['n']] = ' '.join(w[:k]).rstrip(',:;.-') + ' ' + x['year']
        while list(NAME.values()).count(NAME[x['n']]) > 1 and k < len(w): k += 1; NAME[x['n']] = ' '.join(w[:k]).rstrip(',:;.-') + ' ' + x['year']
readt = {nt(x['title']) for x in F}; readn = {x['n'] for x in F}
oa2 = {x['n']: x['oa'] for x in rd('prisma/round2/records_new.csv')}
R = [dict(x, r='1') for x in rd('prisma/evidence_table.csv')] + [dict(x, r='2') for x in rd('prisma/round2/evidence_round2.csv')]
NOTE = {x['id']: x for x in rd('fulltext_status.csv')} if os.path.exists('fulltext_status.csv') else {}
for x in R:
    x['id'] = x['r'] + '-' + x['n']; x['q'] = x['question'].split('/')[0]; x['oa'] = x.get('oa') or oa2.get(x['n'], '')
    x['close'] = x['closeness'] in '23'; x['read'] = (x['r'] == '1' and x['n'] in readn) or nt(x['title']) in readt
    s = NOTE.get(x['id'], {}).get('status')
    x['status'] = 'read' if x['read'] else s or ('locked' if x['oa'] in ('closed', '') else 'open')
BY = {x['id']: x for x in R}; LOG = rd('prisma/search_log.csv') + rd('prisma/round2/search_log.csv'); errs = []

def cite(m):
    b = m.group(1)
    if b.startswith('abs:'):
        x = BY.get(b[4:])
        if not x: errs.append(f'{doc}: no paper {b}'); return m.group(0)
        if x['read']: errs.append(f'{doc}: {b} is read in full, cite a finding'); return m.group(0)
        t = re.split(r'[:?]', x['title'])[0]; t = ' '.join(t.split()[:7])
        return f"[{cell(t).replace('[','').replace(']','')} {x['year']}, abstract only]({link(x['doi'])})"
    n, _, s = b.partition('|'); hit = [x for x in F if x['n'] == n and s.lower() in x['finding'].lower()]
    if len(hit) != 1 or not s: errs.append(f'{doc}: {{{{{b}}}}} matches {len(hit)} findings'); return m.group(0)
    x = hit[0]; f = '' if x['doc'] == doc else x['doc'] + '.md'
    return f"[{NAME[n]}, {x['id']}]({f}#{x['id'].lower()})"

def numbers(d):
    K = [x for x in R if x['q'] == d]; C = [x for x in K if x['close']]; c = collections.Counter(x['status'] for x in C)
    s = [x for x in LOG if x['search'] in SEARCH[d]]; src = {x['n'] for x in F if x['doc'] == d}
    o = ['| Step | Papers |', '|---|---:|', f"| Hits in OpenAlex + PubMed (before removing duplicates) | {sum(int(x['retrieved']) for x in s):,} |",
         f'| Kept after screening title and abstract, with this as main question | {len(K)} |', f'| Close enough to need a full read (closeness 2 or 3) | {len(C)} |']
    o += [f'| ... {t} | {c[k]} |' for k, t in (('read', 'read in full'), ('open', 'not read yet, listed as open access'), ('locked', 'not read yet, probably locked')) ]
    o += [f'| ... {k} | {v} |' for k, v in sorted(c.items()) if k not in ('read', 'open', 'locked')]
    return '\n'.join(o + [f'| Papers read in full that gave findings for this document | {len(src)} |'])

def search(d):
    sys.path.insert(0, 'prisma'); import run_search as rs
    Q = rs.S
    if d == 'B6': Q = dict(re.findall(r"'(B6\w)': '(.*)',?\n", open('prisma/round2/search2.py', encoding='utf-8').read()))
    o = []
    for k in SEARCH[d]:
        n = {x['database']: x['retrieved'] for x in LOG if x['search'] == k}
        o += [f"**{k}** ({', '.join(f'{a}: {b} hits' for a, b in n.items())})", '', '```text', Q[k], '```', '']
    return '\n'.join(o).strip()

def findings(d):
    o = []
    for q in sorted({x['question'] for x in F if x['doc'] == d}, key=lambda q: (q != d, q)):
        o += [f'### For {q}', '', '| ID | Finding | Paper and place | What we do with it |', '|---|---|---|---|']
        for x in F:
            if x['question'] != q or x['doc'] != d: continue
            t = 'cudacoq' if x['n'] == '1109' else x['n']; p = f"[{NAME[x['n']]}]({link(x['doi'])})" if x['doi'] else NAME[x['n']]
            assert os.path.exists(f'prisma/fulltext/text/{t}.txt'), t
            o.append(f"| <a id=\"{x['id'].lower()}\"></a>{x['id']} | {cell(x['finding'])} | {p}, {cell(x['where'])} ([text](prisma/fulltext/text/{t}.txt)) | {cell(x['use_for_us'])}{(' **Audit, ' + cell(x['audit']) + '**') if x.get('audit') and not x['audit'].startswith('checked') else ''} |")
        o.append('')
    return '\n'.join(o).strip()

def close(d):
    K = [x for x in R if x['q'] == d and not x['read'] and (x['close'] or d == 'R1')]
    o = ['| ID | Closeness | Paper | What it did | Numbers in the abstract | Full text |', '|---|---:|---|---|---|---|']
    for x in sorted(K, key=lambda x: (-int(x['closeness']), x['id'])):
        t = cell(x['title']).replace('[', '(').replace(']', ')'); t = f"[{t}]({link(x['doi'])})" if x['doi'] else t
        o.append(f"| {x['id']} | {x['closeness']} | {t} ({x['year']}) | {cell(x['what'])} | {cell(x['key_numbers'])} | {x['status']} |")
    return '\n'.join(o)

def total(_):
    o = ['| Document | Kept | Need a full read | Read | Open, not read | Sabian has to download | Saved, not read | No access | Findings |', '|---|---:|---:|---:|---:|---:|---:|---:|---:|']; T = [0] * 8
    for d in DOCS:
        C = [x for x in R if x['q'] == d and x['close']]; c = collections.Counter(x['status'] for x in C)
        v = [sum(x['q'] == d for x in R), len(C), c['read'], c['open'], c['locked'] + c['open in browser'], c['downloaded'], c['no access'], sum(x['doc'] == d for x in F)]; T = [a + b for a, b in zip(T, v)]
        o.append(f'| [{d}]({d}.md) | ' + ' | '.join(map(str, v)) + ' |')
    return '\n'.join(o + ['| **Total** | ' + ' | '.join(f'**{v:,}**' for v in T) + ' |'])

AUTO = dict(numbers=numbers, search=search, findings=findings, close=close, total=total)
for doc in DOCS + ['README', 'METHOD']:
    p = doc + '.md'
    if not os.path.exists(p): print('missing', p); continue
    s = open(p, encoding='utf-8').read(); s = re.sub(r'\{\{(.+?)\}\}', cite, s)
    s = re.sub(r'(<!-- AUTO (\w+) -->).*?(<!-- END -->)', lambda m: f'{m.group(1)}\n{AUTO[m.group(2)](doc)}\n{m.group(3)}', s, flags=re.S)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)
with open('reading_list.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f); w.writerow(['id', 'document', 'closeness', 'status', 'open_access', 'year', 'title', 'doi', 'type'])
    for x in sorted((x for x in R if x['close']), key=lambda x: (x['status'] == 'read', -int(x['closeness']), DOCS.index(x['q']), x['id'])): w.writerow([x['id'], x['q'], x['closeness'], x['status'], x['oa'], x['year'], x['title'], x['doi'], x['type']])
with open('DOWNLOAD_LIST.md', 'w', encoding='utf-8', newline='\n') as f:
    W = sorted((x for x in R if x['close'] and x['status'] in ('locked', 'open in browser')), key=lambda x: (-int(x['closeness']), DOCS.index(x['q']), x['id']))
    f.write(f'# Papers to download\n\n**Project 3, research** · [All documents](README.md)\n\n{len(W)} close papers that a script can\'t get. "Open in browser" ones are free, so no VPN needed: just click the link. The others probably need the VPN. Made by `build_docs.py`, don\'t edit by hand. Most important first.\n\nSave each PDF in `papers/` with the ID as name, for example `{W[0]["id"]}.pdf`. If you can\'t get one, just say which ID.\n\n| ID | For | Closeness | How | Paper | Year |\n|---|---|---:|---|---|---:|\n')
    for x in W:
        t = cell(x['title']).replace('[', '(').replace(']', ')'); f.write(f"| {x['id']} | {x['q']} | {x['closeness']} | {'open in browser' if x['status'] == 'open in browser' else 'VPN'} | " + (f"[{t}]({link(x['doi'])})" if x['doi'] else t) + f" | {x['year']} |\n")
print('\n'.join(errs) or 'all citations OK'); sys.exit(bool(errs))
