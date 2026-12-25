"""Makes ../METHODOLOGY.md from methodology_source.txt: turns {{F1395}} into a link to the finding. Stops if a finding doesn't exist."""
import re, glob, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__))); D = {d: open(d, encoding='utf-8').read() for d in ['R1.md','R2.md','R3.md','R4.md','R5.md','R6.md','R7.md','B3.md','B6.md','R8.md']}
def link(m):
    k = m.group(1); d = next((d for d, t in D.items() if f'id="{k.lower()}"' in t), None)
    if not d: sys.exit(f'{k} not found')
    return f'[{k}](research/{d}#{k.lower()})'
s = re.sub(r'\{\{([FG]\d+)\}\}', link, open('methodology_source.txt', encoding='utf-8').read())
open('../METHODOLOGY.md', 'w', encoding='utf-8', newline='\n').write(s); print(len(s.split()), 'words')
