"""Settles the undecided records with the wide rules (Sabian, 23 Dec 2026) and writes final_list.csv."""
import csv, json, sys, collections
sys.stdout.reconfigure(encoding='utf-8')
rd = lambda f: list(csv.DictReader(open(f, encoding='utf-8-sig')))
A = rd('screening_result.csv'); S = {r['n']: r for r in rd('to_decide.csv')}
F = json.load(open('exports/found_abstracts.json', encoding='utf-8'))
NOT_ENGLISH = set('804 754 628 817 813 661'.split())            # rule 2
NOT_A_PAPER = set('608 721 557 572 690 485 487 435 390 374 411'.split())  # rule 3: books, courses, talks, empty session slots
MACHINE = set('280 229 366 396 264 253 180 341 265 299 276 545 135 61 413'.split())
out = []
for r in A:
    n, st = r['n'], r['status']
    if st == 'keep': f, w = 'keep', 'both screeners kept it'
    elif st == 'drop': f, w = 'drop', 'both screeners dropped it'
    elif n in NOT_ENGLISH: f, w = 'drop', 'no English abstract (rule 2)'
    elif n in NOT_A_PAPER: f, w = 'drop', 'not an eligible record type (rule 3)'
    elif 'keep' in (r['A'], r['B']): f, w = 'keep', 'one screener kept it'
    elif n in MACHINE: f, w = 'keep', 'validation of one machine or setup, kept under the wide rules'
    elif S[n]['suggestion'] == 'keep': f, w = 'keep', 'settled by Claude: fits the rules'
    elif 'R4' in r['question'] and r['A'] == r['B'] == 'unsure': f, w = 'keep', 'possible WebGPU computing, kept under the wide rules'
    elif S[n]['suggestion'] == 'get abstract': f, w = 'keep', 'title fits, abstract still missing'
    else: f, w = 'keep', 'background: at least one screener was unsure'
    if n in F and not r['abstract']: r['abstract'] = F[n]['text']
    r['final'], r['final_reason'] = f, w; r['group'] = '' if f == 'drop' else 'background' if w.startswith('background') else 'main'; out.append(r)
c = ['n', 'final', 'group', 'final_reason', 'question', 'year', 'title', 'authors', 'source', 'type', 'doi', 'oa', 'A', 'B', 'reason_A', 'reason_B', 'abstract']
with open('final_list.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, c, extrasaction='ignore'); w.writeheader(); w.writerows(out)
K = [r for r in out if r['final'] == 'keep']
print(len(out), collections.Counter(r['final'] for r in out)); print(collections.Counter(r['final_reason'] for r in out))
Q = collections.Counter(r['question'].split('/')[0] for r in K); print('first question', sorted(Q.items()), sum(Q.values()))
print('kept without abstract', sum(not r['abstract'] for r in K))
print('groups', collections.Counter(r['group'] for r in K))
assert len(out) == 1889 and len({r['n'] for r in out}) == 1889
assert all(r['final'] == 'keep' for r in out if 'keep' in (r['A'], r['B']) and r['n'] not in NOT_ENGLISH | NOT_A_PAPER)
assert all(r['final'] == 'drop' for r in out if r['A'] == r['B'] == 'drop')
print('checks passed')
