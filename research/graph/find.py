"""Search our saved findings and kept papers by words. No AI, instant.
python find.py "dose error from 32-bit atomics" [how many, default 15] [--papers]"""
import csv, re, sys, math, collections, os
H = os.path.dirname(os.path.abspath(__file__)) + '/../prisma/'
W = lambda t: [w[:6] for w in re.findall(r'[a-z0-9]{3,}', t.lower())]
rd = lambda p: list(csv.DictReader(open(H + p, encoding='utf-8-sig')))
def load(papers=False):
    if papers: return [(f"{r}-{x['n']}", f"{x['title']} ({x['year']}) {x['what']} | {x['key_numbers']}", f"{x['question']}, closeness {x['closeness']}, {x['doi']}") for r, p in ((1, 'evidence_table.csv'), (2, 'round2/evidence_round2.csv')) for x in rd(p)]
    return [(f'F{i:03d}', x['finding'], f"{x['title'][:50]}, {x['where']}, for {x['question']}", x['use_for_us']) for i, x in enumerate(rd('findings_full_text.csv'), 1)]
def search(q, n=15, papers=False):
    A = load(papers); D = [W(' '.join(a[1:])) for a in A]; df = collections.Counter(w for d in D for w in set(d))
    s = [(sum(math.log(len(D) / df[w]) for w in set(W(q)) if w in d), -i) for i, d in enumerate(D)]
    return '\n'.join(f'{A[-i][0]} {A[-i][1]} [{A[-i][2]}]' for v, i in sorted(s, reverse=True)[:n] if v)
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); a = [x for x in sys.argv[1:] if x != '--papers']
    print(search(a[0], int(a[1]) if len(a) > 1 else 15, '--papers' in sys.argv))
