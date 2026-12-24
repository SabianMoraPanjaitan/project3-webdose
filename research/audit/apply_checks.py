"""Puts the fixes from check_<DOC>.csv into the document. Usage: python audit/apply_checks.py B6 R2 ... [--write]"""
import csv,sys
W='--write' in sys.argv
for d in [a for a in sys.argv[1:] if a!='--write']:
    f='audit/KEY_POINTS_draft.md' if d=='KEY_POINTS' else d+'.md'
    s=open(f,encoding='utf-8',newline='').read(); nl='\r\n' if '\r\n' in s else '\n'; s=s.replace('\r\n','\n')
    n=0; bad=[]
    for r in csv.DictReader(open(f'audit/check_{d}.csv',encoding='utf-8-sig')):
        if r['verdict'].strip()!='fix': continue
        a,b=r['fix_old'].replace('\r\n','\n'),r['fix_new'].replace('\r\n','\n')
        if a and s.count(a)==1: s=s.replace(a,b); n+=1
        else: bad.append((r['finding'],s.count(a) if a else 'empty'))
    print(d,'fixes that fit:',n,'| by hand:',bad)
    if W: open(f,'w',encoding='utf-8',newline='').write(s.replace('\n',nl))
