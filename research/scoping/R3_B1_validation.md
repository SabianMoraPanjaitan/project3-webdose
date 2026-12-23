# Scoping search: R3 and B1 (how to validate the dose engine)

Date of search: 2026-12-23. This is a scoping search, not a systematic review.

Status labels used below:
- **opened**: I read the page or full text (often only the relevant parts).
- **abstract only**: I read the abstract record.
- **snippet only**: seen in a search result, not opened.

PubMed records are cited with their DOI links.

---

## 1. Short answers

| # | Answer | Confidence |
|---|---|---|
| 1 | "A GPU Monte Carlo code agrees with Geant4 in water and water-lung-bone" has been published many times. It is not a research contribution by itself. | High |
| 2 | A GPU code has already been checked against GATE/Geant4 with a **511 keV point photon source in water** (ARCHER-NM, CUDA). This narrows the physics novelty a lot. | High |
| 3 | A WebGPU (WGSL) Monte Carlo dose code already exists (scan-kit, merged Sept 2026). It is a desktop Python app, checked against MCsquare, apparently for protons. Do not claim "first WebGPU Monte Carlo dose engine". | High that it exists. Medium that it is proton only (my reading; the page does not say) |
| 4 | I found no in-browser WebGPU **photon** dose engine validated against Geant4. This means "not found", not "does not exist". | Medium-low |
| 5 | I found no single standard pass limit for "new Monte Carlo code against reference Monte Carlo code". Clinical guidance (TG-218, MPPG 5.a) is about calculation against **measurement**, so it is only a weak lower bar. | Medium-high |
| 6 | Gamma pass rate alone is a poor main test for two noisy Monte Carlo doses. It depends on the noise and on which dose is the reference. Use a margin-based test on dose differences as the main result, and gamma as a secondary one. | High on the problem, medium on the fix |
| 7 | For a photon-only code, compare first with a Geant4 set up to do the **same physics** (electron energy deposited locally, same cross sections and Compton model). Then compare with full Geant4 and report that gap separately. | Medium-high (my reasoning) |
| 8 | I found no tabulated 511 keV monoenergetic photon dose kernel for water to download. NIST tables and analytic attenuation are usable. You can make the kernel yourself in Geant4. | Medium |

---

## 2. Findings

### 2a. Prior work that narrows novelty (most important)

| Title | Authors, year | Link | Benchmark | Metric and result / limit | Status |
|---|---|---|---|---|---|
| Development of a GPU-accelerated Monte Carlo dose calculation module for nuclear medicine, ARCHER-NM | Peng et al., 2022 | [10.1088/1361-6560/ac58dd](https://doi.org/10.1088/1361-6560/ac58dd), preprint [arXiv 2111.11687](https://arxiv.org/pdf/2111.11687) | Point sources in water (preprint: 0.511 MeV point photon source), PET/CT patient. Reference GATE 9.0 / Geant4 10.6.2 | Preprint: average dose difference < 0.3% where dose > 10% of max; uncertainty about 0.47%. Published abstract: organ dose rates within -2.45% to 2.58%. No pre-set limit seen | opened (preprint), abstract (journal). The two versions report different numbers; cite the journal one |
| Patient-specific QA from DICOM on a WebGPU Monte Carlo (pull request #34, scan-kit) | Pyramid Technical Consultants repository, 2026 | [GitHub PR](https://github.com/Pyramid-Technical-Consultants/scan-kit/pull/34) | Ion plans; reference MCsquare | 21/21 validation cases pass; patient gamma 2%/2 mm at least 99.98% | opened. Not peer reviewed. Desktop, not browser |
| A GPU-accelerated Monte Carlo dose engine for external beam radiotherapy (GARDEN) | Z. Liu et al., 2025 | [10.1002/mp.17899](https://doi.org/10.1002/mp.17899) | Water and water-lung-bone phantoms vs Geant4; film; clinical plans | Dose difference < 1% vs Geant4; 3%/3 mm > 99.23% on plans | abstract only |
| A GPU-accelerated Monte Carlo dose computation engine for small animal radiotherapy | Z. Liu et al., 2023 | [Consensus record](https://consensus.app/papers/details/w:7527ef48-f9e4-440d-8ae0-2ddc371b31c1/?utm_source=claude_code) | Water and water-bone-lung vs Geant4 and measurement | gamma 2%/0.3 mm 98.7% | abstract only |
| Development of GPU Accelerated Photon Radiation Dose Calculation Program (GAPMC) | Liu Zhaoxing et al., 2026 | [Consensus record](https://consensus.app/papers/details/w:bbb640bc-a281-4688-a737-b719a356f979/?utm_source=claude_code) | Photon only, electrons deposited locally, voxel human phantoms vs Geant4, 0.5-10 MeV | effective dose within 5% | abstract only |
| GPU-accelerated Monte Carlo simulation of electron and photon interactions for radiotherapy (FRED) | Franciosini et al., 2023 | [Consensus record](https://consensus.app/papers/details/w:38f709cb-5283-4834-952a-0844cb9d1292/?utm_source=claude_code) | Water and non-homogeneous phantom vs FLUKA, Geant4 | agreement at 2% level | abstract only |
| MCX Cloud, in-browser Monte Carlo simulation platform | Fang et al., 2022 | [Consensus record](https://consensus.app/papers/details/w:426d2610-f25a-49eb-8d8c-836584bfd1a7/?utm_source=claude_code) | Optical photons; browser front end, **cloud** GPUs | not relevant | abstract only |

### 2b. Guidance documents

| Title | Authors, year | Link | What it actually says (relevant part) | Status |
|---|---|---|---|---|
| RECORDS (AAPM TG-268) | Sechopoulos et al., Jan 2018 | [10.1002/mp.12702](https://doi.org/10.1002/mp.12702), [PDF](https://people.physics.carleton.ca/~drogers/pubs/papers/Se18.pdf) | 20-item reporting checklist. Items 4 and 17: describe and report validation. Note: new GPU codes should be compared thoroughly with the original code, with various parameter values. Item 5: timing over a range of conditions. Items 9, 10: cross sections and cuts. Items 13, 14, 18: histories, uncertainty method, error bars. Item 16: state any denoising, or state none. It sets **no** pass limits | opened (all) |
| AAPM TG-105, Monte Carlo treatment planning | Chetty et al., 2007 (pre-2018, essential) | [10.1118/1.2795842](https://doi.org/10.1118/1.2795842), [PDF](https://people.physics.carleton.ca/~drogers/pubs/papers/tg105.pdf) | Verify a Monte Carlo algorithm like other model-based algorithms. Acceptance criteria are outside its scope. Report uncertainty averaged over voxels above 50% of Dmax; avoid single voxel values. It cites 2% on the Dmax voxel as suggested adequate for isodose viewing. Table IV lists test phantoms (water, lung slab, bone slab, interfaces). Typical voxels 2-5 mm | opened (parts) |
| AAPM TG-195, Monte Carlo reference data sets for imaging | Sechopoulos et al. (task group), 2015 (pre-2018, essential) | [10.1118/1.4928676](https://doi.org/10.1118/1.4928676) (DOI from snippet), [report PDF](https://people.physics.carleton.ca/~drogers/pubs/papers/tg195.pdf) | Six cases with tables from EGSnrc, Geant4, MCNPX, Penelope. Most results agree within statistics; larger differences mostly about 5%, within 10%. Radiography dose within 2%. Different Compton models gave small but significant differences. Energies are imaging energies (for example 56.4 keV), not 511 keV. It does not force one pass limit on users | opened (parts) |
| AAPM MPPG 5.a, commissioning of dose calculations | 2015 (pre-2018, essential) | [10.1120/jacmp.v16i5.5768](https://doi.org/10.1120/jacmp.v16i5.5768), PMC5690154 | Calculation vs **measurement**: 2% in high dose with one parameter changed; 5% with several; 3% of max in low-dose tail; 3% beyond lung-like slab; 2%/2 mm gamma used to find problems, with no pass-rate tolerance | opened (parts, via PubMed full text) |
| AAPM TG-218, IMRT QA tolerance limits | Miften et al., 2018 | [10.1002/mp.12810](https://doi.org/10.1002/mp.12810) | Patient QA, calculation vs measurement. The often quoted 3%/2 mm, 95% tolerance, 90% action limit | abstract only; the numbers are snippet only |
| IAEA TRS-430; AAPM TG-157 | 2004; (TG-157 year not checked) | none opened | TPS commissioning guidance | snippet only, numbers not verified |

### 2c. Metrics, statistics and gamma weaknesses

| Title | Authors, year | Link | Key point | Status |
|---|---|---|---|---|
| Effect of statistical fluctuation in Monte Carlo based photon beam dose calculation on gamma index evaluation | Graves, Jia, Jiang, 2013 (pre-2018, essential) | [arXiv 1208.2379](https://arxiv.org/pdf/1208.2379) | Noise in the **reference** tends to raise gamma values (fewer points pass). Noise in the **evaluated** dose tends to lower them (more points pass). So a noisy new engine can look better than it is | opened (preprint) |
| A noise correction of the gamma-index method for Monte Carlo dose distribution comparison | Cohilis et al., 2020 | [10.1002/mp.13888](https://doi.org/10.1002/mp.13888) | Proton plans. Mean absolute error of 4.31% in gamma pass rate at 2% noise. Proposes a correction | abstract only |
| Fast CPU-based Monte Carlo simulation for radiotherapy dose calculation (PhiMC) | Ziegenhein et al., 2015 (pre-2018) | [10.1088/0031-9155/60/15/6097](https://doi.org/10.1088/0031-9155/60/15/6097) | Uses a per-voxel equivalence test (TOST, alpha 0.05, 40 runs each) against DPM. Pass rates 100% electrons, over 99.5% photons. So **equivalence testing for MC validation is not new** | opened; the numeric margin was not readable |
| Investigation of variance reduction techniques ... XVMC | Kawrakow, Fippel, 2000 (pre-2018, essential) | [10.1088/0031-9155/45/8/308](https://doi.org/10.1088/0031-9155/45/8/308) | Method to separate systematic from statistical differences between two MC doses, using differences in units of combined uncertainty | abstract only |
| Treatment plan verification: a review on the comparison of dose distributions | Diamantopoulos et al., 2019 | [Consensus record](https://consensus.app/papers/details/w:58d5dfae-a859-4d3a-83ce-8dd22f174ce2/?utm_source=claude_code) | 31 comparison methods; gamma is the usual one but has known limits | abstract only |

### 2d. Physics references and 511 keV data

| Title | Authors, year | Link | Key point | Status |
|---|---|---|---|---|
| Report on G4-Med, a Geant4 benchmarking system | Arce et al., 2021 | [10.1002/mp.14226](https://doi.org/10.1002/mp.14226) | Geant4 10.5. All EM constructors match NIST XCOM total photon attenuation in water within XCOM uncertainty. Option4 gives good agreement in all tests. Option4 Compton uses G4LowEPComptonModel, not plain Klein-Nishina | opened (parts) |
| Results of a Geant4 benchmarking study ... G4-Med | Arce et al., 2025 | [10.1002/mp.17678](https://doi.org/10.1002/mp.17678) | Recommends G4EmStandardPhysics_option4. Warns that option3 multiple scattering in Geant4 11.1 is not adequate for clinical x-ray dosimetry | abstract only |
| NIST X-ray mass attenuation, liquid water | NIST | [table](https://physics.nist.gov/PhysRefData/XrayMassCoef/ComTab/water.html) | 500 keV: mu/rho 0.09687, mu_en/rho 0.03299 cm2/g. 600 keV: 0.08956, 0.03284. **My log-log interpolation at 511 keV: about 0.0960 and 0.0330.** Get the exact value from XCOM at 0.511 MeV | opened |
| A dose point kernel database using GATE | Papadimitroulas et al., 2012 (pre-2018) | [10.1118/1.4737096](https://doi.org/10.1118/1.4737096) | Kernels for isotopes (including Ga-68) in water, bone, lung; GATE within 10% of other codes. No monoenergetic 511 keV photon kernel mentioned | abstract only |
| ANS-6.4.3 buildup factors | ANS, 1991 (pre-2018) | [INIS record](https://inis.iaea.org/records/0arzw-ez976) | Point-source buildup factors, 15 keV to 15 MeV, includes water. A later source says it is withdrawn and omits coherent scatter. 511 keV needs interpolation | snippet only |
| Standardization and validation of brachytherapy seeds' modelling using GATE and GGEMS | 2021 | [PMC8582469](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8582469/) | OpenCL GPU code vs GATE, water and CT phantom | snippet only |

---

## 3. Recommended validation recipe

"[S]" = taken from a source. "[M]" = my suggestion. All limits should be written down before the first real comparison.

### 3.1 Test ladder

| Step | Test | Reference | Proposed pass limit |
|---|---|---|---|
| T0 | Sampling unit tests: free path length, Compton angle and energy | analytic formulas | chi-square p > 0.01 [M] |
| T1 | Uncollided transmission of a narrow 511 keV beam through several water depths | exp(-mu x) with XCOM mu [S: same idea as TG-195 half value layer case and the G4-Med attenuation test] | fitted mu within 3 standard errors **and** within 0.5% of the XCOM value [M]. Note: if the engine reads XCOM tables, this checks sampling and geometry, not the data |
| T2 | Energy conservation: deposited + escaped = emitted | arithmetic | relative error < 0.1% [M]. WGSL has no 64-bit float, so test the tally with large history counts [M, from general knowledge] |
| T3 | Noise floor: Geant4 vs Geant4 with another seed (A/A run) | Geant4 | all T5 metrics must pass here first; if not, add histories [M] |
| T4 | Negative control: add a known error (for example density +1%) | Geant4 | the test **must fail** [M] |
| T5 | Water box, point isotropic source and pencil or small square beam | matched Geant4 (3.3) | see 3.2 |
| T6 | Water box vs full Geant4 (electrons transported) | full Geant4 option4 [S: G4-Med recommends option4] | no pass/fail; report the difference and where it matters [M] |
| T7 (later) | Lung and bone slabs, then CT phantom | matched Geant4 [S: phantom types from TG-105 Table IV] | same as T5 [M] |

### 3.2 Metrics for T5

**Primary (decides pass or fail)**
- Define regions before running: depth-dose bins and lateral profile points, only where reference dose is above 10% of Dmax [10% threshold is common practice; the choice here is M].
- For each region, take the ratio engine/Geant4 from independent batches. Pass if the 90% confidence interval lies fully inside **0.99 to 1.01** (TOST). [Method S: Ziegenhein 2015. Margin M, set with these anchors in mind: GARDEN < 1%, ARCHER-NM < 0.3%, MPPG 5.a 2% vs measurement]

**Secondary**
- 3D gamma, global, 10% threshold, Geant4 as reference: 2%/2 mm at least 99%, and 1%/1 mm reported (target 95%) [M]. Also report local gamma. Do not use 95% at 3%/2 mm as your limit: it is a patient QA value [S: TG-218 scope].
- No denoising or smoothing [report this: S, RECORDS item 16].

**Diagnostics (find hidden bias)**
- z = (D_engine - D_G4) / sqrt(se_engine^2 + se_G4^2) per voxel. For two correct codes, mean near 0, SD near 1, about 5% of voxels with |z| > 2 [idea S: Kawrakow and Fippel 2000; thresholds M]. Plot z against depth and radius.

**Statistical uncertainty**
- Report the mean relative uncertainty of voxels above 50% of Dmax [S: TG-105].
- Target 0.5% or less (1 standard deviation) in both codes [M; ARCHER-NM used about 0.47%, PhiMC below 0.5%].
- Use independent batches or history-by-history, and say which [S: RECORDS item 14].
- Voxel size 2 to 4 mm for gamma [M; within TG-105 typical 2-5 mm].

### 3.3 What to match in Geant4 (photon-only, 511 keV)

All [M] unless marked. Print every setting [S: RECORDS items 9, 10].

| Setting | Matched reference (code verification) |
|---|---|
| Version | state it |
| EM constructor | start from G4EmStandardPhysics_option4 [S: G4-Med]. Its Compton model includes bound-electron effects [S: G4-Med 2021 Table II]. If the engine uses free-electron Klein-Nishina, either switch Geant4 to the same model or expect a difference, and measure it |
| Processes | 511 keV is below the pair production threshold of 1.022 MeV [S]. Compton, photoelectric, Rayleigh must be on or off in **both** codes |
| Electrons | kill secondary electrons at creation and deposit their energy there (stacking or stepping action). A large production cut alone may not stop all photon-induced secondaries; check the ApplyCuts option |
| Fluorescence, Auger | same in both (very small effect in water) |
| Photon low-energy cutoff | same value and same "deposit locally" rule |
| Material | G4_WATER, density 1.0 g/cm3, same composition in the engine |
| Scoring | same voxel grid and same quantity (energy deposit per voxel mass) |

Note on electrons: a 511 keV photon gives Compton electrons up to about 341 keV, with a range in water of about 1 mm or less (general knowledge; **check in NIST ESTAR**). So local deposit should be good with voxels of 2 mm or more, except near surfaces and interfaces. This will be a bigger problem for lung and fails for 6 MV.

---

## 4. Gaps

### Not a gap (do not claim these)
- GPU Monte Carlo dose agreeing with Geant4 within about 1-2% in water and slabs.
- A GPU code verified at 511 keV in water against GATE/Geant4.
- "Monte Carlo in WebGPU for dose" in general.
- Using an equivalence test (TOST) to validate a Monte Carlo dose code.
- Knowing that noise biases the gamma index.
- Monte Carlo used through a web browser (with server GPUs).

### Possibly still open (my judgement; each needs a targeted search before it is claimed)
1. A photon dose engine that runs **fully in the browser** on WebGPU, validated against Geant4. Not found.
2. **Portability**: does the same validation pass on different GPUs, drivers and browsers (Intel, AMD, NVIDIA, Apple), and how much do 32-bit floats and 32-bit atomics cost in accuracy? I did not search this topic specifically. It seems the most specific angle for a WebGPU project.
3. A published, **pre-set, noise-calibrated acceptance protocol** (TOST plus A/A and negative controls) for a new MC engine. The parts exist; I did not find them combined. This is a modest method contribution, not a big one.
4. An open, reusable 511 keV water reference set (Geant4 inputs and results). Not found.

---

## 5. Suggested rewording

**R3 (literature question)**
> Which test cases, reference codes, comparison metrics, uncertainty levels and acceptance limits have been used since 2018 to validate GPU or newly written Monte Carlo photon dose engines, and which of these can apply to a photon-only 511 keV engine?

**B1 (testable question)**
> In a water box with a 511 keV source, is the dose from the WebGPU engine equivalent, within a pre-set margin of ±1% (90% confidence interval, regions above 10% of Dmax), to the dose from Geant4 configured with the same photon physics and local electron deposition?

**B1b (second question, model error)**
> How large is the difference between this photon-only result and full Geant4 electron transport, and in which regions does it exceed 1%?

**Optional B2 (likely stronger novelty)**
> Does the engine meet the same limits on different GPUs and browsers, and at what speed?

---

## 6. Search log (date of all searches: 2026-12-23)

### Web search (Claude WebSearch tool, US only)
1. WebGPU Monte Carlo photon dose calculation browser validation Geant4
2. GPU Monte Carlo dose engine validation against Geant4 water phantom lung bone inserts gamma pass rate 2%/2mm 2023
3. AAPM TG-268 RECORDS recommended reporting checklist Monte Carlo radiation transport studies medical physics
4. gamma index comparison of two Monte Carlo dose distributions statistical noise bias reference vs evaluated noisy
5. AAPM TG-218 gamma analysis tolerance limits 3%/2mm 95% action limit 90% global normalization 10% threshold
6. AAPM TG-105 Monte Carlo treatment planning statistical uncertainty 2% acceptance testing recommendation
7. "WebGPU" "Monte Carlo" photon transport radiation browser 2024 2025 2026
8. WebGL OR JavaScript in-browser Monte Carlo radiotherapy dose calculation web-based GPU engine
9. IAEA TRS 430 OR "TG-157" OR "MPPG 5.a" dose algorithm commissioning tolerance heterogeneity photon beam model-based verification tests Monte Carlo benchmarking
10. AAPM TG-195 Monte Carlo reference data sets imaging research benchmarking cases photon energy deposition 2015
11. G4-Med Geant4 medical physics benchmark 2021 2025 low energy photon dose point kernel electromagnetic physics list recommendation option4
12. Graves Jia Jiang 2013 effect of statistical fluctuation Monte Carlo photon beam dose gamma index evaluation abstract
13. Kawrakow Fippel z-score statistical comparison two Monte Carlo dose distributions voxel differences normalized by combined uncertainty systematic deviation fraction benchmarking
14. equivalence testing TOST Monte Carlo code validation per-voxel dose difference pre-specified margin simulation verification
15. NIST XCOM water mass attenuation coefficient 511 keV table; NIST X-Ray mass attenuation coefficients water liquid 500 keV 600 keV
16. 511 keV point source water dose kernel buildup factor Monte Carlo benchmark data positron annihilation photons energy absorption buildup factor water ANS-6.4.3
17. GGEMS GPU Monte Carlo photon validation GATE Geant4 dosimetry voxelized phantom relative difference OpenCL 2018 2021
18. github WebGPU gamma photon Monte Carlo dose simulation WGSL compute shader medical physics project
19. Geant4 physics list photon comparison Livermore Penelope emstandard_opt4 NIST XCOM mass attenuation coefficient water 511 keV agreement validation
20. "WebGPU" radiotherapy OR dosimetry "Monte Carlo" arXiv 2025 2026 browser dose calculation proton photon WGSL validation
21. WebGPU x-ray OR gamma transport Monte Carlo runs in browser GitHub demo voxel phantom photon Compton dose WebGPU 2026
22. WebGPU Monte Carlo light transport tissue browser validated against MCML MCX WGSL 2025 paper
23. new GPU Monte Carlo code photon kV PET internal dosimetry validated against Geant4 GATE 511 keV dose difference within 1% 2022 2024
24. gamma index weaknesses local versus global normalization insensitive review 2017 Hussein Clark Nisbet challenges in calculation of the gamma index
25. "A correction of the gamma test for Monte Carlo dose distributions comparison" Cohilis abstract OR chi-square test voxel-wise comparison Monte Carlo dose statistical uncertainty benchmarking 2018 2023
26. Geant4 Physics Reference / Book for application developers photon physics constructors Rayleigh atomic deexcitation production cuts default 1 mm gamma cut Livermore recommended below 1 MeV "EM physics constructors"
27. IAEA TRS-430 commissioning treatment planning systems tolerance homogeneous 2% heterogeneity 3% central axis dose calculation accuracy table
28. MPPG 5.a heterogeneity correction tolerance "3%" basic photon tolerance values high dose region 2% penumbra 3 mm TG-157 Monte Carlo
29. WebGPU particle transport Monte Carlo dose arXiv browser-native radiation simulation (arxiv.org, github.com only)
30. gPUMCD OR gDPM OR goMC photon transport "point source" water 511 keV validation EGSnrc analytic first collision primary dose verification new code

### PubMed (number of hits)
1. 511 keV photon dose point kernel water Monte Carlo (0)
2. Monte Carlo dose engine GPU validation Geant4 gamma photon, from 2018 (1)
3. gamma index noise Monte Carlo dose comparison (3)
4. PhiMC Monte Carlo dose calculation validation equivalence (0)
5. photon dose point kernels water monoenergetic Monte Carlo Geant4 tabulated (0)
6. buildup factors 511 keV water Monte Carlo (0)
7. Papadimitroulas dose point kernel database GATE (1)
8. WebGPU Monte Carlo (0)
9. G4-Med Geant4 benchmarking medical physics 2025 Arce (1)
10. GPU Monte Carlo photon dose validation heterogeneous phantom benchmark EGSnrc 1%/1mm, from 2018 (0)
11. ARCHER-NM GPU Monte Carlo internal dosimetry (1)
12. AAPM TG-218 tolerance limits IMRT measurement-based verification QA Miften (1)
13. Kawrakow Fippel variance reduction techniques Monte Carlo photon dose XVMC 2000 (1)
14. gamma index reference evaluated Monte Carlo plans which should be reference Krishnan Momeen (0)

### Consensus (only top 3 results per query on this plan)
1. GPU Monte Carlo photon dose engine validated against Geant4
2. WebGPU browser-based Monte Carlo radiation transport simulation
3. statistical methods to compare two Monte Carlo dose distributions beyond gamma index

bioRxiv/medRxiv was not searched (its tool has no keyword search). For PRISMA, rerun these in PubMed, Scopus or Web of Science and record counts; web search results cannot be reproduced exactly.

---

## 7. What I could not check

- IEEE Xplore, Scopus, Web of Science, conference proceedings, theses, and a direct GitHub code search. A browser WebGPU engine could be there.
- The scan-kit repository itself (only the PR page): particle types and code are unconfirmed.
- Full text of GARDEN, GAPMC, FRED, the 2025 G4-Med report, the journal version of ARCHER-NM, TG-218, Cohilis. Some PMC pages showed a browser check.
- IAEA TRS-430, TG-157, ANS-6.4.3 tables: not opened.
- The numeric equivalence margin used by Ziegenhein 2015.
- The exact XCOM value at 511 keV, and the electron range from ESTAR.
- Geant4 documentation for cuts, ApplyCuts and Compton model switching. The setup in 3.3 should be tested, not trusted.
- TG-105, TG-195, MPPG 5.a and G4-Med 2021 were read only in the relevant parts.
- Whether any guidance newer than these exists specifically for code-to-code Monte Carlo acceptance.
