"""Claude's own check of codex's 3 points and agy's 1 point (25 Dec 2026). Usage: python codex_methodology_check.py ../../geant4-reference/tables/water.csv
Own small engine from sections 6 and 7 of METHODOLOGY.md. F = float32 (like the card) or float64 (like the test's Python)."""
import sys, numpy as np
U=np.uint64; M=U(0xffffffff); S=U(32)
T=np.genfromtxt(sys.argv[1],delimiter=',',names=True); G=T[T['is_grid_point']==1]; assert len(G)==256
TAB=[np.log(G[k]).astype(np.float32) for k in('compton_per_cm','photoelectric_per_cm')]
def draws(n,step,block,seed):
    c=[np.asarray(n,U),np.zeros(len(n),U),np.full(len(n),step,U),np.full(len(n),block,U)]; k0,k1=U(seed),U(0)
    for r in range(10):
        if r: k0=(k0+U(0x9E3779B9))&M; k1=(k1+U(0xBB67AE85))&M
        a=c[0]*U(0xD2511F53); b=c[2]*U(0xCD9E8D57); c=[(b>>S)^c[1]^k0,b&M,(a>>S)^c[3]^k1,a&M]
    return c
assert [int(v[0]) for v in draws([0],0,0,0)]==[0x6627e8d5,0xe169c58d,0xbc57ac4c,0x9b00dbd8]   # official answer
def unit(w,F): return ((w>>U(9)).astype(F)+F(.5))*F(2.**-23)
def mu(E,F):
    t=(np.log(E)-F(2.302585092994046))*F(64.79087295379853); i=np.clip(np.floor(t).astype(int),0,254); f=np.clip(t-i.astype(F),0,1).astype(F)
    return [np.exp(L[i].astype(F)+f*(L[i+1].astype(F)-L[i].astype(F))) for L in TAB]
def start(n,seed,face,width,F):
    w=draws(n,0,0,seed); return [face[0]+F(width)*(unit(w[0],F)-F(.5)),face[1]+F(width)*(unit(w[1],F)-F(.5)),np.full(len(n),face[2],F)]
def run(n,seed,E0,cut,face,d,width,F,bug=None):
    """gives hits (word 14) and last slice (word 15, 30 = left), photons without a hit"""
    n=np.asarray(n,U); N=len(n); hits=np.zeros(N,int); last=np.full(N,30); nohit=0
    face=[F(v) for v in face]; p=start(n,seed,face,width(1) if callable(width) else width,F); D=[np.full(N,v,F) for v in d]; E=np.full(N,E0,F); a=np.arange(N)
    for step in range(1,201):
        if not len(a): break
        w=draws(n[a],step,0,seed); mc,mp=mu(E[a],F); path=np.maximum(-np.log(unit(w[0],F)),F(0))/(mc+mp)
        for j in range(3): p[j][a]+=path*D[j][a]
        ins=(p[2][a]>=0)&(p[2][a]<30)&(abs(p[0][a])<15)&(abs(p[1][a])<15)
        if step==1: nohit=int((~ins).sum())
        a,w,mc,mp=a[ins],[v[ins] for v in w],mc[ins],mp[ins]
        hits[a]+=1; sl=np.floor(p[2][a]).astype(int); pe=unit(w[1],F)*(mc+mp)<mp; last[a[pe]]=sl[pe]
        a,sl,w=a[~pe],sl[~pe],[v[~pe] for v in w]; todo=np.arange(len(a)); c=np.ones(len(a),F); q=np.ones(len(a),F)
        for b in range(1,129):
            if not len(todo): break
            v=draws(n[a[todo]],step,b,seed); cc=F(2)*unit(v[0],F)-F(1); u2=unit(v[1],F); qq=np.minimum(F(1),F(1)/(F(1)+(E[a[todo]]/F(510.99891))*(F(1)-cc)))
            ok=u2<qq*qq*(qq+F(1)/qq-F(1)+cc*cc)/F(2); c[todo[ok]]=cc[ok]; q[todo[ok]]=qq[ok]; todo=todo[~ok]
        phi=F(np.pi)*(F(2)*unit(w[1] if bug=='turn2' and step>1 else w[2],F)-F(1)); x,y,z=[D[j][a] for j in range(3)]
        g=np.where(z>=0,F(1),F(-1)); A=F(-1)/(g+z); B=x*y*A; s=np.sqrt(np.maximum((F(1)-c)*(F(1)+c),F(0))); C,Sn=np.cos(phi),np.sin(phi)
        r=[c*x+s*(C*(F(1)+g*x*x*A)+Sn*B),c*y+s*(C*g*B+Sn*(g+y*y*A)),c*z+s*(-C*g*x-Sn*y)]; l=np.sqrt(sum(v*v for v in r))
        for j in range(3): D[j][a]=r[j]/l
        E[a]=E[a]*q; end=E[a]<=cut; last[a[end]]=sl[end]; a=a[~end]
    return hits,last,nohit
f32,f64=np.float32,np.float64
print('== codex 1: test 16 b) and c), photons that leave without a hit')
m=sum(mu(np.array([30.]),f64))[0]; print(f'mu(30 keV) = {m:.8f}, expected {1e6*np.exp(-30*m):.2f} of 1,000,000')
for name,seed,x,y in(('16 b)',2001601,1.9,-1.9),('16 c)',2001602,2.1,-2.1)):
    h,l,no=run(np.arange(10**6),seed,30,100,(x,y,0),(0,0,1),0,f32); print(name,'no hit',no,' photons with more than one hit',int((h>1).sum()),' left',int((l==30).sum()))
print('== codex 2: square bigger than the face'); m=sum(mu(np.array([510.99891]),f64))[0]
p=start(np.arange(10**6),1,[f64(14),f64(0),f64(0)],10,f64); print(f'starts outside the water {np.mean(p[0]>15):.4f}, 5 cm of vacuum counted as water: {1-np.exp(-m*5):.4f} stop too early')
print('== codex 3: which beam widths in test 8 catch which mistake (photons 0 to 999, 20 seeds, starts more than 0.00001 cm off)')
wrong={'always 10 if above 0':lambda w:10.,'never above 10':lambda w:min(w,10.),'never below 10':lambda w:max(w,10.)}
for w in(10,8,4,20):
    print(f'width {w:2}:',{k:min(int(sum((abs(start(np.arange(1000),s,[f64(0)]*3,w,f64)[j]-start(np.arange(1000),s,[f64(0)]*3,g(w),f64)[j])>1e-5) for j in(0,1)).astype(bool).sum()) for s in range(4000000,4000020)) for k,g in wrong.items()})
print('== test 8, whole life with the new widths: photons of 1,000 whose hits or last slice differ from 64-bit (40 seeds)')
n=np.arange(1000); t=(0.353553,0.353553,0.866025)
for name,E,cut,face,d,ws in(('511 keV',510.99891,10,(0,0,0),(0,0,1),(10,)),('30 keV',30,10,(0,0,0),(0,0,1),(10,4)),('tilted',511,100,(2,-1,0),t,(10,20))):
    for w in ws:
        R,B=[],[]
        for s in range(4000000,4000040):
            a=run(n,s,E,cut,face,d,w,f64); b=run(n,s,E,cut,face,d,w,f32); c=run(n,s,E,cut,face,d,w,f32,'turn2')
            R.append(int(((a[0]!=b[0])|(a[1]!=b[1])).sum())); B.append(int(((a[0]!=c[0])|(a[1]!=c[1])).sum()))
        print(f'{name:8} width {w:2}: right engine at most {max(R)}, mistake "same word for type and turn angle from step 2 on" at least {min(B)}')
print('== agy: mass of one picture cell'); print('1 x 30 x 1 cm x 1 g/cm3 =',1*30*1*1,'g, 30 of them =',30*30,'g = one slice')
print('== codex, second look: (p - gap x d) + gap x d in 32-bit, largest error over 200,000 starts')
print('its example, face x = 14, direction (1, 0, 1e-10): photon enters at x =',float(f32(f32(14)-f32(1e9))+f32(1e9)))
x=np.random.default_rng(1).uniform(-15,15,200000).astype(f32)
for dz in(.866,.1,.01,.001,1e-4,1e-6):
    v=f32(f32(.1/dz)*f32(np.sqrt(1-dz*dz))); print(f'direction part towards the face {dz}: {np.abs(((x-v)+v).astype(f64)-x.astype(f64)).max():.1e} cm')
print('length of the refused direction in test 22:',np.sqrt(.99996**2+.009**2))
