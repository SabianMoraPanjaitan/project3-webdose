"""Numbers used to check agy's review (24 Dec 2026). NOT the engine and not a B1 result:
a small numpy simulation of the B1 setup, only to see how big each problem is.
Usage: python agy_check.py path/to/water.csv [million photons per batch] [batches]"""
import sys, math, numpy as np
T = np.genfromtxt(sys.argv[1], delimiter=',', names=True)
M = float(sys.argv[2]) if len(sys.argv) > 2 else 0.4
B = int(sys.argv[3]) if len(sys.argv) > 3 else 20
E0 = 510.99891; lE = np.log(T['energy_keV']); lc = np.log(T['compton_per_cm']); lp = np.log(T['photoelectric_per_cm'])
mus = lambda E: (np.exp(np.interp(np.log(E), lE, lc)), np.exp(np.interp(np.log(E), lE, lp)))

print('== 1. sqrt limit that follows from 1/inverseSqrt (2 ULP) and division (2.5 ULP)')
worst = (0, 0)
for x in np.linspace(1, 4, 6001)[:-1]:
    y = 1/math.sqrt(x); uy = 2.0**(math.floor(math.log2(y))-23)
    for s in (-2, 2):
        r = 1/(y+s*uy); true = math.sqrt(x); ur = 2.0**(math.floor(math.log2(min(r, true)))-23)
        worst = max(worst, (abs(r-true)/ur+2.5, x))
print('   worst about %.2f ULP near x = %.3f' % worst)

print('== 2. dose counter scale: largest deposit 511 keV must stay below 4294967040')
for k in (10, 16, 20, 22, 23, 24):
    print('   2^%d: 511 keV -> %.0f (%s), one whole run %.1e of 2^64' % (k, E0*2**k, 'ok' if E0*2**k < 4294967040 else 'TOO BIG', 1.4e7*E0*2**k/2**64))

print('== 3. first 1 mm in vacuum treated as water: every slice changes by %.2f%%' % (100*(math.exp(-0.1*sum(mus(E0)))-1)))

def batch(rng, n):
    z = np.zeros(n); x = rng.uniform(-5, 5, n); y = rng.uniform(-5, 5, n); d = np.zeros((n, 3)); d[:, 2] = 1
    E = np.full(n, E0); w = np.ones(n); D = np.zeros(30); W = np.zeros(30); P = np.zeros(30); L = np.zeros(30); npe = nlow = nd = 0
    tr = {k: 0.0 for k in (4, 10, 16, 22)}; small = 0.0
    while len(E):
        c, p = mus(E); s = -np.log(rng.random(len(E)))/(c+p); pos = np.stack([x, y, z], 1)
        with np.errstate(divide='ignore', invalid='ignore'):
            far = np.where(d > 0, (np.array([15, 15, 30])-pos)/d, np.where(d < 0, (np.array([-15, -15, 0])-pos)/d, np.inf)).min(1)
        inn = s < far
        E, w, d, s, c, p, pos = E[inn], w[inn], d[inn], s[inn], c[inn], p[inn], pos[inn]
        w = w*np.exp(-0.05*p*s); pos = pos+d*s[:, None]; i = np.clip(np.floor(pos[:, 2]).astype(int), 0, 29)
        pe = rng.random(len(E))*(c+p) < p; w = np.where(pe, w*1.05, w)
        cos = np.zeros(len(E)); todo = np.arange(len(E))
        while len(todo):
            u = rng.uniform(-1, 1, len(todo)); q = 1/(1+E[todo]/E0*(1-u)); ok = rng.random(len(todo)) < q*q*(q+1/q-1+u*u)/2
            cos[todo[ok]] = u[ok]; todo = todo[~ok]
        q = 1/(1+E/E0*(1-cos)); E2 = np.where(pe, 0, E*q); cut = E2 <= 10; dep = np.where(cut, E, E-E2)
        D += np.bincount(i, dep, 30); W += np.bincount(i, dep*w, 30); P += np.bincount(i, dep*pe, 30); L += np.bincount(i, dep*(E < 100), 30)
        npe += pe.sum(); nlow += (pe & (E < 100)).sum(); nd += len(dep); f = dep.astype(np.float32)
        for k in tr: tr[k] += (np.floor(f*np.float32(2**k)).astype(np.float64)/2**k - f).sum()
        k = ~cut; phi = rng.uniform(0, 2*np.pi, k.sum()); u = d[k]; ct = cos[k]; st = np.sqrt((1-ct)*(1+ct)); sg = np.where(u[:, 2] >= 0, 1., -1.)
        a = -1/(sg+u[:, 2]); b = u[:, 0]*u[:, 1]*a
        t1 = np.stack([1+sg*u[:, 0]**2*a, sg*b, -sg*u[:, 0]], 1); t2 = np.stack([b, sg+u[:, 1]**2*a, -u[:, 1]], 1)
        d = ct[:, None]*u+st[:, None]*(np.cos(phi)[:, None]*t1+np.sin(phi)[:, None]*t2); d /= np.linalg.norm(d, axis=1)[:, None]
        E = E2[k]; w = w[k]; x, y, z = pos[k].T
    return D, W, P, L, npe, nlow, nd, tr

n = int(M*1e6); R = [batch(np.random.default_rng(777+b), n) for b in range(B)]
D = np.array([r[0] for r in R]); W, P, L = (sum(r[j] for r in R) for j in (1, 2, 3)); S = D.sum(0); N = n*B
print('== 4. simulation, %.1f million photons' % (N/1e6))
print('   dose, last slice / first slice: %.1f%%' % (100*S[29]/S[0]), '| first slice %.6f keV/g per photon' % (S[0]/900/N))
print('   photoelectric endings %.2f%%, of which below 100 keV %.1f%%' % (100*sum(r[4] for r in R)/N, 100*sum(r[5] for r in R)/sum(r[4] for r in R)))
sh = lambda a: ' '.join('%.1f' % v for v in (100*a/S)[[0, 4, 9, 14, 19, 24, 29]])
print('   slices 1, 5, 10, 15, 20, 25, 30:'); print('   share of dose from photoelectric hits, %:', sh(P)); print('   share of dose from photons below 100 keV, %:', sh(L))
print('   dose change if photoelectric is 5%% higher, %%: %s' % ' '.join('%+.2f' % v for v in (100*(W/S-1))[[0, 4, 9, 14, 19, 24, 29]]))
nd = sum(r[6] for r in R); print('   deposits per photon %.2f, average deposit %.1f keV' % (nd/N, S.sum()/nd))
for k in (4, 10, 16, 22): print('   always rounding down at 2^%d counts per keV: total dose %+.2e %%' % (k, 100*sum(r[7][k] for r in R)/S.sum()))
