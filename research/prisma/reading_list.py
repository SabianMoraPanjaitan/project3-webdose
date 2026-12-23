"""Papers to read in full: closeness 3, plus the ones Claude added by hand."""
import csv, collections, sys
sys.stdout.reconfigure(encoding='utf-8')
ADD = {'10.1002/mp.17899': 'closest rival', '10.1088/1361-6560/ad694f': 'full GPU engine with agreement test', '10.1007/s41365-021-00866-2': 'GPU brachytherapy engine, scored low only because it has no abstract',
       '10.1145/3763075': 'WebGPU data races', '10.1002/mp.17678': 'which Geant4 physics to trust', '10.1016/j.ejmp.2025.105700': 'denoising with the noise map', '10.23919/date.2019.8715160': 'proofs on compiled GPU code'}
HAVE = {'10.1002/mp.14143': 'ARCHER-RT_2020.pdf', '10.1088/1361-6560/ab98d1': 'kerma-slabs_2020.pdf', '10.1002/mp.13888': 'gamma-noise_2020.pdf', '10.23919/date.2019.8715160': 'cuda-coq_2019.pdf'}
T = [r for r in csv.DictReader(open('evidence_table.csv', encoding='utf-8-sig')) if r['closeness'] == '3' or r['doi'] in ADD]
assert set(ADD) <= {r['doi'] for r in T}, set(ADD) - {r['doi'] for r in T}
for r in T:
    r['added'] = ADD.get(r['doi'], '') if r['closeness'] != '3' else ''
    r['access'] = 'have PDF: ' + HAVE[r['doi']] if r['doi'] in HAVE else 'locked' if r['oa'] == 'closed' else 'check' if not r['oa'] else 'free'
c = ['n', 'question', 'access', 'year', 'title', 'doi', 'key_numbers', 'use_for_us', 'added']
with open('reading_list.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, c, extrasaction='ignore'); w.writeheader(); w.writerows(sorted(T, key=lambda r: r['question']))
print(len(T), collections.Counter(r['access'].split(':')[0] for r in T))
for r in T:
    if r['access'] in ('locked', 'check'): print(r['access'], r['doi'], r['title'][:80])
