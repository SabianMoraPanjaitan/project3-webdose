"""Puts a rewritten answer into its document: python assemble.py R3 R4
Takes sections 5 to 8 from prisma/fulltext/rewrite/<DOC>_new.md, turns {F123} into named links, keeps the old text in old/."""
import csv, glob, os, re, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
F = list(csv.DictReader(open('prisma/findings_full_text.csv', encoding='utf-8-sig')))
NAME, HOME = {}, {}
for d in glob.glob('[RB][0-9].md'):
    for l in open(d, encoding='utf-8').read().split('\n'):
        m = re.match(r'\| <a id="f(\d+)"></a>', l)
        if not m: continue
        u = re.search(r'\| \[([^\]]+)\]\(http', l) or re.search(r'\| ([^|\[\]]+? \d{4}), ', l); NAME[int(m[1])] = u[1]; HOME[int(m[1])] = d
ALSO = {'R3': ' Also holds the literature for **B1** (our Geant4 test, [locked](../B1_TEST.md)).', 'R2': ' Also holds the literature for **B2** (speed).',
        'R4': ' Also holds the literature for **B4** (our 64-bit dose counter).', 'R6': ' Also holds the literature for **B5** (planting bugs on purpose), our main research idea.',
        'R7': ' Also holds the literature for **B7**, which comes last.', 'B3': ' This is only the literature part: B3 itself gets answered by building.', 'B6': ' This is only the literature part: B6 itself gets answered by building.'}
def link(m):
    i = int(m[1]); assert i in NAME, f'{D}: F{i} does not exist'
    return f"[{NAME[i]}, F{i:03d}]({'' if HOME[i] == D + '.md' else HOME[i]}#f{i:03d})"
for D in sys.argv[1:]:
    new = open(f'prisma/fulltext/rewrite/{D}_new.md', encoding='utf-8').read().strip()
    assert [h[:5] for h in re.findall(r'^## .*', new, re.M)] == ['## 5.', '## 6.', '## 7.', '## 8.'], D + ': wrong headings'
    c = {int(x) for x in re.findall(r'\{F(\d+)\}', new)}; p = {F[i - 1]['n'] for i in c}
    new = re.sub(r'(?<=\})\s*,?\s*(?=\{F)', ', ', new); new = re.sub(r'\{F(\d+)\}', link, new)
    assert not re.search(r'\{F|\bF\d{3,4}\b(?!\]\()', new), D + ': a source is not in the right form'
    s = open(D + '.md', encoding='utf-8').read(); a, b = s.index('## 5. Results'), s.index('## 9. ')
    os.makedirs('old', exist_ok=True)
    if not os.path.exists(f'old/{D}_answer_before_rewrite.md'): open(f'old/{D}_answer_before_rewrite.md', 'w', encoding='utf-8', newline='\n').write(s[a:b])
    s = s[:a] + new + '\n\n' + s[b:]
    s = re.sub(r'^\*\*Status \(.*?\):\*\* .*$', lambda m: f"**Status (23 Dec 2026, evening):** answer rewritten with everything read so far. It cites {len(c)} findings from {len(p)} papers. Some close papers aren't read yet (section 4)." + ALSO.get(D, ''), s, count=1, flags=re.M)
    open(D + '.md', 'w', encoding='utf-8', newline='\n').write(s); print(D, len(new.split()), 'words,', len(c), 'findings from', len(p), 'papers')
