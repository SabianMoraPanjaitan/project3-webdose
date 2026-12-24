# Audit: are the findings themselves right?

**Project 3, research** · [All documents](README.md) · [Rules](audit/RULES.md) · [Every result, with old and new text](audit/AUDIT.csv)
**Date:** 24 Dec 2026

Before this, a script checked that every quote exists, and a second AI compared our answers with our findings. Nobody had compared the findings with the **papers** a second time. So 16 AI agents that hadn't written them did that, for every finding our answers or key points used then (783). Later on 24 Dec, the 121 findings from ten new papers were checked the same way, before anything from them went into an answer. The table has both.

| Result | Findings | Meaning |
|---|---:|---|
| right | 654 | nothing to change |
| condition missing | 157 | true, but only under a condition we left out |
| too strong | 38 | says more than the paper |
| use doesn't follow | 33 | the finding is right, but what we wanted to do with it doesn't follow |
| wrong | 22 | a number, unit or fact is wrong |
| **Total** | **904** | |

The corrected text is in the findings table, and the old text is kept in `audit/AUDIT.csv`. In a few cases the correction has a number the auditor calculated and that isn't in the paper. Those keep the old text, with the problem written next to it.

**Limits:** the auditors are AI too. Claude checked only a few of the corrections by hand. Findings that no answer uses weren't audited. The answers are updated since 24 Dec, see the next part. The key points too, with Sabian's OK.

## The second check: are the updated documents right?

One AI updated each document with the audit, and another AI compared every change with the paper and read the whole answer again. Claude read all fixes before they went in.

| Document | Lines checked | Needed a fix |
|---|---:|---:|
| [Key points](KEY_POINTS.md) | 36 | 12 |
| [R1](R1.md) | 2 | 1 |
| [R2](R2.md) | 37 | 8 |
| [R3](R3.md) | 35 | 5 |
| [R4](R4.md) | 33 | 6 |
| [R5](R5.md) | 24 | 5 |
| [R6](R6.md) | 37 | 8 |
| [R7](R7.md) | 29 | 9 |
| [R8](R8.md) | 34 | 3 |
| [B3](B3.md) | 25 | 6 |
| [B6](B6.md) | 32 | 2 |
| **Total** | **324** | **65** |

So even after an audit, about one line in five still needed a fix. One of them came from the audit itself (F664). A text that was checked once isn't finished.

## The basics (R8)

All 394 findings of R8 were compared with their sources by six AI agents. Every result: [AUDIT_R8.csv](audit/AUDIT_R8.csv).

| Result | Findings |
|---|---:|
| right | 331 |
| condition missing | 40 |
| use doesn't follow | 26 |
| too strong | 7 |
| wrong | 3 |
| can't check | 1 |
| **Total** | **408** |

## A mistake our script can't see

Some PDF texts lose small raised digits and special signs. So 10^7 became "107" (F1884, F1896, F1901) and a microvolt became a volt (F159). The quote and the number then really are in the text, so the script says it's fine. Rule from now on: a number that looks odd gets checked in the PDF itself.

## How much of each document is touched

| Document | Findings it uses | Not right as written |
|---|---:|---:|
| [KEY_POINTS](KEY_POINTS.md) | 90 | 33 |
| [R1](R1.md) | 4 | 1 |
| [R2](R2.md) | 96 | 34 |
| [R3](R3.md) | 116 | 31 |
| [R4](R4.md) | 75 | 13 |
| [R5](R5.md) | 107 | 18 |
| [R6](R6.md) | 113 | 30 |
| [R7](R7.md) | 131 | 31 |
| [B3](B3.md) | 45 | 14 |
| [B6](B6.md) | 108 | 44 |

## Key points that were corrected

In the order of [KEY_POINTS.md](KEY_POINTS.md).

| Finding | Verdict | Problem |
|---|---|---|
| [F787](R3.md#f787) | too strong | It was not 'only' the cross sections that changed. Figure 4 compares EGSnrc with DHFS against PENELOPE-2018 with MCDF, so the code changed too. The code-to-code part is up to 0.5% below 3 mean free paths. The numbers are also maximum differences. |
| [F793](R6.md#f793) | condition missing | 'Everywhere' is only the depth curve on the central axis. The fault is in the data for low-energy electrons in air, so it can't appear in a photon-only engine. The average systematic difference in air was about 5%, with 1.7% noise. |
| [F024](R3.md#f024) | wrong | They do compare with Penelope: in simulation case 2 GATE with EmPenelope is taken as ground truth. EmStandard is the like-for-like comparison, used in cases 1 and 3 and beside Penelope in case 2. |
| [F025](R3.md#f025) | condition missing | These differences are in an LSO crystal (effective Z 66), where binding matters much more than in water, and are averages of per-bin differences. The broadening moves only 0.6% of the events. They don't show percent-sized differences for dose in water. |
| [F633](R3.md#f633) | too strong | The paper's own Table 4 is not steady: +1.7% at 50 mm, 3.1 at 100, 2.5 at 150, 2.1 at 200, then 7.4 at 250. Gamma was normalised to the maximum dose, which shrinks deep differences, and 1%/1 mm caught it (25.9%). |
| [F603](R3.md#f603) | condition missing | These are protons, 1 million per run in 1 mm voxels. The 'before the Bragg peak' limit is stated only for the integral curve, and the authors say the central-axis curve is highly sensitive to voxel sampling and scattering-angle limits, so the 16% is not all model error. |
| [F466](R3.md#f466) | too strong | 'Very good' was said about the 0.12% and 0.06% interaction counts, not about these gaps. The 2.86% in randoms is only 19 counts on 660 with a spread of 27 to 37 per run, so it's mostly noise. |
| [F506](R6.md#f506) | too strong | Not only reading the source showed it. The run stood out at 12.9% error while runs of three other models stayed below 0.07%, and it missed the paper's own under-1% class. Source reading was needed to name the cause, not to see a problem. |
| [F001](R3.md#f001) | condition missing | The 0.3% is for the average dose, below the runs' own uncertainty (0.47% and 0.46%), in a box only about 5 cm wide. It does not show per-bin or deep agreement within 1%. |
| [F1395](R3.md#f1395) | wrong | It isn't only 30 degrees: the 8 cm breast also differed by 0.9% at 25 degrees. The authors blame the beam collimation code, not photon transport, and breast-CT was much worse (mean 0.87%, max 12.6%). |
| [F900](R3.md#f900) | condition missing | The two numbers cover different voxels: global statistics use all voxels in the phantom, most of them at almost no dose, while local ones use voxels above 20 Gy. That also pulls the global mean to zero. And the PenRed global mean is -0.01%; 0.00% is the MCNP mean or the PenRed peak. |
| [F915](R3.md#f915) | condition missing | The two numbers cover different voxels. The 99.9% is above the 10% dose threshold, where the local difference was only -0.05 ± 0.78% with 0.45% noise. The 1.12% spread is over all non-zero voxels, low-dose ones included. The two calculations also used different source models (Flexisource against generic). |
| [F125](R6.md#f125) | condition missing | The 0% rejection is not a result: the thresholds for the residual and mass balance checks were set to the maximum over the same correct runs. Mutants were also counted only if they changed the error by more than 5%. |
| [F481](B6.md#f481) | too strong | The regressions appeared while recording the constraint and rebuild control flow, which had been moved to the device for this. So more changed than the scheduling of the same kernels. The paper names no races. |
| [F723](R4.md#f723) | condition missing | Every measured dispatch had its own command encoder and queue submit, which make up most of the cost (submit 40%, encoder create and finish about 39%). It is not the price of one more dispatch inside a shared pass. The use should say few submits, not few dispatches. |
| [F256](R4.md#f256) | condition missing | The working fix was shown on a Colab T4, not on Kaggle; Kaggle was not retested with it, only assumed. The installed driver library must match the running driver version. |
| [F972](R4.md#f972) | condition missing | This is a warning about what happens if a compiler applies fast-math rules, not something they observed. The next section says WGSL forbids reordering across parentheses, and gives an fma() barrier plus a start-up self-test as the fix; none of it is measured. |
| [F1810](R6.md#f1810) | too strong | The paper doesn't say the expected values were taken from the wrong simulator. It says saved values matched expected values within tolerance, on behaviour made by a wrong simulator, and that the diagnostic didn't target the actual defect. |
| [F1790](R6.md#f1790) | condition missing | The code did print an error message each time before returning zeros, so it was not fully silent. It also could not start at first (a mechanism file that does not exist); the behaviour was seen only after the authors fixed that by hand. |
| [F1797](R6.md#f1797) | condition missing | One build only. Builder and Critic were the same LLM in different roles, and no wrongly blocked proposals are reported. The authors warn that a wrong specification would be enforced faithfully. One of the 6 was a scope error, not a constant. Nothing tests whether running would have missed them. |
| [F1527](R4.md#f1527) | condition missing | The uniqueness proof also uses SC-per-location (an increment can't read its own or a later write) and value agreement, holds only without mixed-size races, and assumes both threads completed. 'Only atomicity and a single order' is one ingredient short. |
| [F1369](R2.md#f1369) | use doesn't follow | Batch is part of the key, so a different batch split changes the random numbers. Equal sequences also do not give equal dose if floats are summed in another order. The paper reports no test of either. |
| [F1108](B6.md#f1108) | condition missing | The comparison is two kernels (CUTLASS and Triton) on one RTX 4090, and 188 of 196 is the 1.7B model. No second GPU was tested, and the authors say nothing carries over between GPU generations. The float step is after the exact sum there, but before it in our counter, so 'between devices' is our own extension. |
| [F1046](B6.md#f1046) | condition missing | Current-version evidence is one GPU model (H100, two software backends) and one x86 CPU, on very few short prompts. Order-free sums are not the only reason: it also needs one shared constants file with lookup tables, bounds against overflow, and 64-bit integers, which WGSL lacks. |
| [F1255](B6.md#f1255) | condition missing | Two more conditions belong to the zero difference. NVRTC was called directly because CuPy adds a flag that flushes subnormals to zero, and no sine or cosine runs on the GPU. Contraction off alone is not shown to be enough. |
| [F926](B6.md#f926) | condition missing | The paper later ties this to XLA autotuning, which picks kernels by timing at compile time: with it off, 0 of 300 changed. Recompiling on both TPUs changed nothing. The metric also flips on near-tied scores, while the structures barely moved. |
| [F1077](R6.md#f1077) | condition missing | The check that caught the fault gives every output bucket its own random weight and compares with the weighted sum of the inputs. A plain energy sum has no such weights, so it stays correct when energy lands in the wrong voxel. The size of the injected fault is not given. |
| [F1037](B6.md#f1037) | wrong | The CPU minimum is 8.2 (CPU2, pdb1HYS), not 8.4. The cost is also for correctly rounded FP64 dot products and matrix-vector products over the whole solve, not for reproducible maths in general; section 6 says fewer splits stay reproducible and run faster. |
| [F1267](B3.md#f1267) | condition missing | The distances are radii from the source's central axis, not from its surface, and they include electrons and betas coming out of the source itself. "Negligible" has no number behind it, and Section II.C.2 says effects reach up to 9 mm for 60Co. |
| [F1298](B3.md#f1298) | too strong | The paper's own Table 3 contradicts its sentence: the ratios were 14-17% low only at lung/bone and lung/water for 68Ga, 124I and 82Rb, 6-9% for 18F, and just 1-3% at water/bone. The 0.3 mm limit holds in water; 82Rb in lung reaches 0.67 mm. |
| [F1946](R7.md#f1946) | condition missing | The median filters were worst on energy (1.61% and 2.07%), although the 5-voxel median came closest to the network in RMSE. So only the Gaussian filters keep energy better, not plain filters in general. |
| [F1850](R7.md#f1850) | condition missing | The photon counts 1.3e6 and 9.9e7 are estimates for reaching 0.99, not simulated settings, so the times are not direct measurements. Network time (under 3 s) is left out, and the authors tie the small gain to ARCHER's non-linear CPU-GPU time scaling; for CPU codes they expect about 76. |
| [F1969](R7.md#f1969) | use doesn't follow | Times are right, but not at equal quality: the network was trained on 1% noise doses, while the under 1 s is for 3% noise. By 1/sqrt(N), GPUMCD at 1% needs about 9 times longer, up to about 9 s, so similar to 7 s. 'More photons can beat a network' isn't shown. |

## Everything that was wrong

| Finding | Problem |
|---|---|
| [F024](R3.md#f024) | They do compare with Penelope: in simulation case 2 GATE with EmPenelope is taken as ground truth. EmStandard is the like-for-like comparison, used in cases 1 and 3 and beside Penelope in case 2. |
| [F159](B6.md#f159) | The units are wrong by a million. The text file lost the micro sign: 203 V and 0.09 V are 203 µV and 0.09 µV. The LSB values (81.5-391 = 0.74-16.5 LSB, LSB 244 or 15.3 µV in paper 687) prove it. |
| [F363](R3.md#f363) | The direction is reversed. The low-noise run is the longer one, and it contains the histories of the high-noise run. Also, the paper only says this limits the sample to one; the correlation problem is our own inference. |
| [F441](B6.md#f441) | Number versus Number leads only in FP64. In FP32, the case that matters for us, Table IX has 2,320 of 14,188 of that kind (16%); the largest class is Zero versus Number with 5,369, all under fast-math. The paper's own text on FP32 disagrees with its table. |
| [F543](R3.md#f543) | No film was used. Measurements came from the OCTAVIUS II verification system only, and the word film does not occur in the paper. The gamma limit and the clinical reason are correct. |
| [F561](R6.md#f561) | About 4 to 5 is only what two participants' tables showed overall. For MCNP6 the bin width was 50 eV, so the missing division alone is a factor of 50 too high. The near-normal tally was a factor 11 too low, which partly hid it and left only about 4. |
| [F729](R4.md#f729) | Not all measurements were native. Figure 1 also shows sequential per-dispatch cost for Chrome (RTX 5090) and Safari (Apple M2), and Sec 5.1 mentions both. Only the fusion experiment was native Dawn alone. |
| [F1037](B6.md#f1037) | The CPU minimum is 8.2 (CPU2, pdb1HYS), not 8.4. The cost is also for correctly rounded FP64 dot products and matrix-vector products over the whole solve, not for reproducible maths in general; section 6 says fewer splits stay reproducible and run faster. |
| [F1042](B6.md#f1042) | With batch-invariant kernels, parallel size 1 and parallel size 2 did not agree with each other. Outputs were stable only across batch sizes while the parallel size stayed at 1 or stayed at 2. |
| [F1097](B6.md#f1097) | The battery compares all bits of the request's first 16 output log-probabilities, not 16 bits. The counts of cells are right; nine extra 'strong' cells come on top. |
| [F1395](R3.md#f1395) | It isn't only 30 degrees: the 8 cm breast also differed by 0.9% at 25 degrees. The authors blame the beam collimation code, not photon transport, and breast-CT was much worse (mean 0.87%, max 12.6%). |
| [F1413](R2.md#f1413) | 1.27 against 1.65 billion/s is 23% lower, not 29%; the paper's 29% is the inverse ratio (1.65/1.27 = 1.30). The tally cost named there is looping over nuclides in depletion tallies, not atomics, so it says nothing about our dose adding. |
| [F1513](R6.md#f1513) | The paper prints 93%, but 215 missed of 2076 injected is 89.6% caught (93.8% only comes out over all 3480 tests). The misses came from two 5-node graphs, and the cause given is control flow not reaching the race, not low contention. |
| [F1584](R5.md#f1584) | The reductions and the Kuiper translations are written by AI agents, not by hand. Only the specifications were inspected by people. |
| [F1823](R7.md#f1823) | The 2 hours on 4 cores is for one arc with 5e7 particles, not for 1e8. A 1e8 sub-simulation is two arcs, so about 16 core-hours; the thesis total of 16k hours confirms this. (Sec. 6.2.1 loosely repeats 2 hours for 1e8.) |
| [F1884](R7.md#f1884) | The particle number lost its exponent. The targets used 10^7 protons per beamlet, not 107. The rest is correct. |
| [F1896](R7.md#f1896) | '107 protons' is a lost superscript: the PDF says 10^7 (10 million) protons per dose. With 107 protons, 0.3% noise is impossible. |
| [F1901](R7.md#f1901) | The paper requests 10^7 (ten million) histories per exam. The text file lost the superscript, and the finding copied it as "107 histories". |
| [F2066](R3.md#f2066) | The 4% offset at 10 MeV is a slip in the paper's text: its figure shows a maximum of 0.432% at 10 MeV and 4.67% only at 1 GeV. The almost 3% at 100 keV is 2.8% at Z = 99; oxygen shows about 0.3%, so it says little about water. |
| [F2078](R3.md#f2078) | The text does give one per-process value for hydrogen (photoelectric, about 10% at 1 GeV), and the figures, now in papers/2-S748.pdf, show more: hydrogen photoelectric at 511 keV and hydrogen and oxygen totals across that energy. |
| [F2108](R3.md#f2108) | The paper says -25%, but that is the slope of a fit (0.75) with an offset of 0.16. In Fig. 13 the points are about 18 to 23% higher for Scanner 3 and roughly 0 to 9% lower for Scanners 1 and 2, so doses are not 25% lower. |
| [F2111](R2.md#f2111) | Fig. 4 shows one kernel per thread that handles photons, electrons and positrons in the same loop, choosing the routine by particle type. It is not a separate kernel run per type. The stack part is right. |
