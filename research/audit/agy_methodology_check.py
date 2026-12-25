import sys,json,glob,pickle,numpy as np
sys.path.insert(0,'m_builder')
G=np.array([json.load(open(f))['slice_keV'] for f in sorted(glob.glob('g4runs/*.json'))])
R=pickle.load(open('m_builder/runs.pkl','rb')); ks=[k for k in R if k.startswith('b1_') and k!='b1_f32']; 
def sl(C):
    C=np.array(C); return (C[:30].astype(float) if C.ndim==1 else C[:30]@np.array([1.,2.**32]) if C.shape[1]==2 else C.sum(0)[:30].astype(float))
B=np.array([sl(R[k]['C']) for k in ks]); print(len(ks),'trial engine runs',G.shape,B.shape)
r=np.random.default_rng(1)
Lg=np.log(G); Lb=np.log(B); X=np.vstack([Lg-Lg.mean(0),Lb-Lb.mean(0)]); n=len(X)-2; S=X.T@X/n; sd=np.sqrt(np.diag(S)); C=S/np.outer(sd,sd)
off=C[np.triu_indices(30,1)]; print('noise per run, first/last slice %',100*sd[0],100*sd[-1],'mean correlation',off.mean(),'neighbours',np.diag(C,1).mean(),'spread expected from chance',1/np.sqrt(n))
def df(S2): return np.trace(S2)**2/np.sum(S2*S2)
# unbiased sum of squared covariances: E[tr(S^2)] = tr(T^2)+(tr(T^2)+tr(T)^2)/n
tr2=(np.sum(S*S)-np.trace(S)**2/n)/(1+1/n); print('effective number of independent slices',np.trace(S)**2/tr2,'naive',df(S))
def fa(T,lo=.5,hi=2,N=200000):
    w,_=np.linalg.eigh(T); w=np.clip(w,0,None); a=(r.chisquare(9,(N,30))@w); b=(r.chisquare(9,(N,30))@w); q=a/b; return np.mean((q<lo)|(q>hi)),q.std()
D=np.diag(np.diag(S)); print('false alarm, independent',fa(D),' measured correlations (too pessimistic, noisy)',fa(S))
print('observed ratio trial(first 10)/G4', Lb[:10].var(0,ddof=1).sum()/Lg.var(0,ddof=1).sum(), Lb[10:20].var(0,ddof=1).sum()/Lg.var(0,ddof=1).sum())
