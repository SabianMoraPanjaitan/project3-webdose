"""python check.py F01 : every quote must really be in that paper's text, and every number in 'finding' too."""
import json, re, sys, os
H = os.path.dirname(os.path.abspath(__file__)); sys.stdout.reconfigure(encoding='utf-8')
sq = lambda t: re.sub(r'[^a-z0-9]', '', t.lower().replace('ﬁ', 'fi').replace('ﬂ', 'fl').replace('ﬀ', 'ff').replace('ﬃ', 'ffi'))
KEYS = {'n', 'question', 'finding', 'where', 'quote', 'use_for_us'}; bad = []; C = {}; k = 0
for i, l in enumerate(open(f'{H}/answers/{sys.argv[1]}.jsonl', encoding='utf-8'), 1):
    if not l.strip(): continue
    try: r = json.loads(l)
    except Exception as e: bad.append(f'line {i}: bad JSON {e}'); continue
    if set(r) != KEYS: bad.append(f'line {i}: fields {sorted(set(r) ^ KEYS)}'); continue
    n = str(r['n']); C[n] = C.get(n, 0) + 1; k += 1
    T = open(f'{H}/text/{n}.txt', encoding='utf-8', errors='ignore').read(); s = sq(T)
    if not 4 <= len(r['quote'].split()) <= 14: bad.append(f'line {i} n={n}: quote must be 4 to 14 words')
    if sq(r['quote']) not in s: bad.append(f'line {i} n={n}: quote not in the text')
    nums = set(re.findall(r'\d+(?:\.\d+)?', re.sub(r'(?<=\d),(?=\d{3})', '', T)))
    m = [x for x in re.findall(r'\d+(?:\.\d+)?', re.sub(r'(?<=\d),(?=\d{3})', '', r['finding'])) if x not in nums]
    if m: bad.append(f'line {i} n={n}: numbers not in the text {m}')
print('\n'.join(bad) or 'PASS'); print(k, 'findings', C)
