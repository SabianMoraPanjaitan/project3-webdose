"""python audit/make_doc.py : writes AUDIT.md from audit/AUDIT.csv."""
import csv, os, re, collections
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
A = list(csv.DictReader(open('audit/AUDIT.csv', encoding='utf-8-sig'))); B = {x['id']: x for x in A}; c = collections.Counter(x['verdict'] for x in A)
F = list(csv.DictReader(open('prisma/findings_full_text.csv', encoding='utf-8-sig')))
HOME = {'B1': 'R3', 'B2': 'R2', 'B4': 'R4', 'B5': 'R6', 'B7': 'R7'}; cell = lambda t: re.sub(r'\s+', ' ', t).replace('|', '/').strip()
def link(k): q = F[int(k[1:]) - 1]['question']; return f"[{k}]({HOME.get(q, q)}.md#{k.lower()})"
use = collections.defaultdict(list)
for d in 'KEY_POINTS R1 R2 R3 R4 R5 R6 R7 B3 B6'.split():
    s = re.sub(r'<!-- AUTO.*?<!-- END -->', '', open(d + '.md', encoding='utf-8').read(), flags=re.S)
    for k in dict.fromkeys(re.findall(r'#(f\d{3,4})\)', s)):
        k = k.upper()
        if k in B: use[d].append(k)
def second():
    o = ['## The second check: are the updated documents right?', '', 'One AI updated each document with the audit, and another AI compared every change with the paper and read the whole answer again. Claude read all fixes before they went in.', '', '| Document | Lines checked | Needed a fix |', '|---|---:|---:|']; t = [0, 0]
    for d in 'KEY_POINTS R1 R2 R3 R4 R5 R6 R7 R8 B3 B6'.split():
        q = f'audit/check_{d}.csv'
        if not os.path.exists(q): continue
        r = list(csv.DictReader(open(q, encoding='utf-8-sig'))); n = sum(x['verdict'].strip() == 'fix' for x in r); t[0] += len(r); t[1] += n
        o.append(f"| {'[Key points](KEY_POINTS.md)' if d == 'KEY_POINTS' else f'[{d}]({d}.md)'} | {len(r)} | {n} |")
    o += [f'| **Total** | **{t[0]}** | **{t[1]}** |', '', 'So even after an audit, about one line in five still needed a fix. One of them came from the audit itself (F664). A text that was checked once isn\'t finished.', '',
     '## The basics (R8)', '', 'All 394 findings of R8 were compared with their sources by six AI agents. Every result: [AUDIT_R8.csv](audit/AUDIT_R8.csv).', '', '| Result | Findings |', '|---|---:|']
    g = collections.Counter(x['verdict'] for x in csv.DictReader(open('audit/AUDIT_R8.csv', encoding='utf-8-sig')))
    return o + [f'| {k} | {v} |' for k, v in g.most_common()] + [f'| **Total** | **{sum(g.values())}** |']
bad = lambda k: B[k]['verdict'] != 'right'
o = ['# Audit: are the findings themselves right?', '', '**Project 3, research** · [All documents](README.md) · [Rules](audit/RULES.md) · [Every result, with old and new text](audit/AUDIT.csv)', '**Date:** 24 Dec 2026', '',
 'Before this, a script checked that every quote exists, and a second AI compared our answers with our findings. Nobody had compared the findings with the **papers** a second time. So 16 AI agents that hadn\'t written them did that, for every finding our answers or key points used then (783). Later on 24 Dec, the 121 findings from ten new papers were checked the same way, before anything from them went into an answer. The table has both.', '',
 '| Result | Findings | Meaning |', '|---|---:|---|']
M = {'right': 'nothing to change', 'condition missing': 'true, but only under a condition we left out', 'too strong': 'says more than the paper', "use doesn't follow": 'the finding is right, but what we wanted to do with it doesn\'t follow', 'wrong': 'a number, unit or fact is wrong'}
o += [f'| {k} | {c[k]} | {v} |' for k, v in M.items()] + [f'| **Total** | **{len(A)}** | |', '',
 'The corrected text is in the findings table, and the old text is kept in `audit/AUDIT.csv`. In a few cases the correction has a number the auditor calculated and that isn\'t in the paper. Those keep the old text, with the problem written next to it.', '',
 '**Limits:** the auditors are AI too. Claude checked only a few of the corrections by hand. Findings that no answer uses weren\'t audited. The answers are updated since 24 Dec, see the next part. The key points too, with Sabian\'s OK.', '', *second(), '',
 '## A mistake our script can\'t see', '', 'Some PDF texts lose small raised digits and special signs. So 10^7 became "107" (F1884, F1896, F1901) and a microvolt became a volt (F159). The quote and the number then really are in the text, so the script says it\'s fine. Rule from now on: a number that looks odd gets checked in the PDF itself.', '',
 '## How much of each document is touched', '', '| Document | Findings it uses | Not right as written |', '|---|---:|---:|']
o += [f'| [{d}]({d}.md) | {len(use[d])} | {sum(map(bad, use[d]))} |' for d in use] + ['', '## Key points that were corrected', '', 'In the order of [KEY_POINTS.md](KEY_POINTS.md).', '', '| Finding | Verdict | Problem |', '|---|---|---|']
o += [f"| {link(k)} | {B[k]['verdict']} | {cell(B[k]['problem'])} |" for k in use['KEY_POINTS'] if bad(k)] + ['', '## Everything that was wrong', '', '| Finding | Problem |', '|---|---|']
o += [f"| {link(x['id'])} | {cell(x['problem'])} |" for x in A if x['verdict'] == 'wrong']
open('AUDIT.md', 'w', encoding='utf-8', newline='\n').write('\n'.join(o) + '\n'); print({d: (len(use[d]), sum(map(bad, use[d]))) for d in use})
