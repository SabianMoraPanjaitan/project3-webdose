from eng import *
def one(d,E,mid=15.,face=None):
    d=np.array(d,float);d/=np.linalg.norm(d);a=int(abs(d).argmax());D=d.astype(F);q=F(.1/abs(d[a]));c,p=mus(np.array([E],F))
    f=[F(0),F(0),F(mid)];f[a]=F([(-15,15),(-15,15),(0,30)][a][int(d[a]<0)]); u=(np.arange(2**23-400,2**23).astype(F)+F(.5))*F(2.0**-23)
    s=np.maximum(-np.log(u),F(0))/(c+p); P=[(v-q*D[i])+q*D[i]+s*D[i] for i,v in enumerate(f)]
    inn=(P[2]>=0)&(P[2]<30)&(abs(P[0])<15)&(abs(P[1])<15); w=inn&((np.floor(P[2])==15)!=(d[2]>0)) if a<2 and mid==15 else inn&(np.floor(P[2])!=np.floor(mid)) if a<2 else inn&False
    return a,int(w.sum()),int((~inn).sum())
r=np.random.default_rng(0)
for mid in (15.,15.5):
    lam=[]
    for t in range(4000):
        d=r.normal(size=3);a,w,l=one(d,r.uniform(50,511),mid); lam.append(14e6*w/2**23)
    lam=np.array(lam);print('middle z',mid,': directions with a wrong u value %.1f%%, chance that a right engine fails, average %.1f%%, max expected %.1f'%(100*(lam>0).mean(),100*(1-np.exp(-lam)).mean(),lam.max()))
for t in ((.8,.3,-.4),(.8,.3,-.2),(-.9,.1,-.1)): print(t,[ (E,one(t,E)) for E in(60,137,300,511)])
