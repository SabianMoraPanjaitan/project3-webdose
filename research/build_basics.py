"""python build_basics.py : collects the checked reading batches of R8 (the basics) in prisma/findings_basics.csv and fills the tables in R8.md.
R8 is a hand-picked list, so it stays out of the PRISMA table. Findings are numbered G001, G002, ... New batches go at the end, so numbers never change."""
import csv, json, os, re, subprocess, sys
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding='utf-8')
P = 'prisma/findings_basics.csv'; K = ['id', 'batch', 'source', 'question', 'finding', 'use_for_us', 'where', 'quote', 'audit']
SRC = {  # short name, type, link
 'H4': ('Ampere GA102 whitepaper, NVIDIA', 'company document', 'https://images.nvidia.com/aem-dam/en-zz/Solutions/geforce/ampere/pdf/NVIDIA-ampere-GA102-GPU-Architecture-Whitepaper-V1.pdf'),
 'H5': ('Goldberg 1991, with a later appendix', 'paper', 'https://docs.oracle.com/cd/E19957-01/806-3568/ncg_goldberg.html'),
 'H6': ('Floating Point and IEEE 754, NVIDIA', 'company document', 'https://docs.nvidia.com/cuda/floating-point/index.html'),
 'H8': ('Aila and Laine 2009', 'paper', 'https://research.nvidia.com/publication/2009-08_understanding-efficiency-ray-traversal-gpus'),
 'H9': ('Laine, Karras and Aila 2013', 'paper', 'https://research.nvidia.com/publication/2013-07_megakernels-considered-harmful-wavefront-path-tracing-gpus'),
 'P5': ('Salmon and others 2011 (Philox)', 'paper', 'https://www.thesalmons.org/john/random123/papers/random123sc11.pdf'),
 'P7': ('Hamilton and others 2017', 'paper', 'https://www.osti.gov/biblio/1414707'),
 'P9': ('Impact of photon cross section uncertainties on depth dose, 2016', 'preprint', 'https://arxiv.org/abs/1603.08890'),
 'A1': ('Long-running Claude, Anthropic 2026', 'company article', 'https://www.anthropic.com/research/long-running-claude'),
 'A2': ('Effective harnesses, Anthropic', 'company article', 'https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents'),
 'A3': ('C compiler with parallel Claudes, Anthropic', 'company article', 'https://www.anthropic.com/engineering/building-c-compiler'),
 'A4': ('Evals for AI agents, Anthropic', 'company article', 'https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents'),
 'A5': ('Emergent misalignment from reward hacking, Anthropic 2025', 'preprint', 'https://arxiv.org/abs/2511.18397'),
 'A6': ('Monitoring reasoning models, OpenAI 2025', 'preprint', 'https://arxiv.org/abs/2503.11926'),
 'A7': ('Why language models hallucinate, OpenAI 2025', 'preprint', 'https://arxiv.org/abs/2509.04664'),
 'A8': ('AlphaEvolve, Google DeepMind 2025', 'preprint', 'https://arxiv.org/abs/2506.13131'),
 'A9': ('GPU kernels with DeepSeek-R1, NVIDIA', 'company article', 'https://developer.nvidia.com/blog/automating-gpu-kernel-generation-with-deepseek-r1-and-inference-time-scaling/'),
 'A10': ('Physics is all you need? 2026', 'preprint', 'https://arxiv.org/abs/2605.30353'),
 'A11': ('Reward hacking by research agents 2026', 'preprint', 'https://arxiv.org/abs/2609.28614'),
 'W1': ('WGSL standard, 28 Nov 2026', 'standard', 'https://www.w3.org/TR/2026/CRD-WGSL-20261128/'),
 'W2': ('WebGPU standard, 16 Nov 2026', 'standard', 'https://www.w3.org/TR/2026/CRD-webgpu-20261116/'),
 'RT': ('Rattle, verified ray tracer, Anthropic 2026', 'software document', 'https://github.com/anthropics/rattle/blob/main/rattle/examples/ray_tracer/README.md'),
 'RR': ('Rattle, main README, Anthropic 2026', 'software document', 'https://github.com/anthropics/rattle')}
F = list(csv.DictReader(open(P, encoding='utf-8-sig'))) if os.path.exists(P) else []
done = {x['batch'] for x in F}
for f in sorted(os.listdir('prisma/fulltext/answers')):
    b = f[:-6]
    if not re.fullmatch(r'K\d\d\.jsonl', f) or b in done: continue
    r = subprocess.run([sys.executable, 'prisma/fulltext/check.py', b], capture_output=True, text=True, encoding='utf-8').stdout
    if not r.startswith('PASS'): print(b, 'not added yet:', r[:300]); continue
    for l in open('prisma/fulltext/answers/' + f, encoding='utf-8'):
        if l.strip(): x = json.loads(l); F.append({'id': f'G{len(F) + 1:03d}', 'batch': b, 'source': str(x['n']), **{k: x[k] for k in K[3:8]}, 'audit': ''})
    print(b, 'added')
with open(P, 'w', encoding='utf-8-sig', newline='') as g: w = csv.DictWriter(g, K); w.writeheader(); w.writerows(F)
c = lambda t: re.sub(r'\s+', ' ', t).replace('|', '/').strip(); o = []
bad = lambda x: '' if not x.get('audit') or x['audit'].startswith('checked') else f"<br>**Audit, {c(x['audit']).replace(':', ':**', 1)}"
for s in SRC:
    X = [x for x in F if x['source'] == s]
    if not X: continue
    n, t, u = SRC[s]; o += [f'### {s}. [{n}]({u})', '', f'Type: {t}. {len(X)} findings.', '', '| ID | For | Finding | Place | What we do with it |', '|---|---|---|---|---|']
    o += [f"| <a id=\"{x['id'].lower()}\"></a>{x['id']} | {x['question']} | {c(x['finding'])} | {c(x['where'])} | {c(x['use_for_us'])}{bad(x)} |" for x in X] + ['']
if os.path.exists('R8.md'):
    s = open('R8.md', encoding='utf-8').read()
    s = re.sub(r'(<!-- AUTO basics -->).*?(<!-- END -->)', lambda m: m[1] + '\n' + '\n'.join(o).strip() + '\n' + m[2], s, flags=re.S); open('R8.md', 'w', encoding='utf-8', newline='\n').write(s)
print(len(F), 'findings from', len({x['source'] for x in F}), 'sources')
