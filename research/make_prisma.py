"""Draws figures/prisma_flow.svg and .png. Every number is counted from the files in prisma/, nothing is typed in."""
import csv, collections, os, re
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
os.chdir(os.path.dirname(os.path.abspath(__file__))); os.makedirs('figures', exist_ok=True)
rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig'))); P = 'prisma/'; Q = P + 'round2/'
L1, L2 = rd(P + 'search_log.csv'), rd(Q + 'search_log.csv'); s = lambda L: sum(int(x['retrieved']) for x in L)
U1, U2 = len(rd(P + 'records_unique.csv')), len(rd(Q + 'records_new.csv'))
D = collections.Counter(x['final_reason'] for x in rd(P + 'final_list.csv') if x['final'] == 'drop'); D2 = sum(x['status'] == 'drop' for x in rd(Q + 'screening_result.csv'))
both = D['both screeners dropped it'] + D2; typ = D['not an eligible record type (rule 3)']; lang = D['no English abstract (rule 2)']
RL = rd('reading_list.csv'); K = len(rd(P + 'evidence_table.csv')) + len(rd(Q + 'evidence_round2.csv')); st = collections.Counter(x['status'] for x in RL); close = len(RL)
F = rd(P + 'findings_full_text.csv'); ids = {x['n'] for x in F}; T = {x['n'] for x in rd(P + 'evidence_table.csv') + rd(Q + 'evidence_round2.csv')}; other = len(ids - T); bg = len(ids) - other - st['read']
assert U1 + U2 - both - typ - lang == K and sum(D.values()) == both - D2 + typ + lang
b6 = sum(int(x['retrieved']) for x in L2 if x['search'].startswith('B6')); rest = ''.join(f'\n{k}: {v}' for k, v in st.items() if k not in ('read', 'open', 'locked'))
n = lambda v: f'{v:,}'
B = {'a': (.02, .86, .36, .12, f'Round 1: OpenAlex + PubMed\nrecords found: {n(s(L1))}'),
 'b': (.42, .86, .36, .12, f'Round 2\nfour B6 searches: {n(b6)}\nreferences and citing papers: {n(s(L2) - b6)}'),
 'c': (.82, .86, .17, .12, f'Other sources\npapers we knew: {other}'),
 'd': (.02, .69, .36, .10, f'Screened in round 1: {n(U1)}\n(duplicates removed: {n(s(L1) - U1)})'),
 'e': (.42, .69, .36, .10, f'Screened in round 2: {n(U2)}\n(duplicates or seen in round 1: {n(s(L2) - U2)})'),
 'f': (.02, .48, .46, .11, f'Kept: {n(K)}\nkey facts taken from every abstract'),
 'g': (.56, .46, .43, .15, f'Dropped: {n(both + typ + lang)}\nboth screeners dropped it: {n(both)}\nnot an eligible record type: {typ}\nno English abstract: {lang}'),
 'h': (.02, .28, .46, .11, f'Close papers, full read needed: {close}'),
 'i': (.56, .28, .43, .11, f'Background, abstract only: {n(K - close)}\n({bg} of these read in full anyway)'),
 'j': (.02, .04, .46, .15, f'Read in full: {len(ids)}\n({st["read"]} close + {bg} background + {other} other sources)\nfindings saved: {len(F)}'),
 'k': (.56, .04, .43, .15, f'NOT READ YET: {close - st["read"]}\nlisted as open access: {st["open"]}\nprobably locked: {st["locked"]}{rest}')}
fig, ax = plt.subplots(figsize=(10, 9)); ax.axis('off'); ax.set_xlim(0, 1); ax.set_ylim(0, 1.03)
for k, (x, y, w, h, t) in B.items():
    ax.add_patch(plt.Rectangle((x, y), w, h, fc='#fff4d6' if k == 'k' else 'white', ec='#333', lw=1.2)); ax.text(x + w / 2, y + h / 2, t, ha='center', va='center', fontsize=9.5, linespacing=1.4)
ar = lambda p, q: ax.annotate('', q, p, arrowprops=dict(arrowstyle='-|>', color='#333', lw=1.2))
ar((.20, .86), (.20, .79)); ar((.60, .86), (.60, .79)); ar((.20, .69), (.20, .59)); ax.plot([.60, .60, .30], [.69, .65, .65], color='#333', lw=1.2); ar((.30, .65), (.30, .59))
ar((.48, .535), (.56, .535)); ar((.25, .48), (.25, .39)); ar((.48, .335), (.56, .335)); ar((.25, .28), (.25, .19)); ar((.48, .115), (.56, .115))
fig.savefig('figures/prisma_flow.svg', bbox_inches='tight'); fig.savefig('figures/prisma_flow.png', dpi=150, bbox_inches='tight')
print(*[v[4].replace('\n', ' | ') for v in B.values()], sep='\n')
