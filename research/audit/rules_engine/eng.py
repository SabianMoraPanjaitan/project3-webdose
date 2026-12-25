"""Independent numpy engine from BUILD_RULES.md. 32-bit where the shader would use it. bugs = set of names."""
import numpy as np, sys
from concurrent.futures import ThreadPoolExecutor
F=np.float32; U=np.uint32
T=np.genfromtxt(r'../b1g4/water.csv',delimiter=',',names=True); G=T[T['is_grid_point']==1]
assert len(G)==256
LC=np.log(G['compton_per_cm']).astype(F); LP=np.log(G['photoelectric_per_cm']).astype(F)
MC=F(510.99891); L10=F(np.log(10)); SCL=F(255/np.log(51.2)); PI=F(np.pi); E0=510.99891
def philox(c0,c1,c2,c3,k0,k1=0,rounds=10):
    n=np.broadcast(c0,c1,c2,c3).shape; M=np.uint64(0xffffffff); S=np.uint64(32)
    c=[np.broadcast_to(np.asarray(v,dtype=np.uint64),n) for v in(c0,c1,c2,c3)]
    k0=np.uint64(k0);k1=np.uint64(k1)
    for r in range(rounds):
        if r: k0=(k0+np.uint64(0x9E3779B9))&M;k1=(k1+np.uint64(0xBB67AE85))&M
        a=c[0]*np.uint64(0xD2511F53);b=c[2]*np.uint64(0xCD9E8D57)
        c=[(b>>S)^c[1]^k0,b&M,(a>>S)^c[3]^k1,a&M]
    return [v.astype(U) for v in c]
def u01(x): return ((x>>U(9)).astype(F)+F(.5))*F(2.0**-23)
def mus(E,bugs=()):
    p=(np.log(E)-L10)*SCL; i=np.clip(np.floor(p).astype(np.int32),0,254); f=p-i.astype(F)
    if 'nointerp' in bugs: f=f*0
    c=np.exp(LC[i]+f*(LC[i+1]-LC[i])); q=np.exp(LP[i]+f*(LP[i+1]-LP[i]))
    if 'pe15' in bugs: q=q*F(1.5)
    return c,q
def scatter(num,seed,step,E,bugs=(),words=None):
    """angle function of the engine: draws its own words from block 1,2,.. returns cos, new energy, tries error"""
    n=len(E); c=np.zeros(n,F); q=np.ones(n,F); todo=np.arange(n); mx=8 if 'tries8' in bugs else 128
    for t in range(1,mx+1):
        w=philox(num[todo],0,step[todo],t,seed); u1=u01(w[0]);u2=u01(w[1])
        if 'u1u2' in bugs: u2=u1
        if 'cos_type' in bugs and t==1 and words: u1=words[1][todo]
        if 'cos_path' in bugs and t==1 and words: u1=words[0][todo]
        cc=F(2)*u1-F(1); qq=np.minimum(F(1),F(1)/(F(1)+(E[todo]/MC)*(F(1)-cc)))
        ok=u2<qq*qq*(qq+F(1)/qq-F(1)+cc*cc)/F(2)
        if t==mx and mx==8: ok[:]=True
        c[todo[ok]]=cc[ok];q[todo[ok]]=qq[ok];todo=todo[~ok]
        if not len(todo):break
    err=np.zeros(n,bool);err[todo]=True
    return c,E*q,err
def newdir(x,y,z,c,phi,bugs=()):
    g=np.where(z>=0,F(1),F(-1))
    if 'rot_g' in bugs: g=np.ones_like(z)
    with np.errstate(all='ignore'): a=F(-1)/(g+z)
    b=x*y*a; s=np.sqrt((F(1)-c)*(F(1)+c)); cp,sp=np.cos(phi),np.sin(phi)
    if 'rot_T' in bugs:   # transposed matrix
        X,Y,Z=s*cp,s*sp,c
        return X*(1+g*x*x*a)+Y*g*b-Z*g*x*0-g*x*Z, X*b+Y*(g+y*y*a)-y*Z, X*x+Y*y+Z*z
    if 'rot_none' in bugs: return s*cp,s*sp,c
    nx=c*x+s*(cp*(F(1)+g*x*x*a)+sp*b); ny=c*y+s*(cp*g*b+sp*(g+y*y*a)); nz=c*z+s*(cp*(-g*x)+sp*(-y))
    return nx,ny,nz
def norm(x,y,z):
    l=x*x+y*y+z*z; i=F(1)/np.sqrt(l); return x*i,y*i,z*i,l
def counts(E): return np.rint(E.astype(F)*F(2**22)).astype(np.uint64)
ERR=['energy','dirlen','path','E_in','mu_in','len_in','slice','steps','tries']
def batch(num,seed,o,bugs,rec):
    n=len(num); R={k:0 for k in ('left','ncomp','npe','ncut','nleft','nohit','fin','psum')}
    sl=np.zeros(30,np.uint64); fh=np.zeros(30,np.int64); pf=np.zeros((6,30),np.uint64); err=dict.fromkeys(ERR,0)
    z64=np.zeros(n,np.int64)
    w=philox(num,0,0,0,seed); sz=F(o['size']); cx,cy,cz=[F(v) for v in o['face']]
    d=np.asarray(o['dir'],float); d=d/np.linalg.norm(d); D=d.astype(F); dist=F(o['dist'])
    if 'vac' in bugs: dist=F(0)
    a=sz*(u01(w[0])-F(.5)); b=sz*(u01(w[1])-F(.5))
    if o['size']==0: a=b=np.zeros(n,F)
    x=cx+a;y=cy+b;z=np.full(n,cz,F)
    dd=F(o['dist']); x=x-dd*D[0];y=y-dd*D[1];z=z-dd*D[2]
    x=x+dist*D[0];y=y+dist*D[1];z=z+dist*D[2]
    dx,dy,dz=[np.full(n,v,F) for v in D]; E=np.full(n,F(o['E'])); step=np.ones(n,np.int64); cut=F(o['cut'])
    if 'cut10' in bugs: cut=F(10)
    if 'cut105' in bugs: cut=cut*F(1.05)
    if 'cut101' in bugs: cut=cut*F(1.01)
    first=True; idx=np.arange(n); N0=num
    r=num<1000; rr=np.where(r)[0]; rec['start'][num[rr]]=np.stack([x[rr],y[rr],z[rr]],1)
    while len(num):
        hits=step
        w=philox(num,0,step if 'nostep' not in bugs else np.minimum(step,3),0,seed,rounds=7 if 'philox7' in bugs else 10); u=u01(w[0]);v=u01(w[1]);t=u01(w[2])
        if 'path_type' in bugs: v=u
        if 'path_phi' in bugs: t=u
        if 'type_phi' in bugs: t=v
        ok=(E>=10)&(E<=512); err['E_in']+=int((~ok).sum())
        c,p=mus(E,bugs); m=c+p; ok2=(m>=F(.09))&(m<=6); err['mu_in']+=int((ok&~ok2).sum())
        s=np.maximum(-np.log(u),F(0))/m; ok3=(s>=0)&(s<=1000); err['path']+=int((ok&ok2&~ok3).sum())
        x=x+s*dx;y=y+s*dy;z=z+s*dz
        inn=(z>=0)&(z<30)&(x>-15)&(x<15)&(y>-15)&(y<15); good=ok&ok2&ok3
        lv=good&~inn; R['nleft']+=int(lv.sum()); R['left']+=int(counts(E[lv]).sum()); R['fin']+=int(lv.sum()); R['psum']+=int(num[lv].sum())
        si=np.where(inn,np.floor(z),30).astype(np.int64)
        pe=(v*m<p) if 'type_side' not in bugs else (v*m>p)
        if first:
            fh+=np.bincount(si[inn],minlength=30)[:30]; R['nohit']+=int((~inn).sum())
            q=num[rr]; rec['path'][q]=s[rr]; rec['pos'][q]=np.stack([x[rr],y[rr],z[rr]],1); rec['slice'][q]=si[rr]
            rec['type'][q]=np.where(inn[rr],np.where(pe[rr],2,1),0)
        k=good&inn; num,step,E,x,y,z,dx,dy,dz,si,pe,t,v,u=[q[k] for q in(num,step,E,x,y,z,dx,dy,dz,si,pe,t,v,u)]
        co=np.flatnonzero(~pe); En=np.zeros(len(E),F); alive=np.ones(len(E),bool)
        ct,e2,er=scatter(num[co],seed,step[co],E[co],bugs,(u[co],v[co])); err['tries']+=int(er.sum()); alive[co[er]]=False
        be=~((e2>0)&(e2<=E[co]))&~er; err['energy']+=int(be.sum()); alive[co[be]]=False
        phi=PI*(F(2)*t[co]-F(1))
        if 'phi_half' in bugs: phi=np.abs(phi)
        if 'later_rot' in bugs and not first:nx,ny,nz=newdir(np.full(len(co),D[0]),np.full(len(co),D[1]),np.full(len(co),D[2]),ct,phi)
        elif 'call_z' in bugs: nx,ny,nz=newdir(np.zeros(len(co),F),np.zeros(len(co),F),np.ones(len(co),F),ct,phi)
        else: nx,ny,nz=newdir(dx[co],dy[co],dz[co],ct,phi,bugs)
        nx,ny,nz,l=norm(nx,ny,nz); bl=~((l>=F(.99))&(l<=F(1.01))); l2=nx*nx+ny*ny+nz*nz; bd=~((l2>=F(.9999))&(l2<=F(1.0001)))&~bl
        a1=alive[co]; err['len_in']+=int((bl&a1).sum()); err['dirlen']+=int((bd&a1).sum()); alive[co[bl|bd]]=False
        if first:
            q=co[num[co]<1000]; j=num[co]<1000; rec['cos'][num[q]]=ct[j]; rec['ndir'][num[q]]=np.stack([nx[j],ny[j],nz[j]],1)
        En[co]=e2; dx[co]=nx;dy[co]=ny;dz[co]=nz
        cu=~pe&(En<=cut); 
        if 'cut_lost' in bugs: pass
        En[cu]=0
        dep=counts(E)-counts(En)
        if 'round' in bugs: dep=np.maximum(counts(E)-counts(En),0)//np.uint64(2)*np.uint64(2)
        dep=np.where(alive,dep,0).astype(np.uint64)
        si2=si+1 if 'shift1' in bugs else si; si2=np.minimum(si2,29)
        if 'shift_noclip' in bugs: ww=si+1; b=(ww>29); err['slice']+=int(b.sum()); alive&=~b; si2=np.minimum(ww,29); dep=np.where(b,0,dep).astype(np.uint64)
        if 'slice_old' in bugs: si2=np.clip(np.floor(z-F(.5)*dz_old[k] if False else z),0,29).astype(int)
        np.add.at(sl,si2,dep)
        ix=np.floor(x).astype(int)+15;iy=np.floor(y).astype(int)+15
        if 'mirror' in bugs: ix=29-ix
        if 'xshift' in bugs: ix=np.minimum(ix+1,29)
        for j,s0 in enumerate((5,15,25)):
            if 'prof_slice' in bugs: s0+=1
            A,B=(ix,iy) if 'swap' not in bugs else (iy,ix)
            ca,cb=(np.abs(y)<2,np.abs(x)<2)
            if 'swap' in bugs: ca,cb=cb,ca
            if 'gate' in bugs: ca,cb=cb,ca
            m1=(si==s0)&ca; np.add.at(pf[2*j],A[m1],dep[m1]); m1=(si==s0)&cb; np.add.at(pf[2*j+1],B[m1],dep[m1])
        R['npe']+=int(pe.sum()); R['ncomp']+=int((~pe&alive).sum()); R['ncut']+=int((cu&alive).sum())
        en=alive&(pe|cu); R['fin']+=int(en.sum()); R['psum']+=int(num[en].sum())
        go=alive&~en; 
        st=go&(step>=200); err['steps']+=int(st.sum()); go&=~st
        if 'oldE' in bugs: pass
        num,step,x,y,z,dx,dy,dz,E=[q[go] for q in(num,step+1,x,y,z,dx,dy,dz,En)]; first=False
    R.update(sl=sl,fh=fh,pf=pf,err=err); return R
B1=dict(size=10,face=(0,0,0),dir=(0,0,1),dist=.1,E=E0,cut=10)
def jobs(n,size,bugs=(),order=1):
    out=[]
    for f in range(0,n,size):
        m=min(size,n-f); inv=-(-m//64)*64; k=np.arange(inv)
        if 'twice' not in bugs: k=k[k<m]
        out.append(f+k)
    return out[::order]
def run(n,seed,o=None,bugs=(),jobsize=200000,workers=4):
    o={**B1,**(o or{})}; bugs=set(bugs) if not isinstance(bugs,str) else {bugs}
    rec=dict(start=np.zeros((1000,3),F),path=np.zeros(1000,F),pos=np.zeros((1000,3),F),slice=np.full(1000,-1),type=np.full(1000,-1),cos=np.zeros(1000,F),ndir=np.zeros((1000,3),F))
    parts=[p for j in jobs(n,jobsize,bugs) for p in np.array_split(j,max(1,len(j)//50000))]
    with ThreadPoolExecutor(workers) as ex: Rs=list(ex.map(lambda p:batch(p,seed,o,bugs,rec),parts))
    T={k:sum(r[k] for r in Rs) for k in Rs[0] if k!='err'}; T['err']={k:sum(r['err'][k] for r in Rs) for k in ERR}
    wrap=(lambda v:int(v)%2**32) if 'nocarry' in bugs else int
    T['sl']=[wrap(v) for v in T['sl']]; T['pf']=[[wrap(v) for v in r] for r in T['pf']]; T['left']=wrap(T['left'])
    T.update(rec=rec,n=n,o=o); return T
if __name__=='__main__':
    import time
    for c,k,a in [((0,)*4,(0,0),'6627e8d5 e169c58d bc57ac4c 9b00dbd8'),((2**32-1,)*4,(2**32-1,)*2,'408f276d 41c83b0e a20bc7c6 6d5451fd'),((0x243f6a88,0x85a308d3,0x13198a2e,0x03707344),(0xa4093822,0x299f31d0),'d16cfe09 94fdcceb 5001e420 24126ea1')]:
        print(' '.join('%08x'%int(v[0]) for v in philox(*[np.array([q]) for q in c],*k))==a)
    t=time.time(); r=run(400000,2001200); print(time.time()-t); n=r['n']
    print(r['ncomp']/n,r['npe']/n,r['left']/2**22/n,r['err'],r['fin']==n,r['psum']==n*(n-1)//2, sum(r['sl'])+r['left']==n*int(counts(np.array([E0],F))[0]), r['sl'][0]/2**22/900/n*1000)
