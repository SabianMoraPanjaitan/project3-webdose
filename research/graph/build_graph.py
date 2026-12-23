"""Turns our saved research into a Graphify graph. No AI calls, so it costs nothing to rebuild.

Run with Graphify's own Python:   see README.md in this folder
Nodes: questions, topics, kept papers, findings. Links: finding -> paper, question, topic; paper -> question, topic.
Topic links come from the word patterns below, so they mean "mentions this", not "is about this".
"""
import csv, re, os, sys, json, collections
from pathlib import Path
H = Path(__file__).resolve().parent; os.chdir(H.parent); sys.stdout.reconfigure(encoding='utf-8')
from graphify.build import build_from_json
from graphify.cluster import cluster
from graphify.export import to_json, to_html
rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig'))); nt = lambda t: re.sub(r'[^a-z0-9]', '', t.lower())
cl = lambda t: re.sub(r'\s+', ' ', t or '').strip()
Q = {'R1': 'Browser Monte Carlo', 'R2': 'Fast GPU dose engines', 'R3': 'Checking a dose engine', 'R4': 'WebGPU limits and precision', 'R5': 'Formal proofs', 'R6': 'AI mistakes in science code', 'R7': 'Machine learning and dose',
     'B1': 'Our dose against Geant4', 'B2': 'Speed test', 'B3': 'Photon-only dose limits', 'B4': '64-bit dose counter', 'B5': 'Planted bugs', 'B6': 'Same numbers on every GPU', 'B7': 'Denoiser against more photons'}
DOC = dict({q: q + '.md' for q in Q}, B1='R3.md', B2='R2.md', B4='R4.md', B5='R6.md', B7='R7.md')
T = {'Random numbers and seeds': r'random.?number|\bseeds?\b|philox|\brng\b|random.?stream|counter-based', 'Atomic adding of dose': r'atomic', '32-bit and mixed precision': r'float32|fp32|single.?precision|32-bit|mixed.?precision|double precision',
 'Fixed-point and integer sums': r'fixed.?point|64-bit integer|integer (sum|accum|count|arith)|int64', 'Kahan summation': r'kahan|compensated sum', 'Rounding and floating-point order': r'round-?off|rounding|non-?associativ|\bulps?\b',
 'Woodcock (delta) tracking': r'woodcock|delta.?tracking', 'GPU threads waiting (divergence)': r'divergen|\bwarps?\b|event-based|history-based', 'Variance reduction': r'variance reduction|splitting|russian roulette|weight',
 'Compton and photoelectric physics': r'compton|photoelectric|klein|penelope|livermore|binding', 'Cross-section tables': r'cross.?section|look-?up table', 'Kerma and local electron deposit': r'kerma|deposited locally|local deposit|on the spot|electron equilibrium|electronic (dis)?equilibrium',
 'Lung, bone and interfaces': r'\blung|\bbone|interface|heterogen', '511 keV and PET': r'511|\bpet\b|annihilation|positron', 'Gamma index': r'gamma (pass|index|anal|criteri|test)|gamma with|local gamma|3 ?%/ ?3', 'Equivalence test': r'equivalen(t only|ce test|ce margin)|\btost\b|margins? (declared|cover)|confidence interval',
 'Statistical noise': r'uncertaint|\bnois[ey]', 'Preset limits': r'pass (bar|limit)|preset|tolerance|acceptance|no limit set|declared in advance', 'Reporting rules': r'\bitems? \d|checklist|reporting guid|records', 'Bugs in the reference code': r'latent bug|fixed version|opentopas fix|wrongly counted|error in the expert',
 'Speed-up claims': r'speed.?up|times faster|× faster|x faster|acceleration factor', 'WebGPU and WGSL': r'webgpu|wgsl', 'Bounds and memory safety': r'bounds|memory safety|out-of-bounds|buffer', 'Driver and compiler bugs': r'(driver|compiler).{0,25}(bug|fail|issue)|miscompil',
 'Same bits on every device': r'bit-?(wise|identical|exact|equal)|reproducib|determinis', 'Cross-vendor GPUs': r'\bamd\b|cross-(vendor|device|platform)|portab|opencl|\bsycl\b|kokkos', 'Lean, Coq and other provers': r'\blean\b|\bcoq\b|\brocq\b|isabelle|\bhol4?\b|theorem prov|proof assistant',
 'Link from proof to real code': r'proof-to-code|link to real code|differential test|translation|refinement|compiled ptx', 'Planted bugs (mutation testing)': r'mutant|mutation|seeded|planted|fault.?injection', 'Metamorphic tests': r'metamorphic', 'Conservation checks': r'conserv|mass balance|energy balance',
 'AI judging AI': r'llm judge|ai critic|\bcritic\b|ai review|llm-as', 'AI-written code': r'\bllms?\b|language model|\bagents?\b|ai-(written|generated)', 'Units and signs': r'unit conversion|\bunits? error|wrong unit|sign error|flux direction', 'Dose denoising': r'denois', 'Networks that predict dose': r'surrogate|dose prediction|predict(s|ing)? dose|deep.?learning', 'U-Net': r'u-net|unet',
 'Geant4 and GATE': r'geant4|\bgate\b|topas', 'EGSnrc': r'egsnrc|dosxyz|beamnrc', 'Protons': r'proton', 'Electrons in tissue': r'secondary electron|electron (transport|range|track)|csda'}
T = {k: re.compile(v, re.I) for k, v in T.items()}; N, E = [], []; cnt = collections.Counter()
tid = lambda t: 'topic_' + re.sub(r'\W+', '_', t.lower()).strip('_')
def node(i, label, ft, src, loc=None, url=None, **k): N.append(dict(id=i, label=label, file_type=ft, source_file=src, source_location=loc, source_url=url, **k))
def edge(a, b, r, src, sure=True): E.append(dict(source=a, target=b, relation=r, confidence='EXTRACTED' if sure else 'INFERRED', confidence_score=1.0 if sure else .75, source_file=src, weight=1.0))
for q, t in Q.items(): node('question_' + q.lower(), f'{q}: {t}', 'concept', DOC[q])
for t in T: node(tid(t), 'Topic: ' + t, 'concept', 'graph/build_graph.py')
def topics(i, text, src):
    for t, p in T.items():
        if p.search(text): edge(i, tid(t), 'mentions', src, False); cnt[t] += 1
F = rd('prisma/findings_full_text.csv'); full = {x['n'] for x in F}; ft = {nt(x['title']): x['n'] for x in F}; seen = {}
for r, p in (('1', 'prisma/evidence_table.csv'), ('2', 'prisma/round2/evidence_round2.csv')):
    for x in rd(p):
        read = r == '1' and x['n'] in full; i = f"paper_{r}_{x['n'].lower()}"
        if read: seen[x['n']] = i
        s = f"prisma/fulltext/text/{'cudacoq' if x['n'] == '1109' else x['n']}.txt" if read else p
        d = f"[{'READ IN FULL' if read else 'abstract only, closeness ' + x['closeness']}]"
        node(i, cl(f"{x['title']} ({x['year']}) {d} {x['what']}") + ('' if x['key_numbers'] in ('none stated', '') else ' | ' + cl(x['key_numbers'])), 'paper', s, url='https://doi.org/' + x['doi'] if x['doi'] else None)
        for q in x['question'].split('/'):
            if q in Q: edge(i, 'question_' + q.lower(), 'kept_for', p)
        topics(i, x['title'] + ' ' + x['what'], p)
for x in F:
    if x['n'] not in seen:
        i = seen[x['n']] = 'paper_other_' + x['n']; node(i, f"{cl(x['title'])} ({x['year']}) [READ IN FULL]", 'paper', f"prisma/fulltext/text/{x['n']}.txt", url='https://doi.org/' + x['doi'])
for k, x in enumerate(F, 1):
    i = f'finding_f{k:03d}'; s = 'prisma/fulltext/text/' + ('cudacoq' if x['n'] == '1109' else x['n']) + '.txt'
    node(i, f"F{k:03d} {cl(x['finding'])} => {cl(x['use_for_us'])}", 'concept', s, cl(x['where']))
    edge(i, seen[x['n']], 'found_in', s); edge(i, 'question_' + x['question'].lower(), 'answers', s); topics(i, x['finding'], s)
G = build_from_json(dict(nodes=N, edges=E, hyperedges=[], input_tokens=0, output_tokens=0), root=str(H.parent)); C = cluster(G)
(H / 'graphify-out').mkdir(exist_ok=True); ok = to_json(G, C, str(H / 'graphify-out/graph.json'), force=True)
print(len(N), 'nodes in,', G.number_of_nodes(), 'in the graph;', len(E), 'links in,', G.number_of_edges(), 'in the graph;', len(C), 'groups')
print('findings without a topic:', sum(1 for n in N if n['id'].startswith('finding') and not any(e['source'] == n['id'] and e['relation'] == 'mentions' for e in E)))
print(cnt.most_common())
try: to_html(G, C, str(H / 'graphify-out/graph.html'))
except Exception as e: print('no picture:', e)
