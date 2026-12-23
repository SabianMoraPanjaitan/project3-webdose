# Research for project 3

One document per question. Read these instead of old chats.

**Status (23 Dec 2026): NOT FINAL.** Every question has a written document, but most close papers still need a full read. Nothing gets built until this is final ([checklist](../CHECKLIST.md)).

## The answers so far

| Question | Short answer | How sure |
|---|---|---|
| [R1](R1.md) Browser Monte Carlo | One browser WebGPU code (electrons, DNA scale). We found none for photon dose in voxels checked against Geant4 | Fairly sure, search again before publishing |
| [R2](R2.md) Fast GPU engines, and B2 | Many photons at once, no electrons, 32-bit numbers. Big speed-ups usually compare with one CPU thread | Medium |
| [R3](R3.md) Checking a dose engine, and B1 | Most set no limit in advance. An equivalence test with a locked limit is stronger | Good |
| [R4](R4.md) WebGPU limits, and B4 | Adding dose in 32-bit decimals can be very wrong. Count whole units in 64-bit instead | Good on the problem, untested on our GPU |
| [R5](R5.md) Proofs | Small parts can be proven. Everybody still trusts something between proof and hardware | Medium |
| [R6](R6.md) AI mistakes, and B5 | AI code runs but often has wrong physics. Comparing every value with a reference caught the most. AI reviewers help, but need a run to confirm | Medium |
| [R7](R7.md) Machine learning, and B7 | Three papers read, none compared with a normal filter | **Weak, too few papers read** |
| [R8](R8_LIST.md) The basics under our engine | List only, nothing read yet | None yet |
| [Key points](KEY_POINTS.md) | The master sheet: the most important points from all papers, for the methodology | |
| [B3](B3.md) Photon-only dose | Depends on electron range against voxel, beam and surface | Medium |
| [B6](B6.md) Same numbers on every GPU | Same bits on one device, only "within a limit" across devices. Nobody measured it for dose | Medium, but mostly from other fields |

## How far the reading is

<!-- AUTO total -->
| Document | Kept | Need a full read | Read | Open, not read | Sabian has to download | Saved, not read | No access | Findings |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [R1](R1.md) | 4 | 1 | 1 | 0 | 0 | 0 | 0 | 4 |
| [R2](R2.md) | 147 | 73 | 32 | 19 | 20 | 0 | 2 | 216 |
| [R3](R3.md) | 285 | 87 | 47 | 21 | 18 | 0 | 0 | 440 |
| [R4](R4.md) | 211 | 57 | 36 | 19 | 2 | 0 | 0 | 188 |
| [R5](R5.md) | 161 | 65 | 44 | 17 | 4 | 0 | 0 | 179 |
| [R6](R6.md) | 168 | 54 | 37 | 14 | 3 | 0 | 0 | 457 |
| [R7](R7.md) | 167 | 47 | 26 | 14 | 7 | 0 | 0 | 166 |
| [B3](B3.md) | 19 | 7 | 4 | 2 | 0 | 0 | 1 | 47 |
| [B6](B6.md) | 113 | 73 | 52 | 14 | 7 | 0 | 0 | 276 |
| **Total** | **1,275** | **464** | **279** | **120** | **61** | **0** | **3** | **1,973** |
<!-- END -->

"Need a full read" = closeness 2 or 3. One background paper and three papers we already knew are read too, so 52 in total. The list per paper: [reading_list.csv](reading_list.csv).

## Final means

- [x] Every question has its own document
- [ ] Every close paper is read, left out with a reason, or marked "no access"
- [ ] The answers are updated after those reads
- [ ] Sabian read all documents and says OK

## Where everything is

| | |
|---|---|
| How it was done, and the PRISMA diagram | [METHOD.md](METHOD.md) |
| All findings with exact quotes | [prisma/findings_full_text.csv](prisma/findings_full_text.csv) |
| Key facts of every kept paper | [round 1](prisma/evidence_table.csv), [round 2](prisma/round2/evidence_round2.csv) |
| Text of every paper read in full | [prisma/fulltext/text/](prisma/fulltext/text/) |
| PDFs | [papers/](papers/) |
| Locked papers for Sabian to download | [DOWNLOAD_LIST.md](DOWNLOAD_LIST.md) |
| First scoping search | [scoping/](scoping/) |
| Open papers that failed to download | [DOWNLOAD_FAILED.md](DOWNLOAD_FAILED.md) |
| Search tool and the Graphify test | [graph/README.md](graph/README.md) |
