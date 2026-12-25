import sys; from eng import *
A=[(0,0,1),(0,0,-1),(1,0,0),(-1,0,0),(0,1,0),(0,-1,0)]; i=int(sys.argv[1])
for i in (i,i+1):
    d=A[i]; f=tuple(np.array([0,0,15])-15*np.array(d)); v=[]
    for k in range(8):
        r=run(60000,2002000+10*i+k,dict(size=0,face=f,dir=d),workers=2); n=r['n']; assert not sum(r['err'].values()); v.append((r['ncomp']/n,r['npe']/n,r['left']/2**22/n))
    v=np.array(v); print(d,v.mean(0).round(5),'SE',(v.std(0,ddof=1)/8**.5).round(5),'rel. SE for 14M %',(100*v.std(0,ddof=1)*(60000/14e6)**.5/v.mean(0)).round(4),flush=True)
