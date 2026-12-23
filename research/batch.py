"""python batch.py J 4 60000 : next reading batches. Letter, how many batches, about how many words per batch, then questions to leave for later. Writes batches.csv, so no paper is given out twice."""
import csv, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding='utf-8')
rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig'))) if os.path.exists(p) else []
L, N, W = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ORDER = 'R3 R4 B6 R2 B3 R5 R6 R7'.split()
B = rd('batches.csv'); given = {x['id'] for x in B}; ok = {x['id']: int(x['words']) for x in rd('open_downloads.csv') if x['result'] == 'ok'}
skip = {x['id'] for x in rd('fulltext_status.csv') if x['status'].startswith('out') or x['status'] == 'no access'}; R = [x for x in rd('reading_list.csv') if x['status'] in ('open', 'downloaded') and x['id'] not in given and x['id'] not in skip and x['document'] not in sys.argv[4:]]
for x in R:
    p = f"prisma/fulltext/text/{x['id'].split('-', 1)[1]}.txt"
    if x['id'] not in ok and x['status'] == 'downloaded' and os.path.exists(p): ok[x['id']] = len(open(p, encoding='utf-8', errors='ignore').read().split())
R = sorted((x for x in R if x['id'] in ok), key=lambda x: (-int(x['closeness']), ORDER.index(x['document']), x['id']))
k = max([int(x['batch'][1:]) for x in B if x['batch'][0] == L] or [0])
for _ in range(N):
    if not R: break
    k += 1; b = f'{L}{k:02d}'; q = R[0]['document']; s = 0; print(f'\n{b} ({q})')
    for x in [y for y in R if y['document'] == q]:
        w = ok[x['id']]
        if s and s + w > W: continue
        s += w; R.remove(x); B.append({'batch': b, 'id': x['id'], 'document': q, 'words': w}); print(f"  {x['id'].split('-', 1)[1]}: {x['title'][:80]} ({w})")
    print('  words:', s)
with open('batches.csv', 'w', encoding='utf-8-sig', newline='') as f: w = csv.DictWriter(f, ['batch', 'id', 'document', 'words']); w.writeheader(); w.writerows(B)
print('\nleft over, downloaded but not in a batch:', len(R))
