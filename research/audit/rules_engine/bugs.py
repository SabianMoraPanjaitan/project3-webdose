import json,time
from tests import *
B=['swap','mirror','gate','xshift','prof_slice','path_type','path_phi','type_phi','cos_type','cos_path','u1u2','type_side','nocarry','twice','cut10','cut105','cut101','shift1','shift_noclip','call_z','later_rot','rot_g','rot_T','phi_half','tries8','pe15','nointerp','vac','nostep','philox7']
import sys
clean=np.array(json.load(open('clean_sl.json')),float)
out=open('bugs_out.txt','a')
for b in (sys.argv[1:] or B):
    t=time.time()
    try: o,m=all_tests(b,1000000,400000)
    except Exception as e: print(b,'EXC',repr(e),file=out,flush=True); raise
    f=[k for k,v in o.items() if not v[0]]; s=100*((np.array(m['sl'],float)/1e6)/(clean/2e6)-1); tot=100*(sum(m['sl'])/1e6/(clean.sum()/2e6)-1)
    print(f"{b:12s} fails: {f} | dose total {tot:+.2f}% s1 {s[0]:+.1f} s15 {s[14]:+.1f} s30 {s[29]:+.1f} | hits {o['12 hit counts'][1][:22]} | axes {o['16 axes'][1]} | cut {o['13 cutoff'][1]} | {time.time()-t:.0f}s",file=out,flush=True)
