# R7 + B7: Machine learning and Monte Carlo dose, and a denoiser in the browser

Scoping search, not a systematic review. Search date: 2026-12-23.
Sources: web search, PubMed, Consensus, direct page fetches. PubMed records are cited with DOI links.

Status labels:
- **full** = full text opened
- **opened** = abstract or web page opened (details beyond the abstract were not checked)
- **abstract only** = only the abstract was returned by a database
- **snippet only** = seen in a search result, not opened

---

## 1. Short answers

**R7. How is ML used with MC dose, and how is trust checked?**
Four uses. Confidence: high for 1 and 2, low for 3 and 4.
1. **Denoising** a low-history dose map (usually with CT, sometimes with the MC uncertainty map). This is crowded and mature. 3D U-Net type networks are the norm.
2. **Direct dose prediction** (surrogate) from CT plus beam shape. Also crowded (for example iDoTA).
3. **Learned sampling or variance reduction.** Well known in computer graphics (neural importance sampling, neural control variates). I found no radiotherapy photon dose work. This is a weak "not found", not proof.
4. **Generative or physics-informed.** Diffusion denoisers for proton and carbon (2025-2026), and a physics-informed dose predictor (2026). Newer, fewer studies.

How trust is usually checked: gamma pass rate, RMSE or mean dose error, DVH values, against a high-history MC run of **the same engine**. Unseen anatomy is tested by holding out patients or a whole body site. Uncertainty estimates (MC dropout, ensembles, variance output) exist for dose prediction networks but are not routine in denoising papers.

Known failure modes, with evidence: over-smoothing of steep gradients and lower D95 (DeepSMCP); bias in penumbra from classical filters that global metrics hide (De Smedt 2006, pre-2018); image metrics improving while task performance does not (SPECT, not dose).

**B7. Can a small in-browser network clean a low-history map and still match a long Geant4 run?**
Probably yes in engineering terms. Not shown for dose. Confidence: medium.
- I found **no** in-browser MC dose denoiser or dose predictor. Confidence that none is prominent: medium. A search cannot prove none exists (GitHub was not searched directly).
- In-browser 3D networks work: Brainchop runs full 256^3 brain volumes with 21K-190K parameter models, about 1.3-1.6 GiB peak memory on an Apple M1 (their README; segmentation, not dose).
- Dose denoisers in the papers are much bigger: 1.4 M to 49 M parameters. I found no dose denoiser below about 1 M parameters. Confidence this is a real gap: low to medium.
- "Match a long Geant4 run" is limited first by the engine's own bias against Geant4. A denoiser cannot fix that honestly.

**Is running more photons simply better than denoising?** It depends on the time budget, and it must be measured. Confidence: high that this is the right test.
- Denoising has a fixed cost. MC noise falls as 1/sqrt(histories). So denoising pays off only when the denoiser time is smaller than the extra MC time it replaces.
- The clearest published example (optical photons, classical filter): the filter is worth about 3.5x more photons, takes about 1.1 s, and only reduces total time above about 10^7 photons on their GPU. Below that, just run more photons (Yuan 2018).
- A denoiser also leaves a bias floor. At long run times raw MC should win. (This is my inference; the Yuan paper shows the filter helps less as photon number rises.)

**Training on a 6 GB laptop GPU:** likely feasible for a small 3D network with 64^3 patches, small batch and mixed precision. This is my judgment, not measured and not found in a paper. Published dose denoisers used larger hardware (RTX 3090 for 28 h; eight A100s for about 24 h).

---

## 2. Table of findings

### A. Denoising MC dose or MC photon maps

| Work | Method | Data and reference | Result | How checked | Status |
|---|---|---|---|---|---|
| Loebner et al. 2025/2026, *DeepSMCP*, Z Med Phys. [DOI](https://doi.org/10.1016/j.zemedi.2025.02.004) | 3D U-Net, 22.6 M params, input noisy dose + CT | 3074 pairs from 106 VMAT arcs, 29 CTs; 6/10/15 MV; 1.5e6 vs 3e8 histories (VMC++); RTX 3090, 28 h | Test gamma 2%/2mm 82.9%, 3%/3mm 94.0%; 12 unseen cases 91.0% / 97.5%; 32.7 s + 2.6 s vs 3 h 19 min | Held-out CTs, unseen site (head and neck). Authors report over-smoothing, lower D95 | full |
| Bai et al. 2021, *Deep Dose Plugin*, Mach Learn Sci Technol. [arXiv](https://arxiv.org/abs/2011.14959), [DOI page](https://iopscience.iop.org/article/10.1088/2632-2153/abdbfe) | Light 3D CNN (split 2D+1D convolutions), about 12 M params (UNet baseline 49 M), noisy-to-noisy training | 199 prostate IMRT patients; 1e6 noisy, 1e9 reference; Tesla K80 | 39 ms denoise; gamma 2%/2mm 95.4% vs 89.2% noisy | No separate generalisation test | full (preprint, ar5iv) |
| Lu et al. 2025, Physica Medica (Elsevier). [DOI](https://doi.org/10.1016/j.ejmp.2025.105700) | CNN, input noisy dose + uncertainty map + CT | 69 IMRT plans, 3 sites, 6 noise levels, GPU MC | Gamma 3%/3mm >97% at >=1e5 histories; uncertainty input beats no uncertainty | Held-out plans | abstract only |
| van Dijk et al. 2022, Phys Med Biol. [DOI](https://doi.org/10.1088/1361-6560/ac8390) | Denoiser with MC uncertainty and density maps | Preclinical kV; large synthetic training set; 1e6 vs 1e9 particles | Median gamma 98% (3%/0.3mm); <6 s vs about 45 min | Tested on real data of a different distribution. Says synthetic training generalised better | abstract only |
| Javaid et al. 2021, Physica Medica. [DOI](https://doi.org/10.1016/j.ejmp.2021.07.022) | 2.5D and 3D CNNs | Proton, 50 patients, 1e6 vs 1e9 | Target D95 error 0.67-1.66% vs 12.4% noisy | 10 new patients | abstract only |
| Javaid et al. 2019, Med Phys. [DOI](https://doi.org/10.1002/mp.13856) | Dilated U-Net, 2D and 2.5D | Proton, 35 patients, 1e6 vs 1e9 | RMSE 16.96 to 1.25 Gy | 5 new patients | abstract only |
| Neph et al. 2021, *DeepMC*, Phys Med Biol. [DOI](https://doi.org/10.1088/1361-6560/abca01); conference version [arXiv](https://arxiv.org/abs/1908.04437) | U-Net branches, beamlet dose + anatomy | MR-guided, photons | 38x faster; also learns electron-return effects | Unseen patient geometries (snippet) | abstract only |
| Peng et al. 2019, *MCDNet*. [arXiv](https://arxiv.org/abs/1910.07735) | CNN | 30 rectal IMRT patients; 1e7 to 1e8 photons | About 10x fewer photons | Gamma | opened |
| Zhang G. et al. 2022, Physica Medica. [DOI](https://doi.org/10.1016/j.ejmp.2022.09.018) | ResNet-deconvolution | Proton, 52 patients, 1e6 vs 1e8 | Gamma 3%/3mm 99% vs 82%; <60 s vs >100 min | 5-fold cross-validation | abstract only |
| Zhang X. et al. 2023, Med Phys. [DOI](https://doi.org/10.1002/mp.16719) | CycleGAN, 3D U-Net, GhostUNet (4.27 M) | Carbon, 59 cases, 1e6 vs 1e8 | Smallest model was best: gamma 99.1% | 6 test cases | abstract only |
| Wang X. et al. 2025, Med Phys. [DOI](https://doi.org/10.1002/mp.70100) | Light 3D U-Net with energy-conservation loss | BNCT, TOPAS, 56/9/11 cases | Better at steep gradients than larger U-Nets | Test cases | abstract only |
| Raayai Ardakani et al. 2022, J Biomed Opt (optical photons, not ionising). [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC9130925/) | 3D DnCNN + U-Net cascade | 1500 synthetic random 64^3 domains; reference 1e9 photons | 14-19 dB SNR gain vs about 3-4 dB for non-local means; claims 1-2 orders of magnitude | Trained on random shapes, tested on larger domains and anatomical atlases. Weak at 1e5 photons | opened |
| Jawaid et al. 2026. [arXiv](https://arxiv.org/abs/2610.08843) | 3D U-Net, gamma-index loss, pruning (13-20% smaller) | Proton | Gamma 1%/1mm 95.7% vs 71.1% with MSE loss | Test set | opened |

### B. Generative and physics-informed

| Work | Method | Data | Result | Status |
|---|---|---|---|---|
| Zhang J. et al. 2025, *Diff-MC*, Med Phys. [DOI](https://doi.org/10.1002/mp.70021) | Multi-modal diffusion denoiser | Carbon beamlets; 15,000 train, 500 + 500 test, 100 extra CTs | Gamma 3%/3mm 99.25% vs U-Net 96.17% | abstract only |
| Ding et al. 2025, diffusion transformer. [arXiv](https://arxiv.org/abs/2506.04467) | Diffusion denoiser, dose + CT | Proton; 80 head-and-neck train, 40 test over 4 sites | Gamma 3%/2mm 95.8-97.6%; works on unseen sites | opened |
| Zhang K. et al. 2026, Sci Rep. [DOI](https://doi.org/10.1038/s41598-026-54537-6) | Physics-informed 3D encoder-decoder (soft transport loss) | Trained on AAA (analytical), not MC; 27 test patients | Gamma 2%/2mm 93.7%; half the data matched data-only baseline | abstract only |

No study in this search tested whether a diffusion dose model **invents** dose. "Invented dose" is a concern raised in image denoising (the PET diffusion paper, [DOI](https://doi.org/10.1016/j.media.2026.104039), reports distorted details and biased uptake in earlier diffusion models; PET images, not dose).

### C. Surrogates and learned sampling

| Work | Method | Result | Status |
|---|---|---|---|
| Pastor-Serrano et al. 2022/2023, *iDoTA*, Med Phys. [arXiv](https://arxiv.org/abs/2209.08923) | Transformer + 3D conv, anatomy + beam shape to dose | 1700 beams from 11 plans; 50 ms per beam; gamma 2%/2mm 97.7% | opened |
| Mentzel et al. 2022. [arXiv](https://arxiv.org/abs/2202.07077) | 3D U-Net GAN surrogate of Geant4 in phantoms | <3% of max deposit in about 99% of in-field voxels; <1 s | opened (held-out geometry not confirmed) |
| Pham et al. 2026. [arXiv](https://arxiv.org/abs/2604.09157) | Network turns monoenergetic MC dose into 6 MV dose | Gamma 3%/3mm >98% | opened |
| Simkó et al. 2026, *PyDoseRT*. [Consensus](https://consensus.app/papers/details/w:76a9416e-577d-4689-bf69-adb115fcff65/?utm_source=claude_code) | Pencil-beam engine + 39k-param priors + 1.36 M U-Net correction | Gamma 1%/1mm 99.1% (CT) | abstract only |
| Müller et al. 2019, neural importance sampling. [Consensus](https://consensus.app/papers/details/w:64a19ae1-3217-48ef-b3ee-ab7ca355b688/?utm_source=claude_code) | Learned sampling density (graphics) | Same or better than other methods at equal sample count | abstract only |
| Müller et al. 2020, neural control variates. [Consensus](https://consensus.app/papers/details/w:5a67b409-2290-4b8d-95cc-7a9b7e0d06a2/?utm_source=claude_code) | Unbiased variance reduction (graphics) | Matches state of the art | abstract only |

### D. Classical baselines (the fair comparison)

| Work | Method | Result | Status |
|---|---|---|---|
| El Naqa et al. 2005 (**pre-2018**). [Consensus](https://consensus.app/papers/details/w:294f8ef7-b453-434e-8105-1f23c43c1c40/?utm_source=claude_code) | Wavelet, hybrid median, Savitzky-Golay, anisotropic diffusion, IRON | MSE down 2-16x depending on case; no single winner | abstract only |
| De Smedt et al. 2006 (**pre-2018**), Med Phys. [DOI](https://doi.org/10.1118/1.2198188) | Bilateral + Savitzky-Golay; sliding-window bias test | Global RMS can hide penumbra bias | abstract only |
| Yuan et al. 2018, J Biomed Opt (optical). [DOI](https://doi.org/10.1117/1.JBO.23.12.121618) | GPU adaptive non-local means | About 5 dB, like 3.5x photons; about 1.1 s; saves time only above about 1e7 photons; low bias; Gaussian filter blurs edges | full |
| Roser et al. 2020. [arXiv](https://arxiv.org/abs/2005.03471) | Low-resolution MC + guided filter upsampling (X-ray dose) | About 10x speed-up, 96.7-97.4% accuracy | opened |
| Sano et al. 2021, Biomed Phys Eng Express. [DOI](https://doi.org/10.1088/2057-1976/abe33c) | Residual U-Net vs Gaussian, median, BM3D, TV (proton PET images, not dose) | Same PSNR as classical filters; better range estimate | abstract only |

### E. Trust

| Work | Finding | Status |
|---|---|---|
| Schneider et al. 2026, Phys Imaging Radiat Oncol (Elsevier). [DOI](https://doi.org/10.1016/j.phro.2026.101072) | Dose network (MR-linac). MC dropout, variance output and ensemble all track error (Spearman 0.64-0.76). Among accepted segments 7-9.5% still failed | abstract only |
| Yu et al. 2023, Med Phys. [DOI](https://doi.org/10.1002/mp.16407) | SPECT: denoiser improved RMSE/SSIM but not, and often worsened, the detection task | abstract only |

### F. In-browser networks

| Work | Finding | Status |
|---|---|---|
| Masoud et al. 2023, *Brainchop*. [arXiv](https://arxiv.org/abs/2310.16162) | Client-side 3D MRI segmentation is practical, mainly due to the small MeshNet design | opened |
| brainchop-core [README](https://raw.githubusercontent.com/neuroneural/brainchop-core/main/README.md) | 256^3 input; 21K-190K params; 1.3-1.6 GiB peak (M1); 2.3-3.9 s end to end on M1 WebGPU | opened |
| ONNX Runtime Web [WebGPU docs](https://onnxruntime.ai/docs/tutorials/web/ep-webgpu.html) | GPU buffers can be passed in and out (IO binding), so dose need not leave the GPU | opened |
| ONNX Runtime commits (via search) | Conv3D added to WebGPU backend, grouped Conv3D not supported; large inputs split to get past buffer binding limits (default 128 MiB) | snippet only |
| [pmndrs/denoiser](https://github.com/pmndrs/denoiser), [oidn-webgpu](https://tympanus.net/codrops/discover/oidn-webgpu/) | In-browser 2D denoising exists for path-traced images | snippet only |

### G. IEEE and Springer items seen but not opened

| Work | Status |
|---|---|
| [MCDNet-style denoising for treatment dose](https://ieeexplore.ieee.org/document/9698910/) (IEEE; page returned no content) | snippet only |
| [MCDNet for CT dose](https://ieeexplore.ieee.org/document/8731974/) (IEEE) | snippet only |
| [3D ConvLSTM for high-particle MC dose](https://link.springer.com/chapter/10.1007/978-3-030-87202-1_48) (Springer, login redirect) | snippet only |
| [Differentiable gamma loss for MC dose](https://link.springer.com/chapter/10.1007/978-3-031-34048-2_37) (Springer, login redirect) | snippet only |
| [DeepMCDose chapter](https://link.springer.com/chapter/10.1007/978-3-030-32486-5_17) (Springer) | snippet only |

---

## 3. Closest prior work to B7, and the difference

| Closest work | What it already does | How our idea differs |
|---|---|---|
| Bai et al. (Deep Dose Plugin) | Denoiser plugged into a GPU MC engine, real time | CUDA/native, 12 M params, hospital data, reference is the same engine |
| DeepSMCP | "One click" MC + denoise, photon | Server cluster, 22.6 M params, clinical CTs, not Geant4 |
| Brainchop | 3D volume network fully in the browser | Segmentation of MRI, no dose, no MC |
| Raayai Ardakani / Fang (MCX) | Denoiser trained on random synthetic domains; classical baseline | Optical light, not ionising photons; native GPU. MCX Cloud is browser-**operated** but computes on cloud GPUs (snippet only) |
| Yuan et al. 2018 | Equal-time logic for denoise vs more photons | Optical, classical filter, native GPU |

So the parts are known. The **combination** was not found: ionising photon MC and a learned denoiser both running client-side in WebGPU, judged at equal wall-clock time against Geant4. That is an integration and measurement contribution, not a new ML method.

---

## 4. Gaps and non-gaps

**Not a gap (do not claim):**
- Deep learning can denoise MC dose.
- Feeding CT, density or MC uncertainty into the denoiser.
- Small or "light" architectures as an idea (GhostUNet, EDGS-UNet, Deep Dose Plugin).
- Training on synthetic phantoms for generalisation.
- Training without clean targets (noisy-to-noisy).
- Diffusion or transformer dose models.
- Direct dose prediction from CT (also overlaps the other student's skin/bolus surrogate project).
- Running 3D medical networks in a browser.

**Possibly open (all "not found", not "proven absent"):**
1. Client-side WebGPU dose denoising tied to a browser MC engine. Confidence: medium.
2. A very small (tens to hundreds of thousands of parameters) dose denoiser with a measured accuracy cost. Confidence: low to medium.
3. Equal wall-clock comparison on consumer hardware: more photons vs classical filter vs learned denoiser, including model load time. Confidence: medium. Most papers report speed-up against the high-history run.
4. Error reported against an **independent** reference (Geant4) instead of a long run of the same engine. Confidence: low to medium.
5. A cheap statistical failure check in the denoiser output, for example comparing (noisy - denoised) with the MC standard error per region. Confidence: low. I did not search this specifically.

**Limit on any of these:** they are small, applied gaps. They suit a student project. They would be weak as a claim of ML novelty.

---

## 5. Suggested questions and one ML addition

**R7 (reworded):**
"How are learned denoisers for Monte Carlo photon dose validated, and which checks (gradient and interface error, unseen geometry, comparison with classical filters and with more histories) are needed before a denoised map can be reported as matching the reference?"

**B7 (reworded):**
"On the same consumer GPU in the browser and at equal total wall-clock time, does a small learned denoiser give a dose map closer to a long Geant4 reference than (a) simulating more photons and (b) a classical filter, including in steep-gradient and interface regions and on geometries not used for training?"

"No, more photons is better" must be an allowed answer.

**Recommended ML addition: one small 3D residual denoiser, built as a test, not as a feature.**
- Input: noisy dose, density, MC standard error. Output: correction to the noisy dose.
- Size: aim for under about 200K parameters, 64^3 patches. Run in WGSL or ONNX Runtime Web (check Conv3D support first; grouped 3D convolution was reported as unsupported).
- Training pairs: short and long runs of your own engine on random slab, insert and interface phantoms. Geant4 is kept only for testing.
- Baselines: raw MC at equal time; Gaussian; one edge-preserving filter (non-local means or Savitzky-Golay).
- Report first the engine vs Geant4 error. The denoiser cannot go below that honestly.
- Report gradient and interface errors and a signed bias map, not only global gamma.
- Write the pass rule before training.

**Adding no ML is a respectable choice.** Drop the denoiser if the engine is not validated in time, or if a first timing test shows that the engine already reaches the target noise in less time than the denoiser needs. Do not add a dose-prediction surrogate (duplicates the other project) or learned importance sampling (no radiotherapy precedent found; high risk for a last stage).

---

## 6. Search log (all 2026-12-23)

**PubMed**
1. `deep learning denoising Monte Carlo dose review` (2018-) : 0 results
2. `Monte Carlo dose denoising uncertainty generalization deep learning photon` (2019-) : 0
3. `Monte Carlo dose denoising neural network` (newest first) : 15
4. `De Smedt[Author] denoising Monte Carlo systematic bias` : 1
5. `Yuan Fang[Author] adaptive non-local means Monte Carlo photon denoising GPU` : 0
6. `deep learning dose engine Monte Carlo out-of-distribution failure photon` : 0
7. `(diffusion model OR physics-informed) AND Monte Carlo dose calculation radiotherapy` (newest first) : 29, first 15 returned

**Consensus** (3 results per search on this plan)

8. `deep learning surrogate predicts 3D photon dose directly from CT without Monte Carlo, generalization to unseen anatomy`
9. `neural network learned importance sampling variance reduction Monte Carlo radiation transport`
10. `diffusion model Monte Carlo radiotherapy dose denoising or dose calculation hallucination uncertainty` : rate limited, no results
11. `diffusion model Monte Carlo radiotherapy dose denoising`
12. `Monte Carlo dose denoising smoothing bias in high-gradient regions compared with classical filters, statistical efficiency gain`

**Web search**

13. `WebGPU Monte Carlo dose deep learning denoising in browser`
14. `deep learning dose denoising in web browser ONNX Runtime Web radiotherapy`
15. `Monte Carlo dose denoising compared with Gaussian, BM3D, anisotropic diffusion, Savitzky-Golay classical filters deep learning`
16. `site ScienceDirect OR Springer OR IEEE deep learning denoising Monte Carlo dose distributions Physica Medica 2023 2024`
17. `denoising Monte Carlo dose versus running more histories equal computation time efficiency comparison deep learning not worth it`
18. `WebGPU Monte Carlo radiotherapy dose engine browser 2025 2026`
19. `arXiv 2024 2025 learned variance reduction Monte Carlo dose neural importance sampling photon transport radiotherapy`
20. `"Noise2Noise" OR self-supervised Monte Carlo dose denoising radiotherapy without high-statistics reference`
21. `in-browser 3D medical image segmentation WebGPU MeshNet brainchop volume size memory limit inference speed`
22. `ONNX Runtime Web WebGPU maxStorageBufferBindingSize 3D convolution support memory limit 4GB wasm`
23. `lightweight denoising network few thousand parameters Monte Carlo dose real-time small CNN radiotherapy 2024 2025 parameters`
24. `deep learning dose denoising failure out-of-distribution anatomy bias uncertainty estimation Monte Carlo dropout ensemble dose prediction safety`
25. `web browser Monte Carlo dose simulation client-side WebGPU OR WebAssembly machine learning denoising medical physics education app 2025 2026`
26. `Fang lab MCX WebGPU browser Monte Carlo photon simulation denoising neural network in browser 2025 2026`
27. `IEEE Xplore denoising Monte Carlo dose map convolutional network radiotherapy conference paper TRPMS` (ieeexplore.ieee.org only)
28. `Springer deep learning Monte Carlo dose denoising radiotherapy brachytherapy 2024` (link.springer.com only)
29. `equal-time comparison neural denoiser versus more samples Monte Carlo low-end GPU break-even when denoising is not worth it`
30. `Monte Carlo dose denoiser trained only on random phantoms synthetic data generalizes to patient anatomy photon 6 MV GPU memory 6 GB patches`
31. `"Fast dose denoising" OR "dose denoising" WebAssembly OR WebGPU OR TensorFlow.js dosimetry browser`
32. `review 2024 2025 artificial intelligence accelerating Monte Carlo dose calculation denoising review ScienceDirect OR Springer radiotherapy`
33. `training 3D U-Net on 6 GB laptop GPU patch size dose denoising small model memory footprint nnU-Net minimum VRAM`
34. `Yuan Yu Fang 2018 "Denoising in Monte Carlo photon transport simulations" GPU-accelerated adaptive nonlocal means filter Journal of Biomedical Optics abstract`
35. `WebGPU particle transport Monte Carlo gamma photon compute shader browser dose validated Geant4 GitHub`

---

## 7. What I could not check

- Full text of most journal papers (marked abstract only). Parameter counts, held-out design and gradient behaviour are unknown for them.
- IEEE Xplore and Springer chapter pages did not load. Publisher coverage is thin. No Scopus, Web of Science or direct ScienceDirect search.
- GitHub was not searched directly. An unpublished in-browser dose denoiser may exist.
- No measured speed for any dose denoiser in a browser. No memory test on a 6 GB GPU.
- ONNX Runtime Web Conv3D support and version: snippet only. TensorFlow.js, WebNN and transformers.js limits for 3D were not checked.
- Learned variance reduction for radiotherapy photons: only lightly searched.
- Whether generative dose models invent dose: no direct study found.
- Your photon energy range and geometry were not given. Results for MV cannot be assumed for kV (van Dijk notes steeper tissue effects at kV).

---

## 8. Five papers worth fetching in full

Paywall status was not checked. Try the university library or a preprint first.

1. Lu et al. 2025, uncertainty-aware denoising. https://doi.org/10.1016/j.ejmp.2025.105700 (closest input design to the recommended one)
2. van Dijk et al. 2022, synthetic training, uncertainty and density inputs. https://doi.org/10.1088/1361-6560/ac8390
3. De Smedt et al. 2006 (pre-2018), sliding-window bias test. https://doi.org/10.1118/1.2198188
4. Javaid et al. 2021, proton multi-site architecture comparison. https://doi.org/10.1016/j.ejmp.2021.07.022
5. Zhang J. et al. 2025, Diff-MC. https://doi.org/10.1002/mp.70021 (only if generative methods stay in the review)
