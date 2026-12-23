# Scoping search: R2 (how GPU dose engines get fast) and B2 (fair speed test)

Date: 2026-12-23. This is a scoping search, not a systematic review. "Not found" means not found by these searches, not that it does not exist.

Status labels used below:
- **opened**: I read the page or the relevant part of the paper. Web pages were read through a fetch tool that returns a summary, so re-check any number before you cite it.
- **abstract only**
- **snippet only**: search result text only. Do not cite before opening.

## 1. Short answers

### R2. How do GPU engines get fast, and what do they give up?

**How they get fast (confidence: high)**
- One GPU thread per particle history, or event/queue based pipelines that group similar work to reduce thread divergence (MYGO, gDPM).
- Woodcock (delta) tracking for photons, so no voxel boundary maths (MC-GPU, GARDEN, oclMC, ARCHER-RT).
- Condensed history (Class II) for electrons, or no electron transport at all (energy dropped on the spot).
- Precomputed physics tables, often exported from Geant4 (MYGO, MOQUI).
- Single precision (f32) for most of the work.

**What they give up (confidence: high)**
- Physics: electrons deposited locally (MC-GPU, a KERMA tally), neutrons and photons ignored in proton codes (MOQUI, FRED), only some materials or particle types.
- Geometry: mostly voxel grids only.
- Precision: single precision can fail badly in dose sums. ARCHER-RT saw voxel differences up to 71.47% with native single precision, and below 0.01% with a compensated (KAS) sum. This matters a lot for your B4.
- Portability: most are CUDA (NVIDIA only).
- Availability: mixed. Some are open (MC-GPU, MOQUI, GGEMS, MYGO, webgpu-dna), many are in-house or commercial.

**Is "many GPU Monte Carlo codes depend on particular hardware or an install" true? (confidence: high, with a limit)**
- **Hardware part: true.** A 2025 review says CUDA dominates GPU medical Monte Carlo (it counts 50 publications vs 11 for OpenCL) and names hardware dependence and CUDA lock-in as open problems.
- **But it is not true that portable codes are missing.** goMC and oclMC (OpenCL, ran on NVIDIA, AMD, Intel CPU, 2015), gPMC v2.0 (OpenCL, 2016), ARCHER-RT (HIP, NVIDIA and AMD, 2020), GGEMS 1.3.1 (OpenCL, NVIDIA and AMD), MYGO (SYCL, NVIDIA and Intel Arc per its GitHub page, 2026).
- **Install part: true for every engine above.** I found one browser engine with no install (webgpu-dna), and one browser front end with a server GPU behind it (MCX Cloud, optical light).

### B2. What is a fair speed test? (confidence: medium-high)

- Compare **time to reach the same uncertainty**, not time for the same number of histories. Use efficiency ε = 1/(s²T).
- Match the physics. If your code does not track electrons, Geant4 must also not track them in the main comparison.
- Use all CPU threads, and also report 1 thread.
- Report end-to-end time and transport-only time.
- State all hardware and software.

**Typical speedups are not comparable with each other.** Published values go from about 1.5 times to about 5000 times. The reason is mostly the baseline and what was timed, not only the code.

## 2. Table of engines and findings

### 2a. The prior work that most affects your novelty

| Title | Authors, year | Link | Particles | Hardware / API | Open source | Simplifications | Reported speed and conditions | Status |
|---|---|---|---|---|---|---|---|---|
| **WebGPU Geant4-DNA** (web app, repo, Zenodo) | A. B. Günaydın, 2026. Not peer reviewed as far as I saw | [GitHub](https://github.com/abgnydn/webgpu-dna), [site](https://webgpudna.com/), [DOI](https://doi.org/10.5281/zenodo.20506339) | Electrons (about 7 eV to 30 keV), water only, track structure, chemistry, DNA damage | WebGPU / WGSL, validated on Apple M2 Pro | Yes, MIT | One Geant4-DNA model option, DNA grid stand-in, fp32 not bit-exact across vendors | Tracking only: about 241x vs Geant4 1 thread, about 148x vs 8 threads. **End to end like for like: 1.48x** (194.8 s vs 289.1 s, 1 thread), because chemistry runs on the CPU | opened |
| **An Open-Source GPU Monte Carlo Dose Engine for Proton and Carbon-Ion...** (MYGO), preprint | W. Wu, Q. Zhou, P. He, Y. Lin, H. Gao, Q. Li, 2026 | [arXiv:2612.18776](https://arxiv.org/abs/2612.18776), [code](https://github.com/vvuvv31/MYGO) | Protons, carbon ions | SYCL; tested RTX A6000. Repo lists NVIDIA and Intel Arc builds | Yes (own "MIT + NO CLAUDE License": read it before using any code) | Physics tables exported from TOPAS/Geant4 | 17.6x to 1039x vs OpenTOPAS on 56 threads. Matched histories, uncertainty reported and close (RMS 0.47 to 0.88% vs 0.47 to 0.87%). Steady-state throughput | opened (methods and results pages) |
| **A GPU-accelerated Monte Carlo dose engine for external beam radiotherapy** (GARDEN) | Liu, Wang, Han, Hu, Zheng, Yan, 2025 | [DOI](https://doi.org/10.1002/mp.17899) | Photons (Woodcock), electrons | NVIDIA 4080 | Not stated in abstract | Condensed history electrons | ">2500x" vs Geant4; clinical plans in 3 s at about 1% uncertainty. Geant4 thread count not in abstract | abstract only (publisher page refused) |
| **Development of GPU Accelerated Photon Radiation Dose Calculation Program** (GAPMC), in Chinese | Liu Zhaoxing et al., 2026, Atomic Energy Science and Technology | [Consensus record](https://consensus.app/papers/details/w:bbb640bc-a281-4688-a737-b719a356f979/) | External photons 0.5 to 10 MeV, voxel human phantoms | NVIDIA style GPU (API not named in abstract) | Not stated | Secondary electrons deposited locally; DDA voxel tracing | 888x to 1028x (f64), 1454x to 2366x (f32) vs "CPU Geant4"; CPU threads not stated. Effective dose within 5% | abstract only |

### 2b. Other GPU engines

| Title / code | Authors, year | Link | Particles | Hardware / API | Open source | Simplifications | Reported speed and conditions | Status |
|---|---|---|---|---|---|---|---|---|
| Review of GPU-based Monte Carlo simulation platforms for transmission and emission tomography in medicine | Chi, Schubert, Badal, Roncali, 2025 | [DOI](https://doi.org/10.1088/1361-6560/adfda7) | review | mostly CUDA | n/a | notes single precision, RNG, lock-in risks | table of 27x to 4860x; warns that direct comparison "may be misleading" | opened |
| gDPM (pre-2018) | Jia et al., 2011 | [arXiv:1107.3355](https://arxiv.org/abs/1107.3355) | photon, electron | CUDA, Tesla C2050 | not checked | same physics as DPM | 69x to 87x vs CPU DPM (Xeon 2.27 GHz; core count not in abstract) | abstract only |
| GPUMCD (pre-2018) | Hissoiny et al., 2011 | [arXiv:1101.1245](https://arxiv.org/abs/1101.1245) | photon, electron | CUDA, GTX480 | not checked | voxels only | >900x vs EGSnrc, >200x vs DPM, **single thread** i7 860 | abstract only |
| Fast personalized CT dose calculations with GPUMCD | Lefol et al., 2026 (Phys Med) | [DOI](https://doi.org/10.1016/j.ejmp.2025.105693) | CT photons | A100 | not stated | | about 6 min per CT study including segmentation and files | abstract only |
| GMC (pre-2018) | Jahnke et al., 2012 | [Consensus record](https://consensus.app/papers/details/w:4538f7bc-3053-4b35-b4f4-49d2b832d1fe/) | Geant4 low energy EM | CUDA, GTX 580 | not stated | voxels only | 4860x vs Geant4 on **one CPU core** | abstract only |
| goMC (pre-2018) | Tian, Shi, Folkerts, Qin, Jiang, Jia, 2015 | [DOI](https://doi.org/10.1088/0031-9155/60/19/7419), [oclMC preprint](https://arxiv.org/abs/1503.01722) | photon, electron | OpenCL: NVIDIA, 2 AMD, Intel CPU | not checked | Woodcock, condensed history | 4 to 16% slower than gDPM (CUDA) on the same card | abstract only (goMC), opened (oclMC, first 3 pages) |
| gPMC v2.0 (pre-2018) | Qin et al., 2016 | [DOI](https://doi.org/10.1088/0031-9155/61/20/7347) | protons | OpenCL, several CPUs and GPUs | not checked | simplified nuclear physics | 8 to 17 s on AMD R9 290x | abstract only |
| New capabilities of ARCHER-RT | Adam, Liu, Caracappa, Bednarz, Xu, 2020 | [DOI](https://doi.org/10.1002/mp.14143) | photon, electron | HIP: NVIDIA and AMD; also CPU | not stated | | VMAT plan: 50.3 s NVIDIA, 187.9 s AMD, 216.8 s Intel CPU. So only about 4x and 1.2x (my arithmetic; CPU thread count not in abstract) | abstract only |
| ARCHER-RT (pre-2018) | Su et al., 2014 | [Consensus record](https://consensus.app/papers/details/w:efc374e3-434f-420a-a83f-300535861d21/) | photon, electron | CUDA | not stated | | one M2090: 50 to 80 s; Xeon E5-2620 with 12 hyperthreads: 500 to 800 s, at 1% error | abstract only |
| ARCHER-NM for PET/CT | Peng et al., 2021 | [arXiv:2111.11687](https://arxiv.org/abs/2111.11687) | 0.511 MeV photons and nuclear medicine | GPU | not stated | | <0.5 min vs up to 376 min in GATE; dose within 0.58 to 4.11% | abstract only |
| MC-GPU (pre-2018 code) | Badal and Badano, US FDA | [GitHub](https://github.com/DIDSR/MCGPU) | X-ray photons | CUDA (also CPU C build) | Yes, public domain | **no electron transport**, KERMA tally; Woodcock | 20x to 40x vs **one CPU core** | opened |
| GGEMS | GGEMS developers | [release 1.3.1](https://github.com/GGEMS/ggems/releases/tag/v1.3.1) | photon, electron (imaging, therapy) | OpenCL, NVIDIA and AMD | Yes | | see Chi review table | opened (release note; year not shown) |
| MOQUI | Lee, Shin, Verburg, Bobić, Winey, Schuemann, 2022 | [DOI](https://doi.org/10.1088/1361-6560/ac8716), [GitHub](https://github.com/mghro/moquimc) | protons | CUDA only | Yes, MIT | photons and neutrons ignored, electrons local | agrees with TOPAS within 2% (except fall-off regions) | abstract + repo opened |
| A comparative study of clinically used fast Monte Carlo dose engines for proton therapy (MOQUI, FRED, MCsquare) | Gadoue, Sahoo, 2025 | [DOI](https://doi.org/10.1002/acm2.70266) | protons | CPU and GPU | MCsquare and MOQUI open | table of omitted physics | 80 CPUs 5 to 8 min; 1 GPU 3 to 5 min; 4 GPUs 1 to 2 min. Authors say platforms are hard to compare | opened (full text) |
| FRED electron/photon | Franciosini et al., 2023 | DOI 10.1088/1361-6560/aca1f2 | electron, photon | GPU and CPU | reported as proprietary | | "200 to 5000" speedup, baseline unknown | snippet only |
| RT2 | 2024 | in Chi review table | photon, electron, neutron | GPU | not checked | | about 300x | snippet only |
| Celeritas | Lund et al., 2025 and ORNL reports | [arXiv:2503.17608](https://arxiv.org/abs/2503.17608), [ORNL report](https://info.ornl.gov/sites/publications/Files/Pub206160.pdf) | EM for particle physics | NVIDIA and AMD | open project (not re-checked) | | whole application about 1.7x to 2.3x on GPU inside Geant4 | abstract only (paper), snippet only (numbers) |
| AdePT | CERN team, CHEP 2025 | [PDF](https://www.epj-conferences.org/articles/epjconf/pdf/2025/22/epjconf_chep2025_01081.pdf) | EM for particle physics | GPU | not checked | | no single number | snippet only (403) |
| Performance Portable Monte Carlo Particle Transport on Intel, NVIDIA, and AMD GPUs (OpenMC) | Tramm et al., 2024 | [arXiv:2403.12345](https://arxiv.org/abs/2403.12345) | neutrons | OpenMP offload, 3 vendors | Yes | not dose | not read | abstract only |
| MCX Cloud | Fang et al., 2022 | [Consensus record](https://consensus.app/papers/details/w:426d2610-f25a-49eb-8d8c-836584bfd1a7/) | optical photons | browser front end, **server** GPU | Yes | not ionising radiation | | abstract only |

### 2c. Sources about fair speed comparison

| Source | Year | Link | What it gives | Status |
|---|---|---|---|---|
| Chetty et al., AAPM TG-105 (pre-2018, essential) | 2007 | [DOI](https://doi.org/10.1118/1.2795842), [PDF](https://people.physics.carleton.ca/~drogers/pubs/papers/tg105.pdf) | ε = 1/(s²T). Describes the ICCR benchmark: report relative uncertainty in voxels above a limit such as 50% of max dose. Says timings vary by at least about 20% with compiler, memory, cache | opened (pages 4824 to 4826) |
| Sechopoulos et al., RECORDS, AAPM TG-268 (pre-2018 online, published 2018) | 2018 | [DOI](https://doi.org/10.1002/mp.12702) | checklist for reporting Monte Carlo studies | abstract only |
| Chi et al. review | 2025 | [DOI](https://doi.org/10.1088/1361-6560/adfda7) | speedups depend on GPU, CPU, reference code, physics and test case; asks for standard benchmarking | opened |
| Lee et al., "Debunking the 100X GPU vs. CPU myth" (pre-2018, essential) | 2010 | [DOI](https://doi.org/10.1145/1815961.1816021) | with both sides optimised, GPU was 2.5x faster on average (not dose, old hardware) | title and authors opened; number is snippet only |
| Hoefler and Belli, "Scientific benchmarking of parallel computing systems" (pre-2018, essential) | 2015 | [DOI](https://doi.org/10.1145/2807591.2807644) | rules for reporting speedup: state the base case, give spread | metadata only; content is snippet only |
| Barbone et al., GPU acceleration of Monte Carlo ... applied to medicine | 2026 | [Consensus record](https://consensus.app/papers/details/w:4eb2ea37-3190-4ae6-90bd-71066849cd6c/) | GPU vs optimised 64 core CPU: 10x, or 5.5x at equal cost | abstract only |
| G4-Med benchmarking report | 2021 | [DOI](https://doi.org/10.1002/mp.14226) | tests Geant4 EM physics options | title and year opened; recommendations snippet only |
| webgpu-dna README | 2026 | [GitHub](https://github.com/abgnydn/webgpu-dna) | worked example: 241x (one stage) becomes 1.48x (whole run) | opened |

## 3. Recommended fair speed test for your project

Items marked **[my advice]** are my own reasoning, not taken from a source.

**1. Fix the problem first.** Same phantom, voxel size, source (511 keV, same beam shape), materials and density, and scoring quantity.

**2. Run two Geant4 comparisons.** [my advice]
- **Matched (the main number):** Geant4 does the same physics as your code. Electrons are not transported (kill them and deposit their energy locally, or use a very large production cut and verify that this has the intended effect). Same photon processes (photoelectric, Compton, Rayleigh, and no pair production at 511 keV).
- **Reference (the honest second number):** normal Geant4 with a named physics list (for example `G4EmStandardPhysics_option4` or Livermore) and a stated cut. This shows what your shortcut costs in accuracy and how much of the speedup comes from the shortcut.

**3. Measure uncertainty the same way in both.** Split the run into batches (for example 10 to 20), take the standard error per voxel, then take the RMS of the relative standard error over voxels above 50% of the max dose (TG-105 / ICCR idea; MYGO reports a similar RMS value). Do not assume equal histories give equal noise.

**4. Compare efficiency.** ε = 1/(s²T). Speedup = ε_yours / ε_Geant4. Show the equivalent "time to reach 1% uncertainty" too.

**5. CPU baseline.** Geant4 multithreaded with all 12 threads, **and** 1 thread. Release build. No ROOT ntuple or heavy output in the timed part (webgpu-dna notes its Geant4 run wrote a 6.8 GB ntuple). Report the measured scaling from 1 to 12 threads; 12 threads on a laptop is not 12 times faster.

**6. Time two ways, for both codes.**
- Cold, end to end: page load or program start, tables, shader compile or Geant4 initialisation, run, read back.
- Steady state: transport only.

**7. Repeat.** At least 5 runs; give median and range. [my advice, in line with Hoefler and Belli]

**8. Report** CPU model and thread count, GPU model and power limit, RAM, Windows and WSL versions, browser and version, GPU adapter actually used, driver, Geant4 version and build flags, physics list, cuts, histories, batch count. Follow the TG-268 checklist.

**Traps specific to your setup** [my advice, not checked by search]
- Geant4 runs in WSL and the browser runs on Windows. Say so. If you can, check WSL overhead once.
- A laptop may give the browser the integrated GPU. Record the adapter name.
- Run on mains power, same power mode, let it cool between runs. CPU and GPU share cooling.
- Windows can reset the GPU if one dispatch runs too long. Use many short dispatches, and include that overhead in the timing.

**How to say the result:** "At 1% uncertainty, on [laptop], our engine was N times more efficient than Geant4 [version] on 12 threads with matched photon-only physics." Do not write "N times faster than Geant4".

## 4. Gap and not-gap

### Not a gap (do not claim these)
- "First Monte Carlo radiation simulation in WebGPU" or "first browser radiation Monte Carlo checked against Geant4". **webgpu-dna already did this** (electrons, microscopic scale).
- "GPU Monte Carlo photon dose is possible and much faster than Geant4". Shown many times since about 2011.
- "A voxel photon dose engine with local electron deposit validated against Geant4". GAPMC (2026), GARDEN (2025) and MC-GPU cover this on native GPUs.
- "First portable or non-NVIDIA dose engine". OpenCL, HIP and SYCL engines exist.
- "Woodcock tracking on GPU". Standard.

### Possible gap (confidence: medium-low that it is empty)
- A **macroscopic voxel photon dose engine in WebGPU/WGSL** (mm voxels, medical imaging or therapy energies), checked against Geant4. I did not find one.
- A **matched-uncertainty speed study of the same WGSL code across several GPU vendors and browsers**, with the browser cost stated. webgpu-dna measured one Apple GPU for its artifacts.
- **What f32 plus 32-bit integer atomics does to dose sums, and a fix that works in WGSL.** ARCHER-RT shows single precision can matter on CUDA/HIP. I found no WGSL dose study.
- Your Lean and AI-checking parts are outside R2/B2 and were not searched.

**Note:** being the first in WebGPU for photons is an engineering gap, not a physics one. It is fine for a portfolio. Present it as "careful validation and honest measurement", not as new science.

## 5. Suggested rewording

**R2 (reading):**
> How do published GPU Monte Carlo dose engines (2018 to 2026) get their speed, which physics, precision and geometry shortcuts do they use, and which of them run without NVIDIA hardware or a local install?

**B2 (building):**
> For 511 keV photons in a water box, how does the efficiency ε = 1/(s²T) of the WebGPU engine compare with multithreaded Geant4 (all 12 threads) on the same laptop with matched photon-only physics, end to end and transport only?

Optional B2b:
> How much of that ratio comes from the physics shortcut (compare with full Geant4 electron transport), and how much changes across GPUs and browsers?

**Problem statement line:** replace "many depend on certain hardware or an install" with:
> Most GPU Monte Carlo dose codes are written for NVIDIA CUDA. Portable ones exist (OpenCL, HIP, SYCL) but still need a local install. Browser Monte Carlo on WebGPU has been shown for DNA-scale electron tracks; we found none for voxel photon dose.

**Also check "Geant4 can be slow":** keep it, but give your own measured number.

## 6. Search strings (all run 2026-12-23)

**Web search tool (US results only)**
1. WebGPU Monte Carlo radiation dose simulation browser WGSL photon transport
2. OpenCL OR SYCL OR Vulkan OR HIP cross-platform GPU Monte Carlo dose calculation vendor-independent 2022 2025
3. unfair GPU versus CPU speedup comparison Monte Carlo medical physics single core baseline criticism
4. "WebGPU" "Monte Carlo" dose OR photon transport 2025 2026 arXiv browser-based simulation
5. github WebGPU Monte Carlo photon transport Compton scattering compute shader dose Geant4 validation
6. "WebGPU" x-ray dose Monte Carlo web application radiology 2024 2025 patient dose in browser
7. GPU Monte Carlo photon dose 511 keV PET nuclear medicine voxel dosimetry GPU speedup Geant4 GATE GGEMS
8. ARCHER Monte Carlo AMD HIP NVIDIA device-independent radiotherapy dose Medical Physics
9. Celeritas AdePT GPU electromagnetic transport 2025 2026 performance report speedup Geant4 AMD HIP SYCL
10. "WebGPU Geant4-DNA" Günaydın Zenodo github
11. WebGPU radiation therapy dose engine github 2026 "WGSL" dose Woodcock tracking browser radiotherapy
12. github WebGPU "photon" "Monte Carlo" "dose" water phantom Klein-Nishina browser demo medical physics
13. WebGPU proton OR x-ray CT Monte Carlo scientific simulation paper 2025 2026 "in the browser" validated particle transport
14. "same statistical uncertainty" GPU Monte Carlo vs Geant4 multithreaded speedup figure of merit 1/(σ²T) fair comparison radiotherapy 2023 2024
15. "Debunking the 100X GPU vs. CPU myth" Lee 2010 speedup 2.5x optimized
16. GGEMS OpenCL open source github 2023 2024 NVIDIA AMD Monte Carlo medical
17. FRED fast paRticle thErapy Dose evaluator GPU Monte Carlo OpenCL photon electron 2023 2025 license availability
18. Celeritas 2025 arXiv GPU Monte Carlo performance energy efficiency Geant4 comparison AMD GPU whole node fair speedup definition capacity
19. Geant4 medical physics electromagnetic physics lists recommendation low energy photons option4 Livermore Penelope benchmarking production cuts G4-Med 2021 2025
20. AAPM TG-268 reporting Monte Carlo studies RECORDS checklist efficiency statistical uncertainty computation time hardware
21. GPU proton Monte Carlo "time to solution" versus MCsquare OR TOPAS multi-core CPU fair comparison 2022 2024 GPU not faster per cost
22. Hoefler Belli "scientific benchmarking of parallel computing systems" speedup baseline reporting rules
23. Vulkan OR Metal compute shader Monte Carlo radiation dose engine 2023 2024 2025 Apple GPU radiotherapy
24. WebGPU limitations scientific computing no float64 storage buffer size limit GPU timeout watchdog Monte Carlo
25. gpuweb WGSL f64 not supported proposal issue double precision WebGPU compute
26. Franciosini 2023 FRED GPU electron photon Monte Carlo Physics in Medicine Biology tracks per second
27. AAPM TG-105 Monte Carlo efficiency 1/(s²T) average statistical uncertainty voxels above 50% of maximum dose Rogers Mohan
28. "WebGPU" "radiation transport" OR "particle transport" Monte Carlo gamma shielding OR neutron browser GPU github 2026

**PubMed**
- GPU Monte Carlo dose engine radiotherapy review (2018 onwards; 3 results)
- GPU Monte Carlo dose calculation open source (2020 onwards; 9 results)
- goMC OpenCL cross-platform Monte Carlo dose engine (1)
- gPMC GPU proton Monte Carlo OpenCL multiple devices (1)
- Monte Carlo GPU efficiency compared multi-core CPU Geant4 water phantom photon speedup equal uncertainty (2018 onwards; 0)

**Consensus** (this plan returns only 3 results per search)
- fair comparison of GPU versus CPU speedup claims Monte Carlo simulation
- WebGPU Monte Carlo radiation transport in the web browser
- WebGPU browser-based high-performance scientific Monte Carlo compute shaders performance compared with CUDA
- GPU Monte Carlo photon dose calculation validated against Geant4 speedup multithreaded CPU hardware reporting
- GPU Monte Carlo CT dose open-source engine Woodcock tracking kerma approximation performance comparison CPU cores

For PRISMA: record counts per database were not logged for the web search, and Scopus, Web of Science, IEEE Xplore and ACM were not searched. Rerun there.

## 7. What I could not check

- GARDEN, GAPMC and ARCHER full texts, so their Geant4 or CPU thread counts are unknown.
- goMC article page and the Chi review's last part were not fully read (PMC pages showed a bot check).
- AdePT paper (403). Celeritas numbers are from snippets.
- FRED licence and API.
- Lee 2010 and Hoefler 2015 content (only metadata opened).
- Open source status of gDPM, GPUMCD, GMC, goMC, gPMC, GARDEN, GAPMC.
- webgpu-dna numbers are the author's own. I did not run or audit anything.
- Current state of 64-bit floats in WGSL. As far as I know there is no f64 type; check the current WGSL spec.
- bioRxiv/medRxiv were not searched (their tool has no keyword search). IEEE, ACM, Scopus, Web of Science and patents were not searched properly.
- GitHub was searched only through web search. Before claiming the WebGPU photon gap, search GitHub directly for "wgsl compton", "webgpu dosimetry", "webgpu radiation".
- Whether Geant4 11.4 offers Woodcock tracking or gamma process options that would make the CPU baseline faster. Check this before the speed test.
