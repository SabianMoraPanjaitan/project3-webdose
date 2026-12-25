import numpy as np, sys, json, time
from scipy.stats import chi2
from eng import *
lE=np.log(G['energy_keV']);lc=np.log(G['compton_per_cm']);lp=np.log(G['photoelectric_per_cm'])
def mu64(E): return np.exp(np.interp(np.log(E),lE,lc)),np.exp(np.interp(np.log(E),lE,lp))
def chi(o,e): return float(((o-e)**2/e).sum())
# --- function tests (small test shaders)
def t_philox(b):
    r=np.random.default_rng(1); c=r.integers(0,2**32,(4,4096),dtype=np.uint64)
    a=philox(*c,12345,rounds=7 if 'philox7' in b else 10); 
    def ref(c,k):
        c=[int(v) for v in c];k0,k1=k,0
        for i in range(10):
            if i:k0=(k0+0x9E3779B9)%2**32;k1=(k1+0xBB67AE85)%2**32
            A=c[0]*0xD2511F53;B=c[2]*0xCD9E8D57;c=[(B>>32)^c[1]^k0,B%2**32,(A>>32)^c[3]^k1,A%2**32]
        return c
    return all([int(a[j][i]) for j in range(4)]==ref(c[:,i],12345) for i in range(0,4096,8)),''
def t_decimal(b):
    v=u01(np.array([0,0xffffffff],U)); return bool(v[0]==2.0**-24 and v[1]==1-2.0**-24),''
def t_table(b):
    ok=(np.log(G['compton_per_cm']).astype(F)==LC).all()&(np.log(G['photoelectric_per_cm']).astype(F)+(F(np.log(1.5)) if 'pe15' in b else 0)==LP).all()
    Em=np.sqrt(G['energy_keV'][1:]*G['energy_keV'][:-1]);c,p=mus(Em.astype(F),b);C,P=mu64(Em.astype(F).astype(float)); m=max(abs(c/C-1).max(),abs(p/P-1).max())
    return bool(ok and m<2e-5),'halfway %.5f%%'%(100*m)
def t_counter(b):
    def add(d):   # sequential atomicAdd with the carry rule
        cs=np.cumsum(d.astype(np.uint64)); low=cs&np.uint64(0xffffffff); old=np.concatenate([[0],low[:-1]]).astype(np.uint64)
        car=0 if 'nocarry' in b else int((((old+d)&np.uint64(0xffffffff))<old).sum()); return car*2**32+int(low[-1])
    r=np.random.default_rng(2); ok=True
    for d in ([0xffffffff,1],[0,0],[2143284736]*3,r.integers(0,2143284737,2**22)): d=np.array(d,np.uint64); ok&=add(d)==int(d.sum())
    return ok,''
def t_numbers(b):
    n=2**21; h=np.zeros(n+64,int)
    for j in jobs(n,100000,b): np.add.at(h,j,1)
    return bool((h[:n]==1).all() and h[n:].sum()==0),''
def t_start(b):
    n=10**6; w=philox(np.arange(n),0,0,0,2000700); x=F(10)*(u01(w[0])-F(.5));y=F(10)*(u01(w[1])-F(.5))
    h=np.histogram2d(x,y,bins=10,range=[[-5,5]]*2)[0]; c=chi(h,n/100); return c<180.8 and max(abs(x).max(),abs(y).max())<5,'%.1f'%c
def t_angle(b):
    n=10**6; out=[]; ok=True
    for i,E in enumerate((511,200,60,20)):
        c,e,er=scatter(np.arange(n),2001000+i,np.ones(n,int),np.full(n,F(E)),b)
        g=np.linspace(-1,1,200001); q=1/(1+E/E0*(1-g)); f=q*q*(q+1/q-1+g*g); cdf=np.concatenate([[0],np.cumsum((f[1:]+f[:-1])/2)]);cdf/=cdf[-1]
        ed=np.interp(np.linspace(0,1,51),cdf,g); x=chi(np.histogram(c,ed)[0],n/50); rel=abs(e/(float(F(E))/(1+float(F(E))/E0*(1-c.astype(float))))-1).max()
        ok&=x<111.1 and rel<5e-6 and not er.any(); out.append('%.0f/%.1e'%(x,rel))
    return bool(ok),' '.join(out)
def t_direction(b):
    n=10**6; s,c=.5,np.sqrt(.75); ok=True; W=[0,0]; r=np.random.default_rng(3); L=[(s,0,c),(0,s,c),(s/2**.5,s/2**.5,c),(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1),None]
    for i,d in enumerate(L):
        m=n if d else 10**5
        w=philox(np.arange(m),0,1,0,2001100+i); ct,_,_=scatter(np.arange(m),2001100+i,np.ones(m,int),np.full(m,F(E0)),b)
        if d: o=np.tile(np.array(d,F),(m,1)).T
        else:
            sp=10**r.uniform(-7,-1,m);a=r.uniform(0,2*np.pi,m);o=np.stack([sp*np.cos(a),sp*np.sin(a),-np.sqrt(1-sp**2)]).astype(F)
        ph=PI*(F(2)*u01(w[2])-F(1)); 
        if 'phi_half' in b: ph=abs(ph)
        nx=np.array(norm(*newdir(*o,ct,ph,b))[:3],float); O=o.astype(float)
        e=np.nanmax(abs((nx*O).sum(0)/np.linalg.norm(O,axis=0)-ct)) if not np.isnan(nx).any() else 9
        ref=np.where(abs(O[0])<.6,np.array([[1.],[0],[0]]),np.array([[0],[1.],[0]])); t1=np.cross(ref.T,O.T); t1/=np.linalg.norm(t1,axis=1)[:,None]; t2=np.cross(O.T,t1)
        an=np.arctan2((nx.T*t2).sum(1),(nx.T*t1).sum(1)); x=chi(np.histogram(np.nan_to_num(an),36,(-np.pi,np.pi))[0],m/36); W=[max(W[0],e),max(W[1],x)]
    return W[0]<5e-4 and W[1]<89.9,'%.1e %.0f'%tuple(W)
# --- engine tests
def okrun(r):
    n=r['n']; return r['fin']==n and r['psum']==n*(n-1)//2 and not any(r['err'].values()) and r['npe']+r['ncut']+r['nleft']==n and sum(r['sl'])+r['left']==n*int(counts(np.array([r['o']['E']],F))[0])
def expect_first(seed,o,n=1000):
    w=[v.astype(float) for v in map(u01,philox(np.arange(n),0,0,0,seed))]; w1=[u01(v).astype(float) for v in philox(np.arange(n),0,1,0,seed)]
    st=np.stack([10*(w[0]-.5),10*(w[1]-.5),0*w[0]],1); C,P=mu64(float(F(o['E']))); path=-np.log(w1[0])/(C+P); lim=1e-4*path+1e-5
    z=path; sl=np.where(z<30,np.floor(z),30); nb=abs(z-np.rint(z))<lim; ty=np.where(z<30,np.where(w1[1]*(C+P)<P,2,1),0); return st,path,lim,sl,nb,ty,abs(w1[1]-P/(C+P))<1e-5,w1[2]
def t_pbp(b,extra=False):
    ok=True;nt=''
    for i,E in enumerate((E0,30.)):
        sd=3141592+i; r=run(1000,sd,dict(E=E),b); R=r['rec']; st,path,lim,sl,nb,ty,nt_,uph=expect_first(sd,dict(E=E))
        ok&=okrun(r) and bool((abs(R['start']-st)<1e-5).all()&(abs(R['path']-path)<lim).all()&((R['slice']==sl)|nb).all()&((R['type']==ty)|nt_|nb).all())
        if extra:  # proposed: cosine and new direction of the first scatter, worked out outside
            m=np.where((R['type']==1)&(ty==1))[0]; e=float(F(E))/E0; c=np.full(1000,np.nan); bad=np.zeros(1000,bool)
            for t in range(1,129):
                w=philox(np.arange(1000),0,1,t,sd);u1=u01(w[0]).astype(float);u2=u01(w[1]).astype(float);cc=2*u1-1;q=1/(1+e*(1-cc));f=q*q*(q+1/q-1+cc*cc)/2
                op=np.isnan(c); bad|=op&(abs(u2-f)<1e-5); c=np.where(op&(u2<f),cc,c)
                if not np.isnan(c).any():break
            ph=np.pi*(2*uph-1);s=np.sqrt(1-c*c);D=np.stack([s*np.cos(ph),s*np.sin(ph),c],1); m=m[~bad[m]]
            ok&=bool((abs(R['cos'][m]-c[m])<1e-5).all() and (abs(R['ndir'][m]-D[m])<1e-3).all())
    return bool(ok),nt
def t_nohit(r):
    n=r['n']; ed=np.exp(-.0961871*np.arange(31)); e=n*np.append(ed[:-1]-ed[1:],ed[-1]); x=chi(np.append(r['fh'],r['nohit']),e); s=r['nohit']/n/.055821-1
    return x<82.0 and abs(s)<.0055*7**.5,'chi %.0f, no-hit %+.2f%%'%(x,100*s)
def t_hits(r):
    n=r['n']; v=np.array([r['ncomp']/n/4.3004,r['npe']/n/.11343,r['left']/2**22/n/188.382])-1; return bool((abs(v)<np.array([.0012,.004,.0011])*7**.5).all()),'%+.2f %+.2f %+.2f%% (limits at 14M: .12 .40 .11)'%tuple(100*v)
def t_cut(b,N):
    r=run(N,2001300,dict(cut=100),b); s=r['ncut']/N/.306993-1; return okrun(r) and abs(s)<.0095,'%+.2f%%'%(100*s)
def t_axes(b):
    r=run(200000,2001600,dict(face=(2,-1,0)),b); R=r['rec']; h=R['type']>0; ok=okrun(r)
    for P in (R['start'],R['pos'][h]): ok&=bool((P[:,0]>=-3).all()&(P[:,0]<=7).all()&(P[:,1]>=-6).all()&(P[:,1]<=4).all())
    ok&=bool((R['start'][:,0]>5).any() and (R['start'][:,1]<-5).any()); b_=np.arange(30)-14.5; m=[float((np.array(p,float)*b_).sum()/sum(p)) for p in r['pf']]
    return ok and all(v>1 for v in m[::2]) and all(v<-.3 for v in m[1::2]),' '.join('%.2f'%v for v in m)
def t_tilt(b):
    r=run(20000,2001150,dict(dir=(.5,0,.75**.5),size=0,dist=.1/.75**.5),b); R=r['rec'];m=R['type']==1; e=abs(R['ndir'][m].astype(float)@np.array([.5,0,.75**.5])-R['cos'][m]).max(); return okrun(r) and e<5e-4,'%.1e'%e
def same(b,N):
    A=[run(N,2001700,None,b,j) for j in(200000,100000,65536)]
    f=lambda r:json.dumps([r['sl'],r['pf'],r['left'],r['fh'].tolist(),*[r[k] for k in('ncomp','npe','ncut','nleft','nohit','fin','psum')],r['err'],{k:v.tolist() for k,v in r['rec'].items()}])
    return f(A[0])==f(A[1])==f(A[2]) and all(map(okrun,A)),''
def t_onehit(b):   # proposed new test: every photon ends at its first hit
    r=run(200000,2001650,dict(E=30.,cut=100.),b); return okrun(r) and r['sl']==[int(v)*125829120 for v in r['fh']],''
def t_beam(b,N,E,d,seed=2001800,mid=15.,quiet=True):
    d=np.array(d,float);d/=np.linalg.norm(d);a=int(abs(d).argmax()); f=np.array([0,0,mid]); f[a]=[(-15,15),(-15,15),(0,30)][a][int(d[a]<0)]
    r=run(N,seed,dict(E=E,dir=d,size=0,face=f,dist=.1/abs(d[a])),b); C,P=mu64(float(F(E))); mu=C+P
    L=min(((np.array([15,15,30.])[i] if d[i]>0 else np.array([-15,-15,0.])[i])-f[i])/d[i] for i in range(3) if d[i]); e=np.zeros(30)
    for k in range(30):
        t=sorted([(k-f[2])/d[2],(k+1-f[2])/d[2]]); lo,hi=max(t[0],0),min(t[1],L); e[k]=N*(np.exp(-mu*lo)-np.exp(-mu*hi)) if hi>lo else 0
    o=r['fh']; zero=o[e<=1e-9].sum(); nz=e>1e-9; O=[];X=[];ao=ae=0
    for q,w in zip(np.append(o[nz],r['nohit']),np.append(e[nz],N*np.exp(-mu*L))):
        ao+=q;ae+=w
        if ae>=20:O.append(ao);X.append(ae);ao=ae=0
    O[-1]+=ao;X[-1]+=ae; x=chi(np.array(O,float),np.array(X)); lim=chi2.isf(1e-6,len(O)-1) if len(O)>1 else 0
    return okrun(r) and zero==0 and x<=lim,'chi %.0f<%.0f, %d in impossible slices'%(x,lim,zero)
def all_tests(b=(),N=2000000,NS=400000):
    b={b} if isinstance(b,str) else set(b); out={}
    for k,f in (('1 philox',t_philox),('2 decimal',t_decimal),('4 table',t_table),('5 counter',t_counter),('6 numbers',t_numbers),('7 start',t_start),('8 photon by photon',t_pbp),('10 angle',t_angle),('11 direction',t_direction)): out[k]=f(b)
    out['11b tilted job']=t_tilt(b); m=run(N,2001200,None,b); out['9 no hit']=t_nohit(m); out['12 hit counts']=t_hits(m); out['14 energy']=(okrun(m),str({k:v for k,v in m['err'].items() if v})); out['13 cutoff']=t_cut(b,N); out['16 axes']=t_axes(b); out['17 same bits']=same(b,NS)
    out['18 beam']=t_beam(b,N//2,137.,(.4,.3,.8)); out['NEW one-hit']=t_onehit(b); out['NEW pbp+cos+dir']=t_pbp(b,True); return out,m
if __name__=='__main__':
    t=time.time(); o,m=all_tests((),2000000,1000000)
    for k,v in o.items(): print(k,*v)
    print(time.time()-t); json.dump(m['sl'],open('clean_sl.json','w')); json.dump([int(v) for v in m['fh']],open('clean_fh.json','w'))
