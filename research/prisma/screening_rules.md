# Screening rules

Written on 23 Dec 2026 before any screening, and approved by Sabian the same day. Any later change gets a date and a reason at the bottom.

This is a scoping review (PRISMA-ScR), because the questions ask "what exists", not "which treatment works better".

## Keep a record if it passes all of these

1. Published 2018 or later. Older papers can still be cited as background, but they don't count in the PRISMA numbers.
2. Has at least an abstract in English.
3. Is a paper, preprint, conference paper, thesis, or software with documentation.
4. Fits at least one question below.

| | Keep if it is about | Drop if |
|---|---|---|
| R1 | Radiation Monte Carlo that computes on the user's own device in a browser, or in WebGPU | Only the web page is in the browser and a server does the work (count these separately) |
| R2 | A GPU Monte Carlo code that gives radiation dose, any particle | GPU code with no dose or radiation transport |
| R3 | How a Monte Carlo dose engine or Geant4 itself was validated: tests, reference code, limits, reporting rules, or how noise affects comparing two doses | Only uses a finished engine for a clinical study |
| B3 | When photon-only dose (kerma, local electron deposit) is or isn't good enough compared with tracking electrons | Kerma used only as a unit or quantity, with no such comparison |
| R4 | WebGPU used or measured for computing, or number precision in Monte Carlo transport | WebGPU only for graphics or games |
| B6 | Whether the same GPU or parallel code gives the same numbers on other GPUs, drivers, compilers or browsers, or when the work is split differently; how to make such sums repeatable | Only compares speed across hardware, or only training AI models with no numbers on differences |
| R5 | Formal proof or checking of radiation, medical device, GPU or numerical code | Hardware chip verification, or proof tools with no such code |
| R6 | AI writing or running science or simulation code, with some check of the result | AI for general software, or chat and teaching only |
| R7 | Machine learning that denoises, replaces or speeds up Monte Carlo radiation dose | "Monte Carlo dropout" with no Monte Carlo dose, or planning AI with no Monte Carlo |

## How the screening runs

1. Two AI agents screen every title and abstract separately, without seeing each other's answers.
2. Each answer is keep, drop or unsure, with the question and a short reason.
3. If they disagree or one is unsure, it goes to Sabian.
4. Sabian also checks a random 10% of the ones both agents dropped.
5. Report how often the two agents agreed, and say clearly in the paper that AI did the first screening.

## Known limits

- Databases: OpenAlex and PubMed. Scopus, Web of Science and IEEE Xplore were not searched directly.
- Extra sources from the scoping search (GitHub, slides, project pages) are counted as "other sources".
- Papers we can only read as abstracts stay in and are labelled "abstract only".

## Changes

- 23 Dec 2026, before screening: added searches R3b and B3. The first searches found only 9 of 15 papers we already knew mattered. With these two it's 13 of 15. The other 2 (GPU Monte Carlo review 10.1088/1361-6560/adfda7 and MCX Cloud 10.1117/1.JBO.27.8.083008) go in as "other sources".
- 23 Dec 2026, before screening: added the B3 row and widened the R3 row to match those searches.
- Screeners see the first 1,400 characters of each abstract. If there is no abstract and the title isn't clearly off topic, the answer is "unsure".
- 23 Dec 2026, after screening: Sabian decided to keep the wide rules ("we need every information"). The keep/drop table did not change. What changed is how unsettled papers are handled: instead of Sabian deciding each of the 290, a paper stays if at least one screener said keep or unsure. It is only dropped if both screeners dropped it, or if it fails rule 2 (English abstract) or rule 3 (record type). Papers that neither screener clearly wanted are marked "background". This was decided after seeing the results, so the paper must say so.
- 23 Dec 2026: screening result: 1,889 screened, same answer from both screeners 91.2%, kappa 0.84. Both screeners were the same AI model (Sonnet), so they may share blind spots. The random 10% check of double-dropped papers (106, `drop_check_10pct.csv`) is still to be done by Sabian.
- 23 Dec 2026, second round, before screening it: added the B6 row and four B6 searches, plus the references (2018 or later) of the papers we read in full and the papers that cite them. Reason: round 1 had no search for B6, and missed gPET, MCGPU-PET and MC-GPU. Same two-screener method, counted separately as round 2. Script: `round2/search2.py`.
- 23 Dec 2026: Sabian won't do the 10% check of double-dropped papers. A different AI model (Claude Opus) looked at it instead. It read all 106 titles, and the abstracts of the 11 it doubted, and found none that should have stayed. So no human checked the dropped papers, and the paper must say so.
- 23 Dec 2026, round 2 result: 1,429 new papers screened, same answer from both screeners 91.0%, kappa 0.80. 971 dropped by both, 458 stay. Same rule as round 1: a paper stays if at least one screener said keep or unsure.
