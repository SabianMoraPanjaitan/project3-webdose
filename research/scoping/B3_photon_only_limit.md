# B3 scoping: where does photon-only (kerma) dose become wrong?

Date of search: 2026-12-23. This is a scoping search, not a systematic review. No Monte Carlo was run; all numbers are from sources or from the simple calculations shown.

Status labels: **opened** = I read the page or PDF text; **abstract** = abstract or database record only; **snippet** = search result only.

## 1. Short answer

**There is no single energy limit.** The error depends on the electron range compared with the size of the thing you score. Confidence: high (physics and several sources agree).

- **Deep inside uniform water, big voxels:** photon-only is good at kV energies and at 511 keV. Confidence: high.
- **Surface / skin (70 um), or voxels smaller than about 1 mm near an air boundary:** photon-only is already wrong at 511 keV. It gives too much dose. One paper puts the start of the error at about 0.2 MeV at 0.07 mm depth and 1 MeV at 3 mm depth (Kim and Kim 1999, pre-2018, abstract only). Confidence: medium on the exact thresholds, high on the direction.
- **6 MV build-up:** photon-only is badly wrong. Confidence: high.
- **Is the question already answered?** Mostly yes for the general physics. Kerma-to-dose ratios from 50 keV to 25 MeV are published (Kumar et al. 2015), brachytherapy guidance gives distance limits, and GPU engines already use local deposition. "At what energy does kerma fail?" is **not** a good research question. A narrower one about voxel size and shallow depth may still be useful (section 5). Confidence that no one has published an energy x voxel size x depth map: **low to medium**. I did not find one, which does not prove there is none.

## 2. Check of our two claims

### Claim 1: "for 511 keV photons, electrons stop within about 1 mm of water"

**Verdict: correct for Compton electrons in water. Add the words "in water" and "at most".**

Maximum Compton electron energy:

    alpha = E / 511 keV = 1
    T_max = E * 2*alpha / (1 + 2*alpha) = 511 * 2/3 = 340.7 keV

CSDA range in liquid water, ICRU 90 values published by NIST ([update to ESTAR](https://www.nist.gov/document/update-estar-pstar-and-astar-databases), Table A.3, opened):

    R(300 keV) = 0.08464 g/cm2      R(400 keV) = 0.1294 g/cm2
    log-log interpolation at 340.7 keV:  R = 0.1021 g/cm2
    divide by density 0.998 g/cm3:       R = 1.02 mm

Notes:
- CSDA range is the path length along a curved track. The straight depth reached is shorter. So 1.0 mm is an upper value.
- The **typical** electron is much slower. At 500 keV, mu_en/mu = 0.03299 / 0.09687 = 0.34 ([NIST XAAMDI water](https://physics.nist.gov/PhysRefData/XrayMassCoef/ComTab/water.html), opened), so the mean energy given to electrons is about 170 keV. Range about 0.35 mm.
- Rare photoelectric electrons (about 511 keV) reach about 1.8 mm.
- Not true in low density. Lung at an assumed 0.26 g/cm3: about 3.9 mm (water mass range used as an approximation). Air (same NIST document, Table A.1): about 0.115 g/cm2, so about **95 cm**.
- Bone at an assumed 1.85 g/cm3: roughly 0.6 mm (water mass range used, approximation).
- "Stops within 1 mm" does **not** mean "kerma is right". Kerma is wrong inside about one range of any boundary.

### Electron ranges at other photon energies

Compton T_max from the formula above. Ranges interpolated from NIST ICRU 90 water table.

| Photon energy | Max Compton electron | CSDA range in water |
|---|---|---|
| 100 keV | 28 keV | 0.016 mm (photoelectrons of 100 keV: 0.14 mm) |
| 140 keV | 50 keV | 0.043 mm |
| 364 keV | 214 keV | 0.50 mm |
| 511 keV | 341 keV | 1.0 mm |
| 662 keV | 478 keV | 1.7 mm |
| 1.25 MeV | 1.04 MeV | 4.6 mm |
| 2 MeV | 1.77 MeV | 8.6 mm |
| 6 MeV | 5.75 MeV | 29 mm |

### Claim 2: "photon-only gives the wrong skin dose at 6 MV"

**Verdict: correct, and the error is very large. It gives too much dose.**

A photon-only engine deposits energy where the photon interacts. The number of interactions is highest at the surface, so it has no build-up. Rough estimate, primary photons only, taking 2 MeV as a representative energy (my assumption; mu = 0.0494 /cm in water, NIST):

    K(0 mm) / K(15 mm) = exp(0.0494 * 1.5) = 1.08

So photon-only shows about 100 % of D_max (or a little more) at the surface.

Full electron transport Monte Carlo of a 6 MV Varian beam gives a surface dose of **about 10 % to 30 %** of maximum, rising with field size from 5x5 to 20x20 cm2 ([Apipunyasopon et al. 2013](https://doi.org/10.1093/jrr/rrs097), abstract). So photon-only is roughly 3 to 10 times too high at the surface, and it cannot show the field-size trend.

Note: part of the real surface dose comes from electrons made in the linac head. A test with a pure photon source will have an even lower true surface dose, so the gap between the two methods will be larger.

The claim is safe but **not new**. It is textbook physics.

## 3. Findings

### Most important for our novelty

| Title | Authors, year | Link | Energy | Geometry / voxel | Result | Status |
|---|---|---|---|---|---|---|
| Monte-Carlo-derived insights into dose-kerma-collision kerma inter-relationships for 50 keV-25 MeV photon beams | Kumar, Deshpande, Nahum, 2015 (pre-2018) | [10.1088/0031-9155/60/2/501](https://doi.org/10.1088/0031-9155/60/2/501) | 50 keV-25 MeV, incl. 6-15 MV | water, Al, Cu; large and small fields | D/K and D/Kcol tabulated vs depth. Beyond d_max, D/K is nearly always <= 1. D/K drops fast in small MV fields. Electron origin is about 0.5 x CSDA range (mean energy) upstream. | abstract |
| Dose equivalent per unit fluence near the surface of the ICRU phantom by including the secondary electron transport for photons | Kim J.K. and Kim J.O., 1999 (pre-2018) | [10.1093/oxfordjournals.rpd.a032675](https://doi.org/10.1093/oxfordjournals.rpd.a032675) | photons, range not stated in abstract | ICRU sphere and slab; 0.07, 3, 10 mm depth | No electron transport overestimates above 1 MeV at 3 mm and above 0.2 MeV at 0.07 mm. | abstract (Consensus) |
| Dose calculation for photon-emitting brachytherapy sources with average energy higher than 50 keV (AAPM/ESTRO report) | Perez-Calatayud et al., 2012 (pre-2018, guidance) | [10.1118/1.3703892](https://doi.org/10.1118/1.3703892), [PDF](https://www.aapm.org/pubs/reports/rpt_229shortreport.pdf) | low energy; 169Yb, 192Ir, 137Cs, 60Co | around sources in water | p. 2912: low-energy sources reach equilibrium within 0.1 mm, so collision kerma = dose. Equilibrium within 1 % beyond 2 mm (192Ir), 3.5 mm (137Cs), 7 mm (60Co), 1 mm (169Yb). | opened (pp. 1-10) |
| Development of a GPU-accelerated MC dose module for nuclear medicine, ARCHER-NM | Peng et al., arXiv 2021 (preprint) | [arXiv:2111.11687](https://arxiv.org/abs/2111.11687) | 511 keV | water, 0.5 mm voxels; patient 4.06x4.06x5 mm | Electrons below **200 keV** are deposited locally, above that they are transported. Point source agrees with GATE within 0.3 % (region above 10 % of max). | opened (pp. 1, 4-8) |
| Evaluation of the KERMA approximation in MC dose calculations for BNCT | Wei et al., 2026 | [10.1093/rpd/ncag111](https://doi.org/10.1093/rpd/ncag111) | BNCT photon field | patient CT phantom | Photon kerma overestimates **skin** photon dose by about 12 %. | abstract |
| VMC++ validation for photon beams 20-1000 keV | Terribilini et al., 2010 (pre-2018) | [10.1118/1.3488892](https://doi.org/10.1118/1.3488892) | 20-1000 keV | 40 cm phantoms of several materials; 1 and 4 mm voxels | Kerma option "validated" for 20-1000 keV against EGSnrc. Abstract does not give surface or interface errors separately. | abstract |

### Kerma vs dose at interfaces, surface, small structures

| Title | Authors, year | Link | Energy | Geometry | Result | Status |
|---|---|---|---|---|---|---|
| Split exponential track length estimator for MC simulations of small-animal radiation therapy | Smekens et al., 2014 (pre-2018) | [10.1088/0031-9155/59/24/7703](https://doi.org/10.1088/0031-9155/59/24/7703) | low energy (kV) | small animal plans | Switching off electrons: at water/bone interface in high dose, max 14 %, mean 2 % of isocentre dose. | abstract |
| A simulation approach to evaluate the effect of increasing energy on relationship between dosimetry quantities | Al Kanti, 2026 | [record](https://consensus.app/papers/details/w:3be635e5-d4c2-40be-a355-7646fc0b50bd/) | 0.5-30 MeV, Co-60, Cs-137 | water, DOSRZnrc | D/K at surface 0.99 at 0.5 MeV and 0.12 at 30 MeV; at d_max 0.99 and 0.88. **Caution:** the surface voxel size is not in the abstract, and 0.99 at 0.5 MeV looks different from Kim and Kim at 70 um. | abstract |
| Photon extremity absorbed dose and kerma conversion coefficients for calibration geometries | Veinot and Hertel, 2007 (pre-2018) | [10.1097/01.HP.0000243165.43316.78](https://doi.org/10.1097/01.HP.0000243165.43316.78) | Cs-137, Co-60, x-rays | finger and wrist phantoms, shallow depth | Kerma-based coefficients overestimate Cs-137 absorbed dose by 62 % (finger), 55 % (wrist), because there is no equilibrium at shallow depth. In-air calibration setup. | abstract |
| Organ and effective dose coefficients for cranial and caudal irradiation: photons | Veinot et al., 2016 (pre-2018) | [10.1093/rpd/ncv183](https://doi.org/10.1093/rpd/ncv183) | 10 keV-10 GeV | ICRP 110 phantoms | Charged particle transport effects "evident" against kerma. No numbers in abstract. | abstract |
| On calculating kerma, collision kerma and radiative yields | Rogers et al., 2019 | [record](https://consensus.app/papers/details/w:186febd8-3c65-46f9-bb60-30daafb39341/) | MV beams | water | D is not always above K past d_max; at 10 cm D is about equal to K and above Kcol. | abstract |
| Investigation of depth dose in the build-up region and surface dose for 6 MV | Apipunyasopon et al., 2013 (pre-2018) | [10.1093/jrr/rrs097](https://doi.org/10.1093/jrr/rrs097) | 6 MV | fields 5x5 to 20x20 cm2 | Surface dose about 10-30 %. | abstract |
| Breakdown of Bragg-Gray behaviour ... small megavoltage photon fields | Kumar et al., 2015 (pre-2018) | [10.1088/0031-9155/60/20/8187](https://doi.org/10.1088/0031-9155/60/20/8187) | 6, 15 MV | fields 0.25-10 cm | Strong electron disequilibrium in very small fields. Background only. | abstract |

### How existing codes use kerma / local deposition

| Title | Authors, year | Link | Energy | Geometry | Result | Status |
|---|---|---|---|---|---|---|
| Development and validation of XrayMC | Andersen et al., 2026 | [10.1088/1361-6560/ae8353](https://doi.org/10.1088/1361-6560/ae8353) | 1-150 keV | x-ray, radiation protection | Scores kerma. States kerma is good when the scoring region is larger than the electron range (150 keV: about 0.3 mm in soft tissue); cites ICRP 2010 for organ dose below 400 keV. | opened (first 100k characters) |
| Development of GPU accelerated photon radiation dose calculation program (GAPMC) | Liu Zhaoxing et al., 2026 | [record](https://consensus.app/papers/details/w:bbb640bc-a281-4688-a737-b719a356f979/) | **0.5-10 MeV** | human voxel phantoms | Photon-only with local deposition; effective dose within 5 % of Geant4. Organ-level, so it hides surface errors. | abstract |
| Introducing EGSnrc application egs_mird | Martinov et al., arXiv 2022 (preprint) | [arXiv:2204.01838](https://arxiv.org/abs/2204.01838) | radionuclide therapy | CT voxels about 1x1x3.75 mm | No electron transport for patient runs; argued reasonable for mm voxels. | opened |
| Design and evaluation of a MC model of an orthovoltage system | Penchev et al., 2015 (pre-2018) | [10.1016/j.zemedi.2015.05.005](https://doi.org/10.1016/j.zemedi.2015.05.005) | orthovoltage kV | water, CT | Kerma with track-length estimator; 4-5 % against measurement down to 20 % of max. | abstract |
| Track length estimator method for dose calculations in low-energy X-ray irradiations (GATE) | Baldacci et al., 2015 (pre-2018) | [10.1016/j.zemedi.2014.04.001](https://doi.org/10.1016/j.zemedi.2014.04.001) | low-energy x-ray | small animal, CBCT pelvis | GATE has a kerma estimator for low energies. | abstract |
| ARCHER-RT: GPU photon-electron coupled engine | Su et al., 2014 (pre-2018) | [PMC4105974](https://pmc.ncbi.nlm.nih.gov/articles/PMC4105974) | 6 MV, tomotherapy | 2-5 mm voxels | Coupled transport; 200 keV electron cutoff. | opened |
| egs_brachy | Chamberland et al., 2016 (pre-2018) | [10.1088/0031-9155/61/23/8214](https://doi.org/10.1088/0031-9155/61/23/8214) | brachytherapy | 1-2 mm voxels | Fast brachytherapy code. Abstract gives no kerma energy limit. | abstract |
| Effect of voxel size on radionuclide dosimetry using direct MC | Hickson and O'Keefe, 2014 (pre-2018) | [10.1007/s13246-014-0277-6](https://doi.org/10.1007/s13246-014-0277-6) | F-18 | XCAT, GATE | Voxel size matters for organ dose (sampling), 2 mm or less for cross dose. Not a test of kerma. | abstract |

### Nearby work, snippet only (please check before using)

- TOPAS validation saying 192Ir dose equals electronic kerma within 1 % beyond 2 mm: [escholarship](https://escholarship.org/content/qt36r9q71p/qt36r9q71p.pdf).
- ARCHER-CT: electrons deposited locally below 140 keV.
- WebGPU work that touches our "browser" angle: [webgpu-dna](https://webgpu-dna.pages.dev/) (electron track structure, a different problem) and [scan-kit PR 34](https://github.com/Pyramid-Technical-Consultants/scan-kit/pull/34) (ion therapy). Whoever handles the novelty question for WebGPU should check these.

## 4. Gap and not-gap

**Not a gap (do not claim these):**
- That kerma fails in the MV build-up region.
- The relation between dose and kerma in water vs energy and depth (Kumar 2015).
- That kerma overestimates shallow/skin dose (Kim and Kim 1999; Veinot and Hertel 2007; Wei 2026).
- Using local electron deposition for kV, CT, nuclear medicine photons (many codes).
- A GPU photon-only engine with local deposition checked against Geant4 (GAPMC 2026 does this from 0.5 to 10 MeV).

**Possibly still open (not found in this search):**
1. A clear table or map: **smallest voxel (or depth) where local deposition stays within X %, as a function of photon energy**, between about 100 keV and 1.5 MeV, with the same code and settings for both methods.
2. The same at 511 keV for thin layers: skin 70 um, 0.5-2 mm layers, printed bolus or applicator on skin, lung and air boundaries.
3. An engine that **warns the user** where its own approximation is unsafe (for example marks voxels within one electron range of a density boundary). I did not search enough to say this is new.

These are small gaps. They suit a validation chapter or a methods contribution, not a main physics discovery.

## 5. Suggested question and test plan

### Rewording

Old: "At what energy does photon-only tracking give the wrong dose?"

New: **"For a photon-only WebGPU engine, which combinations of photon energy (100 keV to 1.25 MeV), voxel thickness and distance from a material boundary keep the dose within 2 % of a Geant4 full-transport reference?"**

Keep two things separate:
- **Code verification:** WebGPU vs Geant4 **with electrons switched to local deposition**. Both use the same approximation. Differences are bugs, cross sections, or statistics.
- **Model error:** Geant4 local deposition vs Geant4 full transport. This is the cost of the approximation. It does not need WebGPU.

### Test plan in Geant4

1. **Runs.** A: full transport (EM option4 or Livermore/Penelope), small production cut (about 10 um in water; check that results do not change when it is halved). B: same photon physics, but stop every electron when it is created and add its kinetic energy to that step's position (stacking action).
2. **Energies.** 100, 364, 511, 662, 1250 keV; then 2 MeV and a 6 MV spectrum to show the failure.
3. **Geometry.** (a) water box, parallel beam, 10x10 cm2 and 2x2 cm2; (b) water / lung / water and water / bone / water slabs; (c) 5 mm PLA slab on water with 0 and 5 mm air gap.
4. **Scoring.** Score once in 0.05 mm depth layers near surfaces and interfaces, then re-bin to 0.07, 0.25, 0.5, 1, 2, 4 mm. One run gives all voxel sizes.
5. **Surface.** Run with vacuum in front and with air in front. The answer can differ.
6. **Statistics.** Aim below 0.5 % (1 sigma) in the layers you judge.
7. **Report.** (B - A) / A_max per layer; the smallest layer and depth with error below 2 %, for each energy.
8. **Starting hypothesis (my estimate, to be tested).** At 511 keV the error is below 2 % for voxels of several mm away from boundaries, and tens of percent in a 0.07 mm surface layer.

## 6. Search log (all on 2026-12-23)

For PRISMA: these were scoping searches. Hit counts are given only where the tool returned a real total.

**WebSearch (web, US)**
1. collision kerma approximation versus absorbed dose Monte Carlo photon energy 511 keV water voxel size validity limit
2. track-length estimator brachytherapy Monte Carlo dose calculation valid up to which energy electron equilibrium Ir-192 distance from source error
3. local energy deposition vs full electron transport 511 keV annihilation photons voxelized dosimetry comparison GATE Geant4 voxel size
4. NIST ESTAR CSDA range electrons liquid water table 300 keV 400 keV g/cm2
5. 6 MV photon beam skin dose build-up region kerma versus absorbed dose Monte Carlo without electron transport surface dose overestimate
6. gDRR OR "photon only" GPU Monte Carlo kV CBCT dose kerma approximation electron transport negligible below energy bone interface error
7. AAPM TG-186 collision kerma approximation absorbed dose valid energies electron transport brachytherapy skin recommendation track-length estimator
8. PET prostate patient-specific internal dosimetry local energy deposition 511 keV photons electrons deposited locally voxel kernel Monte Carlo error lung bone interface 2019 2022
9. Chofor Harder Poppe relationship collision kerma absorbed dose photon 20 keV to secondary electron equilibrium brachytherapy kV dosimetry interfaces Monte Carlo study energies where kerma differs from dose
10. Monte Carlo 3D printed bolus 6 MV surface dose electron transport kerma photon-only GPU skin underestimate bolus thickness
11. WebGPU Monte Carlo radiation transport photon dose browser 2024 2025 WGSL
12. Perez-Calatayud 2012 high-energy brachytherapy dosimetry AAPM ESTRO report electronic equilibrium within 1% distances greater than 60Co 7 mm 137Cs 192Ir collisional kerma
13. "local energy deposition" 511 keV OR "annihilation photons" voxel dosimetry secondary electron range comparable voxel size lung error percent Monte Carlo study 2020 2024 PET dose engine GPU
14. webgpudna OR WebGPU medical physics dose calculation browser Monte Carlo photon validation EGSnrc Geant4 preprint 2026
15. GPUMCD OR gDPM OR ARCHER-NM photon kerma local deposition secondary electrons below energy threshold "deposited locally" nuclear medicine GPU Monte Carlo PET/CT ARCHER-NM electron transport
16. "voxel size" "photon energy" map validity kerma approximation electron range Monte Carlo systematic study threshold energy as a function of voxel size
17. "Dose Equivalent Per Unit Fluence near the Surface of the ICRU Phantom by Including the Secondary Electron Transport for Photons" Radiation Protection Dosimetry

**PubMed**
1. kerma approximation absorbed dose Monte Carlo photon electron transport voxel (0)
2. kerma approximation Monte Carlo skin dose photon (4)
3. local energy deposition electron transport voxel size 511 keV dosimetry (0)
4. "track-length estimator" brachytherapy electron equilibrium Monte Carlo, from 2015 (0)
5. electron transport switched off photon Monte Carlo dose error megavoltage build-up lung interface kerma (0)
6. kerma[Title] AND "absorbed dose"[Title] AND Monte Carlo (3)
7. "kerma approximation" Monte Carlo, from 2012 (10)
8. Kumar S[Author] AND Deshpande DD[Author] AND Nahum AE[Author] AND kerma (1)
9. Kumar S[Author] AND Nahum AE[Author] AND 2015[dp] (2)
10. Apipunyasopon L[Author] AND surface dose (3)
11. Hickson KJ[Author] AND O'Keefe GJ[Author] voxel (1)
12. Chamberland MJP[Author] AND egs_brachy (7)
13. Kim JO[Author] AND secondary electron transport photons ICRU phantom dose equivalent (0)

**Consensus (top 3 only per search on this plan)**
1. accuracy of kerma approximation in photon-only Monte Carlo dose calculation compared with full electron transport at different photon energies
2. WebGPU or GPU Monte Carlo photon-only dose engine browser validation Geant4 kerma
3. voxel S values 511 keV photon local energy deposition versus electron transport error small voxels
4. kilovoltage Monte Carlo dose kerma versus absorbed dose bone-soft tissue interface secondary electron equilibrium voxel size
5. kerma versus absorbed dose megavoltage photon beams build-up region interface heterogeneity Monte Carlo comparison collision kerma
6. A Simulation Approach to Evaluate the Effect of Increasing Energy on Relationship between Dosimetry Quantities DOSRZnrc kerma absorbed dose surface
7. skin depth 70 micrometre dose versus kerma photons 662 keV no electron equilibrium Monte Carlo beta secondary electrons overestimation
8. when can electron transport be neglected in Monte Carlo photon dose calculation: threshold energy as a function of voxel size (first try rate-limited, then run)

**bioRxiv:** the tool has no keyword search. One listing call (bioengineering, last 30 days) gave nothing useful. medRxiv and arXiv were not searched directly.

## 7. What I could not check

- Full text of Kumar 2015, Kim and Kim 1999, Terribilini 2010, Wei 2026, Al Kanti 2026, Smekens 2014. Their numbers come from abstracts.
- AAPM TG-186 itself (not opened). No statement from it is used here.
- The interactive ESTAR page. I used the NIST ICRU 90 table and interpolated by hand (log-log).
- One PMC page (PMC11370651) was blocked by a browser check and was not used.
- The GATE production cuts used as reference in ARCHER-NM.
- Lung-interface and small-field errors for photon-only at MV: not quantified here.
- ICRU reports, textbooks (Attix), theses and conference papers were not searched properly. A voxel-size map could exist there.
- Full author list of the Rogers et al. 2019 paper (the record showed only the first author).
- Densities for lung (0.26 g/cm3) and bone (1.85 g/cm3) are my assumed values.
