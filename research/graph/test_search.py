"""Fair test: does the graph find the right findings with less text than plain search?
Right answers = the findings cited in the question documents. Tokens are estimated as characters / 4."""
import csv, re, subprocess, collections, sys
sys.stdout.reconfigure(encoding='utf-8')
F = list(csv.DictReader(open('../prisma/findings_full_text.csv', encoding='utf-8-sig')))
TEST = [('random numbers: can photons be copies of each other', 'random seed|random number|philox', 'Topic: Random numbers and seeds', '261 155 269 268 147'),
 ('dose error from adding with 32-bit atomics', 'atomic|float32|kahan', 'Topic: Atomic adding of dose', '58 59 259 62 255 57'),
 ('gamma pass rate when the dose is noisy', 'gamma', 'Topic: Gamma index', '4 5'),
 ('equivalence test with confidence interval and margin', 'equivalen|margin|confidence interval', 'Topic: Equivalence test', '13 14 15 16 218 203'),
 ('which check catches planted bugs', 'mutant|mutation|seeded|gate caught', 'Topic: Planted bugs (mutation testing)', '130 125 127 89 108 107'),
 ('how is the proof linked to the code that runs', 'proof|prove', 'Topic: Link from proof to real code', '274 283 292 301 281 315'),
 ('speedup compared with one CPU thread', 'speedup|times faster|thread', 'Topic: Speed-up claims', '28 29 35 37 185 34')]
def g(*a): return subprocess.run(['graphify', 'query', *a, '--graph', 'graphify-out/graph.json'], capture_output=True, text=True, encoding='utf-8').stdout
from find import search
from concurrent.futures import ThreadPoolExecutor
def grep(p): return '\n'.join(f"F{i:03d} " + ','.join(x.values()) for i, x in enumerate(F, 1) if re.search(p, ' '.join(x.values()), re.I))
def run(t):
    q, pat, topic, ans = t
    return [('graph, question', g(q, '--budget', '3000')), ('graph, topic', g('findings', '--seed', topic, '--depth', '1', '--budget', '3000')), ('grep in the csv', grep(pat)), ('find.py, top 15', search(q)), ('find.py, top 30', search(q, 30))]
with ThreadPoolExecutor(4) as p: OUT = list(p.map(run, TEST))
tot = collections.defaultdict(lambda: [0, 0, 0])
for (q, pat, topic, ans), out4 in zip(TEST, OUT):
    A = {f'F{int(a):03d}' for a in ans.split()}; print(f'\n{q}  ({len(A)} right answers)')
    for name, out in out4:
        f = len(A & set(re.findall(r'\bF\d{3}\b', out))); t = len(out) // 4; z = tot[name]; z[0] += f; z[1] += len(A); z[2] += t; print(f'   {name:22} {f}/{len(A)} found, about {t:,} tokens')
print('\nTOTAL'); [print(f'   {k:22} {v[0]}/{v[1]} found, about {v[2]:,} tokens') for k, v in tot.items()]
