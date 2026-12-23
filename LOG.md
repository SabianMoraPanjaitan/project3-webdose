# Project 3 log

What happened and what we decided, newest at the bottom. **Rule (Sabian's order, 23 Dec 2026): document everything, more than seems needed. Every step, test, result, decision and mistake goes into a file when it happens, also things that failed. Then a small commit and a push. If it's only in the chat, it isn't done.**

| Where | What's in it |
|---|---|
| `project3.md` | Goal, versions, research questions |
| `CHECKLIST.md` | What's done and what's next |
| `research/README.md` | Status of the research, one document per question |
| `B1_TEST.md`, `B1_RESULTS.md` | The locked B1 test and its results |
| `AI_MISTAKES.md` | Mistakes AI made, for B5 |
| `LOG.md` | This file: decisions and dates |

## 22 Dec 2026

- Geant4 11.4.3 installed in WSL Ubuntu. Each project gets its own folder.
- Project 3 = the AI project: use AI to build something hard and prove that it works.
- Only subscriptions, no API keys.

## 23 Dec 2026

**Research**
- Scoping search done (`research/scoping/`). Research questions rewritten after an outside AI review and fixed.
- Limits confirmed by Sabian: ±1% (B1), ±2% (B3), ±0.5% (B6), about 60 planted bugs (B5).
- Round 1: 1,889 papers screened, 817 stay. Sabian chose wide rules ("we need every information").
- Round 2 for B6, plus references of our top papers: 1,429 screened, 458 stay.
- 40 papers read in full, 357 findings saved with the exact place in the paper.
- Sabian doesn't check the 106 dropped papers himself. Claude Opus did, and none should have stayed. The paper has to say that no human checked them.

**Plan**
- Order after B1: B4, B2, B6, B3, B5, B7.
- Sabian pushes to GitHub himself. (Changed later the same day: Claude commits and pushes regularly.)

**Geant4 (B1)**
- Two outside AI reviews of the B1 plan, each claim checked at the source.
- Table rule changed before locking: a limit per table failed for photoelectric because of Geant4's own jumps, so the main limit is on both together. Reason is in `B1_TEST.md`.
- B1 test locked (tag `b1-locked`, commit `a39a464`).
- First start of the batch script crashed before any run (`set -u`). Fixed in `ee87c49`.
- 10 final Geant4 runs done, all checks passed. Results in `B1_RESULTS.md`.

**Decided at the end of the day**
- No building until the research is final and written down, one document per question.
- **Fixed order: research final -> methodology final -> build.** The methodology (`METHODOLOGY.md`) holds every engine step with the paper it comes from and how we check it. Sabian approves it and it gets locked before any engine code. His words: "building it is easy when we have all of our research and a fixed methodology".

**Research written down**
- Nine documents (R1 to R7, B3, B6), plus `research/README.md`, `METHOD.md`, the PRISMA diagram and `DOWNLOAD_LIST.md`.
- Scripts: `build_docs.py` (tables and citations), `make_prisma.py` (diagram), `check_docs.py` (links, quotes, numbers). Check result: all 357 quotes found in the papers, no broken links inside the project. Web links were not opened.
- Corrected count: 462 close papers, 36 read, 426 not. The 43 and 419 from earlier in the day were wrong.
- Every cited sentence was read next to its saved finding. About 20 were changed, because they said more than the source or were unclear.
- Weakest documents: R7 (three papers read) and B6 (new papers known from abstracts only).
- Still open, Sabian decides: read the remaining 426 papers, starting with the 24 most important.

**Searching tool: Graphify or Spanner code graph**
- Sabian's idea: set one up before reading more papers. Spanner's tool is made for code and needs paid Google Cloud or Docker, so it can't help with papers. Graphify 0.9.132 installed (`uv tool install "graphifyy[pdf]"`), without its automatic hooks.
- Built a graph from our own findings without AI calls: 1,690 nodes, 3,836 links.
- Tested on seven questions with 37 known right findings: Graphify 14 or 24, grep 30, our own small `find.py` 23 with the least text. **Graphify didn't save tokens here**, so `find.py` is for searching and Graphify stays as a map. Numbers and limits: `research/graph/README.md`.

**Reading the most important papers**
- 20 open papers tried by script. 12 arrived, 1 of those is only a protocol file (S48) and 1 a self-published note (S78).
- 8 didn't: 2-S382, 2-S1118, 2-S31 and 2-S71 are blocked for scripts (error 403), also at university archives where we tried one. 2-S1052 is blocked at ACM and ETH's archive gave an error page. 1-317, 1-1448 and 1-1456 had server errors or limits. We didn't try to get around any block.
- Mistake: Claude first counted 13, because ETH's error page was saved as a PDF. Found by the text converter. The file was deleted.
- Four Claude Sonnet readers started on the 12 (batches H01 to H04).

**GitHub**
- New rule from Sabian: log everything and push often.
- `publish.py` copies only a fixed list of files into the public repo, leaves out lines about private plans, and stops when it finds private words. Its first run stopped on "risk-intelligent" (false alarm, pattern fixed).
- First push of the research: Geant4 results, documents, log (`18fcb2b`, `24adec9`, `f906bac`), plus the tag `b1-locked`.

**Result of the reading**
- 12 papers read in full, 85 new findings (F358 to F442). Every quote was checked against the text by script, and Claude Opus read all 85. Total: 52 papers, 442 findings, 48 of 462 close papers done.
- **Changed answer (R6):** AI reviewers named 36 to 49 of 67 known mistakes in one study. Before, we wrote that AI review catches little, based on one other study. Now it says mixed, and that every claim needs a run.
- B6 now rests on full reads: same bits only on the same device, and nobody measured the effect on dose.
- New for the methodology: a count-ones test, an order test (+L, -L, tiny), hidden checks the coding AI never sees, one fixed energy unit, nothing that tunes itself during tests, and matching on measured noise.
- Possible risk: adding through atomics was about 100 times slower than the fastest way in one test. We have to time the case where many photons hit the same voxels.
- 12 of the 24 most important papers are left. They're at the top of `research/DOWNLOAD_LIST.md`.

**Decided: AI reads everything, then the methodology**
- AI reads all 462 close papers in full (48 done). Sabian doesn't read them himself. The paper has to say that the full reading was done by AI, with quotes checked by script.
- After that comes the methodology, as detailed and documented as possible (`METHODOLOGY.md`). Sabian approves it before anything gets built.
- First step: Sabian downloads the 12 most important papers that scripts couldn't get. The other 63 in `research/DOWNLOAD_LIST.md` are still needed too.

**Downloads and stand-ins**
- Sabian saved 10 of the 12 PDFs. The title page of each was checked: 9 are right. `2-S31.pdf` is another paper with a similar title (Bit-Identical Medical Deep Learning), so it doesn't count.
- No access: GMMC-IR (1-81) and KERMA for BNCT (1-490). Sci-Hub isn't used. Stand-ins were searched in OpenAlex, only at ScienceDirect and Springer for the KERMA one.
- GMMC-IR: 1-320 is the main stand-in (GPU, event-based, checked against Geant4), 1-313 the earlier paper by the same first author. Both were graded 1 from the title only. Their abstracts are on Springer's page, so both are now 2. That makes 464 close papers instead of 462.
- KERMA for BNCT: only a partial stand-in, 1-40 (irtGPUMCD, already on the list). We found no other paper with the same question about skin. Two kerma papers are already read in full (2019, 2020).
- Open gap for ScienceDirect: when photon-only dose is good enough at 511 keV to 1 MeV, by voxel size and depth (B3). First to get there: 1-40, then 1-501 (only its title is known).
- Sabian saved both stand-ins: 1-320 and 1-40 (saved as `irtGPUMCD.pdf`, renamed to `1-40.pdf`). Titles checked. 11 papers are now saved but not read.
- 2-S31 (bit-identical machine learning): SSRN says it's under review or removed. No copy found elsewhere with one web search, OpenAlex, Zenodo and arXiv (the arXiv search may not have worked). SSRN also lists a second version, 10.2139/ssrn.7689720, still to try.
- Crossref does have its abstract. It claims the same bits on NVIDIA and AMD with its own math functions, so B6 now mentions that as a claim, from the abstract only.
- No access: 1-215 (noise and GPU dose calculation, 2026). We only know its title. The Monaco paper on noise and voxel size (2020) is read in full and covers part of the topic.
- Sabian also saved 1-226 (noise and gamma analysis) and 1-1864 (real-time 3D dose with neural networks). Titles checked. 13 papers are now saved but not read.

**New question: R8, the basics under our engine**
- Sabian's idea: read the core sources too, on hardware and electronics, and from Anthropic, OpenAI, Google DeepMind and NVIDIA.
- Decided by Sabian: sources for this project don't have to be peer reviewed. We write down the type of each source instead.
- List of 28 hand-picked sources in `research/R8_LIST.md` (9 hardware, 8 physics, 11 AI). Not read yet, waiting for Sabian to cut or add.
- Mistake caught: one link Claude gave from memory (Attix 1979 on kerma) pointed to a different paper. It was left out.

**Big reading round, 23 to 25 December**
- Reason: Sabian's Claude limit can be reset once, before 25 December 15:00, so tokens used before then cost nothing extra. As much research as possible gets read before that.
- Order, decided by Sabian: closeness 3 first, then R3, R4, B6 and R2, because the first version of the engine depends on them. R7 last.
- Reading is done by Claude Sonnet agents with the same instructions as before (`prisma/fulltext/instructions.md`). Every quote and number is checked by script.
- `get_open.py` downloads the open papers. It checks the title of every file, because `2-S31.pdf` turned out to be a different paper. What it couldn't get is in `open_downloads.csv`.
- Batches I01 to I04 and J01 to J03 read: 21 papers, 165 new findings (F443 to F607). All quotes passed. The answers in R1 to R7, B3 and B6 are **not updated yet** with these.
- Bug in `get_open.py`, found on the first run: this `pdftotext` can't read a PDF from memory, so every PDF looked empty. Fixed, and tested on a right and a wrong paper.
- 1-208 is the same report as 1-1874 (RECORDS), so it's out as a duplicate.
- Batches J04, J05, J06, J08 and J09 are in too. J07 and J11 were still being read when the 5-hour limit was almost used up (23 Dec, about 19:06).
- J07 is in as well.
- J11 is in as well. Nothing is half finished.
- **To continue:** `python batch.py J 4 75000 R7` for the next batches. Each batch goes to one Sonnet agent.
- Sabian asked whether the findings were documented. The findings were, but the conclusions were only in the chat. Now they're in `research/KEY_POINTS.md`. From now on that page gets updated with every reading round.

**Start here after the limit resets (written 23 Dec, evening)**
1. Waiting to be read: 165 downloaded papers (R3 4, R4 16, B6 42, R2 23, B3 2, R5 33, R6 24, R7 21).
2. In `research/`: `python batch.py J 4 75000 R7` makes four batches. One Sonnet agent per batch, with `prisma/fulltext/instructions.md`. Leave out R7 until the rest is read.
3. When an agent is done: `python merge.py J12` (the batch name), then `build_docs.py`, `make_prisma.py`, `check_docs.py`, `publish.py`, `commit.sh`. Then send Sabian the push command.
4. After every round: new conclusions go into `research/KEY_POINTS.md`.
5. When a question is fully read: update its answer. First R3, R4, B6 and R2.
6. R8 (`research/R8_LIST.md`, 28 sources) isn't read yet, and Sabian hasn't said if the list is final.
7. When the sweep ends: add the top 10 or so key points from the first 52 papers to `research/KEY_POINTS.md`, each linked to its finding (Sabian's idea). At least: the 128 MiB buffer limit, the 71.7% float32 tally bug, the Philox known answers, and the 94.2% mass-balance miss. That page then becomes the one master sheet for the methodology.
8. After that: `METHODOLOGY.md`, approved by Sabian, and only then the engine.

- 120 open papers failed to download. They're in `research/DOWNLOAD_FAILED.md` with the reason.
- Cost, for planning: about 64 papers took a quarter of one 5-hour limit.
- **Rule from Sabian: every push goes through him.** Claude copies and commits, then sends the command. Claude had pushed tonight's commits itself, because it read "rajin git push" as its own job.
- The push rule is now a must in `README.md` and `project3.md`.
