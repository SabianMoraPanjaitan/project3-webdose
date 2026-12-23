# R1. Has anyone done Monte Carlo radiation transport or dose in a web browser?

Scoping search, not a systematic review. Search date: 23 December 2026.

## 1. Short answer

**Yes.** "Monte Carlo radiation transport in a browser", and even "with WebGPU, checked against Geant4", is already taken.

- **WebGPU Geant4-DNA** (2026) runs electron track-structure Monte Carlo fully in the browser with WebGPU and compares it with Geant4 11.4.1.
- **YAPTIDE** runs real Geant4, compiled to WebAssembly, in the browser and shows dose maps.
- **Scan Kit** (2026) has a proton Monte Carlo dose engine written in WGSL (the WebGPU shader language), but as a desktop app.

**What I did not find:** a browser WebGPU Monte Carlo for **photon dose in a voxel volume** (water box or CT), checked against Geant4.

Confidence:

- High that prior browser Monte Carlo exists (I opened the sources).
- Moderate that the narrow photon-voxel-dose case is still open. "Not found" is not "does not exist". Small GitHub projects are easy to miss, and at least one appeared in 2026 with no paper.

## 2. Findings

"Where computed" means where the Monte Carlo itself runs.

Status: **opened** = I read the page or file. **abstract** = abstract or metadata only. **snippet** = search result text only.

### 2a. Closest: particle transport on the user's own machine

| Title | Authors, year | Link | What it did | Where computed, radiation type | Why it matters | Status |
|---|---|---|---|---|---|---|
| WebGPU Geant4-DNA (software, v0.8.0) | A. B. Günaydın, 2026 | [GitHub](https://github.com/abgnydn/webgpu-dna), [demo](https://webgpudna.com), [Zenodo](https://doi.org/10.5281/zenodo.20506339) | Rewrites Geant4-DNA electron physics and radiolysis chemistry in WGSL; compares with Geant4 11.4.1; scores DNA strand breaks | Client, browser, WebGPU. Ionising (electrons, water only, eV to 20 keV) | **Biggest threat to novelty.** WebGPU + browser + Monte Carlo + radiation + Geant4 check | opened (README, demo page, CITATION file) |
| WebGPU Geant4-DNA preprint draft (`paper/main.tex`) | A. B. Günaydın, 2026 | [folder](https://github.com/abgnydn/webgpu-dna/tree/HEAD/paper) | Draft says that, to the author's knowledge, no open-source browser-native GPU Monte Carlo for radiation transport existed | Same | A priority claim is already written down. The folder calls it a draft. I found no arXiv or journal version | opened (part of the .tex) |
| Geant4 in the Browser: Challenges and Progress in WebAssembly-Based Particle Transport (talk) | L. Grzanka, K. Michalik, L. Kwinta, S. Ciosek, J. Niechaj, S. Kania, 18 Dec 2025 | [slides](https://indico.cern.ch/event/1615896/contributions/6823824/attachments/3194368/5685586/Grzanka_Geant4_Webassembly.pdf), [code](https://github.com/yaptide/geant-web-application), [app](https://yaptide.github.io/) | Geant4 11.3.2 compiled to WebAssembly inside YAPTIDE; 150 MeV protons in water; GDML geometry; dose maps | Client, browser, CPU. Ionising | Geant4 itself already runs in a browser. Slides cite about 10% slowdown vs native (from a 2024 AGH master thesis), with over 1 GB RAM and about 2 GB of data files | opened |
| The benefits of particle transport simulations in web browsers (talk) | L. Grzanka, S. Kania, J. Niechaj, 2023 | [slides](https://indico.in2p3.fr/event/28828/contributions/123740/attachments/77945/113469/GATE_LG_Leszek_Grzanka.pdf) | Earlier Geant4 WebAssembly timing and the case for fully client-side apps | Client, browser. Ionising | Already argues "no install, share, teaching". Early result: simulation about 2.7x slower than native (conflicts with the newer 10% figure) | opened |
| Scan Kit, PR #34: patient-specific QA on a WebGPU Monte Carlo | GitHub user mcnichols, merged Sep 2026 | [PR](https://github.com/Pyramid-Technical-Consultants/scan-kit/pull/34) | Proton dose engine moved from OpenGL compute to WGSL; DICOM plans on CT; reports 21/21 tests and patient gamma 2%/2 mm at or above 99.98% against MCsquare | Client, **desktop app, not a browser**. Ionising (protons) | A WGSL voxel dose Monte Carlo already exists. Self-reported, not peer reviewed | opened |

### 2b. Browser front end, computation on a server (not the same thing)

| Title | Authors, year | Link | What it did | Why it matters | Status |
|---|---|---|---|---|---|
| MCX Cloud: a modern, scalable, high-performance and in-browser Monte Carlo simulation platform with cloud computing | Q. Fang et al., 2022, J. Biomed. Opt. | [DOI](https://doi.org/10.1117/1.JBO.27.8.083008) | Web GUI; MCX runs on cloud GPUs. **Optical light, not dose** | "In-browser" in the title, but server computation. Say this clearly in your paper | abstract |
| CALDose_X online: web-based, real time Monte Carlo calculations for patient dosimetry in X-ray diagnosis | R. Kramer et al., about 2010 or later (**likely pre-2018**; year not confirmed) | [PDF](https://www.irpa.net/members/P07.82fp.pdf) | EGSnrc on a university server, started from a web page; 60 to 90 s per radiograph. X-ray organ dose | Web Monte Carlo dose is old | opened |
| SU-E-T-213: Development of a web wrapper to facilitate radiotherapy research | M. Folkerts et al., 2012 (**pre-2018**) | [DOI](https://doi.org/10.1118/1.4735274) | Browser UI for a remote GPU Monte Carlo | Same | abstract |
| Towards real-time photon Monte Carlo dose calculation in the cloud | P. Ziegenhein et al., 2017 (**pre-2018**) | [DOI](https://doi.org/10.1088/1361-6560/aa5d4e) | Cloud cluster, client inside a planning system (not clearly a browser) | The usual alternative answer to "no expensive hardware" | abstract |
| WAZA-ARI II: web-based CT dose system | N. Ban et al., 2011 (**pre-2018**) | [DOI](https://doi.org/10.1093/rpd/ncr161) | Java server; looks up precomputed Monte Carlo dose coefficients | Not live Monte Carlo | abstract |
| Fetal dose from CT of pregnant patients: web-based tool | N. Saltybaeva et al., 2020, Invest. Radiol. | [DOI](https://doi.org/10.1097/RLI.0000000000000701) | Web calculator built from 750 offline Monte Carlo runs | Not live Monte Carlo | abstract |
| Geant4 application in a Web browser | L. Garnier, 2014 (**pre-2018**) | [DOI](https://doi.org/10.1088/1742-6596/513/6/062016) | Web interface to a C++ Geant4 app (server side is my inference) | Old web-Geant4 idea | abstract |

### 2c. Browser, but not real Monte Carlo dose, or not ionising

| Title | Link | What it is | Why it does not overlap much | Status |
|---|---|---|---|---|
| RadCAD (2026) | [GitHub](https://github.com/zanydruid6/RadCad) | Browser shielding CAD with live Beer-Lambert dose maps | Analytical, not Monte Carlo | opened (README) |
| RADIANT Monte Carlo Transport Lab | [GitHub](https://github.com/AaryanVegda-3106/Radiant--Monte-Carlo-radiation-simulation) | Teaching slab simulator in Web Workers | Simplified probabilities, not real photon cross sections (physics limits seen in search summary) | opened (README) |
| Particle-Tracing | [GitHub](https://github.com/seashyne/Particle-Tracing) | WebGPU/JS forward photon tracing for caustics | Visible light, graphics | opened (README) |
| thomas-gale/monte-carlo | [GitHub](https://github.com/thomas-gale/monte-carlo) | Rust/wgpu learning project: ray tracing, walk on spheres | Not particle transport, native window | opened (README) |
| eslang50/mcx-webgpu (2024) | [GitHub](https://github.com/eslang50/mcx-webgpu) | Named as a WebGPU MCX-style simulation | README is only links; looks like a stub. Optical. I did not read the code | opened (README) |
| WebCT | [article](https://www.sciencedirect.com/science/article/pii/S2949673X25000105) | Browser UI for the gVXR X-ray simulator, Python backend | Attenuation only as far as I saw, no Monte Carlo dose | snippet |
| VICTORIA | [arXiv 2105.14145](https://arxiv.org/pdf/2105.14145) | Browser viewer for Monte Carlo dose files | Views dose, does not compute it | snippet |
| MC-GPU breast CT dosimetry | [GitHub](https://github.com/dilan-vf/mcgpu-breast-ct-dosimetry) | CUDA Monte Carlo on a cluster plus a WebGL2 dose viewer | Only the viewer is in the browser | snippet |
| Web-accessible gamma-spectrum simulator with on-line Monte Carlo (Nucleonica) | [article](https://www.sciencedirect.com/science/article/abs/pii/S0168900209013862) | Web gamma spectrum tool, about 2009 (**pre-2018**) | Spectra, not voxel dose; server or client not checked | snippet |

### 2d. Neighbours that matter for other questions

| Item | Link | Note | Status |
|---|---|---|---|
| SirPicklee/gamma-shielding | [GitHub](https://github.com/SirPicklee/gamma-shielding) | Python photon Monte Carlo checked against ANS-6.4.3 and OpenMC. Not browser. Good model of careful validation | opened (README) |
| GARDEN GPU dose engine, Liu et al. 2025, Med. Phys. | [Consensus record](https://consensus.app/papers/details/w:c7402d4c-40dd-414c-a667-fbc57ae72388/?utm_source=claude_code) | Native GPU, checked against Geant4 | abstract |
| MYGO, Wu et al., arXiv 2612.18776, Dec 2026 | [arXiv](https://arxiv.org/abs/2612.18776) | SYCL proton and carbon engine, "portable GPU" without the browser, checked against OpenTOPAS | abstract |

## 3. Closest prior work, and how this idea differs

| | This project (v0.1 to v1) | WebGPU Geant4-DNA | YAPTIDE Geant4 | Scan Kit |
|---|---|---|---|---|
| Runs in browser | yes | yes | yes | no |
| Uses the GPU | yes (WebGPU) | yes (WebGPU) | no (CPU) | yes (WGSL, native) |
| Radiation | photons (511 keV, later 6 MV with electrons) | electrons, eV to 20 keV | what Geant4 supports (demo: protons) | protons |
| Geometry | voxel water box, then CT phantom | liquid water with a DNA fibre grid | GDML solids, simple cases | patient CT voxels |
| Output | 3D dose | tracks, chemistry, DNA breaks, dose projections | dose histograms | dose, gamma, DVH-type QA |
| Reference | Geant4 | Geant4-DNA | is Geant4 | MCsquare |

So the real differences are: **photons**, **macroscopic voxel dose**, **Woodcock tracking** (v0.2), **GPU in the browser**, and **formal proofs** (R5 covers whether that part is new; I did not check it here).

"Built with AI" and "no install" are not physics novelty.

Two warnings taken from the closest work:

1. **Speed claims.** WebGPU Geant4-DNA reports about 241x for tracking against one Geant4 thread, but says the like-for-like end-to-end figure is 1.48x. Plan B2 so that start-up, data loading and output are counted the same way on both sides.
2. **Validation claims.** Its README also lists calibrated values, negative results and changes between versions. Say exactly what was tuned and what was predicted.

## 4. Gap or not a gap

**Not a gap (do not claim these):**

- First Monte Carlo radiation simulation in a browser.
- First WebGPU Monte Carlo for ionising radiation.
- First browser WebGPU Monte Carlo compared with Geant4.
- First WGSL voxel dose engine (Scan Kit, protons).
- "Geant4 cannot run in a browser" or "Geant4 needs an install". YAPTIDE shows otherwise. **The problem statement in `project3.md` needs this fix.**
- "Web-based Monte Carlo dose" in general (server versions are old).

**Still open as far as this search shows:**

- Browser WebGPU Monte Carlo for **photon dose in voxel geometry**, validated against Geant4.
- The same with **heterogeneous or CT phantoms** and Woodcock tracking.
- **Same-noise speed** of such an engine against multithreaded native Geant4, and possibly against Geant4 WebAssembly in the same browser.
- **Cross-device behaviour**: do different GPUs and browsers give statistically the same dose? WebGPU Geant4-DNA states they are equivalent only within Monte Carlo noise, but its results come from one machine.
- A **precision study** (32-bit vs 64-bit reference) for voxel dose (check R4).

The open part is an engineering and measurement gap, not a new physics method. For a portfolio project that is fine if it is stated honestly.

## 5. Suggested rewording

R1 (the reading question):

> What Monte Carlo codes for ionising radiation transport or dose run on the user's own device in a web browser, and what particles, geometry, hardware (CPU or GPU) and validation do they cover?

Main objective (narrow it):

> Build and validate a WebGPU photon dose engine for voxel phantoms that runs fully in the browser, and measure its dose agreement and same-noise speed against Geant4 on several GPUs.

Problem statement line to replace:

> Geant4 can already run in a browser through WebAssembly, but on the CPU and with large memory and data needs. Browser WebGPU Monte Carlo exists for DNA-scale electron tracks. We found no validated browser WebGPU engine for photon dose in voxel phantoms.

Always write "we found no", not "there is no" or "first".

## 6. Search log (all on 23 December 2026)

Result counts are given only where the tool returned them. "Web" is the WebSearch tool (US only). "ext." and "std." are its two modes.

**Web search**

1. `WebGPU Monte Carlo radiation dose calculation browser` (ext.)
2. `WebGPU Monte Carlo photon transport WGSL github` (ext.)
3. `web-based Monte Carlo radiotherapy dose engine running in browser WebAssembly` (ext.)
4. `Geant4 compiled to WebAssembly browser simulation` (ext.)
5. `WebGL x-ray Monte Carlo simulation browser shader photon Compton` (ext.)
6. `JavaScript Monte Carlo gamma ray shielding simulation online client-side` (ext.)
7. `WebGPU particle transport physics "compute shader" Monte Carlo arXiv 2025 2026 browser dosimetry` (ext.)
8. `github WebGPU proton dose Monte Carlo treatment planning browser` (ext.)
9. `wgpu Rust Monte Carlo radiation transport dose engine photons electrons voxel phantom` (ext.)
10. `MCX web browser WebGPU optical photon transport simulation WebAssembly MCX Cloud` (ext.)
11. `"WebGPU" "Monte Carlo" dose "in the browser" radiation phantom validated against Geant4 demo github.io` (ext.)
12. `browser-based x-ray CT dose simulator WebGPU interactive voxel dose open source 2026` (ext.)
13. `web browser Monte Carlo electron photon transport JavaScript EGSnrc web application runs locally education medical physics` (ext.)
14. `WebGPU neutron transport Monte Carlo browser reactor simulation github` (ext.)
15. `webgpu-dna Geant4-DNA WebGPU track structure in-browser paper arXiv` (ext.)
16. `arXiv WebGPU Monte Carlo browser Geant4 2026 "track structure" OR "dose engine" abgunaydin preprint` (ext.)
17. `"Monte Carlo" "WebGPU" photon transport MCX "wgpu" port Fang 2025 2026 portable browser light simulation` (ext.)
18. `"Geant4" "WebAssembly" paper 2025 2026 browser performance YAPTIDE Grzanka journal OR arXiv` (ext.)
19. `gVirtualXray WebAssembly browser Monte Carlo dose; x-ray simulator JavaScript education scatter Monte Carlo web app radiography dose` (ext.)
20. `"Show HN" OR blog "WebGPU" Monte Carlo gamma photons "dose" simulator browser Klein-Nishina compute shader` (ext.)
21. `Monte Carlo dose calculation "WebAssembly" nuclear medicine OR brachytherapy OR CT dose web application runs client-side 2024 2025` (ext.)
22. `WebGPU scientific computing Monte Carlo accuracy float32 limitations browser medical physics AAPM abstract 2025 2026 "WebGPU" dose` (ext.)
23. `511 keV PET shielding Monte Carlo web app browser calculator simulation photon transport online tool positron room shielding` (ext.)
24. `AGH thesis WebGPU Monte Carlo proton transport browser Yaptide WebGPU dose GPU port student Grzanka WebGPU` (ext.)
25. `WebGPU 蒙特卡罗 剂量计算 浏览器 光子输运` (std.)
26. `WebGPU Monte Carlo x-ray scatter CT voxel phantom in-browser photon simulation github.io 2026 electron photon coupled WGSL radiotherapy` (ext.)

**PubMed**

27. `"web browser" AND "Monte Carlo" AND dose` (3 results)
28. `WebGPU OR WebAssembly OR WebGL AND "Monte Carlo"` (2 results, neither relevant)
29. `"web-based" AND "Monte Carlo" AND dose AND "radiation"`, 2018 onwards (5 results)
30. `(WebGPU OR WebAssembly OR "in-browser" OR "browser-based") AND (dosimetry OR radiotherapy OR "radiation dose")`, 2018 onwards (7 results, none a browser Monte Carlo)

**Consensus** (free plan, top 3 only)

31. `Monte Carlo radiation dose simulation running in a web browser with WebGPU or WebAssembly`
32. `WebGPU compute shaders Monte Carlo particle transport simulation`

**GitHub repository search API** (matches names and descriptions, not code)

33. `webgpu monte carlo dose` (1: this project's own repo)
34. `webgpu dose` (2)
35. `webgpu geant4` (2: webgpu-dna and this project)
36. `webgpu x-ray simulation` (1, not relevant)
37. Zero results: `webgpu radiation transport`, `webgpu photon transport`, `wgsl dosimetry`, `wasm monte carlo radiation`, `webgpu particle transport`, `webgpu proton`, `webgpu neutron`, `webgpu gamma shielding`, `webgpu radiotherapy`, `browser monte carlo photon compton`, `webgl monte carlo dose`, `webgpu nuclear medicine`, `wgpu dose monte carlo`, `webgpu CT dose`
38. `monte carlo dose browser` (1: this project)
39. `geant4 webassembly` (3)
40. Zero results: `monte carlo radiation transport javascript`, `monte carlo photon transport webgl`, `proton therapy webgpu`, `compton monte carlo webgpu`, `egsnrc web`, `particle therapy browser monte carlo`, `x-ray monte carlo browser`, `topas webgpu`, `penelope javascript monte carlo`, `openmc wasm`, `mcx wgsl`, `xray dose webgl`, `gamma photon monte carlo javascript`
41. `mcx webgpu` (1)
42. `radiation shielding browser` (6, mostly games)
43. Also listed the repositories of the `fangq`, `yaptide` and `abgnydn` accounts

**arXiv API**

44. `all:WebGPU AND all:"Monte Carlo"` (0 results)
45. `all:WebGPU AND all:photon AND all:transport` (0 results)

The zero counts in 44 and 45 look low for so broad a query, so do not rely on them without re-running on arxiv.org.

For PRISMA: the GitHub and web results are grey literature. Record them as a separate "other sources" arm.

## 7. What I could not check

- **Not run:** I did not run any demo or code. All accuracy and speed numbers above are the authors' own claims.
- **Failed searches:** some arXiv API queries (dosimetry, WebAssembly + Geant4, and others) and one GitHub query (`dose calculation webgpu`) hit rate limits.
- **Not searched:** Scopus, Web of Science, IEEE Xplore, ACM, Google Scholar, ProQuest or other thesis databases, AAPM/ESTRO abstract books directly, Hugging Face Spaces, Observable, ShaderToy, npm and crates.io.
- **bioRxiv/medRxiv:** the available tool has no keyword search, so I did not use it.
- **GitHub limits:** a browser Monte Carlo with a vague repository description would not show up. Code search needs a login and was not used.
- **Not opened:** the 2024 AGH master thesis on WebAssembly performance (S. Kania); full texts of MCX Cloud, GARDEN, WebCT and VICTORIA.
- **Publication status:** I found no peer-reviewed paper for WebGPU Geant4-DNA or for the Geant4 WebAssembly work. The YAPTIDE slides say a publication is planned. Re-check both before submitting anything, because either could appear soon.
- **Languages:** English plus one Chinese query only.
