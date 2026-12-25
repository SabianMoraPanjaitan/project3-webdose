from tests import *
def onehit(b,E=30.,N=1000000):
    r=run(N,2001650,dict(E=E,cut=100.,size=0,face=(1.5,-1.5,0)),{b} if b else ()); k=int(counts(np.array([E],F))[0]); ok=okrun(r) and r['sl']==[int(v)*k for v in r['fh']]
    for j,s in enumerate((5,15,25)):
        for q,c in((2*j,16),(2*j+1,13)): ex=[0]*30; ex[c]=r['sl'][s]; ok&=r['pf'][q]==ex
    return ok,[int(r['fh'][s]) for s in(5,15,25)]
if __name__=='__main__':
    for b in ('','swap','mirror','gate','xshift','prof_slice','shift1','shift_noclip','nocarry','cut10','type_side'): print(b or 'right engine',onehit(b),flush=True)
