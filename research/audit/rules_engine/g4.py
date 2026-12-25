import json,numpy as np
from math import sqrt
R=[json.load(open(f'../b1g4/final/run_{i}.json')) for i in range(50,60)]; n=14e6
for k,l in(('n_compton',.12),('n_photoelectric',.4),('escaped_keV',.11)):
    v=np.array([r[k] for r in R])/n; s=100*v.std(ddof=1)/v.mean(); print(k,v.mean(),'sd of a run %.4f%%, error of the difference %.4f%%, limit = %.1f'%(s,s*sqrt(1.1),l/(s*sqrt(1.1))))
D=np.array([r['slice_keV'] for r in R])/n/900; m=D.mean(0)
print('table check',np.round(m[[0,14,29]]*1000,4),'noise',np.round(100*np.log(D).std(0,ddof=1)/sqrt(10),3).min(),np.round(100*np.log(D).std(0,ddof=1)/sqrt(10),3).max())
c=np.array(json.load(open('clean_sl.json')),float)/2**22/2e6/900
s2=np.array([r['slice_keV2'] for r in R]).sum(0); N=1.4e8; e=np.array([r['slice_keV'] for r in R]).sum(0)
rel=np.sqrt(s2/N-(e/N)**2)/(e/N)  # noise per photon
z=(c/m-1)/(rel*sqrt(1/2e6+1/N)); print('engine 2M against Geant4: total %+.3f%%, slices %+.2f to %+.2f%%, z max %.2f, chi2/30 %.2f'%(100*(c.sum()/m.sum()-1),100*(c/m-1).min(),100*(c/m-1).max(),abs(z).max(),(z**2).mean()))
print('last slice noise planned %.4f'%(100*rel[29]/sqrt(N)))
# copy of the 3M pilot printed in B1_GEANT4_REVIEW.md
import re
t=open(r'E:/Programming/Projects/project3-webdose/B1_GEANT4_REVIEW.md',encoding='utf-8').read(); i=t.index('"slice_keV": [')
p=np.array(json.loads(t[i+13:t.index(']',i)+1]))/3e6/900; print('pilot in B1_GEANT4_REVIEW against final: worst slice %.2f%%, total %.3f%%'%(100*abs(p/m-1).max(),100*(p.sum()/m.sum()-1)))
