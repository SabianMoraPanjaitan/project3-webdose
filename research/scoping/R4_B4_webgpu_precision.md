# Scoping search: R4 (WebGPU limits) and B4 (32-bit precision in Monte Carlo dose)

Date of search: 2026-12-23. This is a scoping search, not a systematic review.

Status labels: **opened** = page or full text read; **abstract only**; **snippet only** = seen in a search result, not opened.

## 0. Read this first: prior work that narrows the novelty

**scan-kit** already has a Monte Carlo dose engine written in WGSL and running on WebGPU (through wgpu, in a desktop app). It does **proton** transport ported from MCsquare, not 511 keV photons, and not in a web browser.

- Repository: https://github.com/Pyramid-Technical-Consultants/scan-kit
- Shader: https://github.com/Pyramid-Technical-Consultants/scan-kit/blob/develop/crates/scan-kit-compute/src/mc_transport.wgsl (opened)
- Pull request: https://github.com/Pyramid-Technical-Consultants/scan-kit/pull/34 (opened; merged 28 September 2026)

What its shader already does (read from the source):

- float32 transport.
- Fixed-point dose "quanta" with random rounding: `floor(e_ev / QUANTUM + urand())`.
- 64-bit tally built from two `u32` atomics with a carry.
- Dose staged in workgroup memory before the global atomics.
- Counter-based RNG (`pcg4d`), so each history's stream depends only on seed and history number.
- Its own `flog()` logarithm using bit operations, accurate to about 1e-7 according to the code comment.

So "a WebGPU Monte Carlo dose engine" and "integer tallies in WGSL" **cannot be claimed as new**. The project should cite scan-kit. Its validation is against MCsquare (21/21 and 5/5 cases, reported in the pull request), not against Geant4.

## 1. Short answers

### R4: WebGPU limits

| Question | Answer | Confidence |
|---|---|---|
| f64? | No. WGSL has only f32, and f16 as an optional feature. No i64 or u64 either. | High (spec) |
| Atomics? | Only `atomic<u32>` and `atomic<i32>`. Optional `atomic-vec2u-min-max` gives 64-bit min and max only, no 64-bit add. No float atomics. | High (spec) |
| Float atomic proposals? | I found no current proposal. | Medium (absence) |
| Fast-math? | Yes in effect. "An implementation may reassociate operations" and may fuse them (WGSL 15.7.5). | High |
| NaN and infinity guaranteed? | No. "Implementations may assume that overflow, infinities, and NaNs are not present during shader execution" (15.7.2). | High |
| Subnormals? | May be flushed to zero in the arithmetic listed in 15.7.4. | High |
| Long dispatches? | The device may be lost if a shader does not finish in reasonable time. Windows TDR default is 2 s. | High |
| Performance vs native? | Depends strongly on workload. Many small dispatches are costly. No measurement exists for photon Monte Carlo that I found. | Medium |

### B4: does 32-bit precision change dose results?

**Yes for the tally, mostly no for the physics, and this is already answered for native GPU codes.** Confidence: high for the tally, medium for transport.

- Adding small deposits into a float32 voxel sum loses dose in high-count voxels. ARCHER-RT reported voxel differences up to 71.47% with native single precision, and below 0.01% with Kahan summation (Adam 2020).
- Magnoux 2015 (pre-2018) found energy accumulation errors near the source, and rare (below 0.1%) badly wrong distances in the tracking code. Most other errors had no significant effect.
- Bossler 2018 found float32 atomic tallies on CUDA non-reproducible between runs, and in one method completely wrong. Integer tallies were consistent.
- GAPMC (2026, abstract) reports that single precision is consistent with double precision for photon voxel dose.

What may be specific to WebGPU (I found no study of it for Monte Carlo):

1. WGSL allows reassociation, so Kahan and double-single code is **not guaranteed** to work. The luma.gl documentation says this and uses an integer-based path on Apple GPUs.
2. WGSL math accuracy is loose for some functions (table below).
3. The same shader runs on different vendors and backends, so results may differ between machines.

## 2. WebGPU limits table

Sources: **W** = WebGPU, W3C Candidate Recommendation Draft, 16 November 2026, https://www.w3.org/TR/webgpu/ . **S** = WGSL, W3C Candidate Recommendation Draft, 28 November 2026, https://www.w3.org/TR/WGSL/ . Both opened.

| Limit | Exact value or rule | Source | Effect on our engine | Workaround |
|---|---|---|---|---|
| Float types | f32; f16 with `shader-f16`. AbstractFloat is 64-bit but only at compile time | S 6.2 | No double-precision tally or geometry on the GPU | Keep f64 sums in JavaScript (`Float64Array`); integer tallies |
| Integer types | i32, u32. No concrete 64-bit integer | S 6.2.3 | u32 with a 1 eV unit overflows at about 4.29 GeV per voxel (my arithmetic) | Two u32 words with carry, or read back and clear after each batch |
| Atomics | `atomic<T>`, T = i32 or u32 only | S 6.2.8 | No float `atomicAdd` | Fixed-point; per-workgroup staging; compare-exchange loop on bit pattern (slow, and keeps float round-off) |
| 64-bit atomics | `atomic-vec2u-min-max`: min and max only | S, enable-extension table | Not useful for dose sums | None needed |
| Reassociation, fusion | "An implementation may reassociate operations"; fusion if at least as accurate | S 15.7.5 | Compensated summation may be optimised away | Use integers for anything that must be exact; test on each backend |
| NaN, infinity, overflow | May be assumed absent; result is an indeterminate value | S 15.7.2 | `isnan` style guards cannot be trusted | Guard inputs before the risky operation (clamp, avoid log(0)) |
| Rounding | No rounding mode specified | S 15.7.4 | Bit-identical results across GPUs not guaranteed | Compare statistically, not bitwise |
| + - * | Correctly rounded | S 15.7.4.1 | Fine | |
| Division | 2.5 ULP for \|y\| in [2^-126, 2^126] | S 15.7.4.1 | Small | |
| inverseSqrt; sqrt | 2 ULP; sqrt inherits from 1/inverseSqrt | S 15.7.4.1 | Small | |
| log | Absolute error at most 2^-21 in [0.5, 2.0]; 3 ULP outside | S 15.7.4.1 | Used for free path length; acceptable | Own log (as scan-kit does) if backends disagree |
| exp | (3 + 2\|x\|) ULP | S 15.7.4.1 | Error grows with path length | Sample depth with log instead |
| sin, cos | Absolute error at most 2^-11 (about 4.9e-4) **for x in [-pi, pi]**. No bound stated outside | S 15.7.4.1 | Affects scattering direction. `phi = 2*pi*u` falls outside the bounded range | Draw phi in [-pi, pi]; or rejection sampling of (cos phi, sin phi); renormalise direction |
| atan, atan2 | 4096 ULP | S 15.7.4.1 | Avoid in kernel | Use vector algebra |
| Storage binding size | `maxStorageBufferBindingSize` default 128 MiB | W 3.6.2 | 256^3 voxels at 8 B is exactly 128 MiB (my arithmetic) | Request higher limit; split buffers |
| Buffer size | `maxBufferSize` default 256 MiB | W 3.6.2 | Same | Same |
| Storage buffers per stage | default 8 | W 3.6.2 | Tight if many tables and tallies | Pack tables into one buffer; request more |
| Workgroup memory | 16384 B | W 3.6.2 | Small dose staging area | Small hash staging (scan-kit) |
| Invocations per workgroup | 256 (compatibility mode 128); size X, Y 256; Z 64 | W 3.6.2 | Use 64 to 256 | |
| Workgroups per dimension | 65535 | W 3.6.2 | Plenty | |
| Devices above the default | Reporting devices: 98% support at least 256 MiB, 79% at least 1.5 GiB binding | https://web3dsurvey.com/webgpu/limits/maxStorageBufferBindingSize (opened; self-selected sample) | Most desktops can go higher | Query adapter, request only what is needed |
| Subgroups | Optional `subgroups`, `subgroup-size-control` | W 3.6.1; S | Possible reduction of atomics | Keep a path without them |
| Watchdog / device loss | May use a watchdog for more than "a few seconds"; "device may become lost if shader execution does not end in a reasonable amount of time" | W 2.1.9 and the compute section | Large runs must be split | Many bounded dispatches; watch `device.lost`; keep totals on the host |
| Windows TDR | Default 2 s | https://learn.microsoft.com/en-us/windows-hardware/drivers/display/tdr-registry-keys (opened) | Practical ceiling per submission | Aim well under 1 s (my suggestion) |
| Timestamps | Written in ns, then coarsened; Chrome quantises to 100 microseconds unless a developer flag is on | W 16.1; https://developer.chrome.com/docs/web-platform/webgpu/developer-features (opened) | Fine for dispatches of 10 ms or more | Time long batches; report wall time too |
| Browser and OS | Chrome/Edge: Windows, macOS, ChromeOS since 113; Android 12+ on listed GPUs; Linux on Intel Gen12+ (144) and NVIDIA with Wayland (147). Firefox: Windows 141; Apple Silicon Mac 145/147; Linux and Intel Mac Nightly only; Android behind flag. Safari 26: on by default | https://github.com/gpuweb/gpuweb/wiki/Implementation-Status (opened; edited 2 October 2026) | State tested browser/OS/GPU in the paper | Test matrix: at least two vendors and two backends |

## 3. Papers and projects

### Precision and tallies

| Title | Authors, year | Link | Finding | Status |
|---|---|---|---|---|
| New capabilities of the Monte Carlo dose engine ARCHER-RT | Adam et al., 2020 | https://doi.org/10.1002/mp.14143 | Single vs double: up to 71.47% voxel difference; Kahan single: below 0.01% | abstract only |
| A study of potential numerical pitfalls in GPU-based Monte Carlo dose calculation | Magnoux, Ozell, Bonenfant, Després, 2015 (**pre-2018**) | https://doi.org/10.1088/0031-9155/60/13/5007 | Accumulation error near source; rare tracking errors; most have no significant effect. Directly the B4 question for CUDA | abstract only |
| Methods for computing Monte Carlo tallies on the GPU | Bossler, 2018 (PHYSOR) | https://www.osti.gov/servlets/purl/1498439 | float32 atomic tallies inconsistent between runs, global atomics completely inaccurate; 32/64-bit integers consistent; replication fastest | opened (full) |
| Performance study of atomic tally methods for GPU-accelerated Monte Carlo dose calculation | Liu, Wolfe, Lin, Carothers, Xu, 2019, Trans. ANS 120:727-730 | https://www.ans.org/pubs/transactions/article-45473 | Related tally study; content not seen | title page only |
| Development of GPU accelerated photon radiation dose calculation program (GAPMC) | Liu Zhaoxing et al., 2026, Atomic Energy Science and Technology | https://consensus.app/papers/details/w:bbb640bc-a281-4688-a737-b719a356f979/ | Photon voxel dose, 0.5-10 MeV, vs Geant4; single consistent with double, 60-114% faster | abstract only (Consensus) |
| Reduced floating-point precision implicit Monte Carlo | Butson et al., 2026, J. Comput. Phys. | https://consensus.app/papers/details/w:0f66ea1d-8c21-4149-b352-390bd3c3833d/ | Scaling and summation tricks make reduced precision work (thermal radiation, not dose) | abstract only |
| GPU floating-point precision techniques | luma.gl documentation | https://luma.gl/docs/api-guide/shaders/gpu-floating-point-precision | WGSL reassociation can break double-single; integer-based path on Apple | opened |
| reassociation is always allowed, issue 2402 | gpuweb | https://github.com/gpuweb/gpuweb/issues/2402 | Discussion of the WGSL permission | snippet only |

### WebGPU compute performance and use

| Title | Authors, year | Link | Finding | Status |
|---|---|---|---|---|
| Characterizing WebGPU dispatch overhead for LLM inference | Maczan, 2026, preprint | https://arxiv.org/abs/2604.02344 | 24-36 microseconds per dispatch on Vulkan, 32-71 on Metal; Firefox about 1040; at batch size 1 overhead dominates. LLM workload, so transfer to Monte Carlo is uncertain | opened |
| Llamas on the Web | Levine et al., 2026, preprint | https://arxiv.org/abs/2605.20706 | CUDA and Vulkan up to 10x (prefill) and 2.5x (decode) faster on RTX 5080; Metal also faster on M4 Pro; WebGPU safety checks cost 14-23% on average in prefill | opened (partly) |
| WebGPU Evaluation: a comprehensive analysis of WebGPU as a compute platform | Kaltschmid, 2024, MSc thesis, Innsbruck | https://ulb-dok.uibk.ac.at/ulbtirolhs/download/pdf/11304364 | Matrix, stencil, N-body vs Vulkan and SYCL: WebGPU usually slower but keeps most of Vulkan speed; one GPU only | opened (abstract, intro, discussion) |
| MOrbVis: browser-based molecular orbital visualization with WebGPU | Ito et al., 2026 | https://doi.org/10.1021/acsomega.6c04162 | Scientific WebGPU compute on five devices, up to about 1000x over single-thread CPU | abstract only (PubMed) |
| Terascale query processing in the browser | 2026, preprint | https://arxiv.org/abs/2607.17571 | Host round trip much costlier than CUDA memcpy | snippet only |
| scan-kit | Pyramid Technical Consultants, 2026 | see section 0 | WebGPU proton Monte Carlo dose | opened |

### Browser or GPU Monte Carlo near our topic

| Title | Authors, year | Link | Finding | Status |
|---|---|---|---|---|
| MCX Cloud | Fang and Yan, 2022 | https://doi.org/10.1117/1.JBO.27.8.083008 | In-browser user interface, but the simulation runs on cloud CUDA GPUs; optical photons | abstract only |
| A GPU-accelerated Monte Carlo dose engine for external beam radiotherapy (GARDEN) | Zi-Hao Liu et al., 2025, Med. Phys. | https://consensus.app/papers/details/w:c7402d4c-40dd-414c-a667-fbc57ae72388/ | Native GPU engine validated against Geant4, under 1% difference. Sets the usual accuracy bar | abstract only |
| thomas-gale/monte-carlo | GitHub | https://github.com/thomas-gale/monte-carlo | wgpu/WGSL learning project on radiation and conduction, not gamma dose | snippet only |

### Random number generators

| Title | Authors, year | Link | Finding | Status |
|---|---|---|---|---|
| Hash functions for GPU rendering | Jarzynski and Olano, 2020, JCGT 9(3):21-38 | https://jcgt.org/published/0009/03/02/ | GPU hashes tested with TestU01; speed/quality recommendations | abstract only |
| scan-kit shader | 2026 | see section 0 | `pcg4d` used as a counter-based generator in WGSL | opened |

Notes on RNG (my judgement, not from a source): PCG-type and Philox generators need only 32-bit integer operations (Philox needs a 32x32 to 64-bit multiply, which WGSL does not have, so it must be built from 16-bit parts). xoshiro128 is also 32-bit, but needs stored state per particle. I found no published PractRand or TestU01 report for a generator **running as WGSL**. A simple plan is to dump the WGSL output, check it equals a C++ reference bit for bit, then test the C++ stream. Check how streams are built from (seed, history, counter): a hash that passes tests on a sequential counter is not automatically tested for that use.

## 4. Open gaps and non-gaps

### Not a gap
- Whether float32 tallies lose dose: answered (Adam 2020, Magnoux 2015, Bossler 2018).
- How to fix it: integer or fixed-point, Kahan, double tally, replication. All known.
- "First Monte Carlo dose on WebGPU": no (scan-kit).
- "First integer 64-bit dose tally in WGSL": no (scan-kit).
- "Monte Carlo in the browser" in the weak sense of a web front end: MCX Cloud.

### Possibly open (I did not find it; this is not proof that it does not exist)
1. A **photon (gamma) dose engine that runs inside a web browser on the user's GPU**, validated against Geant4.
2. **Reproducibility of the same Monte Carlo shader across GPU vendors, backends and browsers**, given WGSL's loose math and reassociation rules.
3. Effect of WGSL function accuracy (sin, cos, log) on dose or on sampled distributions.
4. Speed of a Monte Carlo transport kernel in browser WebGPU against the same kernel in native CUDA or Vulkan.
5. Whether compensated summation survives the WGSL compilers on each backend (a small test, useful as a side result).

Risk: for 511 keV in a water box the physics is simple, so gap 1 alone is mainly an engineering contribution. Gaps 2 and 4 give measurable research results.

## 5. Suggested rewording

**R4 (old: what are WebGPU's limits).** The limits are documented, so they are background, not a research question. Suggested:

> RQ-A: How accurately and how reproducibly can a browser WebGPU engine compute the dose of 511 keV photons in water, compared with Geant4, across GPU vendors, backends and browsers, given that WGSL has no 64-bit types and allows reassociation?

> RQ-B (optional): What throughput does the browser kernel reach compared with the same transport in native code, and how does it depend on dispatch size?

**B4 (old: does 32-bit precision change the results).** Already answered in general. Suggested as a verification step:

> RQ-C: In the WGSL engine, how large is the voxel dose difference between (i) float32 tallies and fixed-point 64-bit tallies, and (ii) float32 transport and a float64 CPU reference using the same random numbers, compared with the statistical uncertainty, up to N histories?

A counter-based RNG makes (ii) possible to check history by history, although paths can split after the first rounding difference.

Practical design (suggestion): fixed-point `u32` tally, read back and clear after each bounded batch, sum in a `Float64Array`. This avoids overflow and float round-off without 64-bit atomics, and also gives batch statistics for uncertainty.

## 6. Search log (all on 2026-12-23)

### Web search (Claude WebSearch tool, US results)
1. gpuweb WebGPU 64-bit atomics OR atomic float proposal 2026 github issue atomic<f32> atomicAdd
2. WebGPU implementation status 2026 browser support Chrome Firefox Safari Linux Android gpuweb wiki
3. WebGPU Monte Carlo photon transport dose calculation browser WGSL
4. single precision vs double precision Monte Carlo dose calculation GPU accumulation error voxel tally
5. Chrome WebGPU compute shader timeout TDR device lost long dispatch 2 seconds Windows how to split workgroups
6. Chrome WebGPU timestamp-query quantized 100 microseconds developer features flag
7. WebGPU compute performance benchmark compared with native Vulkan CUDA Metal paper arXiv 2025 2026
8. "Performance study of atomic tally methods" GPU Monte Carlo dose calculation single precision
9. fixed-point integer dose tally GPU Monte Carlo reproducibility Kahan summation particle transport mixed precision 2020 2024
10. WebGPU pseudo random number generator WGSL PCG Philox xoshiro quality test TestU01 PractRand shader
11. WebGPU medical imaging scientific simulation compute shader paper 2025 2026 tomography reconstruction OR molecular dynamics OR photon Monte Carlo in browser
12. "ARCHER" GPU Monte Carlo single precision accumulation KAS "Kahan" absorbed dose Su Du Xu atomic add single-precision pitfalls
13. github WebGPU Monte Carlo radiation transport simulation repository gamma ray photon dose WGSL 2025 2026
14. WGSL random number generator compute shader "Hash Functions for GPU Rendering" PCG Jarzynski Olano TestU01 counter-based Philox WebGPU library
15. WGSL Kahan summation optimized away fast math reassociation Metal gpuweb issue precise compensated sum WebGPU double-single emulation
16. WebGPU Monte Carlo light photon transport tissue optics browser compute shader github "WebGPU" MCML OR MCX port
17. WebGPU neutron OR particle transport Monte Carlo paper arXiv 2025 2026 browser-based reactor physics WebGPU
18. Magnoux Ozell Bonenfant Despres "study of potential numerical pitfalls in GPU-based Monte Carlo dose calculation" abstract Physics in Medicine and Biology 2015
19. Qianqian Fang WebGPU MCX web Monte Carlo photon 2025 2026 "WebGPU" fangq webmcx
20. "WebGPU" "Monte Carlo" dose radiotherapy abstract AAPM 2025 OR 2026 browser dose engine validation Geant4 TOPAS
21. WebGPU x-ray OR gamma photon transport simulation browser CT scatter Monte Carlo demo WGSL Klein-Nishina
22. Chromium WebGPU GPU watchdog timeout long running compute dispatch device lost official documentation toji best practices device loss
23. Microsoft Learn Timeout Detection and Recovery TDR default 2 seconds TdrDelay WDDM
24. "WebGPU Evaluation: A Comprehensive Analysis of WebGPU as a compute platform" Innsbruck thesis CUDA comparison
25. WebGPU scientific computing sparse linear algebra OR fluid OR N-body benchmark against CUDA native paper 2024 2025 overhead percent "WebGPU"
26. WebGPU subgroups Chrome 134 ship f16 shader-f16 support developer blog subgroup size min max
27. single precision Monte Carlo voxel boundary crossing error stuck particle float GPU transport epsilon nudge robust ray traversal 2019 2024
28. WGSL emulate 64-bit double precision double-single arithmetic WebGPU library df64 reliability fast math

### PubMed
29. WebGPU (5 results)
30. single precision Monte Carlo dose GPU (6 results)
31. web browser Monte Carlo dose simulation GPU (0 results)

### Consensus (free plan: 3 results per search)
32. single precision versus double precision Monte Carlo radiation dose calculation on GPU
33. WebGPU browser-based Monte Carlo simulation of particle transport
34. floating-point precision effects in Monte Carlo particle transport: single, mixed and double precision tallies
35. GPU Monte Carlo dose scoring integer or fixed-point accumulation reproducibility and round-off error

### arXiv API
36. all:WebGPU AND all:"Monte Carlo" (0 results)

### GitHub search
37. webgpu monte carlo photon (repositories 0; issues 15, first page showed no dose engine)
38. webgpu dose monte carlo (1 repository: this project's own)
39. webgpu monte carlo transport (0)
40. webgpu monte carlo radiation (0)
41. webgpu photon transport (0)
42. user:fangq webgpu (0)

## 7. What I could not check

- No Scopus, Web of Science, IEEE Xplore, ACM, Embase, INIS or Google Scholar search. Conference abstracts (AAPM, ESTRO, IEEE NSS/MIC, M&C) were not searched properly. A missing WebGPU photon engine could be there.
- GitHub code search needs a sign-in, so I searched only repository names, descriptions and issues. scan-kit did not appear in the repository searches, so other hidden engines are possible.
- Full text of Adam 2020, Magnoux 2015, Liu 2019, GAPMC and GARDEN was not read. The 71.47% figure comes from one test case in an abstract.
- I did not read the scan-kit validation data or check whether it compared float32 with float64.
- The Metal, D3D12 and Vulkan compiler settings used by Dawn, wgpu and WebKit (actual fast-math behaviour) were not checked. The spec only says what is allowed.
- I did not search well for single-precision boundary-crossing fixes. Magnoux 2015 is the only dose-specific source here.
- Philox and xoshiro in WGSL: no quality report found; the RNG literature was only lightly searched.
- The arXiv API searches titles and abstracts, not full text.
