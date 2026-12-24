"""Recalculates the biggest claims of the two gap lists (24 Dec 2026). NOT the engine, not a B1 result.
Usage: python gaps_check.py water.csv [million photons] [seed]"""
import sys, numpy as np
from concurrent.futures import ThreadPoolExecutor
T = np.genfromtxt(sys.argv[1], delimiter=',', names=True); N = int(float(sys.argv[2])*1e6) if len(sys.argv) > 2 else 2000000
S = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
E0 = 510.99891; lE, lc, lp = (np.log(T[k]) for k in ('energy_keV', 'compton_per_cm', 'photoelectric_per_cm'))
def run(a):
    seed, n, reuse, fpe, tries = a; r = np.random.default_rng(seed); z = np.zeros(n); x = r.uniform(-5, 5, n); y = r.uniform(-5, 5, n)
    d = np.zeros((n, 3)); d[:, 2] = 1; E = np.full(n, E0); D = np.zeros(30); nc = np_ = 0
    while len(E):
        c = np.exp(np.interp(np.log(E), lE, lc)); p = fpe*np.exp(np.interp(np.log(E), lE, lp)); u = 1-r.random(len(E))
        x = x-np.log(u)/(c+p)*d[:, 0]; y = y-np.log(u)/(c+p)*d[:, 1]; z = z-np.log(u)/(c+p)*d[:, 2]
        k = (z >= 0) & (z < 30) & (abs(x) < 15) & (abs(y) < 15); x, y, z, d, E, c, p, u = x[k], y[k], z[k], d[k], E[k], c[k], p[k], u[k]
        pe = (u if reuse else r.random(len(E)))*(c+p) < p; cos = np.zeros(len(E)); todo = np.arange(len(E)); t = 0
        while len(todo):
            v = r.uniform(-1, 1, len(todo)); q = 1/(1+E[todo]/E0*(1-v)); t += 1; ok = (r.random(len(todo)) < q*q*(q+1/q-1+v*v)/2) | (t == tries)
            cos[todo[ok]] = v[ok]; todo = todo[~ok]
        E2 = np.where(pe, 0, E/(1+E/E0*(1-cos))); E2[E2 <= 10] = 0; D += np.bincount(z.astype(int), E-E2, 30); np_ += pe.sum(); nc += (~pe).sum()
        k = E2 > 0; x, y, z, E, o, ct = x[k], y[k], z[k], E2[k], d[k], cos[k]; phi = r.uniform(0, 2*np.pi, len(E)); st = np.sqrt((1-ct)*(1+ct))
        g = np.where(o[:, 2] >= 0, 1., -1.); q = -1/(g+o[:, 2]); b = o[:, 0]*o[:, 1]*q
        t1 = np.stack([1+g*o[:, 0]**2*q, g*b, -g*o[:, 0]], 1); t2 = np.stack([b, g+o[:, 1]**2*q, -o[:, 1]], 1)
        d = ct[:, None]*o+st[:, None]*(np.cos(phi)[:, None]*t1+np.sin(phi)[:, None]*t2)
    return np.concatenate([D, [nc, np_]])
def sim(*o):
    with ThreadPoolExecutor(6) as ex: return sum(ex.map(run, [(S+i, N//8, *o) for i in range(8)]))/(N//8*8)
f = lambda a: ' '.join('%+.2f' % v for v in a)
good = sim(False, 1, 0)
print('right version: Compton %.4f and photoelectric %.4f per photon (Geant4: 4.3004 and 0.1134)' % tuple(good[30:]))
for name, o in (('same number for path and type', (True, 1, 0)), ('photoelectric 50% too high', (False, 1.5, 0)), ('angle sampling stops after 8 tries', (False, 1, 8))):
    b = sim(*o); g = lambda v: v[:30].reshape(6, 5).sum(1)
    print('%s: dose in groups of 5 slices %s | total %+.2f | first slice %+.2f | Compton hits %+.1f | photoelectric hits %+.1f (all %%)' % (name, f(100*(g(b)/g(good)-1)), 100*(b[:30].sum()/good[:30].sum()-1), 100*(b[0]/good[0]-1), *(100*(b[30:]/good[30:]-1))))
r = np.random.default_rng(5); true = 0.067*np.sqrt(good[29]/good[:30])  # planned noise: 0.067% in the last slice, less where the dose is higher
m = true*np.sqrt(r.chisquare(9, (200000, 30))/9); print('a perfect engine shows more than 0.07%% noise in some slice: %.0f%% of tests, in the last slice: %.0f%%' % (100*(m > .07).any(1).mean(), 100*(m[:, 29] > .07).mean()))
from math import sqrt
s = 0.067*sqrt(2); t = 2.1; d = 1.0+s*r.standard_normal((400000)); se = s*np.sqrt(r.chisquare(18, 400000)/18); p = (d+t*se < 1).mean()
print('last slice really 1%% off: one try passes %.1f%%, one of 30 tries %.0f%%' % (100*p, 100*(1-(1-p)**30)))
