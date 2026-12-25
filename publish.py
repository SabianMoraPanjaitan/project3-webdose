"""Copies the public part of this project into the GitHub repo in Ubuntu. Then commit and push there.
Only files on the list below go. Lines about private plans are left out. Stops if something private is still in there."""
import glob, os, re, shutil, sys
H = os.path.dirname(os.path.abspath(__file__)); os.chdir(H); sys.stdout.reconfigure(encoding='utf-8')
REPO = sys.argv[1]; assert os.path.isdir(os.path.join(REPO, '.git')), REPO
LIST = ['AGENTS.md', 'METHODOLOGY.md', '.claude/skills/*/SKILL.md', 'LOG.md', 'CHECKLIST.md', 'AI_MISTAKES.md', 'B1_TEST.md', 'B1_RESULTS.md', 'publish.py', 'research/*.md', 'research/*.py', 'research/methodology_source.txt', 'research/*.csv', 'research/audit/methodology_*.csv', 'research/audit/agy_methodology_check.py', 'research/figures/*', 'research/graph/*.py', 'research/graph/*.md', 'research/scoping/*.md',
        'research/prisma/screening_rules.md', 'research/prisma/search_words.md', 'research/prisma/*.py', 'research/prisma/search_log.csv', 'research/prisma/evidence_table.csv', 'research/prisma/findings_full_text.csv', 'research/prisma/findings_basics.csv', 'research/audit/recheck*.csv', 'research/audit/H?.csv', 'research/audit/C?.csv', 'research/audit/new_consensus*.csv', 'research/audit/new_N5*.csv', 'research/audit/guess_list.csv', 'research/audit/unread_picks.csv', 'research/audit/rules_engine/*.py', 'research/prisma/round3/sources.csv', 'research/audit/RULES.md', 'research/audit/*.py', 'research/audit/AUDIT.csv', 'research/audit/AUDIT_R8.csv', 'research/audit/check_*.csv', 'research/audit/changes_*.csv', 'research/audit/last_*.csv', 'research/audit/gaps_*.csv',
        'research/prisma/fulltext/instructions.md', 'research/prisma/fulltext/check.py', 'research/prisma/round2/*.py', 'research/prisma/round2/search_log.csv', 'research/prisma/round2/evidence_round2.csv']
SKIP = re.compile(r'CERN deadline|openlab|21 Jan|Project 1 (still )?comes first', re.I)                                      # these lines are left out of LOG and CHECKLIST
STOP = re.compile(r'openlab|21 Jan|polimi|simrs|kemenkes|rumah sakit|[\w.]+@gmail|C:\\Users|C:/Users|api[_-]?key\s*=\s*\S|\bsk-[A-Za-z0-9]{8}', re.I)   # nothing may go out with one of these
for f in ('LOG.md', 'AI_MISTAKES.md'):                 # their home is the repo, because the build agents write there. Never edit the copies here
    new = open(os.path.join(REPO, f), encoding='utf-8').read(); old = open(f, encoding='utf-8').read() if os.path.exists(f) else ''
    lost = [l for l in old.split('\n') if l.strip() and l not in set(new.split('\n')) and not SKIP.search(l)]
    if lost: sys.exit(f'STOPPED: {f} has {len(lost)} lines here that the repo does not have, like: {lost[0][:120]}')
    open(f, 'w', encoding='utf-8', newline='\n').write(new)
F = sorted({f.replace('\\', '/') for p in LIST for f in glob.glob(p) if os.path.isfile(f)}); out, bad = {}, []
for f in F:
    if f.endswith(('.pdf', '.png', '.svg')):
        assert not f.endswith('.pdf'), f; b = open(f, 'rb').read(); out[f] = b.replace(b'\r\n', b'\n') if f.endswith('.svg') else b; continue
    t = open(f, encoding='utf-8-sig' if f.endswith('.csv') else 'utf-8').read()
    if f in ('LOG.md', 'CHECKLIST.md'): t = '\n'.join(l for l in t.split('\n') if not SKIP.search(l))
    if f.endswith('.md'): t = re.sub(r' \(\[text\]\(prisma/fulltext/text/[^)]*\)\)', '', t)   # the saved paper texts stay on the laptop, so no dead links
    if f != 'publish.py': bad += [f'{f}:{i}: {m.group(0)}' for i, l in enumerate(t.split('\n'), 1) for m in [STOP.search(l)] if m]
    out[f] = t.replace('\r\n', '\n').encode('utf-8')
if bad: print('STOPPED, private words found:\n' + '\n'.join(bad)); sys.exit(1)
big = [f for f, b in out.items() if len(b) > 3_000_000]; assert not big, big
for f, b in out.items():
    p = os.path.join(REPO, f); os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    if not os.path.exists(p) or open(p, 'rb').read() != b: open(p, 'wb').write(b); print('updated', f)
print(len(out), 'files,', sum(map(len, out.values())) // 1024, 'KB')
