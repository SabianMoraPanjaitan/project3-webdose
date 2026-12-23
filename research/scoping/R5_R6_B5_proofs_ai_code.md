# Scoping search: proofs, AI-written code, proofs vs tests (R5, R6, B5)

Date of search: 2026-12-23. This is a scoping search, not a systematic review.
"Not found" means not found in these searches. It does not mean it does not exist.

Access labels:
- **opened**: the text of the paper or page was read (at least the parts that matter).
- **abstract only**: only the abstract or landing page was read.
- **snippet only**: seen only in search results. Do not cite before opening.

Abstract pages were read through a summarising fetch tool, so check exact wording and numbers in the original before citing. Many 2026 items are arXiv preprints and are not peer reviewed.

---

## 1. Short answers

**R5. Has formal verification been used here?** Yes, nearby. Confidence: high.
- Radiotherapy **control software** has been formally checked (University of Washington neutron therapy machine, 2016 and 2017).
- **Scientific simulation code** has been proven in Lean 4 (LeanLJ, Lennard-Jones energies).
- **LLM-written GPU kernels** have been proven in Lean (CUDA, 2026 preprints).
- **Samplers** have been verified in Coq and Lean.
- **Not found:** a machine-checked proof about a Monte Carlo radiation transport or dose code, about Woodcock tracking, or about application code written in WGSL. Confidence in this "not found": medium.

**R6. How do people check AI-written scientific code?** Mostly by running it and comparing with a reference. Confidence: medium.
- Known main risk: code that runs, looks plausible, and solves the wrong physics.
- Methods seen: reference comparison, static checks of the physics, metamorphic relations, seeded checks, human review, proofs.
- Studies on LLM-written Monte Carlo or Geant4 code are few and small. None found that classifies the errors of an LLM-written **dose engine**.

**B5. Proofs or tests?** They catch different things. Confidence: medium for the general point, low for any ratio.
- Proofs cover all inputs but only the property you wrote, on the model you wrote.
- Tests reach code, libraries and integration that proofs do not cover.
- No controlled seeded-fault comparison was found for Monte Carlo or GPU compute code.

**Three warnings for the project design** (more important than the novelty question):
1. A Lean proof on a hand-written model says nothing about the WGSL file unless there is a link (translation, extraction, or differential testing). Cedar uses a Lean model plus differential random testing for this reason. A bug seeded in the WGSL is invisible to such a proof by construction.
2. From background knowledge, not checked here: WGSL does not crash on an out-of-bounds index; it clamps or returns some in-bounds value. So an index bug is a silent wrong-dose bug. That makes the bounds proof useful, but frame it as dose correctness, not memory safety.
3. Also background knowledge: the majorant and overflow proofs need stated assumptions (f32 rounding, interpolation of cross-section tables, maximum histories times maximum deposit per history, float-to-integer conversion). Check those assumptions at run time. A proof over real numbers does not cover f32.

---

## 2. Findings

### 2.1 Formal methods in radiotherapy, science, sampling, GPU (R5)

| Title | Authors, year | Link | What it did | Why it matters | Status |
|---|---|---|---|---|---|
| Investigating Safety of a Radiotherapy Machine Using System Models with Pluggable Checkers | Pernsteiner, Loncaric, Torlak, Tatlock, Wang, Ernst, Jacky, 2016 (pre-2018) | [PDF](https://homes.cs.washington.edu/~mernst/pubs/neutrons-cav2016.pdf), [Springer](https://link.springer.com/chapter/10.1007/978-3-319-41540-6_2) | Alloy system model plus SMT verifier and static checkers for a neutron therapy machine in clinical use. Found safety-critical flaws in a pre-release control program, including a gantry angle check that accepted wrong angles | Kills "first formal verification in radiotherapy". Includes a library bug the code depended on | opened |
| Automatic Formal Verification for EPICS | Jacky, Banerian, Ernst, Loncaric, Pernsteiner, Tatlock, Torlak, 2017 (pre-2018) | [doi:10.18429/JACoW-ICALEPCS2017-TUDPL02](https://proceedings.jacow.org/ICALEPCS2017/papers/tudpl02.pdf) | Symbolic interpreter (symbolic execution + SAT) on the therapy control program; found serious errors missed by reviews and unit tests. Authors keep unit testing as a complement | Direct evidence that proof-like tools and tests are complementary in radiotherapy | opened |
| Computer Aided Verification of Radiotherapy Treatment Plans | authors not shown, 2019 | [Consensus record](https://consensus.app/papers/details/w:7a0e8dd9-dfad-4798-8f23-681f65c50a9c/?utm_source=claude_code) | SMT solvers check the logic of the physics chart review | Formal methods on plan QA, not on dose physics | abstract only |
| Benchmarking Energy Calculations Using Formal Proofs (LeanLJ) | Ugwuanyi, Jones, Velkey, Josephson, 2025 | [arXiv:2505.09095](https://arxiv.org/abs/2505.09095) | Lean 4 proofs over reals; the same polymorphic code runs on floats; matched NIST values | Closest "proven scientific simulation code, checked against a reference". Also shows the real-vs-float gap | abstract only |
| Formally Verified Samplers From Probabilistic Programs With Loops and Conditioning (Zar) | Bagnall, Stewart, Banerjee, 2022 | [arXiv:2211.06747](https://arxiv.org/abs/2211.06747) | Coq-verified compiler to samplers for discrete distributions | Verified sampling exists (discrete only) | abstract only |
| Verified Foundations for Differential Privacy (SampCert) | de Medeiros et al., 2024 | [arXiv:2412.01671](https://arxiv.org/abs/2412.01671) | Lean-verified discrete Laplace and Gaussian samplers | Verified sampling in Lean is established | abstract only |
| mcmc-lean (repository) | xukai92, year not shown | [GitHub](https://github.com/xukai92/mcmc-lean) | Lean 4 proofs for MCMC methods; states that exact-real proofs do not cover Float64 or RNG | Good template for an honest "what the proof does not cover" section | opened (README; self-published) |
| Proving LLM-Generated GPU Kernels Correct and Safe: Floating-Point Verification in Lean and VerCors | Browne, Lee, Salvi, 2026 | [arXiv:2610.24548](https://arxiv.org/abs/2610.24548) | Agent writes CUDA kernels and proves equivalence in Lean plus race freedom in VerCors | Narrows "proofs on AI-written GPU code" | abstract only |
| LARK: Lean-Assisted Reasoning for LLM-Generated GPU Kernels | Zhang et al., 2026 | [arXiv:2611.02028](https://arxiv.org/abs/2611.02028) | LLM agents prove kernels equal to PyTorch references; found a new data race in a production kernel | Same direction, larger scale | abstract only |
| SentryWard: Formal Verification of Warp-Specialized GPU Kernels | Wu et al., 2026 | [arXiv:2611.33817](https://arxiv.org/abs/2611.33817) | Race, synchronisation and equivalence checks for CUDA kernels | GPU verification is active | abstract only |
| SafeRace: Assessing and Addressing WebGPU Memory Safety in the Presence of Data Races | Levine, Lee, Abbas, Little, Sorensen, 2025 | [doi:10.1145/3763075](https://doi.org/10.1145/3763075) | Shows WGSL data races can let compilers remove bounds checks; proposes a guarantee; fuzzes 21 compiler stacks | Key WGSL correctness work. It is analysis and fuzzing, not a proof of application code | abstract only (Crossref) |
| From Formal Methods to Fuzzing and Back | Donaldson, 2026 | [arXiv:2611.12338](https://arxiv.org/abs/2611.12338) | Personal review: GPUVerify and GPU compiler fuzzing | Background on proofs vs random testing for GPU code | abstract only |
| GPUVerify; TensorRace; formal PTX in Lean | various; GPUVerify is 2012 (pre-2018) | [TensorRace](https://arxiv.org/pdf/2612.03145), [PTX in Lean](https://arxiv.org/pdf/2611.04447) | Race-freedom verification for CUDA/OpenCL class kernels | Not WGSL | snippet only |
| Gappa, Flocq, FloVer (verified floating-point error) | various, mostly pre-2018 | [Gappa](https://arxiv.org/pdf/0801.0523), [FloVer](https://arxiv.org/pdf/1707.02115) | Machine-checked rounding error bounds | Tools exist; none found applied to Monte Carlo dose tallies | snippet only |
| A Control System for a Radiation Therapy Machine | Jacky et al., 2001 (pre-2018) | [Consensus record](https://consensus.app/papers/details/w:df821a86-702d-4d95-9841-e85a4a636c8a/?utm_source=claude_code) | Formal specification, theorem proving and model checking on the same machine | History only | abstract only |

### 2.2 Related engines and checking AI-written scientific code (R6, and novelty of the engine)

| Title | Authors, year | Link | What it did | Why it matters | Status |
|---|---|---|---|---|---|
| WebGPU-DNA | Günaydın (site copyright), 2026 or earlier | [webgpudna.com](https://webgpudna.com/) | Browser WebGPU port of Geant4-DNA electron track structure, compared with Geant4 11.4.1 metric by metric. Page mentions no AI help and no formal proofs | **Kills "first WebGPU Monte Carlo radiation code validated against Geant4".** Differs: electrons, water, up to 30 keV, not a voxel patient dose engine | opened (project page; self-published) |
| scan-kit pull request #34: Patient-specific QA from DICOM on a WebGPU Monte Carlo | mcnichols, 2026 | [GitHub](https://github.com/Pyramid-Technical-Consultants/scan-kit/pull/34) | Proton dose on patient CT in WGSL; validated against MCsquare (not Geant4); commits co-authored by the Cursor AI agent | **Narrows "WebGPU patient dose engine written with AI agents".** No study of errors, no proofs seen | opened (PR page) |
| Your Simulation Runs but Solves the Wrong Physics: Verifying What LLM-Generated Simulation Code Encodes | Song et al., 2026 | [arXiv:2605.09360](https://arxiv.org/abs/2605.09360) | 220-case benchmark; 41 to 60% of runnable MOOSE inputs solve a different problem; static checker tested with preserving and breaking mutations | Best evidence that "it runs" is not enough; good model for mutation-based evaluation of a checker | abstract only |
| False Summit and Silent Drift: A Failure Taxonomy ... of LLM-Assisted Multiphysics Simulation | Chiang, He, 2026 | [arXiv:2606.21841](https://arxiv.org/abs/2606.21841) | Eight failure types; converged but physically wrong models | Error categories to reuse. One case study | abstract only |
| Generating a simple silicon detector simulation with an open-weight LLM | Bamber, Wong, 2026 | [arXiv:2611.21338](https://arxiv.org/abs/2611.21338) | 50 agent runs; 42% matched the reference energy deposit distribution | Closest study of LLM-written Geant4-based simulation against a reference | abstract only |
| Toward AI-Agent-Driven Particle Transport Simulations (PHITS) | Sato et al., 2026 | [arXiv:2607.11309](https://arxiv.org/abs/2607.11309) | Agents edit inputs, run and debug PHITS; lesson includes human verification | Agents use a transport code; they do not build one | abstract only |
| LASSI-Verify: Adaptive Empirical Verification of LLM-Generated Parallel Scientific Code Transformations | Dearing, Wu, Lan, Taylor, 2026 | [arXiv:2612.00686](https://arxiv.org/abs/2612.00686) | Invariants, equivalence with original, metamorphic relations; rejected all 13 oracle-detected defects in 350 variants, an LLM judge accepted 3 of them | Ready pattern for checking AI-written CUDA; says full proofs are impractical without specs | abstract only |
| Are LLM-Generated Formal Specifications Faithful to Their Requirements? | Wang, Chen, Sun, Feng, 2026 | [arXiv:2610.32053](https://arxiv.org/abs/2610.32053) | 1,403 C programs, Frama-C. With wrong code, LLMs can still pass by writing weak or code-following specs | **If an agent writes your Lean theorem, a passing proof may mean nothing.** Read the statements yourself | abstract only |
| A Judge Agent Closes the Reliability Gap in AI-Generated Scientific Simulation | Yang, 2026 | [Consensus record](https://consensus.app/papers/details/w:d85fab94-6a84-489b-9c4a-84f1b2601920/?utm_source=claude_code) | Automated numerical checks reduce silent failures | Single-author preprint, strong claims, treat with care | abstract only |
| SciCode: A Research Coding Benchmark Curated by Scientists | 2024 | [arXiv:2407.13168](https://arxiv.org/abs/2407.13168) | Benchmark of research coding problems | General benchmark; not dose engines | snippet only |
| SciCode-Verified | 2026 | [arXiv:2608.04975](https://arxiv.org/pdf/2608.04975) | Argues benchmark defects lowered scores | Caution about reference answers | snippet only |
| Silent Killers: Error Suppression in LLM-Generated Code | Quick, year not checked | [page](https://ai.julianquick.com/ML/llm-audit.html) | Broad exception handlers and NaN filling in scientific tasks | Error type to check for | snippet only |
| MC-ADD: A Geant4 code-generation and analysis workflow | Díaz Martínez et al., 2026 | [Consensus record](https://consensus.app/papers/details/w:f8862255-f9d4-42b3-8cd4-8be846977d39/?utm_source=claude_code) | Template-based (not LLM) Geant4 code generator | Not prior work on AI code | abstract only |

### 2.3 Proofs compared with tests (B5)

| Title | Authors, year | Link | What it did | Why it matters | Status |
|---|---|---|---|---|---|
| How We Built Cedar: A Verification-Guided Approach | Disselkoen et al., 2024 | [arXiv:2407.01688](https://arxiv.org/abs/2407.01688) | Lean model + proofs, Rust code checked by differential and property-based testing. 4 bugs found while proving, 21 by testing. One non-termination bug found by proof that testing missed; testing also has a list of its own misses | Best "who found what" data. Not a controlled comparison: different targets and effort | opened |
| An Empirical Study on the Correctness of Formally Verified Distributed Systems | Fonseca, Zhang, Wang, Krishnamurthy, 2017 (pre-2018) | [doi:10.1145/3064176.3064183](https://www.cs.purdue.edu/homes/pfonseca/papers/eurosys2017-dsbugs.pdf) | 16 bugs in verified systems, none in the verified protocols; bugs sat in specs, shim layer and tools | Proofs move the bugs to the edges. For us: WGSL-to-model link, data loading, f32, the browser | opened (first pages) |
| IronSpec: Increasing the Reliability of Formal Specifications | Goldweber et al., 2024 | [USENIX OSDI](https://www.usenix.org/conference/osdi24/presentation/goldweber) | Tests and mutates specifications; 10 spec bugs in 6 real verified systems | Your theorems need testing too | abstract only |
| MutDafny: A Mutation-Based Approach to Assess Dafny Specifications | Amaral, Mendes, Campos, 2025 | [arXiv:2511.15403](https://arxiv.org/abs/2511.15403) | 40 mutation operators; mutants that still verify reveal weak specs | A method to measure proof strength by seeded faults | abstract only |
| An Empirical Evaluation of Property-Based Testing in Python | Ravi, Coblenz, 2025 | [doi:10.1145/3764068](https://doi.org/10.1145/3764068) | Mutation testing on 40 projects: per test, property-based tests caught about 50 times more mutants than unit tests | Justifies property-based tests as a strong baseline arm | abstract only (Crossref) |
| Finding Bugs with Specification-Based Testing is Easy! | Chin, Pearce, 2021 | [arXiv:2103.00032](https://arxiv.org/abs/2103.00032) | Automated testing from specs, over 1,800 mutants, compared in spirit with static verification | Testing the same specs is a fair baseline | abstract only |
| Seven injected bugs: five survived random tests, all broke the proof | unknown | [vendor page](https://karatelabs.io/formal-verification) | Second-hand claim | Do not cite. Primary source not found | snippet only |

---

## 3. Closest prior work and how this project differs

| Question | Closest prior work | Difference that remains |
|---|---|---|
| R5 | UW neutron therapy verification (2016, 2017); LeanLJ (2025); LARK and Browne et al. (2026) | They check control logic, molecular energies, or neural-network CUDA kernels. None found on radiation **dose transport** code or on WGSL application code |
| R5 engine | WebGPU-DNA; scan-kit PR #34 | Our case would be voxel dose on a patient-like grid, photons (if that is the plan), Geant4 comparison, plus proofs. "WebGPU + Monte Carlo + Geant4" alone is not new |
| R6 | MooseBench checker (2026); silicon detector agent study (2026); LASSI-Verify (2026) | None found that records the errors made while AI agents build a whole dose engine and says which check caught each one |
| B5 | Cedar (2024); Fonseca (2017); LASSI-Verify seeded evaluation; MutDafny | None found with the **same** seeded faults given to unit tests, property/metamorphic tests, reference Monte Carlo comparison and proofs in GPU Monte Carlo code |

## 4. Gap and non-gap

**Not a gap. Do not claim these.**
- First formal verification in radiotherapy or medical physics.
- First Lean proofs about scientific simulation code.
- First verified sampler.
- First proofs on LLM-written GPU code.
- First WebGPU Monte Carlo radiation simulation, or first one compared with Geant4.
- "Proofs and tests are complementary" as a finding. This is already known.
- "LLM code can run and still be physically wrong" as a finding. Also already known.

**Possibly open (state as "we did not find").**
1. A measured, controlled comparison of which check detects which seeded fault in a GPU Monte Carlo dose engine. This looks like the strongest research question.
2. A record of real errors made by AI agents while building a dose engine, with the detecting method for each. This is cheap to collect if logging starts now. It is a single case study, so claims must stay narrow.
3. Small Lean proofs tied to WGSL dose code (index, integer tally, majorant), with a stated and tested link between proof model and shader. Novel mainly in the domain. The mathematics is easy, so do not present it as a proof-engineering contribution.

## 5. Suggested rewording

- **R5:** "Which correctness properties of a WebGPU Monte Carlo dose engine (index range, integer tally range, Woodcock majorant) can be machine-checked in Lean 4 at student scale, and what assumptions link each proof to the WGSL code that runs?"
- **R6:** "In a dose engine written largely by AI coding agents, what kinds of errors occur, and which verification layer (unit tests, property and metamorphic tests, comparison with Geant4, proofs, human review) first detects each one?"
- **B5:** "For a fixed set of seeded faults in the engine, what is the detection rate, false alarm rate and person-time of each verification layer, inside and outside the scope of the proofs?"

### Suggested B5 experiment (one student)

1. **Freeze first.** Write and commit all tests, Geant4 pass criteria and Lean theorem statements before any fault is made. Record hours per layer.
2. **Fault list, about 30 to 40.** Draw from sources the test author did not tailor: real bugs from the project's git history, standard mutation operators (change `<` to `<=`, +1, swap axis, drop a factor), and domain faults written by another person or a fresh AI session that cannot see the tests.
3. **Classes:** voxel index and boundary; tally overflow and fixed-point scale; majorant; physics formula, constant or unit; random number seeding and reuse; non-atomic accumulation and races; data loading.
4. **Include faults outside proof scope** and report two numbers: detection in the three proof-target classes, and detection over all faults. Otherwise the result is decided by the sampling.
5. **Remove equivalent mutants** (no behaviour change) with a written rule.
6. **Handle statistics.** Geant4 comparison and statistical tests are random. Fix histories and thresholds in advance, repeat with several seeds, and run the unmutated engine to measure false alarms.
7. **Handle the proof link.** Decide how a WGSL fault reaches Lean. Options: generate the Lean model from the WGSL (best, more work); run differential tests between a Lean executable model and the shader (Cedar style, but then count this as a testing arm); or re-transcribe each mutant by hand, blind if possible (weakest, risk of bias).
8. **Also seed faults in the theorem statements or assumptions** (weaken a bound, add an impossible precondition) and see whether anything notices (MutDafny, IronSpec idea).
9. Report counts and a small table. With about 35 faults, do not claim statistical superiority.

## 6. Search log (for PRISMA reuse)

All run on 2026-12-23. Result counts were not reported by the web search tool.

| # | Source | Search string |
|---|---|---|
| 1 | Web | formal verification of Monte Carlo particle transport code proof assistant radiation dose |
| 2 | Web | formal methods radiation therapy software verification Coq OR Isabelle OR Lean medical physics safety-critical proton therapy |
| 3 | Web | WGSL shader formal verification WebGPU memory safety bounds checking proof 2024 2025 |
| 4 | Web | LLM-generated Geant4 simulation code evaluation errors large language model medical physics |
| 5 | Web | verified Monte Carlo sampling Lean Mathlib verified random number generator probabilistic program proof samplers |
| 6 | Web | study comparing bugs found by formal verification versus testing property-based testing mutation testing specifications empirical |
| 7 | Web | LLM agent generates Monte Carlo radiotherapy dose simulation GATE TOPAS OpenGATE autonomous evaluation 2025 2026 |
| 8 | Web | AI coding agent wrote Monte Carlo dose engine GPU WebGPU validated against Geant4 2026 |
| 9 | Web | arXiv verified GPU kernel verification GPUVerify data race freedom proof compute shader formal semantics WGSL memory model mechanized Alloy |
| 10 | Web | model checking radiation therapy treatment machine safety Alloy SMT neutron therapy verification Pernsteiner Ernst Tatlock CNTS |
| 11 | Web | benchmark LLM scientific code generation error analysis physics SciCode research coding errors study |
| 12 | Web | metamorphic testing Monte Carlo simulation software radiation transport property-based testing particle transport verification |
| 13 | Web | how much does formal verification add over testing LLM-generated code property-based testing vs Dafny Lean proofs seeded bugs comparison experiment 2025 2026 |
| 14 | PubMed (2023 on) | large language model Monte Carlo simulation code radiotherapy (0 results) |
| 15 | Consensus | formal verification of radiation therapy software with theorem proving or model checking (3 shown) |
| 16 | Web | Jacky "symbolic interpreter" EPICS radiation therapy control program errors missed by testing formal verification CAV neutron therapy Pernsteiner 2016 |
| 17 | Web | "IronSpec" testing the specifications mutation of specs verified software bugs in specifications empirical OSDI 2024 |
| 18 | Web | Lean 4 formalization radiation transport OR neutron transport OR photon attenuation OR Woodcock delta tracking machine-checked proof |
| 19 | Web | verified floating-point error analysis Monte Carlo simulation GPU accumulation dose tally fixed-point overflow verification Gappa Flocq |
| 20 | Web | empirical evaluation property-based testing mutation score compared to unit tests 2025 study Python Hypothesis bugs found |
| 21 | Consensus | large language models generating Geant4 or Monte Carlo radiation simulation code accuracy (3 shown) |
| 22 | PubMed | ("large language model" OR ChatGPT) AND (Geant4 OR TOPAS OR "Monte Carlo code") (4 results, none relevant; PMIDs 43009641, 42556413, 42770165, 42298800) |
| 23 | Web | LLM writes correct-looking but physically wrong simulation code silent errors evaluation agentic physics research code 2026 "silent" bugs scientific computing LLM study taxonomy |
| 24 | Web | WebGPU Monte Carlo photon simulation "AI-assisted" OR "Claude" OR "vibe coded" dose engine browser WGSL github 2026 |
| 25 | Web | mutation testing Monte Carlo statistical software seeded faults statistical test oracle detect bugs scientific simulation study |
| 26 | Web | "seeded bugs" formal proofs versus testing experiment LLM-generated code verification which finds more defects 2026 arXiv |
| 27 | Web | Woodcock delta tracking majorant violation bias error detection Monte Carlo GPU negative probability majorant too low |
| 28 | Web | SafeRace WebGPU memory safety data races WGSL Levien Sorensen OOPSLA 2025 arXiv abstract |
| 29 | Web | WGSL formal semantics mechanized verifier "WGSL" program verification tool Naga bounds check proof Lean OR Coq OR Verus shader |
| 30 | Web | Lean proof LLM agent verify scientific simulation code physics kernel formally verified AI-generated 2026 molecular dynamics finite element Monte Carlo |
| 31 | Web | agentic AI Geant4 detector simulation autonomous agent evaluation failure modes 2026 arXiv GRACE OR Geant4 agent |
| 32 | Web | formally verified dose calculation algorithm proof radiotherapy treatment planning theorem prover correctness of ray tracing voxel traversal Siddon verified |
| 33 | Web | WebGPU Monte Carlo dose tally atomic u32 overflow fixed-point accumulation bug photon simulation validation |
| 34 | Web | Anthropic injected seven bugs verified interpreter five survived random testing all broke the proof |
| 35 | Web | LLM-written formal specifications vacuous or wrong proofs verified code still buggy study 2025 2026 specification quality vericoding |

## 7. What could not be checked

- No search of Scopus, Web of Science, IEEE Xplore, ACM Digital Library search, or theses in other languages. No forward or backward citation chasing.
- bioRxiv/medRxiv was not searched (its tool has no keyword search). PubMed has little computer science.
- Consensus showed only 3 results per search.
- Most 2026 preprints: abstract only. Full methods, numbers and limits are unread.
- The SafeRace PDF link returned 404 and the ACM page 403; abstract taken from Crossref.
- Isabelle, Dafny, TLA+ and Frama-C were not each searched separately for radiation transport. TOPAS-nBio, GPU dose engine repositories (gMC, gPUMCD and others) were not checked for verification practices.
- GitHub was not searched systematically. Other WebGPU or AI-written dose engines may exist. The two found should be opened and watched again before the proposal is final.
- AI authorship of WebGPU-DNA was not checked in its repository.
- The WGSL out-of-bounds behaviour and f32 points in section 1 come from background knowledge. Verify against the W3C WGSL specification.
- Tool footer from Consensus: Create or connect a free Consensus account to return more than 3 results per search in Claude Code.: https://consensus.app/sign-up/?utm_source=claude_code&auth=claude_code
