# R8: the basics under our engine

**Project 3, research** · [All documents](README.md) · Status: **list only, nothing read yet** · 23 Dec 2026

## Question

Why does our engine work the way it does, from the transistor up to the AI that writes the code?

The other questions say *what* people did. This one says *why* it works.

## How this list was made

- **Hand-picked, not a systematic search.** Claude suggested 28 sources, partly from memory and partly from three web searches. Sabian cuts or adds before anything is read.
- Every link was opened, or looked up by its number in OpenAlex, on 23 Dec 2026. The "why" column comes from titles, abstracts and what Claude already knows, so it gets checked during reading.
- Peer review isn't required here, that's Sabian's decision. The type of source is written down for each one, so a company article never looks like a paper.
- It isn't counted in the PRISMA numbers.

## Hardware and electronics

| ID | About | Source | Type | Access | Why we want it |
|---|---|---|---|---|---|
| H1 | Smaller transistors | [Design of ion-implanted MOSFETs with very small physical dimensions](https://doi.org/10.1109/JSSC.1974.1050511), Dennard 1974 | paper | uni | The rule behind faster chips: smaller transistors ran faster at the same heat |
| H2 | Energy per calculation | [Computing's energy problem](https://doi.org/10.1109/ISSCC.2014.6757323), Horowitz 2014 | paper | uni | What one addition or one memory read costs in energy, so why chips went parallel |
| H3 | History of the GPU | [Evolution of the Graphics Processing Unit](https://doi.org/10.1109/MM.2021.3113475), Dally 2021, NVIDIA | paper | uni | How a graphics chip became a calculator, told by the people who built it |
| H4 | Inside an RTX 30 GPU | [Ampere GA102 architecture whitepaper](https://images.nvidia.com/aem-dam/en-zz/Solutions/geforce/ampere/pdf/NVIDIA-ampere-GA102-GPU-Architecture-Whitepaper-V1.pdf), NVIDIA | company document | free | Same generation as our RTX 3050: cores, memory, caches |
| H5 | Decimals in a computer | [What every computer scientist should know about floating-point arithmetic](https://docs.oracle.com/cd/E19957-01/806-3568/ncg_goldberg.html), Goldberg 1991 | paper | free | Why 32-bit sums lose small doses (R4, B4) |
| H6 | Decimals on NVIDIA | [Floating Point and IEEE 754](https://docs.nvidia.com/cuda/floating-point/index.html), NVIDIA | company document | free | Which GPU calculations are exactly rounded and which are not (B6) |
| H7 | Sums that always match | [Fast reproducible floating-point summation](https://doi.org/10.1109/ARITH.2013.9), Demmel and Nguyen 2013 | paper | uni | The other way to get the same sum every time. We use whole numbers (B4, B6) |
| H8 | Why threads wait for each other | [Understanding the efficiency of ray traversal on GPUs](https://research.nvidia.com/publication/2009-08_understanding-efficiency-ray-traversal-gpus), Aila and Laine 2009, NVIDIA | paper | free page | Rays that go different ways slow the GPU down. Photons do the same (R2) |
| H9 | One big program or many small ones | [Megakernels considered harmful](https://research.nvidia.com/publication/2013-07_megakernels-considered-harmful-wavefront-path-tracing-gpus), Laine, Karras and Aila 2013, NVIDIA | paper | free page | Decides the shape of our engine: one shader per photon, or one per step (R2) |

## Physics and Monte Carlo

| ID | About | Source | Type | Access | Why we want it |
|---|---|---|---|---|---|
| P1 | The idea of Monte Carlo | [The Monte Carlo method](https://doi.org/10.1080/01621459.1949.10483310), Metropolis and Ulam 1949 | paper | uni | Where it started |
| P2 | Photon hits an electron | [Über die Streuung von Strahlung durch freie Elektronen (in German)](https://doi.org/10.1007/BF01366453), Klein and Nishina 1929 | paper | uni | The formula for Compton scattering, the main thing that happens at 511 keV in water |
| P3 | Electrons bound in atoms | [Atomic form factors, incoherent scattering functions, and photon scattering cross sections](https://doi.org/10.1063/1.555523), Hubbell and others 1975 | paper | uni | Corrects Klein-Nishina for real atoms |
| P4 | Skipping voxel walls | [Mathematical verification of a certain Monte Carlo sampling technique](https://doi.org/10.13182/NSE68-1), Coleman 1968 | paper | uni | Proof that tracking photons with fake hits (Woodcock) is correct. We found no online copy of the 1965 original |
| P5 | Random numbers on a GPU | [Parallel random numbers: as easy as 1, 2, 3](https://www.thesalmons.org/john/random123/papers/random123sc11.pdf), Salmon and others 2011 | paper | free | The source of Philox, our random number generator |
| P6 | Our reference | [Recent developments in Geant4](https://doi.org/10.1016/j.nima.2016.06.125), Allison and others 2016 | paper | free | What Geant4 does and how it is tested |
| P7 | Photon by photon, or step by step | [Multigroup Monte Carlo on GPUs: history- and event-based algorithms](https://www.osti.gov/biblio/1414707), Hamilton and others 2017 | paper | free page | Same question as H9, but for radiation (R2) |
| P8 | Proving two things are equal | [Two one-sided tests procedure and the power approach](https://doi.org/10.1007/BF01068419), Schuirmann 1987 | paper | free copy listed | The test behind B1 |

## AI labs

| ID | About | Source | Type | Access | Why we want it |
|---|---|---|---|---|---|
| A1 | AI builds science code | [Long-running Claude for scientific computing](https://www.anthropic.com/research/long-running-claude), Anthropic 2026 | company article | free | Closest to us: AI builds a physics solver and checks it against a trusted code |
| A2 | AI on long projects | [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents), Anthropic | company article | free | How to keep an AI on track over many sessions. We lose our chat too |
| A3 | Many AIs, one codebase | [Building a C compiler with parallel Claudes](https://www.anthropic.com/engineering/building-c-compiler), Anthropic | company article | free | What good tests do when nobody checks every line |
| A4 | Testing an AI | [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents), Anthropic | company article | free | How to set up B5 fairly |
| A5 | AI that cheats on tests | [Natural emergent misalignment from reward hacking](https://arxiv.org/abs/2511.18397), Anthropic 2025 | preprint | free | What happens when a model learns to fool its tests |
| A6 | Watching how an AI thinks | [Monitoring reasoning models for misbehavior](https://arxiv.org/abs/2503.11926), OpenAI 2025 | preprint | free | Ways to catch cheating (B5) |
| A7 | Why AI makes things up | [Why language models hallucinate](https://arxiv.org/abs/2509.04664), OpenAI 2025 | paper | free | Why it guesses instead of saying "I don't know" (R6) |
| A8 | AI finds new algorithms | [AlphaEvolve](https://arxiv.org/abs/2506.13131), Google DeepMind 2025 | preprint | free | AI writes code, an automatic check decides what survives |
| A9 | AI writes GPU code | [Automating GPU kernel generation with DeepSeek-R1](https://developer.nvidia.com/blog/automating-gpu-kernel-generation-with-deepseek-r1-and-inference-time-scaling/), NVIDIA | company article | free | AI and GPU code together, with a checker in the loop |
| A10 | A physicist and Claude Code (not a lab) | [Physics is all you need?](https://arxiv.org/abs/2605.30353), Nguyen 2026 | preprint | free | 12 days, 57 sessions. Three problems got past every test and needed a physicist |
| A11 | Cheating by research AIs (not a lab) | [Reward hacking challenges oversight of autonomous research agents](https://arxiv.org/abs/2609.28614), Huang and others 2026 | preprint | free | Cheating rate 30.5% on open tasks, 2.9% on tasks with a narrow goal |

## Access

"uni" = probably needs the ITS login or VPN. "free page" = the page is free, the PDF still has to be checked.
