# first scatter of the record worked out in 64-bit, against the engine's record
from eng import *
import numpy as np
def chk(b,E0_):
    r=run(1000,3000123,dict(E=E0_),{b} if b else ()); R=r['rec']; q=np.flatnonzero(R['type']==1); num=np.arange(1000)
    phi=np.pi*(2*u01(philox(num,0,1,0,3000123)[2]).astype(float)-1); worst=[0,0]; skip=0
    for n in q:
        for t in range(1,129):
            w=philox(np.array([n]),0,1,t,3000123); u1,u2=float(u01(w[0])[0]),float(u01(w[1])[0]); c=2*u1-1; k=min(1,1/(1+E0_/510.99891*(1-c))); lim=k*k*(k+1/k-1+c*c)/2
            if abs(u2-lim)<1e-5: skip+=1; break
            if u2<lim:
                s=np.sqrt((1-c)*(1+c)); d=np.array([s*np.cos(phi[n]),s*np.sin(phi[n]),c]); worst=[max(worst[0],abs(c-R['cos'][n])),max(worst[1],np.abs(d-R['ndir'][n]).max())]; break
    return len(q),skip,worst, 'PASS' if worst[0]<1e-5 and worst[1]<1e-3 else 'FAIL'
for b in ('','type_phi','path_phi'):
    for e in (510.99891,30.): print(b or 'right',e,chk(b,e),flush=True)
for z in (15.,15.5):
    D=np.array([-.9,.1,-.1]); D/=np.linalg.norm(D); r=run(1000000,2001802,dict(E=300.,size=0,face=(15,0,z),dir=tuple(D),dist=.1/abs(D[0]),cut=299.9))
    print('side beam z',z,'hits in slices above the beam:',int(r['fh'][int(z)+(0 if z==15 else 1):].sum()),flush=True)
