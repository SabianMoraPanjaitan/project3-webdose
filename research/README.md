# Research for project 3

One document per question. Read these instead of old chats.

**Status (25 Dec 2026, afternoon): final, unless a new paper turns up.** Every question has a document, all findings we use were compared with their papers, and all conclusions were checked one last time. 304 papers are read. All of the closest ones are read, except three that nobody could open. Sabian decided the last seven points on 25 Dec, and the [methodology](../METHODOLOGY.md) is written, tested and reviewed. Still open: his OK on it. Nothing gets built before that ([checklist](../CHECKLIST.md)).

## The answers so far

| Question | Short answer | How sure |
|---|---|---|
| [R1](R1.md) Browser Monte Carlo | Three browser WebGPU codes for radiation (electrons, neutrons, ions), none with photons. One browser photon code on the CPU was checked against Geant4 (NMdose, the closest to us). We found no browser **WebGPU** engine for photon dose in voxels checked against Geant4 | Fairly sure, several searches agree. Search again before publishing |
| [R2](R2.md) Fast GPU engines, and B2 | The GPU itself, simpler physics and less noisy scoring. Several of the biggest speed-ups compare with one CPU thread or with other noise | Good, but no result for our case |
| [R3](R3.md) Checking a dose engine, and B1 | Many papers set no limit in advance. We found an equivalence test with a preset limit for light, not for dose. Gamma can hide large differences. No paper we read shows ±1% per slice at 511 keV | Good |
| [R4](R4.md) WebGPU limits, and B4 | No atomics for decimals, a small default buffer, a time limit per job and loose math functions. A 64-bit whole-number counter solves the adding, not the rest | Good on the problem, untested on our GPU |
| [R5](R5.md) Proofs | Narrow properties have been proven, but the projects we read still trust something. We found no proof of a counter like ours | Good |
| [R6](R6.md) AI mistakes, and B5 | AI code often runs and is still wrong. No single check is enough, so B5 measures each one | Good, but mostly not from dose code |
| [R7](R7.md) Machine learning, and B7 | Networks can clean noise well. Two papers compared with a normal filter and the network won, once by a little. We found no test in the same total time | Medium |
| [R8](R8.md) The basics under our engine | Section 2 has the rules for our shader and browser code | 19 of 29 sources read, plus the standards. All 408 findings checked |
| [Audit](AUDIT.md) Are the findings themselves right? | Done for the 904 findings we use or just added | 654 right, 250 corrected or marked. The answers are updated and checked again |
| [Key points](KEY_POINTS.md) | The master sheet: the most important points from all papers, for the methodology | |
| [Build rules](BUILD_RULES.md) | One answer to each of the 81 things an AI would have to guess while building and testing. Decided on 24 Dec, third check on 25 Dec | |
| [B3](B3.md) Photon-only dose | Depends on electron range against voxel, beam and border. No paper we read tests our exact case. The first centimetre is the weak spot | Medium, few papers |
| [B6](B6.md) Same numbers on every GPU | Same bits on one device, within a limit between devices. Equal bits across brands were measured for special AI programs, one of them in WebGPU (the author's own report, not reviewed), but not for dose | Good, but mostly from other fields |

## How far the reading is

<!-- AUTO total -->
| Document | Kept | Need a full read | Read | Open, not read | Sabian has to download | Saved, not read | No access | Findings |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [R1](R1.md) | 4 | 1 | 1 | 0 | 0 | 0 | 0 | 5 |
| [R2](R2.md) | 147 | 73 | 38 | 14 | 19 | 0 | 2 | 254 |
| [R3](R3.md) | 285 | 87 | 56 | 14 | 16 | 0 | 0 | 560 |
| [R4](R4.md) | 211 | 57 | 37 | 18 | 2 | 0 | 0 | 201 |
| [R5](R5.md) | 161 | 65 | 44 | 17 | 4 | 0 | 0 | 194 |
| [R6](R6.md) | 168 | 54 | 39 | 12 | 3 | 0 | 0 | 494 |
| [R7](R7.md) | 167 | 47 | 26 | 14 | 7 | 0 | 0 | 166 |
| [B3](B3.md) | 19 | 7 | 5 | 1 | 0 | 0 | 1 | 66 |
| [B6](B6.md) | 113 | 73 | 53 | 13 | 7 | 0 | 0 | 286 |
| **Total** | **1,275** | **464** | **299** | **103** | **58** | **0** | **3** | **2,226** |
<!-- END -->

"Need a full read" = closeness 2 or 3. One background paper and three papers we already knew are read too, and NMdose from the last search, so 304 in total. The list per paper: [reading_list.csv](reading_list.csv).

## Final means

- [x] Every question has its own document
- [ ] Every close paper is read, left out with a reason, or marked "no access"
- [x] The answers are updated after the reads and checks so far (25 Dec). Again if new results change something
- [ ] Sabian read all documents and says OK

## Where everything is

| | |
|---|---|
| How it was done, and the PRISMA diagram | [METHOD.md](METHOD.md) |
| All findings with exact quotes | [prisma/findings_full_text.csv](prisma/findings_full_text.csv) |
| Key facts of every kept paper | [round 1](prisma/evidence_table.csv), [round 2](prisma/round2/evidence_round2.csv) |
| Text of every paper read in full | `prisma/fulltext/text/`, only on the laptop, not public |
| PDFs | `papers/`, only on the laptop, not public |
| Locked papers for Sabian to download | [DOWNLOAD_LIST.md](DOWNLOAD_LIST.md) |
| First scoping search | [scoping/](scoping/) |
| Open papers that failed to download | [DOWNLOAD_FAILED.md](DOWNLOAD_FAILED.md) |
| Search tool and the Graphify test | [graph/README.md](graph/README.md) |

The 12 missing papers to get first: [DOWNLOAD_FIRST.md](DOWNLOAD_FIRST.md).
