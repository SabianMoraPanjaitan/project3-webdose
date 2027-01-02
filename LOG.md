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

**Old start list (23 Dec, evening). Steps 1 to 4 and 7 are done, step 5 except R1. Use the newest list at the bottom**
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

**Reading round, 23 December, from 21:45**
- S16 (AlphaFold 3 on different hardware, about 74,000 words) is only **partly** read: main text, key methods and checks. Skimmed: supplementary tables, the sensitivity analysis and follow-ups 13 to 21. Not read: exploratory analyses, follow-ups 1 to 12, center guides, reporting rules and the campaign simulation.
- Ten of the R4 papers (685, 687, 693, 695, 698, 700, 809, 956, 958, 972) are by one author, Tseng. They count as one source, not as ten that agree with each other. The numbers in 685 can't be checked.
- S57 (Granum) doesn't say that AI wrote its code, only that AI operates the program. So it can't be cited as an example of checking AI-written physics.
- For KEY_POINTS.md: S405 and S709 (averages and gamma hide local differences), 934 (same WGSL function, different bits on Apple's Metal), 943 (right in Chrome, wrong in Safari), 866 (WGSL only guarantees sin and cos to about 5e-4), 693 (32-bit result with the wrong sign, hidden by symmetric tests), 685 (two-number trick silently falls back to 32-bit), 880 (Firefox lost the GPU and work was skipped), S11 (same bits on CPU and GPU cost 5.6 to 41.4 times the speed), S127 (whole-number sums and shipped tables gave the same bits on H100 and CPU), S16 (recompiling alone changed results).
- For KEY_POINTS.md, from J16: S125 (the same fault every time still passes a repeat test), S15 (reproducible isn't the same as correct; combined multiply-add and functions like sin and log differ between devices), S110 (what they fixed to get the same bits, but equality across hardware is only claimed). None of these seven papers measured equal bits across GPU brands. That fits our B6 limits: same bits on one device, 0.5% between devices.
- For KEY_POINTS.md, from J18, J19 and J22: S208 and S356 (whole-number sums only give the same bits if the numbers going in are already the same), S311 (shader compilers got `floor`, `round`, `fract` and squaring wrong; WebGPU not tested), S327 (67 silent CUDA compiler bugs), S351 (GPU random numbers differed between brands, so we use our own Philox), S22 and S18 (exact sums cost 1.8 to 32 times), S24 (32-bit within 0.004% of 64-bit, but only for a total), S359 (stopping at the first difference hides other bugs), S98 (a fixed seed wasn't enough, 32-bit still differed in up to 30.08% of examples).
- For KEY_POINTS.md, from J20, J21 and J26: S38 (three GPUs made the same decisions with strict 32-bit), S39 (a hidden lower-precision fallback), S45 (correctly rounded functions were 4 to 5 times slower on a GPU with weak 64-bit), S69 (AI-written physics code: a finer mesh without a smaller time step gave smooth but wrong curves), S95 (same bits on CPU and one GPU needed three things: no combined multiply-add, no flushing of tiny numbers to zero, no GPU sine or cosine), S90 (whole numbers matched the CPU, decimal sums didn't), 508 (electrons matter up to 2 to 3 mm from Yb-169, Ir-192 and Cs-137 sources in water, and 6 to 7 mm for Co-60; important for B3). S602 only repeats the 7 mm from another paper, so don't cite it as a test.
- For KEY_POINTS.md, from J25: S887 (difference divided by its noise, per bin, as an extra check for B1; one step at a time was faster mainly because each program needed fewer registers, but for neutrons), S861 (point sources agreed well while borders between materials were off by 13 to 15%), S854 and S860 (speed-ups against one CPU thread, or with other physics and noise. B2 has to say exactly what it compares).
- For KEY_POINTS.md, from J24: S806 (32-bit rounding let photons leak through borders; zero dose in a vacuum layer is a cheap test for that), S1417 (Philox is among the fastest random number generators on a GPU), S432 (speed-ups from different papers can't be compared), S460 and S845 (50 times and 1500 to 2000 times faster, but with a trick that lowers noise, or against one CPU core).
- For KEY_POINTS.md, from J23: 65 (photon-only engine against other codes: mostly below 0.25%, 3% at one slanted angle), S288 (one step at a time about 6 times faster than one photon at a time on a GPU, for neutrons; with 320 the second source for this, so B2 must compare both), 27 (Philox with one key per photon and step, same idea as ours), S289 (only write dose when a photon leaves a voxel), 55 (32 CPU threads came close to the GPU), 44 (full physics gave only 2.5 to 4.6 times).
- For KEY_POINTS.md, from J27 and J32: 1053 (safe memory proven for 74% of GPU programs, same result for only 14%), 1110 (overflow checks, a list of what is NOT claimed, and bit-exact test vectors: copy these), 1090 (reading outside a table can go unnoticed), S328 (a proof can't catch a wrong specification), S352 ("equal" there means exact math, without rounding, so B6 still has to be measured). None of the seven J27 papers proves a counter with two atomics and a carry. We have to model that ourselves in Lean.
- S1061 (Exo-GPU) is only **partly** read: most of its formal semantics and the appendices were skipped. S1067: appendices after B skipped.
- For KEY_POINTS.md, from J29: S1142 (a Lean proof of an atomic counter, the closest one to our B4, but without carry or overflow), S1078 (GPU programs with proven safety still gave wrong answers), S1067 (its proven race-free way of programming doesn't allow shared atomics, which our dose needs), S1074 (race checkers miss code that didn't run).
- For KEY_POINTS.md, from J31: S1232 (five believable bugs all passed a mesh study, only independent checks caught them; good for B5), S1354 (WebGPU work must not wait for another workgroup, so no spin locks around our dose counter), S1369 (a test that passed for the wrong reason). No proof of a counter with two atomics and a carry here either.
- Partly read: 1115 (most proof sketches in the appendix skipped), 1117 (parts of the appendix), S1079 (appendices A, C, D and part of B), S1086 (most appendices), S1141 (appendix A skimmed).
- For KEY_POINTS.md, from J28 and J30: 1121 (two of 100 AI-written GPU programs did nothing at all and still passed the tests with a tolerance), S1141 (its prover refuses any program that uses the value an atomic gives back, and our carry needs exactly that), S1182 (a formal check found 2 bugs after 13,000 passing tests), 1159 and S1144 (tools that prove rounding limits, but not for loops or `log`), S1086 (32-bit proofs in Lean assume no infinities or NaN).
- **B4:** in all 33 R5 papers read tonight we found no proof of a counter with two atomics and a carry. The proof has to be our own.
- For KEY_POINTS.md, from J39: S1315 (an AI agent ended with a model that ran but was wrong on 21 of 38 hard tasks), S60 (limit for the translated physics code taken from the spread between 22 builds of the original).
- For KEY_POINTS.md, from J37: S1235 (a check on whether numbers trace back to their source caught 49 of 49 that didn't match, but 0 of 25 that were made up consistently; an AI reviewer caught 30% of code mistakes and flagged 16% of correct code), S1309 (AI-written simulations often ran but gave wrong statistics; a second set of settings showed hidden errors; "no significant difference" counted there as agreement, our test is stricter), S1229 (an AI judge approved 10 of 10 cases, 2 of them had crashed).
- Partly read: S1164 (appendix D skimmed, most of appendix C not read), S1157 (code listings, agent logs and example lists skipped).
- For KEY_POINTS.md, from J34 and J36: S1164 (checks written by the same AI passed wrong work, because code and test shared one wrong rule; so our expected values have to come from outside, like Geant4, formulas and published test values), S1157 (the best agent ran 92.2% of its programs but only 32.4% were right; it sometimes made up data or used an easier method), 1696 (set expected values by hand, not by the AI), S1089 (a checked Lean proof doesn't show that the physics is right).
- For KEY_POINTS.md, from J35: S1163 (each test has to pass the right code and fail code that is known to be wrong; same rule for our B5), S1215 (69% of AI-translated parallel programs compiled, only 33% were right). Some table entries in the appendices of S1162 and S1163 weren't read.
- For KEY_POINTS.md, from J33: 1638 (expected values taken from the buggy solver itself let the bug pass), 1619 (tests written without seeing the code; copy that), 1497 (AI makes up constants when it isn't given them, so every constant in our engine needs a source), 1490 (a silent fallback hid errors), 1488 (AI-written tests that test no science), 1427 (a default setting left as it was gave complete-looking but unreliable results), 1440 (AI reviewers raise many false alarms).
- S1416 is partly read: chapter 1 before 1.4 not read, 5.1 to 5.3 skimmed, appendix partly.
- For KEY_POINTS.md, from J43: S1416 (raw dose 81.6%, a normal filter 80.5%, the network 83.2%, in 2D at 3%/3 mm: a small gain; its noisy inputs were parts of the low-noise reference, so their noise is linked). **R7.md now says that no paper compared with a normal filter. That has to change.**
- S123 (speeding up biology models with Claude) is partly read: main text, methods, limits and the protocol. The sections per model (S1 to S8) were only searched, S9 partly skimmed.
- For KEY_POINTS.md, from J38: S123 (a fast version passed its test and still had a fault; an overflow silently damaged results; the authors loosened some pass limits after failures. Ours are locked before the test, and that stays).
- 72 (DoseRAD2026) is partly read: tasks 2 to 4 were only searched for keywords.
- For KEY_POINTS.md, from J42: 74 (MCDNet: 76 times fewer photons, but only about 6 times less waiting time, and only gamma as a check), 75 (good test design for B7: test cases from other animals, a low-noise reference, and a check if the error is within the noise), 72 (a challenge that scores at 1%/1 mm with about 2% noise in its own reference).
- For KEY_POINTS.md, from J41: 47 (trained on noisy pairs, no clean dose needed; useful for B7, but no separate test set), 195 (high gamma hid range errors and too little dose in the target), 1864 (failed for a beam angle it had never seen), 1811 (its noise-cleaning competitor got 100 times fewer photons, so that comparison isn't fair), 93 (network only makes small, limited corrections; failures at low dose). None of these eight checked whether the total energy stays the same. B7 should. Some table rows in 195 weren't read.
- For KEY_POINTS.md, from J40: 1783 (error 1.25 Gy with the network, 1.38 Gy with a median filter; a 2 mm Gaussian filter kept the total energy better, 0.15% off against 0.56%), 196 (the network way was slower than Monte Carlo on a GPU: 7 s against under 1 s), 1769 (training only on gamma made false dose where there is none), 119 (only 61% of points within 3%), 1805 (worse for new shapes). **So two papers did compare with a normal filter (1783 and S1416), and our line in `project3.md` and R7 that nobody did is wrong.**
- **Result of this round:** all 167 downloaded papers handled (165 plus 2 that weren't in the count) between 21:45 and 21:53 by Sonnet agents (batches J12 to J43). 283 papers read, 1,973 findings, 0 errors in the quotes. 16 papers are only partly read; they're named above (S16, S1061, S1067, 1115, 1117, S1079, S1086, S1141, S1164, S1157, S1162, S1163, S1416, S123, 72, 195).
- `KEY_POINTS.md` is now the master sheet, also with points from the first 52 papers. Not every point listed in this log is in there, only the ones that matter most for the engine.
- Corrected in `project3.md` and R7: "nobody compared with a normal filter" was wrong.
- Next: update the answers in R1 to R7, B3 and B6. The papers that failed to download and the locked ones need Sabian's login.

**Answers rewritten, 23 December, evening**
- Eight answers (R2 to R7, B3, B6) rewritten with all 1,973 findings as input: one Sonnet agent per document wrote, a second one that hadn't written it checked every source it cites. `assemble.py` puts the text in place, the old text is kept in `old/`.
- The checkers corrected about 10 points per document, mostly text that said more than the source. Examples: a wrong comparison partner (R3, F25), RECORDS and TG-268 are the same report, "mostly" and "often" without enough papers behind them.
- Mistake found in our counter plan: the overflow limit counted one deposit per photon. Corrected in R4, R5, the key points and two notes in the findings file (F489, F1526).
- R1 isn't rewritten, because it has almost no new papers.
- The checkers compared with the findings and quotes, and only in some cases with the whole paper. Unread papers can still change these answers.
- The public version no longer links to our saved paper texts, because those stay on the laptop.

**START HERE next session (written 23 December, late evening)**
1. Go through neon's review of the key points, `KEY_POINTS_REVIEW.md` (on the laptop, not public). Ten points. Check each one against the source first, then decide with Sabian. Nothing from it is changed yet.
2. Read R8, the basics (`research/R8_LIST.md`, 28 sources). Also read Rattle's proven ray tracer for R5 (see the last lines of this log).
3. The 181 close papers we don't have: 121 open ones that failed to download (120 in `research/DOWNLOAD_FAILED.md`, plus S31) and 60 probably locked ones (`research/DOWNLOAD_LIST.md`). They need Sabian's login. R3 and R2 first.
4. After new papers: `merge.py`, `build_docs.py`, `make_prisma.py`, `check_docs.py`, then update the answers and the key points.
5. Sabian reads the answers and says OK. Then all conclusions one last time, then `METHODOLOGY.md`, and after his OK on that, the engine. The paper version comes after the methodology.
6. Claude commits, Sabian pushes.

- **Decision by Sabian, late evening:** new order: research final, paper, all conclusions one last time, `METHODOLOGY.md` (10 to 15 pages, a complete instruction so the AI doesn't make things up while building), build. The paper goes in its own folder `paper/` and is written for people.
- **Priority by Sabian, late evening:** documents for AI agents first, so progress stays clear, and above all the best possible `METHODOLOGY.md`. New start page for every agent: `AGENTS.md`.
- Proposal, not decided: every step in the methodology gets the same form: what to build, exact values, why (finding), how we check it, what's not allowed, and "if something isn't covered, stop and ask".
- **Decision by Sabian, replaces the order from earlier tonight:** the methodology for the agents comes first, the paper version after it.
- Sabian probably has no time to read this week, and will read everything after the project. Proposal, not decided: until then he gets short decision lists instead of full documents.
- **What matters most, by Sabian:** the methodology is verified, has proof, nothing is made up, and we know what to do. Claude turned that into four conditions in `CHECKLIST.md`, step 3.
- Two own skills made: `webdose-papers` (one reading round) and `webdose-verify` (a second AI checks a text against its sources). They're made from how we worked tonight, and not tested in a real round yet. A third one, `webdose-build`, comes after the methodology is locked.
- Ponytail (a skill that makes AI write as little code as possible) looked at and not used: it asks for few comments and one small test, and we need every step documented and checked. Karpathy guidelines cover the useful part.
- **Idea by Sabian for the build:** rules for when to call which skill, and his own orchestrator way of working from an earlier project. Claude's proposal, not decided: a card per methodology step with "done when" as a number and a fix prompt per kind of failure, results measured again by someone who didn't build it, skills tied to steps instead of lines, and Sabian merges. Draft on the laptop.
- **Preference by Sabian for the build:** an orchestrator AI writes a full prompt per step, and he pastes it into the agents himself instead of letting it run automatically. Safer, because he sees every prompt first. Prompts and results are both saved.
- **Idea by Sabian for the build:** two Opus agents around every prompt. The orchestrator (high) reads results and writes the prompt, a checker (medium) compares it with `METHODOLOGY.md` and corrects it, and reads the research when unsure. Sabian won't check the prompts himself. Claude suggests one more rule: if the methodology doesn't cover it or the research disagrees, stop and ask Sabian.
- **Sabian drew the prompt loop.** Correction to the line above: the checker doesn't correct the prompt itself. It sends it back to the orchestrator, and the new version is reviewed again, so nothing goes out unchecked. Claude suggests three additions: results go back to the orchestrator, a right prompt goes out after reading the research, and stop and ask Sabian after two rounds or when the methodology has a gap.
- **Decision by Sabian on the prompt loop:** test results go back to prompt making, and a prompt that turns out right after reading the research goes out directly. No separate "stop and ask Sabian" step, because that's inefficient. Suggested instead, not decided: an open point goes as one line above the next prompt, which he gets anyway.
- **Idea by Sabian for later, outside the box:** after `METHODOLOGY.md` is final, ask 30 separate AI sessions (10 Claude, 10 Gemini, 10 GPT) which animals, brain parts or plants solve problems like ours, compare the answers, and write `OUTSIDE_THE_BOX.md`. Claude suggests, not decided: give every session the same prompt and only the problem, not our methodology. Ask per problem, not about the whole project. Agreement isn't proof, since the models learned from much of the same text. Every idea gets a literature check and has to beat the normal method in the same test.
- **Idea by Sabian for later, language test:** the same part in Rust, Lean 4 with C++, and Rattle. Rattle is Anthropic's new language for proven programs, released 17 December 2026. From its README: research preview, not maintained, takes no contributions, and only makes programs for x86-64 Linux. So it can't make WebGPU code, but it can test a small processor version. Not tried yet.
- **Found on the way, important for R5:** Rattle's repo has a [proven ray tracer](https://github.com/anthropics/rattle/blob/main/rattle/examples/ray_tracer/README.md) that follows random light paths. The README says its specification is proven to converge to the rendering equation, and the code is proven to follow the specification, including rounding. That's light on surfaces, not photon dose, and it's the authors' own claim. Only part of the README was read. To do: read it fully for R5, and check if our sentences about "no proof found" still hold.

**24 December, from 04:27: neon's points, the basics, and an audit against the papers**

- Sabian's order: continue to read and document, with many agents at the same time.
- **Neon's ten points checked** against our findings, the papers and the official WGSL standard. Neon is right nine times and half right once. Four of its details are off. The result and a pick per point are in `KEY_POINTS_REVIEW.md` (on the laptop). Nothing is changed in the key points until Sabian decides.
- **R8, the basics, read:** 18 of the 28 sources, plus the WGSL and WebGPU standards and Rattle. New document `research/R8.md`, new table `research/prisma/findings_basics.csv` (findings G001 and up), new script `research/build_basics.py`. H1, H2, H3, H7, P1, P2, P3, P4, P6 and P8 are missing, they probably need the uni login.
- **Philox constants** taken from the authors' code, because the paper doesn't print them all. A small Python version gave all three published 10-round answers. Written down in R8, section 3.
- **Download retry:** 6 of the 120 failed papers worked now (S506, S594, S734, 975, 123, 518). All read, batches J44 to J47, findings F1974 to F2011. 289 papers read now.
- **Audit started:** until now nobody had compared our cited findings with the papers a second time, only with the quotes. 783 cited findings from 233 papers, split over 16 agents (`research/audit/`).
- **Mistake found by the audit:** in F1884, F1896 and F1901 the number "107" is really 10^7. The PDF text lost the small raised digit, so our script couldn't see it.
- **Audit finished, about 04:40:** all 783 findings our answers and key points use were compared with the papers. 563 right, 139 miss a condition, 32 say too much, 31 are right but don't support what we wanted to do with them, 18 wrong. Summary in `research/AUDIT.md`, everything in `research/audit/AUDIT.csv`. 209 findings got a corrected text, the old one is kept. 32 of the 86 findings in the key points are touched.
- **The answers and key points aren't updated yet.** Four agents started on B6, R2, R3 and a draft of the key points. Their rules are in `audit/UPDATE_RULES.md` (on the laptop). After that: R4, R5, R6, R7, B3 and R1, and a second AI has to check all of it.
- **Important for the engine, from the standards (R8):** direction angle = pi * (2u - 1); path = max(-log(u), 0); normalize after every scatter; check the input before `sqrt`, `log` and division, because NaN checks aren't safe; clear the dose buffer before a rerun; a run number and a photon count go into the same result as the dose. "Same bits on one device" isn't promised by the WGSL standard, so B6 really has to measure it. The locked B6 goal stays.
- **Two sources disagree:** the paper behind F972 says WGSL doesn't allow changing the order across brackets. The WGSL standard of 28 Nov 2026 does allow it (G331). We follow the standard.
- **R5 needs an update for Rattle's ray tracer:** five sentences in sections 5.2, 6 and 8 are too strong now. Still right: we found no proof of a two-word counter with a carry, and no checker for WGSL. A useful example for our counter is `rattle/tests/programs/counter` in their repository.
- Mistake by Claude: all audit agents got the same temp folder, so they overwrote each other's scripts and rows landed in the wrong file. They noticed it themselves and cleaned up. Afterwards every finding had exactly one result in the right file. Rule added: every agent gets its own folder.

**START HERE next session (written 24 December, about 04:50)**
1. Finish the update after the audit: B6, R2, R3 and the draft of the key points are done. Do R4, R5 (also for Rattle), R6, R7, B3 and R1 the same way.
2. A second AI checks every changed sentence (`webdose-verify`), and also R8, because nobody has checked that one yet.
3. Sabian decides: neon's ten points (`KEY_POINTS_REVIEW.md`) and the corrected key points (`research/audit/KEY_POINTS_draft.md`), both on the laptop.
4. Papers we still miss: 114 open ones that a script can't get, 60 locked ones, and 10 sources of R8. They need Sabian's login. R3 and R2 first.
5. Then all conclusions one last time, `METHODOLOGY.md`, his OK, and the engine. The paper version comes after the methodology.
6. Claude commits, Sabian pushes.

**Update after the audit, 24 December, about 04:55**
- B6 (32 changes), R2 (34) and R3 (32) updated by three agents, one per document. The key points draft has 36 changed rows and waits for Sabian. Every change with old and new text is in `research/audit/changes_*.csv`. Claude checked that headings and automatic parts are unchanged and read the changes of R3 and the key points. No second AI has compared them with the sources yet.
- **No locked decision changed, but some reasons got weaker:**
  - B1, ±1% per slice: the only paper at 511 keV (F001) shows 0.3% for the average dose in a 5 cm box, below its own noise, and nothing per slice. So the papers don't prove that ±1% per slice is reachable. The limit was set beforehand and stays.
  - B6, ±0.5% between devices: our own choice, no source gives this number.
  - Philox: its speed lead is tiny for large counts. The reasons are now that it needs no storage and ties numbers to the photon. Never put the batch number in the key or counter, because then the split of the work changes the dose.
  - 64-bit counter: its own speed cost isn't known. We have to measure it.

**24 December, midday: the plan until the reset (Sabian)**
- Sabian: research runs until the free usage reset, then "we will launch the execution". The date is 25 December, before 15:00 (confirmed by Sabian).
- The order stays: conclusions one last time, `METHODOLOGY.md`, Sabian's OK, then the engine.
- Papers that aren't on the laptop by then stay unread for the first version. They are listed as a limit, not hidden.

**Side idea for after B1 (Sabian, 24 December):** prove our two-word dose counter with a carry in Rattle, and publish that as our own small post or repository. It isn't part of the main goal. What we know: in the papers we read we found no such proof, so it could be new, but it needs its own search before anybody calls it new. Rattle's README says the project takes no contributions, is a research preview, and has known holes in its prover (G387, G394). It proves x86-64 Linux programs, not WGSL, so it would prove the counter's idea and not our shader.

**24 December, 11:27 to about 11:45: all documents updated and checked twice**
- R4, R5, R6, R7, B3 and R1 updated after the audit by five agents. R5 also got Rattle's proven ray tracer. Every change is in `research/audit/changes_*.csv`.
- **Second check:** other agents compared all changes in R1 to R7, B3, B6 and the key points draft with the papers. 290 lines checked, 62 needed a fix (`research/audit/check_*.csv`). Claude read all fixes before they went in.
- **R8:** six agents compared all 394 findings with their sources: 321 right, 37 miss a condition, 26 don't support the advice, 6 too strong, 3 wrong, 1 not checkable from the text. That last one (G375, no atomics in Rattle's ray tracer) Claude looked up in the source code: a search for "atomic" in that folder finds nothing. The text of R8 is updated, and one more agent is checking it.
- **New rules for the engine from the check:**
  1. Test if the photon is inside the box before turning its position into a voxel number. (Not enough by itself, see the check of R8 below.)
  2. Number of the photon = start of the job + invocation id. The id alone repeats in every job.
  3. No `x != x` test for broken numbers. Check the input before `sqrt`, `log` and division.
  4. Never index outside a buffer: the GPU may stop that worker, and its photons are lost.
  5. The only proof that a dose is finished: `mapAsync` worked, and the run number and the photon count both match. A "GPU lost" flag can come too late.
  6. That `atomicAdd` wraps around is never said by itself in the standard (6.2.3 says it for expressions). It's an assumption in the proof, and we test it on every device.
  7. The counter for random numbers has photon, step and draw block, as locked in `B1_TEST.md`. No batch number.
  8. Divide the difference in each slice by the dose of that same slice.
- **B3 has a weak spot:** in the first 1 cm of water, electrons carry energy out and none come in from above. A checker's rough hand calculation gives 1 to 2% there, next to our limit of ±2%. Not measured and not from a paper. B1 isn't touched, because Geant4 stops electrons on the spot there too. The locked ±2% stays.
- **B1:** no paper we read shows ±1% per slice at 511 keV or as deep as 30 cm. The limit stays locked.
- **Rule dropped:** hiding from a builder why its work was rejected. A builder gets a clear reason.
- **Reading:** all papers of the closest kind are read, except three without access. The 12 most useful of the rest are in `research/DOWNLOAD_FIRST.md` for Sabian. 1-89 (a Brazilian thesis on photons in water) was tried twice again, but the server doesn't answer.

**Decision, 24 December, midday (Sabian): yes to all ten of neon's points, with Claude's picks**
1. Slanted beam test stays, as a test of our geometry and not of the physics.
2. The GPU's own sine and cosine, angle from -pi to pi, then normalize. Plus a histogram of the angles.
3. Start-up test of each GPU's math, with the limits from the WGSL standard.
4. The photon leak belongs to B3 and v0.2, not B1. An empty layer has to get exactly zero dose. A whole-number voxel index only if we step from wall to wall.
5. No `log` table of our own. Tables only for the physics data, with a checksum.
6. The "same bits" test is repeated after a browser restart too.
7. Read results only after `mapAsync` is done, and stop the whole run if the GPU is lost.
8. Wording: bugs in the scheduling broke repeatability, not the whole-number sums.
9. Small Lean proof: only the arithmetic of the counter, with the behaviour of atomics written down as assumptions.
10. B7: the papers compared with different noise. We give every method the same total time.

The other corrected rows of the key points went in too. Those only make our claims more careful. The old version is in `research/old/` on the laptop.

**Check of R8's new text, 24 December, midday:** 34 changed rows, 31 fine, 3 fixed.
- **Voxel number:** rule 1 above isn't enough. Claude recalculated it in 32-bit: in a box from -15 to 15 cm with 1 cm voxels, a photon at 14.999999 is inside, but the sum rounds to 30.0 and gives voxel 30, while the last one is 29. As one flat number, that dose lands in the next row without an error. **New rule:** make the number per axis with `i32(floor(x))`, check each axis for below 0 and too high, and only then combine the three. Count how often it happens, so the energy doesn't disappear unseen. With a depth from 0 to 30 it doesn't happen (last value 29.999998, slice 29).
- **Long jobs:** if the browser stops one, the whole GPU can be lost, with all dose that wasn't read back yet. So read back often.
- **`createBuffer`:** open the error scopes before the call. Opened afterwards, they say "no error".

**Ten more papers, 24 December, midday**
- Sabian got ten PDFs: 1-22, 1-71, 1-207, 1-309, 1-313, 1-501, 2-S459, 2-S562, 2-S680, 2-S748. All read in full by agents, 121 findings (F2012 to F2132). One free paper about errors in photon tables (arXiv 1603.08890) went to the basics as P9, 14 findings (G395 to G408). Now 299 papers and 2,132 findings.
- Not possible: an IOP account alone doesn't open the locked IOP papers. The Brazilian thesis 1-89 doesn't load for Sabian or for Claude, so it stays "not read". 2-S607 was skipped, because F786, F787 and F838 already cover it.
- 2-S680 has no readable text. An agent typed it over from pictures, that copy stays on the laptop.
- 1-207 is another version of the same report as 1-209, so they count as one source.
- **What the agents say matters most (being checked now):**
  1. A small error in the photon table raises the dose near the surface and lowers it deep down, and near one mean free path it almost cancels. B1 could miss a small copying mistake, so a script has to compare our table with the exported one, number by number.
  2. Extra check to copy from G4-Med: count the photons that pass through water without a hit, and compare with the XCOM table.
  3. Look at the direction of the differences and at trends, not only at pass or fail. In one paper the fast code was too low at all seven points.
  4. Speed: report the whole run and the calculation apart, and name the hardware on both sides. In one paper the text claims far more than its own table shows.
  5. No paper settles the error in the first centimetre (B3). Proposal: the same Geant4 run with electrons moving and with electrons stopped, in thin slices.

**Check of the new findings, 24 December, about 12:20**
- Three agents compared all 121 new findings and the 14 of P9 with the papers: 101 right, 34 corrected or marked, 4 of them wrong. Now 904 findings are checked in total: 654 right, 250 corrected or marked.
- Worst ones: "2,700 times faster" was for electrons of 0.01 MeV, photons near our energy gain about 155 times over one CPU thread (F2118). The "4%" Compton difference at 10 MeV is a slip in the paper's own text, its figure shows 0.43% (F2066). The depth where a table error is almost invisible moves deeper with a wider beam, so P9's numbers can't be copied to our 10 x 10 cm beam (G399, G400).
- Eight points added to section 7 of R2, R3 and B3, all proposals. They are in `research/audit/changes_*.csv`. No second AI has read these eight lines yet, the last pass over all conclusions will.
- Review by another model: Sabian can send agy a prompt for `KEY_POINTS.md` and section 2 of `R8.md`. All agents here are Claude, so they can share the same blind spots.

**Review by another model (agy), 24 December, afternoon**
- Sabian sent the key points and section 2 of R8 to agy. It came back with 12 points and 3 gaps. Claude checked all 15 against the standards, our files and a small simulation (`research/audit/agy_check.py`, 6 million photons, not the engine and not a B1 result): 12 right, 1 half right, 2 mostly or partly already there.
- **Direction of a photon that flies exactly along z:** every photon starts that way, and the usual rotation formula then divides by zero. Nobody here had written that down, and our 30 degree test can't see it.
- **Scale of the dose counter:** no file had one. Pick: 2^22 counts per keV. From 2 keV up nothing is rounded, and a run fills 0.16% of the counter.
- **Duplicate photons:** the photon count can't see them. Pick: also add up all photon numbers.
- **`sqrt` limit:** ours was too strict. The standard allows up to 6.5 ULP near 1.
- **Low energies:** 92% of the photoelectric hits are below 100 keV, also with a 511 keV beam. But 5% more photoelectric changes the dose by at most about 0.06% in the seven slices we looked at.
- Vacuum treated as water in the first millimetre would lower every slice by 0.96%.
- Nothing is changed in the documents yet, Sabian decides first.
- Sabian is learning linear algebra for machine learning now, and wants a list of what to learn for this project once the research is done. It is on the checklist.
- **Sabian said yes to all 15 picks.** They are in `KEY_POINTS.md` and `R8.md` now, marked "agy point N". Old and new text: `research/audit/changes_agy.csv`. The photon table script and the photons without a hit (from the ten new papers) went into the key points too, not marked as decided.

**Last pass over all conclusions, started 24 December, late afternoon**
- One agent per document checks every sentence of the answers against its findings, looks for contradictions with the other documents, and for findings we forgot. Two more agents act as builders: they only get our documents, and list everything they would have to guess.
- **Nine checkers are done:** 130 problems found, 127 fixed. The other 3 were proposed twice. No number in the big result tables was wrong. Most problems were old wording in section 7 that didn't match the decisions of 24 December. All of them, with old and new text: `research/audit/last_*.csv`.
- **Two mistakes in Claude's own check of agy's review, found by a checker and recalculated by Claude:** the sum of the photon numbers has to be 64-bit, because a 32-bit sum misses repeated photons when a job has 65,536 photons or a multiple of it. And 1 mm of vacuum treated as water lowers the dose by 0.08% in the first slice to 0.78% in the last if the scattered photons go on, not by 0.96% everywhere. B1 could miss that.
- **XCOM trap:** our table has no Rayleigh scattering, the normal XCOM total does. Compare without it. The known 2 to 5% photoelectric difference belongs to Geant4's models, nobody may "repair" it.
- **What B1 can see in the table:** 1% more Compton gives +1.06% in the first slice, about 0 near 20 cm and -0.83% in the last. Two separate simulations agree.
- **Dose counter:** the simple proof that it can't overflow needs at most 614 deposits per photon.
- **B3:** Geant4's option4 also changes the photon models, so B3 may only take its electron settings.
- **RADIANT** (GitHub, October 2026) does run a Monte Carlo in the browser. Its README says photons keep all their energy when they scatter. So never say "first radiation Monte Carlo in a browser".
- **Open for Sabian:** what the 0.5% between devices (B6) applies to. Proposal: the total and each 1 cm slice.

**What would an AI have to guess? 24 December, evening**
- One agent planned the engine from our documents alone, one planned the tests. They found 34 and 47 gaps (`research/audit/gaps_engine.csv`, `gaps_tests.csv`). Claude merged them into `research/BUILD_RULES_DRAFT.md`, one answer per gap. A third agent attacked that page and found 28 problems (`check_BUILD_RULES.csv`), all fixed. **All proposals, nothing is decided.**
- **Most important result: B1 passes wrong engines.** Simulated by an agent and repeated by Claude (`research/audit/gaps_check.py`): photoelectric 50% too high changes the total dose by only about 0.4 to 0.5%, but the photoelectric hits by 20%. One random number used for path and type of hit: dose -0.5%, photoelectric hits -21%. Ten copies of the same run pass too. So the checks before B1 decide as much as B1 itself.
- **Noise limit of 0.07%:** a perfect engine shows more than that in some slice in about 75% of tests. Proposal: it was for planning. Only the "Pass" line decides. Sabian has to say yes before the first run.
- **Quiet tries:** an engine that is really 1% off in the last slice passes one try in 40, but about half the time with 30 tries. Proposal: every comparison with Geant4's slice dose counts as an attempt and is logged.
- **Exact energy check:** deposit = counts of the old energy minus counts of the new one. Then the sum has to match to the last count.
- **Rotation formula:** read in its source (Duff and others, 2017). It is the same, line by line.
- In our own simulation one of three runs gave 4.2955 Compton hits instead of 4.3004. Two more with other random numbers gave 4.3005 and 4.3007, so it was noise.
- **Sabian asked if the documentation is really complete. It wasn't.** Results and log were there, but the status pages still had yesterday's numbers, and `METHOD.md` didn't say how anything was checked. Fixed: `METHOD.md` section 8 (all nine checks with results and limits), `research/README.md`, `CHECKLIST.md`, `DOWNLOAD_FIRST.md` and `AGENTS.md`.
- Seven decisions about the draft build rules are with Sabian: noise limit, tests before B1 must pass, hidden case, locked tests and attempts, what 0.5% means in B6, Geant4 again after a fail, all small technical rules.
- **Sabian said yes to all seven points of the build rules**, 24 December, evening, before any run of our engine. The page is now `research/BUILD_RULES.md` (it was `BUILD_RULES_DRAFT.md`), with the seven points at the top.
- **About the locked test:** `B1_TEST.md` is not changed. Its line "at most 0.07% per slice" is read as the target for planning the photon number. Only the line that starts with "Pass" decides. This was settled before our engine exists, so no result could influence it.
- Not done yet: the last 28 fixes of that page were not checked again. The hidden case needs a small script for Sabian, and a test run to know its noise.

**Last research round, 24 December, started about 18:48**
- 12 agents at the same time: one rechecks `BUILD_RULES.md`, seven finish the 16 half-read papers (rules: `research/audit/FINISH_RULES.md`), four search for new papers and software and try to prove our claims wrong (`research/audit/SEARCH_RULES.md`).
- Where the results land: `research/audit/recheck_BUILD_RULES.csv`, `research/prisma/fulltext/answers/P1.jsonl` to `P7.jsonl`, `research/audit/P*_wrong.csv`, `research/audit/new_N1.csv` to `new_N4.csv` with a search log each.
- **If we hit the usage limit:** see which of these files exist, restart only the missing ones, then check the results against the sources before anything goes into a document. `merge.py` refuses papers that are already in the table, so P1 to P7 need another way in.
- Done so far: S16 (7 new findings) and S123 (8 new findings, F1829 and F1834 are too strong, not changed yet). For B6: force a real shader rebuild in the same-bits test, and don't trust it after one small run.
- S1164 done too (8 new findings, F1723 needs clearer wording). Usage at 18:51: this session 84%, week 77%.
- **All seven reading agents are done.** The 16 papers are read to the end. Raw tables, logs and code listings were only paged through. 57 new findings (P1 7, P2 8, P3 8, P4 7, P5 12, P6 6, P7 9), all quotes pass the script. **Not checked by a second agent and not merged yet.** Six old findings may be too strong or unclear: F1610, F1723, F1740, F1829, F1834, F1889 (`research/audit/P*_wrong.csv`).
- **For the methodology, from those papers:** force a real shader rebuild in the same-bits test and use more than one small run. Pass or fail comes from the runner, never from the AI (an AI called a function validated after a printed FAIL). If something fails, stop and report, never switch methods quietly. Our Lean proofs must also show that their starting conditions can really happen. New bug for B5: errors divided by the maximum instead of the real value.
- **Build rules checked again:** 21 problems, Claude read all and agrees. 20 fixed. The worst: the cutoff rule and the bad energy rule clashed, the variance check was about 38 for a right engine while the limit was 0.5 to 2, and swapped x and y profiles would have passed. The agent's own engine, written only from the page, gave 4.299 Compton hits per photon (Geant4 4.300) and kept the energy exact over 3 million photons.
- **Open for Sabian:** decided point 4 says every comparison with Geant4's slice doses is an attempt. The hidden case and the B5 bug runs need an exception.
- Still running: the four search agents (N1 to N4).
- **Search agent N3 is done, and it found the closest work so far:** "Staff and Caregiver Exposure Around Patients Treated with 177Lu Radioligands: Browser-Based Monte Carlo Calculations Verified Against Geant4" (2026, https://doi.org/10.3390/jne7040072). Photons only, in the browser, compared with Geant4 11.3.2, limits written down before the runs (group average within 3%). The agent found no mention of WebGPU (it uses Web Workers), and it gives dose equivalent for 177Lu, not 511 keV.
  - Our exact sentence says "browser **WebGPU** engine", so it still stands. The short version in `research/README.md` leaves out WebGPU, so it has to change.
  - **New rule for our wording:** never say or suggest that we are the first browser photon Monte Carlo checked against Geant4, also not with limits set in advance.
  - To do after 21:20: Claude reads the paper itself (voxels? limits? method?), then R1, R3, the README and the key points get updated.
- Also from N3: pyRadMC (GPU engine that tests how small an error its own checks can see: 0.5% yes, 0.2% no) and G4GPU (a dead Rayleigh angle that its dose comparison with Geant4 didn't see). Both support our tests before B1. Some searches were refused, so there are gaps.
- **Search agent N2 (software) is done:** still no browser WebGPU engine for photon dose in voxels checked against Geant4. But R1 is outdated in two places, to be checked by Claude and then fixed: more browser tools do particle transport than we wrote (yamc with neutrons and photons, checked against OpenMC; SimpleMC; particle_transport), and SRIM-Web is a second browser WebGPU Monte Carlo (ions). Also never claim the first photon transport in WGSL: g4wgpu and simind-rs run outside the browser. Not opened, because the site refused: the Ionactive skyshine calculator, Sabian could look at it (https://ionactive.co.uk/resource-hub/guidance/gamma-radiation-skyshine-calculator).
- **Search agent N4 (numbers, proofs, AI code) is done:** 30 new items, 11 of them close. Our sentence in B6 and the README that equal bits across brands were never measured for WebGPU is probably wrong now: samebits and One Digest TR-2026-23 report it for AI programs, SunaEngine for particle physics with whole numbers. All three only report it themselves, nobody reviewed it. Nothing for dose. "We found no proof of a counter like ours" still stands.
- **Careful with `new_N4.csv`:** the quotes came through a tool that summarises pages, so every quote has to be compared with the real page before we use it. Some searches were refused.
- Still running: N1 (browser papers). After that: check all hits, then fix R1, R3, B6, the README and the key points.
- **Search agent N1 (browser papers) is done, so all 12 agents are finished.** The main claim stands: no browser WebGPU engine for photon dose in voxels checked against Geant4. New browser tools on the normal processor: RFMCEdu (X-ray photons with real NIST data), SimpleMC, Medical Physics Labs (preprint, December 2026) and a PET simulation with 511 keV photons but no dose. R1 sections 5.2 and 6 are outdated.
- **Weak spot of this search:** N1 looked for exactly this kind of paper and still missed the 177Lu paper that N3 found. OpenAlex and Semantic Scholar refused its searches (too many requests). So one more search in OpenAlex is needed before we trust "we found none" again.

**To do next, in this order (from 21:20)**
1. Claude reads the 177Lu paper (10.3390/jne7040072) in full.
2. Search OpenAlex and Semantic Scholar again, slowly, for R1 and B1.
3. Check all rows of `new_N1.csv` to `new_N4.csv` on the real pages, take out doubles, keep only what matters.
4. Second agent checks the 57 new findings (P1 to P7) and the 6 corrections, then merge.
5. Update R1, R3, B6, the README and the key points, only where something changes.
6. Last check of the 20 newest fixes in `BUILD_RULES.md`.
- **The Ionactive skyshine calculator, opened by Sabian** (the site had refused the agent; version 2.0.2, 18 December 2026, https://ionactive.co.uk/resource-hub/guidance/gamma-radiation-skyshine-calculator). It does run photon Monte Carlo live in the browser, but only for roof slabs, pipes and collimators. The main result comes from a formula (line-beam method) with a correction fitted to MCNP6. Compared with 214 MCNP6 runs, not Geant4. For an open bunker without options it is within about -35% to +45%. Dose rate at a point outside a bunker, no voxels. The page text doesn't mention WebGPU, we didn't look at its code.
  - Our main claim still stands. R1 gets it as one more browser photon Monte Carlo, checked against another Monte Carlo code.
  - One idea for our web page: it shows next to every result how close it got to the reference.
- **Neon gets one job now:** search for anything that breaks our claim "We found no browser WebGPU Monte Carlo engine for photon dose in voxels that was checked against Geant4". Only the search, the full review comes after `METHODOLOGY.md`. The message lists the hits we already know and asks for one exact quote per hit. Sabian sends it. The answer gets checked with N1 to N4.
- **What the project is, in one sentence:** a photon dose simulation on the graphics card in a browser, tested against Geant4 with limits that were locked before the engine was written. Browser photon Monte Carlo alone isn't rare anymore. The strict check is what's different.
- Break from about 19:15. The next session starts after 21:20 with the to-do list above.

**Neon's search, 24 December, pasted by Sabian on 25 December, about 07:00**
- Neon found no browser WebGPU engine for photon dose in voxels checked against Geant4 either. It searched in eight languages and also on GitHub, arXiv, Zenodo, MDPI and other journal sites.
- Three hits are written down in `research/audit/new_neon.csv`, not checked on the real pages yet: mc.keff.uk (neutrons, WebGPU in the browser), tellurion.dev (photons in a water slab with depth dose, on the processor) and mysimulator.uk (gamma shielding).
- One false alarm, sorted out by neon: dosiplot.com only draws finished PRIMO runs.
- Neon on what is new: the browser WebGPU engine for photon dose together with the test against Geant4 that was locked in advance. Not new: radiation Monte Carlo in the browser, radiation transport with WebGPU, dose in voxels on a GPU. That fits what we say.

**25 December, morning (started about 06:55)**
- Nine agents check last night's results: three compare the 57 new findings with the papers, four open the 60 hits on the real pages, one searches OpenAlex and others again, one checks the newest 20 build rule fixes with its own small engine and planted bugs.
- **Claude read the 177Lu paper (NMdose) itself:** methods, checks, discussion of the checks and appendices A and B in full. The dose results for staff and family only quickly. **It is closer to us than the agent said:** photon Monte Carlo through a voxel patient, in the browser, checked against Geant4 with limits set before the runs, the hash of the protocol recorded, code checked with Claude, and exactly the same bits in two versions of Edge.
- **What still separates us:** the graphics card (WebGPU, the paper never mentions a GPU), absorbed dose in water slice by slice, ±1% with the whole interval inside (theirs is ±3% for a group average), everything public (theirs isn't), and planted bugs (B5).
- **So we don't say that locking the test in advance, checking against Geant4 in a browser, or AI help are new.** Findings are in `prisma/fulltext/answers/T1.jsonl`.
- **All 57 new findings checked by agents that didn't write them:** 49 right, 8 corrected (one was plainly wrong, P4-7: it compared the wrong two things). All six doubts about older findings were justified and are corrected. None of those six was used in an answer. Merged as F2133 to F2189 (`research/audit/apply_round3.py`, `merge.py --more`).
- **All hits checked on the real pages** (`research/audit/H1.csv` to `H4.csv`): 59 rows (N1 12, neon 3, N2 9, N3 5, N4 30), 38 right, 21 corrected, none made up. The 60th is NMdose, which Claude read. Nobody ran any of the programs.
- **What changed in our answers:** R1 (three browser WebGPU codes for radiation instead of one: electrons, neutrons, ions, and NMdose as the closest work), R3 (NMdose in the table of limits, G4GPU and pyRadMC as test examples), R4 (measured errors of `exp`, sine and cosine, and WebDGS, which has a counter like ours without a proof), B6 (equal bits across brands is now reported in WebGPU too, for AI, not for dose), the overview and `project3.md`.
- **Claims that still stand:** no browser WebGPU engine for photon dose in voxels checked against Geant4. No proof of a counter like ours. Nobody who planted bugs in dose code and compared the checks (B5). The closest there is a 2018 study of nuclear industry code (IEEE Transactions on Reliability), only its abstract read.
- Consensus (paper search) also puts NMdose first and shows no other browser dose engine, but only 3 results per search without a login.
- Findings of NMdose are F2190 to F2198, merged before the check by another agent, which is running now.
- **Another agent checked Claude's nine NMdose findings: 2 right, 7 needed more exact wording.** For example, the second comparison wasn't blind either, and the paper doesn't say if the same-bits test ran on the same computer. Three points were missing and are in now: no test at 511 keV, choosing another Geant4 physics list moves the reference by up to 0.6%, and the Geant4 scene was written by a script from the same settings. NMdose is F2190 to F2201.
- Sabian connected his Consensus account, so searches there can give up to 300 results. One agent now uses it to attack three claims: the gap, planted bugs in dose code, and the equivalence test for dose.
- **Four more agents started (about 07:05)**, so seven are running: check of the changed R1 and overview (`audit/C5.csv`), check of the changed B6, R3 and R4 (`audit/C6.csv`), a list of every place where a building AI would have to guess (`audit/guess_list.csv`, made for METHODOLOGY.md), and the unread papers that could still change something (`audit/unread_picks.csv`).
- **Key points: 17 new rows** from the last papers and NMdose. The ones that aren't in the build rules yet: force a new shader build in the repeat test, plant "divided by the biggest dose" as a bug, a test with 90 degree turns, a check that can't run counts as failed, one settings file for both sides, try every check on a run known to be right, and check the setup against the locked plan before the dose. They go in after the third check of the build rules is back, because that agent is reading the file now.
- **Check of the changed R1 and overview is back: 13 problems, all fixed** (`research/audit/C5.csv`). The worst one was Claude's: R1 already counted today's search, which is still running. Also, `project3.md` still had the old answer to R1.
- **Check of the changed B6, R3 and R4 is back: 11 problems, all fixed** (`research/audit/C6.csv`). The biggest one: we said the measured error of `exp` is inside the standard's limit, but the report doesn't say where on the range it was measured. No conclusion changed.
- **Consensus search is back** (`research/audit/new_consensus.csv`): 6 searches, 599 results, abstracts only. None of the three claims is broken: the gap, planted bugs in dose code, and the equivalence test for dose. NMdose came up in only one of the three searches for the gap, so an empty search proves little. Four papers added to R3 as not read in full. One gives an idea for an extra test (average path length, known exactly), not checked yet and not in the plan.
- **The guess list is back** (`research/audit/guess_list.csv`): an agent played the building AI and found 34 places where it would have to guess: 10 that block the work, 12 that change the result, 12 small. All 34 get an answer in `METHODOLOGY.md`. It also checked our numbers again (table, Geant4 results, chi-square limits, cutoff share, two Philox answers) and they agree.
- **Four places where our documents disagree:** if the hidden case counts as an attempt, how often results are read back (`R2.md` against the build rules), if the Lean proofs come before B1, and the dose picture on the web page, which the planned counters can't make. The Geant4 run script also can't do a second attempt yet, because its seeds are fixed.
- **Seven decisions for Sabian, with Claude's pick (open):**
  1. The hidden case and the runs with planted bugs don't count as attempts at B1
  2. After a failed test: find the cause, fix it, run the same test with the same seed. No cause found: stop and ask him
  3. If the RTX 3050 fails the start-up test: stop and ask him, never loosen the limit
  4. The Lean proofs come after B1 and don't block it
  5. Add the counters for a dose picture (30 x 30, seen from the side) before B1, because adding them later means doing B1 again. Its columns have to add up exactly to the slice doses
  6. A second agent writes the test program, not the one that builds the engine. Sabian locks it
  7. In the hidden case he can change energy and beam width, not the direction
- **Unread papers gone through** (`research/audit/unread_picks.csv`): from the 169, an agent picked the 12 that could still change something and could open 4 (Opticks, GPUHarbor, FESOM port, brain model audit). No answer or rule has to change. New for B5: show that each planted bug really changes something, and one wrong version for every pass line. The findings are being checked by another agent (`C7.csv`) before they're merged. The file `papers/2-S31.pdf` turned out to be another paper. It was never read or used.
- **The four last papers are checked and merged:** 24 findings right, 1 corrected (`research/audit/C7.csv`). F2202 to F2226, 304 papers read, 165 close ones unread. Four new rows in the key points.
- **The repeated database search is back** (`research/audit/new_N5.csv`, 140 log lines): nothing close besides NMdose. One older teaching tool added to R1 (EGS5, 2019, abstract only). NMdose cites no other browser Monte Carlo, and nobody cites it yet. Four Semantic Scholar searches were still refused. **With this, all searches are done.** Only the third check of the build rules is still running.
- **The third check of the build rules is back** (`research/audit/recheck2_BUILD_RULES.csv`). The agent built its own engine from the page and planted 30 bugs. 26 were caught. 8 problems, all fixed. The two worst:
  - One bug passes all 17 tests, the random beam **and** B1: the same random number for the type of hit and for the turn angle. The total dose changes by only +0.04%. Now the test photon by photon also compares the angle and the new direction of the first scatter.
  - The random beam test could fail a right engine, because a side beam started exactly on the border between two slices. It starts at z = 15.5 cm now.
- **Claude ran the most important new checks with that engine** (`research/audit/rules_engine/claude_*.py`): the right engine passes, the 4 missed bugs fail now, and one more (same number for path and turn angle) fails too. The side beam showed 1 photon in an impossible slice at z = 15, and 0 at 15.5.
- **New rules from the last papers, marked KP:** a check that can't run is a fail, the test program decides and not the AI, a new Chrome profile for the repeat test, same setup on both sides before the dose, divide by the slice's own dose, one wrong version for every line that can pass, and a new test: a beam into each of the six faces of the cube must give the same hit counts. Its limits (0.17%, 0.6%, 0.17%) are from Claude's own small simulation, not checked by another agent yet.
- **The research part is done, apart from Sabian's seven decisions.**
- **Sabian said yes to all seven decisions** (25 Dec, points 8 to 14 in the build rules). Research is final. Claude starts writing `METHODOLOGY.md`.
- **`METHODOLOGY.md` written as a draft** (source: `research/methodology_source.txt`, links made by `research/make_methodology.py`). It answers all 34 rows of the guess list.
- **Found by a small probe, no engine code:** Chrome 159 uses the Intel chip by default, also with `powerPreference: "high-performance"`, and `isFallbackAdapter` is false on both. Only `--force_high_performance_gpu` gave the RTX 3050 (tried with and without a window). Without this check, B1 could have run on the wrong graphics card.
- Claude cited a wrong finding in the draft (F254 for "buffers start at 0", it's about size limits). Found by reading every cited finding again, now F1628.
- Pages that disagreed are fixed: `R2.md` section 7 (read back once), `CHECKLIST.md` (Lean after B1, dose picture), `BUILD_RULES.md` (hidden case, dose picture).
- Four new agents test the draft: one builds from it, one writes the tests from it, one looks for contradictions, one checks WGSL and WebGPU.
- **WebGPU check of the methodology is back** (`research/audit/methodology_wgsl.csv`): 11 problems, 2 would have stopped the builder (names and groups of the bindings, and WGSL doesn't promise that a check notices NaN). All fixed in the source. `new` is a reserved word in WGSL. Everything else it checked fits the standard. Nothing ran on a graphics card.
- **Reader agent is back** (`research/audit/methodology_contradictions.csv`, `_guess_rows.csv`, `_citations.csv`): 25 points, 21 of the 34 guesses fully answered, 13 partly, 35 citations with none wrong and 11 that only support a part. Claude read them and fixed them in the source. The worst: the clean copy could never pass its own check (no `.git`), and new Geant4 runs could have got the same seeds as ours.
- Claude's own choices in these fixes, Sabian can still say no: a second lock for the files that need a graphics card, because they can't be tried before an engine exists, and the page tests every visitor's card before it shows a dose.
- **Builder agent is back** (`research/audit/methodology_builder.csv`): its trial engine in Python, built only from the page, passed 9.2 in 140 runs and tests 9, 12, 13, 16, 18 and 20. No limit is too tight. 33 gaps in the text, 14 would have stopped a step. All handled in the source. The worst: side profiles from the wrong slice passed every test, and cutting the lowest bit of a deposit changes nothing, so that planted bug could never be caught.
- **Tester agent is back** (`research/audit/methodology_tester.csv`, `methodology_tester_results.csv`): a perfect engine passes B1 in 20,000 of 20,000 simulated tries. But 4 wrong versions slipped through their own test, and 3 kinds of new mistakes were caught by nothing, not even by B1: the same random word for type and turn angle only from the second hit on, side profiles 3 cm wide instead of 2, and energy missing in the profiles. Tests 8 and 16 catch them now (tried by the agent: 419 or more of 1,000 photons differ, a right engine has at most 1).
- Claude read the whole final text once and fixed four slips. **`METHODOLOGY.md` is ready for an outside review (neon, agy) and Sabian's OK.** Still true: nothing of the engine has run on a graphics card.

## START HERE (25 Dec 2026, noon)

1. Sabian pushes, then clicks the usage reset before 15:00.
2. neon or agy reads `METHODOLOGY.md`. Claude checks every point they find.
3. Sabian says OK. Then step 0 of section 10. No engine code before that.
4. Claude makes the learning list (linear algebra and the rest, tied to the parts of the engine).
- **agy's review of the methodology** (17 points, `research/audit/methodology_agy.csv` with Claude's verdict on each): 12 right, 4 partly, 1 wrong. New because of it: error checks are tried in the real shader (test 15 b), refusals are tested (test 22), the table is tested at exactly 10 and 512 keV, two separate lock commands, the entry face comes from the point on the box. The wrong one: agy said a right engine fails our noise check in 6.2% of tries. From 30 real runs it is at most 0.03% (`research/audit/agy_methodology_check.py`), so the rule stays.
- A second reviewer, a new Opus agent on extra high effort, is still reading the text from before agy's fixes. Its points come next, then one commit.
- **The Opus reviewer is done** (17 points, `research/audit/methodology_opus.csv`): ready to build after its fixes. No wrong physics, formula or constant. Its own engine gives a total dose 0.005% below Geant4. The worst point: if the energy of all later hits goes into the slice of the first hit, the dose is 56% too high in the first slice, and still every test before B1 passed. New test 16 d) compares 200,000 photons with Python. Claude reran it: a right engine stays at 0.23% or less, the wrong ones are 1% to 130% off, the limit is 0.5%. Claude agrees with all 17 and put them in.
- **Next:** one new agent reads only the changes since the two reviews, then Sabian says OK. Best after his usage reset.
- **Four more agents started at 12:39** after the two reviews: newest changes, build order on paper, hunt for bugs that no test catches, learning material. **Build order is back** (13 points, `research/audit/methodology_walk.csv`): the draft status blocked step 0, and several files and commands had no exact form. All in the source, not committed yet. The other three work in the scratch folders `f_diff`, `f_bugs` and `f_learn`.
- **Learning list ready:** `LEARN.md` (only on Sabian's laptop, not in the repo). 10 topics, about 15 hours, made by an agent, every exercise recalculated by Claude.
- **Check of the newest changes is back** (16 points, `research/audit/methodology_changes.csv`): all 33 accepted points of agy and Opus are in the text, but 10 only partly. All fixed now. The worst: log commits after the tag would have blocked B1, Python's own cache folder would have stopped every Chrome command, and deleting `build/` would have deleted the Geant4 program of the 10 locked runs. New rule in the text, Sabian can say no: if only our own noise rule (0.5 to 2) fails, B1 hasn't failed, but nothing is said about the result before the cause is found.
- **14:15: the bug hunter was cut off** because the laptop slept twice between 13:07 and 14:15 (gaps in its own log). It reconnected by itself. 60 planted mistakes simulated so far, no conclusion yet.
- **14:17: three more agents started**: one reads the final text with fresh eyes, one compares the plan with the real Geant4 scripts, one reads the learning sources. **The fresh reader is back** (5 points, `research/audit/methodology_fresh.csv`): no wrong physics, constant, limit or cross reference. One gap would have blocked the clean check in step 8. A second one would have too, but the repo's `.gitignore` already has `node_modules/`, which the reader couldn't see. All five are in the text. One is a new rule that Sabian can refuse: if a locked test has to change after the tag but before any comparison with Geant4, steps 8 and 9 are repeated with a new tag, and that doesn't count as an attempt.
- **The study agent is back:** the sources in `LEARN.md` fit their topics. Added: where a source differs from our engine, one interview question per topic, two newer backup sources.
- **The script checker is back** (6 points, `research/audit/methodology_scripts.csv`): the plan fits the real Geant4 files, all field names and numbers match, and `run_b1.sh` can't overwrite the 10 locked runs. Two gaps could have changed a result: the hidden case didn't save its beam width, and nothing checked that B1 reads exactly the 10 right Geant4 files. All six are in the text. The scripts themselves are not changed, that's step 0. **Known gap in our records:** the Geant4 run behind 0.306993 (test 13) was never saved. Two separate Python simulations gave 0.3075 and 0.3073.
- **14:27: committed for a second look by agy** (Sabian's wish), before the bug hunter is back. Its fixes come in a later commit.
- **agy's second look is back** (8 points, `research/audit/methodology_agy2.csv`), on commit 2780b31. It recalculated the formulas, limits and statistics and found them right. All 8 points are right: six places where a builder or tester would have had to guess, two mistakes that every test misses (neither changes the dose), and two sentences that claimed too much. One of its code suggestions was wrong: its check says "not lost" for a lost device. Tested in Node, and a version that works is in the text now.
- **The bug hunter is back** (82 planted mistakes, 68 simulated, `research/audit/methodology_bugs.csv`). 16 that matter get past every test before B1, or can. None changes a B1 slice by more than about 0.12%, except a photon number cut to 23 bits, which adds noise. The worst: a photon number that goes through a 32-bit decimal looks perfect in B1, but photons repeat above 16.7 million, so it would hurt the hidden case. Claude checked that one: of 20,000 photon numbers near 400 million only 626 stay different. Extra checks are in tests 8, 9, 15 c), 17, 22 and `page`. Not simulated again by Claude.
- **Next:** Sabian says ok or no to the few rules Claude added, then OK to `METHODOLOGY.md`, then step 0.
- **Decided by Sabian, 25 Dec ("Yes, all five"):** (1) the tests are locked in two rounds; (2) the page tests every visitor's graphics card first and shows no dose if that fails; (3) if only our own noise check fails, B1 hasn't failed, but nothing is said about the result before the cause is found; (4) if a locked test turns out broken after the engine tag but before any comparison with Geant4, it's fixed and steps 8 and 9 are repeated with a new tag, and that isn't an attempt; (5) after a failed B1 the builder only hears "fail" and the cause, no slice doses. All five are already in `METHODOLOGY.md`. **Still open: his OK to the whole methodology.** Nothing is built before that.
- **14:42: all documents checked** because Sabian asked if they're complete. They weren't: the README was from 23 Dec, `AGENTS.md`, `CHECKLIST.md` and `research/README.md` from this morning, and `AI_MISTAKES.md` had nothing from this afternoon. All updated now.

## START HERE (25 Dec 2026, 14:45)

1. Sabian pushes, and clicks the usage reset before 15:00.
2. **Sabian says OK to `METHODOLOGY.md`.** Everything else for it is done. The newest extra checks (from the bug hunt) haven't been read by another AI.
3. After his OK: change the status line of `METHODOLOGY.md` (edit `research/methodology_source.txt`, then run `make_methodology.py`), then step 0 of section 10. No engine code before that.
4. Sabian learns with `LEARN.md` (on his laptop), starting with topic 1.
- **15:29:** Sabian is back, everything is pushed. He sent the methodology to two reviewers once more, with one question: is there anything that blocks building?
- **codex (first time) and agy (third time) are back** (`research/audit/methodology_codex.csv`): 3 + 1 points, all right, all fixed. Claude recalculated them with its own small engine (`research/audit/codex_methodology_check.py`, 11 seconds):
  - Test 16 b) and c) asked for something impossible. About 65 of 1 million photons fly through without a hit (74 and 60 with the two fixed seeds, the same as codex).
  - A beam square could stick out of the water. In codex's example 40% of the photons start outside. It's refused now. It can't happen in B1 or the hidden case.
  - All tests before B1 used a beam of 10 cm or a point, so an engine that always uses 10 cm would have passed. codex suggested a run with 8 cm, but that misses an engine that never goes above 10. Test 8 now uses 10, 4 and 20 cm, which catches all three kinds. A right engine still differs in 0 of 1,000 photons, the planted mistake in at least 353 (limit 20).
  - The mass of a picture cell (30 g) was missing.
- None of the four touches the locked B1 test or the Geant4 runs. No other AI has read these four fixes yet. No more review rounds planned.

- **15:49: another agy read the version with the four fixes** (29604f6). It checked the fixes, the constants, the formulas, the limits and the 10 Geant4 runs: right. One contradiction left: section 9.2 skipped one check in test 15 c), test 14 skipped all of them. Now nothing is skipped there, the sum of the photon numbers just has its own value (7,999,799,990,000, calculated by Claude). agy: everything else is ready to build.

- **15:51: another Claude Opus read the older version** (496aca7, before the five fixes). No blockers, ready to build. It wrote its own trial engine from sections 6 and 7. Its numbers, not repeated by Claude here:
  - B1 setup, 6 million photons: total dose 0.002% above Geant4, every slice within noise.
  - Share that ends at the 100 keV cutoff (test 13): 0.30684 ± 0.00038, the page says 0.306993. A third simulation that fits the number whose Geant4 run wasn't saved.
  - Hidden case at its hardest corner (50 keV, 28 cm): total 0.024% below a new Geant4 run, every slice within noise. It needs 209.7 million photons per run, the page says 210.
  - The same Geant4 seed three times gives the same file, except for the time.
  - Not checked by it: the graphics card, the 82 planted mistakes, the "3 in 10,000" of the noise rule.
  - It missed the five points that codex and agy found in that version. So "no blockers" from one reviewer isn't proof. The three files it saw changing were Claude's fixes.
- Sabian sends codex and agy one more prompt, about the five fixes (commit 652751e). Stop rule proposed by Claude: small slips get fixed without another round, only wrong physics or a wrong engine that passes everything needs one.

- **15:53: codex checked the five fixes** (652751e): all right. Two new points, both about settings that B1 and the hidden case never use:
  - The refusal of a beam that sticks out was only tested along x. Test 22 now tries all four sides.
  - A beam almost parallel to the surface: rounding moves the start by up to 14 cm. Recalculated: right. codex wanted to start the photons on the surface, but the locked `B1_TEST.md` says 1 mm before the water in both codes. So the start stays, and directions with a part below 0.01 towards the face are refused. At 0.01 the error is below 0.000001 cm.
- Claude's advice: no further round. Both points only touch settings we don't use, and nobody found wrong physics in five readings today by codex, agy and Opus.

- **15:54: two agy runs also checked the five fixes** (652751e and 8049485, the same methodology text). Both: all five right and complete, no blockers, ready to build. One simulated test 8 with its new widths: a right engine differs in 0 of 1,000 photons, the planted mistake in 429, 159 and 387 (Claude had at least 411, 130 and 353). Both missed codex's two points and called the sticking-out refusal complete. Their yes doesn't cover the fixes of those two.

- **16:02: which languages we have:** C, C++ and Lean 4 (4.36) work on Windows, C and C++ in Ubuntu. Rust is installed on Windows, but can't build anything, because the linker is missing. Rattle isn't installed. B1 needs none of them, so nothing gets changed now.
- **Why the engine isn't in Rust** (Sabian asked): WebGPU in the browser only takes WGSL. Rust would need a translator, and then a wrong dose could be our mistake or the translator's. For the code around the shader Rust would work, but B1 gains almost nothing from it.
- **Order decided by Sabian:** first the web app up to and including the neural network (B7), then a desktop app in Rust.

- **16:04: folder for the prompt maker** (Sabian's wish), the AI that writes one prompt per build step. **Decided by Sabian: Claude Opus 5.6 on medium effort**, before it was high. In the folder: its rules, a template and a history. It only repeats what the methodology says, marks gaps as open, and may not open the B1 results or the tester's own code, so it can't give them away to the builder. Not tried yet.
- **Found on the way:** once the builder writes in the repo's log, `publish.py` would overwrite it with the version from the Windows folder. Has to be solved before step 0.

- **16:06: correction to the prompt maker line above.** Claude mixed up the two agents. Sabian's plan from 23 Dec, looked up in his own words and his drawing: the **orchestrator** (Opus high) reads the results and writes the prompt, the **prompt maker** (Opus medium, "prompify" back then) checks it against `METHODOLOGY.md`. Good goes to Sabian, bad goes back, unsure means reading the research first. So the effort levels haven't changed, and there are two folders now.
- Results reach the orchestrator through `git pull` (Sabian): the builder writes its report in this log and commits it, Sabian pushes. Each of the two has its own copy from GitHub, without the B1 results and the tester's own shaders, because the builder may not know those. The copies pull fine. The loop itself hasn't been tried.

- **16:16: who does what in the build, decided by Sabian:** builder = Claude Opus 5.6 on low effort, tester = Gemini Helium on high, checker = GPT Astra in Codex. Three different companies, and nobody checks their own work. Claude's advice, not decided: if the builder fails the same way twice, one effort level higher.
- **Metrics and a scoreboard** (Sabian's wish, after the system of an earlier project of his): four gates first (the numbers are within the limits, only the right files changed, no limit or lock touched, committed and logged), then a score out of 100. Over a limit or below 80 points: the step goes back with a fix prompt. A good score never makes up for a failed gate.
  - 51 limits, each with its exact words from `METHODOLOGY.md`. The script stops if one of them is no longer in there. Tried with 14 made-up cases (over the limit, missing number, NaN, no result file and so on), all 14 judged right.
  - One job may take 500 ms (methodology). Sabian's goal of about 100 ms is written next to it, but missing it doesn't send a step back.
  - The AIs never see their score, only what has to be fixed. B1 and the hidden case never get numbers there.
- It's all on Sabian's laptop for now, not in the repo.

- **16:23: a protocol and skills for every AI in the build** (Sabian's wish: enough instructions, rules, goals and what to report back, and he doesn't want to start skills himself).
  - `protocol-project3` runs before and after every prompt: time, usage, right role, clean repo, then the numbers against their limits, what wasn't checked, the cost, and the next step. Taken over from the protocol of an earlier project of his.
  - The others: `webdose-task-brief`, `webdose-build`, `webdose-test`, `webdose-check`, `webdose-find-cause`, and the public `karpathy-guidelines`.
  - The orchestrator names the skills in every prompt, the prompt maker checks that they fit, the AI starts them. If a skill is useful for Sabian himself, the prompt maker recommends it with the prompt. If the same mistake comes back, the orchestrator proposes a new line for a skill, and Sabian decides.
  - One source, copied to the five folders by a script that also checks they're equal. Codex and agy were asked what they see in their folder: their rules and exactly the right skills.
  - All of it is on Sabian's laptop, not in the repo. No real step has gone through the loop yet.

- **16:24: Sabian only passes things on** ("my job is literally a human API"). In the protocol he gives one usage number at the start and one at the end. The AIs read the clock, work out minutes and cost and write the log. No number: "unknown", and nobody waits. The prompt maker puts the protocol command on top of the finished prompt, so it's one paste.
- The three Claude folders were asked for their role: all three named the right job, model and skills, and all three stop while the methodology is a draft.

## START HERE (25 Dec 2026, 15:54)

1. Sabian pushes.
2. **Sabian says OK to `METHODOLOGY.md`.** Everything else for it is done.
3. After his OK: change the status line of `METHODOLOGY.md` (edit `research/methodology_source.txt`, then run `make_methodology.py`), then step 0 of section 10. No engine code before that.
4. Sabian learns with `LEARN.md` (on his laptop), starting with topic 1.

- **16:25: Sabian approved the methodology** ("OK, approved"). The status line, AGENTS, the checklist and both readmes say so, and the commit gets the tag `methodology-approved`. From now on every change to `METHODOLOGY.md` needs his OK, a date and a reason here.
- **One home for this log and for `AI_MISTAKES.md`: the repo.** Before, Claude's script copied them from a Windows folder and would have overwritten what the build agents write. Now it copies them the other way, and stops if the Windows copy has lines of its own. The commit script no longer picks up files of a running step.
- What isn't known yet: nothing has run on the graphics card, and no step has gone through the prompt loop.

- **16:35: warm-up of the five agents.** Four passed: builder, tester, orchestrator and prompt maker know their role, see the approved plan, and the builder and the tester can write in the repo. The checker (Astra) couldn't reach Ubuntu. Tested: Codex's sandbox can't start it ("access denied").
  - **Decided by Sabian:** Codex may run Ubuntu commands outside its sandbox, only in the checker's folder. Commands that delete or stop Ubuntu are forbidden there. The rule was tried on its own, the warm-up has to show if it's enough.
  - The checker works on high effort, because it's the last one to look before B1.
  - Step 0 waits until all five pass (Sabian).
- Two gaps in our loop that the agents found: step 0 makes no result file, so somebody else than the builder has to run its check (Claude in the planning chat does). And the prompt maker commits nothing, so there is nothing to push after a check.

- **16:41: all five agents pass the warm-up.** The rule for the checker is enough: it reads and writes in the repo now. It couldn't say which effort level it runs on, so Sabian looks at that in the tool itself. Step 0 can start.

## START HERE (25 Dec 2026, 16:25)

1. Sabian pushes.
2. **Step 0 of section 10** through the loop: orchestrator writes the prompt, prompt maker checks it, Sabian pastes it into the builder.
3. The builder writes its report below this line, commits, Sabian pushes, and the orchestrator goes on.
4. Sabian learns with `LEARN.md` (on his laptop), starting with topic 1.

## 2026-12-25 17:05 · Step 0, try 1 · builder, Claude Opus 5.6, low
- Prompt: step-00_v2
- Result: PASS
- Numbers: no measurements in this step. Versions, read from the installed tools, the same as in `environment.yml` and `package.json`:

| Tool | Version | File |
|---|---|---|
| Python | 3.13.18 | `environment.yml` |
| numpy | 2.5.5 | `environment.yml` |
| scipy | 1.18.1 | `environment.yml` |
| Node.js | 26.15.1 | `environment.yml` |
| TypeScript | 7.0.2 | `environment.yml` |
| `@webgpu/types` | 0.1.74 | `package.json` |

- Rules built: section 4 (tools, LF), section 5 (folders), 7.5 and 7.6 (`Settings`, `run`, `shaderText`, `layout.json`), section 10 step 0 and 11.4 (`run_b1.sh`).
- Files changed: `environment.yml`, `package.json`, `package-lock.json`, `tsconfig.json`, `.gitattributes`, `.gitignore`, `engine/layout.json`, `engine/engine.ts`, `geant4-reference/run_b1.sh`, `LOG.md`
- One extra option in `tsconfig.json`: `skipLibCheck`. TypeScript 7.0.2 has the WebGPU types in its own browser library too, so together with `@webgpu/types` every type exists twice ("Duplicate identifier"). The option only stops `tsc` from checking the type files themselves. Tried with two small files: normal WebGPU code compiles, and a wrong type, a wrong word and a missing function are all still errors.
- `layout.json` is the same as the block in 7.6, byte for byte (`cmp`).
- `run_b1.sh`, tested with a fake `b1ref` in a throwaway copy with its own git, now deleted. The script there was the same file (`cmp`). 0 failed checks:

| Test | Real output |
|---|---|
| no argument, `0`, `abc`, `01`, `-1`, `1.5`, empty, `1 2` | "give the attempt, a whole number from 1 up (attempt 0 is finished)", code 1, nothing new in `results/` |
| changed file, new file in `geant4-reference/`, changed `B1_TEST.md` | "not committed, stopping:" and the file, code 1, nothing new in `results/` |
| attempt 1 stopped during run 53 | `run_50.json run_51.json run_52.json run_53.json.part` |
| started again | "is finished, skipping" for 50 to 52, then only seeds 1000153 to 1000159. Finished files: same SHA-256 and time. `info.txt` keeps its old lines |
| attempt 1 at the end | ten files, seeds 1000150 to 1000159, 14000000 photons, 12 threads, no `.part`, "all 10 runs OK" |
| attempt 2, error in run 51 | code 3, `run_50.json run_51.json.part`, attempt 1 unchanged |
| attempt 0 after all of this | same SHA-256 and time |

- Failed on the way: the first `tsc` gave "Duplicate identifier" errors (cause and fix above). My first check of `skipLibCheck` found no files, because `tsc` leaves out `build/` by itself. Fixed, then it ran.
- Also changed in `run_b1.sh`: if `git status` itself fails, the script now stops. Before, that looked the same as "everything is committed".
- Not checked: `run_b1.sh` with the real `b1ref`. Two starts of the same attempt at the same time would write the same files, the script doesn't notice that.
- Questions: the script has no highest attempt. Section 9.1 keeps seeds up to 1,999,999 for B1, so from attempt 10000 on the seeds would leave that range. Far away, so nothing was added.
- Time: 3 min · Usage: before unknown, after unknown, cost unknown
- Next: Sabian pushes, Claude in the planning chat runs the "done when" checks, then the orchestrator writes the prompt for step 1 (tester).

## 2026-12-25 17:09 · Step 0, try 1 · gate 1, checked by Claude in the planning chat

**Gate 1: pass.** Checked on commit 8f4842e, not from the builder's report:

| Check | Result |
|---|---|
| `git status --porcelain -- results/b1/geant4` | nothing |
| `git diff --quiet methodology-approved -- results/b1/geant4` | 0 |
| SHA-256 of the 10 locked Geant4 files and `info.txt`, against a list made before step 0 | all 11 the same |
| `tsc -p .` in the environment `webdose` | no errors. A wrong function name and a wrong type in a test file are both caught, also with `skipLibCheck` |
| Versions of the installed tools | the same as in `environment.yml` and `package.json` |
| `layout.json` against section 7.6 | same 21 names, numbers and order |
| `engine.ts` against section 7.5 | same fields, arguments and types |
| `run_b1.sh`, with another fake `b1ref` than the builder's, in a throwaway copy | 18 of 18: seven wrong attempts, a new and a changed file, a stop in the middle, going on, seeds, an error in a run, attempts 0 and 1 untouched |
| Files changed | only the ones in the prompt |

Not checked: `run_b1.sh` with the real Geant4 program. Known and left as it is: two starts of the same attempt at once aren't noticed.

**Decided by Sabian for step 0,** because the methodology doesn't cover it: the exact "done when" commands, `run_b1.sh` refuses no attempt and attempt 0, a run is written as `.part` first and renamed when it's finished, the script is tested with a fake `b1ref`, no filler files for empty folders, the environment is called `webdose`, `module` and `target` are `esnext`.

**How we work, changed today (Sabian's idea):** he only types `read-project3` in every tab. A script copies a prompt that was reviewed as good, word for word, into the folder of the agent. Tested with 13 cases, all right. Step 1 is its first real use. Step 0 was the trial run of the loop and was still pasted by hand.

**Fixed on the way (Claude):** `research/figures/prisma_flow.svg` had Windows line endings, which would have shown up as changed in every new copy because of the new `.gitattributes`.

**Next:** Sabian pushes. The orchestrator scores step 0 and writes the prompt for step 1 (tester).

## 2026-12-25 18:10 · Step 1, try 1 · tester, Gemini Helium, high
- Prompt: step-01_v2
- Result: PASS
- Numbers:
  - `selftest` (commit `1197a23`): **132 version checks, 0 wrong versions passed (limit 0), 0 wrong answers of `b1_statistics.py` (limit 0)** → `results/tests/selftest_summary_20261225_181024.json`
  - `stub` (commit `3891115`, NVIDIA GeForce RTX 3050 6GB Laptop, `nvidia`/`ampere`, driver `610.91`, Chrome `159.0.8154.113`, `engine.js` SHA-256 `4a618be1558427e69d583a34d2ffd12954662d3306b9254240cfeafec658e6b1`): **all tests PASS (with Sabian's new `LOG_ULP_LIMIT = 4`), all 8 Test 3 mutants FAIL, Test 17 stub right PASS & both mutants FAIL, Test 22 right PASS (26+1) & all 6 mutants FAIL** → `results/tests/stub_*_20261225_1757*.json` (never counts as an engine pass)
  - `tsc -p .`: **0 errors** (exit `0`)
- **Sabian's decision (25 Dec 2026, Test 3):** `LOG_ULP_LIMIT` for `log` outside `[0.5, 2]` changed from **3 ULP** to **4 ULP** in `tests/device_test.ts` and `tests/TESTS.csv` only (commit `3891115`). All other limits unchanged, including `LOG_ABS_LIMIT = 2 ** -21`. Reason: RTX 3050 reached `3.325059 ULP` vs exact 64-bit (`3 ULP` vs `f32(exact)`) on **1,254** of `2^23` values of `unit` below `0.5` (worst: `idx=3256831`, `x=0.3882445693016052`, exact `-0.9461198046838659`, GPU `-0.9461196064949036`, err `1.9818896235257455e-07`, ULP `5.960464477539063e-08`). Old result files including the 3-ULP FAIL (`stub_t3_20261225_173625.json`) were kept. `METHODOLOGY.md` was NOT touched; the planning chat updates it.
- Files changed: `tests/TESTS.csv`, `tests/reference.py`, `tests/checks.py`, `tests/b1_statistics.py`, `tests/wrong_versions.py`, `tests/device_test.ts`, `tests/harness.ts`, `tests/harness.html`, `tests/run.py`, `tests/stub/functions.wgsl`, `tests/stub/engine.ts`, `tests/shaders/t01_philox.wgsl`, `tests/shaders/t02_unit.wgsl`, `tests/shaders/t04_mu.wgsl`, `tests/shaders/t05_add64.wgsl`, `tests/shaders/t06_photon_number.wgsl`, `tests/shaders/t07_start_point.wgsl`, `tests/shaders/t10_scatter.wgsl`, `tests/shaders/t11_turn.wgsl`, `tests/shaders/t15a_errors.wgsl`, `results/tests/*`, `LOG.md`, `AI_MISTAKES.md`. Nothing changed in `engine/`, `METHODOLOGY.md`, `B1_TEST.md`, `geant4-reference/`, or `results/b1/geant4/`. No `LOCK.csv` written, no tags set, no push.
- Commands:
  - `~/.local/bin/micromamba run -n webdose python -u tests/run.py selftest` → `selftest: 132 version checks, slipped=0, b1_stats_wrong=0 -> PASS`, exit `0` (commit `1197a23`, ~12m30s)
  - `~/.local/bin/micromamba run -n webdose python tests/run.py stub` → all PASS/mutants FAIL, exit `0` (commit `3891115`, ~39s; no TS/WGSL/TESTS.csv/run.py changes since `3891115`)
  - `~/.local/bin/micromamba run -n webdose tsc -p .` → exit `0`
  - Throwaway copy (`build/tmp_repo_test` + `build/tmp_copy_test`, deleted afterwards, nothing copied from `results/`): `lock 1` (11 entries), `lock 2` (23 entries), `copy` (31 files + `commit.txt` 32 lines), `page` (synthetic valid dose.json → PASS; B1 seed 1000000 → refused exit 1), `b1 0` (no tag → refused exit 1), `hidden` (no tag → refused exit 1), `again` (missing file → refused exit 1).
- Failed on the way:
  1. `stub` on `a2af50b`: `GPUAdapter` consumed error in Test 22 `device_destroyed` (fixed in `345fdfa` by requesting a fresh adapter).
  2. `stub` on `345fdfa`: `uncapturedError` (`Invalid CommandBuffer`) hidden in `stub_ERROR` (logging added in `beb8834` and `3e41ccc`).
  3. `stub` on `3e41ccc`: WGSL reserved keyword `target` in `tests/shaders/t05_add64.wgsl` (renamed to `ctr` in `ce40b49`).
  4. `stub` on `ce40b49`: Test 3 right FAILED at 3 ULP limit (`log_unit_ulp_out = 3.33`, 1,254 values > 3 ULP); stopped and asked Sabian; Sabian raised `LOG_ULP_LIMIT` to 4 ULP (`3891115`).
  5. Single-threaded `selftest` cancelled after 5m16s (~33 min estimate); parallelized 24 distinct 14M runs across 8 cores + reused post-counter mutations (`65e9559`).
  6. `selftest` on `65e9559`: 130/132 passed; Test 14 and Test 17s right reference failed due to `if not np.any(is_c): break` leaving `ph` non-empty and falsely incrementing `errors[8]` (word 2268). Fixed with `ph = ph[:0]` (`1197a23`).
  7. First `build/test_other_cmds.sh` run failed `copy` because `.gitignore` wasn't copied into the throwaway repo so `__pycache__/` looked uncommitted; fixed in the throwaway script.
- Not checked:
  - `small`, `quick`, `big`, `full`, `serve`, `again` (valid result file), `b1` (with real tag/engine runs), `hidden` (with real tag/engine runs) have never run with an engine because `engine/` isn't built yet.
  - `stub` was run on commit `3891115` rather than re-run after the Python-only `tests/reference.py` fix in `1197a23` (`git diff --stat 3891115 HEAD` on `tests/device_test.ts`, `tests/harness.ts`, `tests/shaders`, `tests/stub`, `tests/TESTS.csv`, `tests/run.py` is empty).
  - Driver shader cache cannot be cleared by Chrome's fresh `--user-data-dir` profile (section 4).
- Questions: none (Sabian already decided `LOG_ULP_LIMIT = 4` ULP; `METHODOLOGY.md` update stays with planning chat).
- Time: 45 min · Usage: before unknown, after used 15% (remaining 85%), cost unknown
- Next: Sabian pushes, then checker (step 2) compares `tests/` line by line with sections 7, 9 and 11.

### Step 1 `b1_statistics.py` synthetic self-test (`20261225_181024`)

| Case | Expected | Got | Check | Note |
|---|---|---|---|---|
| equal_runs | PASS | PASS | OK | `total_diff=0.0012%` |
| last_slice_1.2pct_off | FAIL | FAIL | OK | `last_low=1.160%` |
| 29_slices | FAIL | FAIL | OK | `['run[0]:slice_keV: expected length 30, got 29']` |
| 9_runs | FAIL | FAIL | OK | `['expected 10 runs each, got 9 and 10']` |
| nan_value | FAIL | FAIL | OK | `['run[0]:slice_keV: contains NaN or Inf']` |
| empty_file | FAIL | FAIL | OK | `load_json_strict must reject empty file` |
| div_by_max_distinguished | PASS | PASS | OK | `right=False wrong_by_max=True wrong_last_diff=0.197%` |

### Step 1 `selftest` table — §9.4 core and right reference (86 checks, `20261225_181024`)

| Test | Version | Expected | Got | Measured | Limit |
|---|---|---|---|---|---|
| 10 | RIGHT reference | PASS | PASS | `chi2=59.34, e_rel=0.000016%, bad_ok=0` | `chi2<111.1; e_rel<=0.0005%; bad_ok=0` |
| 10 | u1 and u2 from same word | FAIL | FAIL | `chi2=30947542.09, e_rel=0.000016%, bad_ok=0` | `chi2<111.1; e_rel<=0.0005%; bad_ok=0` |
| 10 | gives up after 8 tries | FAIL | FAIL | `chi2=869624.03, e_rel=0.000016%, bad_ok=336000` | `chi2<111.1; e_rel<=0.0005%; bad_ok=0` |
| 11a | RIGHT reference | PASS | PASS | `dot=0.000001, comp=0.000000, chi2=53.62` | `dot<=0.0005; comp<=0.001; chi2<89.9` |
| 11a | turns as if always along z | FAIL | FAIL | `dot=2.000000, comp=2.000000, chi2=53.57` | `dot<=0.0005; comp<=0.001; chi2<89.9` |
| 11a | g is always 1 | FAIL | FAIL | `NaN/Inf` | `dot<=0.0005; comp<=0.001; chi2<89.9` |
| 11b | RIGHT reference | PASS | PASS | `max_err=0.000000 (949 photons)` | `dot<=0.0005` |
| 12 | RIGHT reference | PASS | PASS | `compton=4.29952 (0.021%), pe=0.11341 (0.014%), left=188.418 (0.019%)` | `compton<=0.12%; pe<=0.4%; left<=0.11%` |
| 12 | photoelectric x 1.5 | FAIL | FAIL | `compton=4.19844 (2.371%), pe=0.13564 (19.576%), left=187.027 (0.719%)` | `compton<=0.12%; pe<=0.4%; left<=0.11%` |
| 12 | same word for path and type | FAIL | FAIL | `compton=4.51317 (4.948%), pe=0.08930 (21.273%), left=189.922 (0.817%)` | `compton<=0.12%; pe<=0.4%; left<=0.11%` |
| 13 | RIGHT reference | PASS | PASS | `share=0.307172 (0.058%)` | `within 0.8% of 0.306993` |
| 13 | cutoff fixed at 10 keV | FAIL | FAIL | `share=0.000000 (100.000%)` | `within 0.8% of 0.306993` |
| 13 | cutoff 5% too high | FAIL | FAIL | `share=0.324230 (5.615%)` | `within 0.8% of 0.306993` |
| 14 | RIGHT reference | PASS | PASS | `OK` | `all 6 rules exact` |
| 14 | lowest 8 bits of deposit cut off | FAIL | FAIL | `energy 135227939911936+79100490996400 != 214328473600000` | `all 6 rules exact` |
| 14 | dose picture one slice too deep | FAIL | FAIL | `picture slice mismatch at slices [0, 1, 2, 3, 4]` | `all 6 rules exact` |
| 15_static | missing check W_ERRORS+0u | FAIL | FAIL | `8/9 exact; bad: check(in_range(E, 10.0, 512.0), W_ERRORS + 0u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+1u | FAIL | FAIL | `8/9 exact; bad: check(in_range(m.x + m.y, 0.09, 6.0), W_ERRORS + 1u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+2u | FAIL | FAIL | `8/9 exact; bad: check(in_range(path, 0.0, 1000.0), W_ERRORS + 2u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+3u | FAIL | FAIL | `8/9 exact; bad: check(k >= 0 && k <= 29 && bx >= 0 && bx <= 29 && by >= 0 && by <= 29, W_ERRORS + 3u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+4u | FAIL | FAIL | `8/9 exact; bad: check(s.ok, W_ERRORS + 4u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+5u | FAIL | FAIL | `8/9 exact; bad: check(in_range(s.energy, 1.0, E), W_ERRORS + 5u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+6u | FAIL | FAIL | `8/9 exact; bad: check(in_range(t.w, 0.99, 1.01), W_ERRORS + 6u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+7u | FAIL | FAIL | `8/9 exact; bad: check(in_range(dot(t.xyz, t.xyz), 0.9999, 1.0001), W_ERRORS + 7u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+8u | FAIL | FAIL | `8/9 exact; bad: check(false, W_ERRORS + 8u) (count=0)` | `each of 9 calls exactly once` |
| 15a | RIGHT reference | PASS | PASS | `got=[5, 5, 5, 5, 5, 5, 5, 5, 5]` | `all 9 words exact` |
| 15a | one counter never goes up | FAIL | FAIL | `got=[5, 5, 5, 5, 0, 5, 5, 5, 5]` | `all 9 words exact` |
| 15a | check lets NaN through | FAIL | FAIL | `got=[4, 4, 4, 4, 4, 4, 4, 4, 4]` | `all 9 words exact` |
| 15c | RIGHT reference | PASS | PASS | `0.0000%` | `L1/sum <= 0.5%` |
| 15c | photon number through 32-bit float | FAIL | FAIL | `11.8735%` | `L1/sum <= 0.5%` |
| 16 | x and y swapped in profiles | FAIL | FAIL | `16a:F 16b:F 16c:P 16d:F \| z=5 mean_x=-0.979 not in [1,2.6]; z=5 mean_y=1.954 not in [-1.6,-0.3]; z=15 mean_x=-0.957 not in [1,2.6]; z=15 mean_y=1.723 not in [-1.6,-0.3]; z=25 mean_x=-0.846 not in [1,2.6]; z=25 mean_y=1.933 not in [-1.6,-0.3]` | `starts/hits in [-3,7]x[-6,4]; mean x in [1,2.6] y in [-1.6,-0.3]` |
| 16 | x mirrored | FAIL | FAIL | `16a:F 16b:P 16c:P 16d:F \| start out of range x=[-7.00,3.00] y=[-6.00,4.00]; start missing tails max_x=3.00 min_y=-6.00; first hit out of range x=[-7.00,3.00] y=[-6.00,4.00]` | `starts/hits in [-3,7]x[-6,4]; mean x in [1,2.6] y in [-1.6,-0.3]` |
| 16 | dose one slice too deep | FAIL | FAIL | `16a:P 16b:F 16c:F 16d:F \| slice != first_hits * 125829120; profile sum mismatch at slice 5; profile wrong bin at slice 5 (px[16]=6927522201600, py[13]=6927522201600, sl=9545522872320); profile sum mismatch at slice 15; profile wrong bin at slice 15 (px[16]=276320747520, py[13]=276320747520, sl=377361530880); profile sum mismatch at slice 25; profile wrong bin at slice 25 (px[16]=9185525760, py[13]=9185525760, sl=15602810880); picture not all in x bin 16` | `exact sums, x bin 16, y bin 13` |
| 16 | x profile one bin off | FAIL | FAIL | `16a:F 16b:F 16c:P 16d:F \| z=5 mean_x=2.938 not in [1,2.6]; z=15 mean_x=2.686 not in [1,2.6]; z=25 mean_x=2.846 not in [1,2.6]` | `starts/hits in [-3,7]x[-6,4]; mean x in [1,2.6] y in [-1.6,-0.3]` |
| 16 | side profiles from next slice | FAIL | FAIL | `16a:P 16b:F 16c:P 16d:F \| profile sum mismatch at slice 5; profile wrong bin at slice 5 (px[16]=5066887004160, py[13]=5066887004160, sl=6927522201600); profile sum mismatch at slice 15; profile wrong bin at slice 15 (px[16]=207743877120, py[13]=207743877120, sl=276320747520); profile sum mismatch at slice 25; profile wrong bin at slice 25 (px[16]=7172259840, py[13]=7172259840, sl=9185525760)` | `exact sums, x bin 16, y bin 13` |
| 16 | dose picture one x bin off (clamped) | FAIL | FAIL | `16a:P 16b:F 16c:F 16d:F \| picture not all in x bin 16` | `exact sums, x bin 16, y bin 13` |
| 16 | profiles with 3 cm instead of 2 | FAIL | FAIL | `16a:P 16b:P 16c:F 16d:F \| side profiles not all 0` | `profiles=0; picture in x bin 17` |
| 16 | photoelectric energy missing in profiles | FAIL | FAIL | `16a:P 16b:F 16c:P 16d:F \| profile sum mismatch at slice 5; profile wrong bin at slice 5 (px[16]=3948895272960, py[13]=3948895272960, sl=6927522201600); profile sum mismatch at slice 15; profile wrong bin at slice 15 (px[16]=156908912640, py[13]=156908912640, sl=276320747520); profile sum mismatch at slice 25; profile wrong bin at slice 25 (px[16]=4781506560, py[13]=4781506560, sl=9185525760)` | `exact sums, x bin 16, y bin 13` |
| 16 | cutoff energy missing in profiles | FAIL | FAIL | `16a:P 16b:F 16c:P 16d:P \| profile sum mismatch at slice 5; profile wrong bin at slice 5 (px[16]=2978626928640, py[13]=2978626928640, sl=6927522201600); profile sum mismatch at slice 15; profile wrong bin at slice 15 (px[16]=119411834880, py[13]=119411834880, sl=276320747520); profile sum mismatch at slice 25; profile wrong bin at slice 25 (px[16]=4404019200, py[13]=4404019200, sl=9185525760)` | `exact sums, x bin 16, y bin 13` |
| 16 | slice of first hit used for all later hits | FAIL | FAIL | `16a:P 16b:P 16c:P 16d:F \| slices=26.7075%, profiles=16.2906%, picture=26.9779%` | `slices<=0.1%; profiles<=0.5%; picture<=0.5%` |
| 16 | x and y bin of first hit used for all later hits | FAIL | FAIL | `16a:P 16b:P 16c:P 16d:F \| slices=0.0000%, profiles=24.7422%, picture=34.1311%` | `slices<=0.1%; profiles<=0.5%; picture<=0.5%` |
| 16a | RIGHT reference | PASS | PASS | `OK` | `starts/hits in [-3,7]x[-6,4]; mean x in [1,2.6] y in [-1.6,-0.3]` |
| 16b | RIGHT reference | PASS | PASS | `OK` | `exact sums, x bin 16, y bin 13` |
| 16c | RIGHT reference | PASS | PASS | `OK` | `profiles=0; picture in x bin 17` |
| 16d | RIGHT reference | PASS | PASS | `slices=0.0000%, profiles=0.0000%, picture=0.0000%` | `slices<=0.1%; profiles<=0.5%; picture<=0.5%` |
| 17s | RIGHT reference | PASS | PASS | `all identical` | `all counters and record identical (except run_number)` |
| 17s | dose added in float32 per job | FAIL | FAIL | `rev: 34 result words differ (first=0)` | `all counters and record identical (except run_number)` |
| 17s | job number used in random numbers | FAIL | FAIL | `J/2: 2156 result words differ (first=0)` | `all counters and record identical (except run_number)` |
| 18 | RIGHT reference | PASS | PASS | `unreachable=0, chi2=23.62 (df=20)` | `unreachable=0; chi2<65.42 (df=20)` |
| 18 | distance taken along z instead of beam | FAIL | FAIL | `unreachable=0, chi2=853911.75 (df=20)` | `unreachable=0; chi2<65.42 (df=20)` |
| 1 | RIGHT reference | PASS | PASS | `official_bad=0, random_bad=0` | `0 mismatches (3 official + 4096 random)` |
| 1 | 7 rounds instead of 10 | FAIL | FAIL | `official_bad=3, random_bad=4096` | `0 mismatches (3 official + 4096 random)` |
| 1 | two key steps swapped | FAIL | FAIL | `official_bad=3, random_bad=4096` | `0 mismatches (3 official + 4096 random)` |
| 20 | RIGHT reference | PASS | PASS | `worst c=0.032%, p=0.058%, l=0.028%` | `compton<=0.17%; pe<=0.6%; left<=0.17%` |
| 20 | box ends at x=14 instead of 15 | FAIL | FAIL | `worst c=9.749%, p=9.316%, l=17.145% (+x: c=0.605% p=0.157% l=1.372%; -x: c=9.749% p=9.316% l=17.145%)` | `compton<=0.17%; pe<=0.6%; left<=0.17%` |
| 2 | RIGHT reference | PASS | PASS | `u(0)=5.96046448e-08, u(max)=0.99999994` | `exact 2^-24 and 1 - 2^-24` |
| 2 | without +0.5 | FAIL | FAIL | `u(0)=0, u(max)=0.999999881` | `exact 2^-24 and 1 - 2^-24` |
| 4 | RIGHT reference | PASS | PASS | `tab_bad=0, half=0.00015%, e10=0.00000%, e512=0.00010%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 4 | row not kept to 254 (log +2 ULP, oob=0) | FAIL | FAIL | `tab_bad=0, half=0.00041%, e10=0.00015%, e512=100.00000%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 4 | photoelectric x 1.5 | FAIL | FAIL | `tab_bad=0, half=50.00022%, e10=50.00001%, e512=50.00015%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 4 | no straight line between rows | FAIL | FAIL | `tab_bad=0, half=3.23601%, e10=0.00000%, e512=4.24418%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 4 | Klein-Nishina formula instead of table | FAIL | FAIL | `tab_bad=0, half=45.94948%, e10=45.50764%, e512=0.40307%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 5 | RIGHT reference | PASS | PASS | `all exact` | `all 6 sub-checks exact` |
| 5 | no carry to high word | FAIL | FAIL | `0xffffffff+1=0; 3x=2134886912; one=3347116913!=71780052303410033; mod30 mismatch` | `all 6 sub-checks exact` |
| 6 | RIGHT reference | PASS | PASS | `size=4194304, bad=0` | `every counter 0..4194303 == 1` |
| 6 | end of job not checked | FAIL | FAIL | `size=4194304, bad=1312` | `every counter 0..4194303 == 1` |
| 7 | RIGHT reference | PASS | PASS | `outside=0, chi2=114.86` | `outside=0; chi2<180.8` |
| 7 | beam 10.2 cm wide | FAIL | FAIL | `outside=38820, chi2=1609.18` | `outside=0; chi2<180.8` |
| 7 | x and y from same word | FAIL | FAIL | `outside=0, chi2=9000189.72` | `outside=0; chi2<180.8` |
| 8 | RIGHT reference | PASS | PASS | `8a:PASS(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8b:PASS(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8c:PASS(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0)` | `all 3 beams within limits` |
| 8 | same word for path and type | FAIL | FAIL | `8a:FAIL(life_diff=112, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| life_diff=112>20) \| 8b:FAIL(life_diff=651, start=0.00e+00, path_r=0.002, place_r=0.002, cos=9.99e-01, dir=9.99e-01, slice_bad=0, type_bad=489 \| type_bad=489; cos=0.999246>0.00001; dir=0.999246>0.001; life_diff=651>20) \| 8c:PASS(life_diff=5, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | same word for type and turn angle | FAIL | FAIL | `8a:FAIL(life_diff=477, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.90e+00, slice_bad=0, type_bad=0 \| dir=1.90184>0.001; life_diff=477>20) \| 8b:FAIL(life_diff=163, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.97e+00, slice_bad=0, type_bad=0 \| dir=1.96939>0.001; life_diff=163>20) \| 8c:FAIL(life_diff=534, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.79e+00, slice_bad=0, type_bad=0 \| dir=1.79397>0.001; life_diff=534>20)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | same word for path and turn angle | FAIL | FAIL | `8a:FAIL(life_diff=468, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.96e+00, slice_bad=0, type_bad=0 \| dir=1.96357>0.001; life_diff=468>20) \| 8b:FAIL(life_diff=160, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.99e+00, slice_bad=0, type_bad=0 \| dir=1.99082>0.001; life_diff=160>20) \| 8c:FAIL(life_diff=526, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.83e+00, slice_bad=0, type_bad=0 \| dir=1.83274>0.001; life_diff=526>20)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | same word for type and turn angle from step 2 on | FAIL | FAIL | `8a:FAIL(life_diff=429, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| life_diff=429>20) \| 8b:FAIL(life_diff=159, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| life_diff=159>20) \| 8c:FAIL(life_diff=387, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| life_diff=387>20)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | turn angle only from 0 to pi | FAIL | FAIL | `8a:FAIL(life_diff=471, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.99e+00, slice_bad=0, type_bad=0 \| dir=1.99016>0.001; life_diff=471>20) \| 8b:FAIL(life_diff=162, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.96e+00, slice_bad=0, type_bad=0 \| dir=1.96361>0.001; life_diff=162>20) \| 8c:FAIL(life_diff=512, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.85e+00, slice_bad=0, type_bad=0 \| dir=1.84566>0.001; life_diff=512>20)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | vacuum treated as water | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=853.050, cos=0.00e+00, dir=1.86e-07, slice_bad=1, type_bad=0 \| place_ratio=853.0496>1; slice_bad=1) \| 8b:FAIL(life_diff=2, start=0.00e+00, path_r=0.002, place_r=2520.105, cos=0.00e+00, dir=1.86e-07, slice_bad=1, type_bad=0 \| place_ratio=2520.1053>1; slice_bad=1) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=861.301, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| place_ratio=861.3013>1)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | 0.0001 cm added to every flight | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=9.747, place_r=9.747, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| path_ratio=9.7475>1; place_ratio=9.7475>1) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=9.923, place_r=9.923, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| path_ratio=9.9231>1; place_ratio=9.9231>1) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=9.748, place_r=8.442, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| path_ratio=9.7475>1; place_ratio=8.4416>1)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | tilted beam starts straight in front of face | FAIL | FAIL | `8a:PASS(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8b:PASS(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8c:FAIL(life_diff=11, start=4.08e-02, path_r=0.004, place_r=3979.424, cos=9.92e-01, dir=9.22e-01, slice_bad=20, type_bad=5 \| start=0.0408251>0.00001; place_ratio=3979.4242>1; slice_bad=20; type_bad=5; cos=0.991717>0.00001; dir=0.922015>0.001)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | beam width always 10 cm if > 0 | FAIL | FAIL | `8a:PASS(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8b:FAIL(life_diff=1, start=3.00e+00, path_r=0.002, place_r=279300.410, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| start=2.99668>0.00001; place_ratio=279300.4095>1) \| 8c:FAIL(life_diff=212, start=4.99e+00, path_r=0.004, place_r=422053.227, cos=0.00e+00, dir=1.86e-07, slice_bad=59, type_bad=59 \| start=4.99446>0.00001; place_ratio=422053.2272>1; slice_bad=59; type_bad=59; life_diff=212>20)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | beam width never above 10 cm | FAIL | FAIL | `8a:PASS(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8b:PASS(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8c:FAIL(life_diff=212, start=4.99e+00, path_r=0.004, place_r=422053.227, cos=0.00e+00, dir=1.86e-07, slice_bad=59, type_bad=59 \| start=4.99446>0.00001; place_ratio=422053.2272>1; slice_bad=59; type_bad=59; life_diff=212>20)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | beam width never below 10 cm | FAIL | FAIL | `8a:PASS(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8b:FAIL(life_diff=1, start=3.00e+00, path_r=0.002, place_r=279300.410, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| start=2.99668>0.00001; place_ratio=279300.4095>1) \| 8c:PASS(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | Compton hit not counted at cutoff | FAIL | FAIL | `8a:PASS(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8b:PASS(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| sum(w14)=2742 != compton+pe=2510)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 9.4 | counts(510.99891) f32 rounding | PASS | PASS | `2143284736` | `==2143284736` |
| 9 | RIGHT reference | PASS | PASS | `chi2=31.92, share=0.055844 (0.041%), max_bin_diff=2` | `chi2<82.0; share_rel<=0.55%; bin_diff<=100` |
| 9 | vacuum as water, lost | FAIL | FAIL | `chi2=21871.38, share=0.064888 (16.243%), max_bin_diff=126620` | `chi2<82.0; share_rel<=0.55%; bin_diff<=100` |
| 9 | box borders 0.001 cm too far in | FAIL | FAIL | `chi2=41.28, share=0.055946 (0.223%), max_bin_diff=1424` | `chi2<82.0; share_rel<=0.55%; bin_diff<=100` |

### Step 1 `selftest` table — added limit-isolating checks (46 checks, `20261225_181024`)

| Test | Version | Expected | Got | Measured | Limit |
|---|---|---|---|---|---|
| 10 | new energy off 0.001% | FAIL | FAIL | `chi2=59.34, e_rel=0.001023%, bad_ok=0` | `chi2<111.1; e_rel<=0.0005%; bad_ok=0` |
| 10 | 1 of 16M returns ok=False | FAIL | FAIL | `chi2=59.34, e_rel=0.000016%, bad_ok=1` | `chi2<111.1; e_rel<=0.0005%; bad_ok=0` |
| 11a | cosine dot off 0.001 | FAIL | FAIL | `dot=0.001001, comp=0.044700, chi2=53.21` | `dot<=0.0005; comp<=0.001; chi2<89.9` |
| 11a | phi only in half circle | FAIL | FAIL | `dot=0.000001, comp=1.999999, chi2=1000061.30` | `dot<=0.0005; comp<=0.001; chi2<89.9` |
| 11b | turns as if always along z | FAIL | FAIL | `max_err=0.517341 (949 photons)` | `dot<=0.0005` |
| 12 | compton off 0.2% | FAIL | FAIL | `compton=4.30812 (0.179%), pe=0.11341 (0.014%), left=188.418 (0.019%)` | `compton<=0.12%; pe<=0.4%; left<=0.11%` |
| 12 | escaped energy off 0.2% | FAIL | FAIL | `compton=4.29952 (0.021%), pe=0.11341 (0.014%), left=188.795 (0.219%)` | `compton<=0.12%; pe<=0.4%; left<=0.11%` |
| 14 | error word nonzero | FAIL | FAIL | `error words nonzero: [1, 0, 0, 0, 0, 0, 0, 0, 0]` | `all 6 rules exact` |
| 14 | finished mismatch | FAIL | FAIL | `finished 99999 != 100000` | `all 6 rules exact` |
| 14 | photon sum mismatch | FAIL | FAIL | `photon_sum 4999950001 != 4999950000` | `all 6 rules exact` |
| 14 | endings mismatch | FAIL | FAIL | `endings 11365+0+88636 != 100000` | `all 6 rules exact` |
| 14 | first_hits+no_hit mismatch | FAIL | FAIL | `first_hits+no_hit 94407+5649 != 100000` | `all 6 rules exact` |
| 14 | header seed mismatch | FAIL | FAIL | `seed 2001401 != 2001400` | `all 6 rules exact` |
| 14 | 0xDEADBEEF filler left | FAIL | FAIL | `0xDEADBEEF filler left in reading buffer` | `all 6 rules exact` |
| 15_static | right 9 checks in engine.wgsl | PASS | PASS | `9/9 exact` | `each of 9 calls exactly once` |
| 15_static | duplicate check W_ERRORS+0u | FAIL | FAIL | `8/9 exact; bad: check(in_range(E, 10.0, 512.0), W_ERRORS + 0u) (count=2)` | `each of 9 calls exactly once` |
| 15a | boundary strict inequality | FAIL | FAIL | `got=[7, 7, 7, 7, 7, 7, 7, 7, 7]` | `all 9 words exact` |
| 15a | check ignores infinity | FAIL | FAIL | `got=[3, 3, 3, 3, 3, 3, 3, 3, 3]` | `all 9 words exact` |
| 16d | slice energy scaled 0.2% | FAIL | FAIL | `slices=0.2000%, profiles=0.0000%, picture=0.0000%` | `slices<=0.1%; profiles<=0.5%; picture<=0.5%` |
| 16d | profile energy scaled 0.6% | FAIL | FAIL | `slices=0.0000%, profiles=0.6000%, picture=0.0000%` | `slices<=0.1%; profiles<=0.5%; picture<=0.5%` |
| 16d | picture energy scaled 0.6% | FAIL | FAIL | `slices=0.0000%, profiles=0.0000%, picture=0.6000%` | `slices<=0.1%; profiles<=0.5%; picture<=0.5%` |
| 18 | unreachable slice has 1 hit | FAIL | FAIL | `unreachable_hits=1` | `unreachable=0; chi2 p>=1e-6` |
| 1 | 1 random word bit flipped | FAIL | FAIL | `official_bad=0, random_bad=1` | `0 mismatches (3 official + 4096 random)` |
| 20 | -z photoelectric off 1% | FAIL | FAIL | `worst c=0.032%, p=1.058%, l=0.028% (-z: c=0.004% p=1.058% l=0.028%)` | `compton<=0.17%; pe<=0.6%; left<=0.17%` |
| 20 | +x compton off 0.3% | FAIL | FAIL | `worst c=0.333%, p=0.058%, l=0.028% (+x: c=0.333% p=0.027% l=0.021%)` | `compton<=0.17%; pe<=0.6%; left<=0.17%` |
| 20 | +y escaped energy off 0.3% | FAIL | FAIL | `worst c=0.032%, p=0.058%, l=0.295% (+y: c=0.019% p=0.018% l=0.295%)` | `compton<=0.17%; pe<=0.6%; left<=0.17%` |
| 4 | one table entry corrupted | FAIL | FAIL | `tab_bad=1, half=0.00050%, e10=0.00000%, e512=0.00010%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 4 | mu at 10 keV off 0.05% | FAIL | FAIL | `tab_bad=0, half=0.00015%, e10=0.05000%, e512=0.00010%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 4 | mu halfway off 0.005% | FAIL | FAIL | `tab_bad=0, half=0.00514%, e10=0.00000%, e512=0.00010%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 5 | 0xffffffff+1 wrong | FAIL | FAIL | `0xffffffff+1=0` | `all 6 sub-checks exact` |
| 5 | 0+0 wrong | FAIL | FAIL | `0+0=1` | `all 6 sub-checks exact` |
| 5 | 3x2143284736 wrong | FAIL | FAIL | `3x=6429854207` | `all 6 sub-checks exact` |
| 5 | one-counter sum off by 1 | FAIL | FAIL | `one=71780052303410032!=71780052303410033` | `all 6 sub-checks exact` |
| 5 | mod-30 counter off by 1 | FAIL | FAIL | `mod30 mismatch` | `all 6 sub-checks exact` |
| 5 | 4096 jobs off by 1 | FAIL | FAIL | `jobs=4095` | `all 6 sub-checks exact` |
| 6 | photon number off by 1 | FAIL | FAIL | `size=4194304, bad=1` | `every counter 0..4194303 == 1` |
| 7 | beam 10.01 cm wide (bounds only) | FAIL | FAIL | `outside=1992, chi2=120.25` | `outside=0; chi2<180.8` |
| 8 | start shifted 0.001 cm | FAIL | FAIL | `8a:FAIL(life_diff=0, start=1.00e-03, path_r=0.004, place_r=97.468, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| start=0.00100005>0.00001; place_ratio=97.4684>1) \| 8b:FAIL(life_diff=0, start=1.00e-03, path_r=0.002, place_r=99.235, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| start=0.00100005>0.00001; place_ratio=99.2354>1) \| 8c:FAIL(life_diff=0, start=1.00e-03, path_r=0.004, place_r=97.515, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| start=0.0010004>0.00001; place_ratio=97.5149>1)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | record place shifted 0.01 cm | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=974.754, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| place_ratio=974.7535>1) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=992.307, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| place_ratio=992.3067>1) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=974.777, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| place_ratio=974.7767>1)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | record slice off by 1 | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=939, type_bad=0 \| slice_bad=939) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=1000, type_bad=0 \| slice_bad=1000) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=890, type_bad=0 \| slice_bad=890)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | record type flipped | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=939 \| type_bad=939) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=1000 \| type_bad=1000) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=890 \| type_bad=890)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | record cosine biased 0.001 | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=1.00e-03, dir=1.86e-07, slice_bad=0, type_bad=0 \| cos=0.00100005>0.00001) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=1.00e-03, dir=1.86e-07, slice_bad=0, type_bad=0 \| cos=0.00100005>0.00001) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=1.00e-03, dir=1.86e-07, slice_bad=0, type_bad=0 \| cos=0.001>0.00001)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | record dir biased 0.01 | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.00e-02, slice_bad=0, type_bad=0 \| dir=0.0100002>0.001) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.00e-02, slice_bad=0, type_bad=0 \| dir=0.0100001>0.001) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.00e-02, slice_bad=0, type_bad=0 \| dir=0.0100001>0.001)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | left counter off by 1 | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| count(w15==30)=892 != left=893) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| count(w15==30)=121 != left=122) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| count(w15==30)=758 != left=759)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 9 | no-hit share off 0.6% | FAIL | FAIL | `chi2=63.98, share=0.056179 (0.641%), max_bin_diff=4691` | `chi2<82.0; share_rel<=0.55%; bin_diff<=100` |
| 9 | first hits swap 200 between slice 0/1 | FAIL | FAIL | `chi2=32.58, share=0.055844 (0.041%), max_bin_diff=200` | `chi2<82.0; share_rel<=0.55%; bin_diff<=100` |

### Step 1 `stub` table — Chrome/RTX 3050 (commit `3891115`, `LOG_ULP_LIMIT = 4`, NEVER counts as an engine pass)

| Test | Check | Expected | Got | Measured | Limit |
|---|---|---|---|---|---|
| 10 | Scatter angle | PASS | PASS | `chi2=59.34, e_rel=0.000018%, bad_ok=0` | `chi2<111.1; e_rel<=0.0005%; bad_ok=0` |
| 11a | Direction (small) | PASS | PASS | `dot=0.000001, comp=0.000000, chi2=62.38` | `dot<=0.0005; comp<=0.001; chi2<89.9` |
| 15a | Error counters (small) | PASS | PASS | `got=[22, 18, 6, 21, 2, 17, 21, 23, 2]` | `all 9 words exact` |
| 17_stub | RIGHT stub forward | PASS | PASS | `jobs=5` | `exact job size and order (stub, NOT test 17 itself)` |
| 17_stub | RIGHT stub reverse | PASS | PASS | `jobs=5` | `exact job size and order (stub, NOT test 17 itself)` |
| 17_stub | ignore photonsPerJob | FAIL | FAIL | `jobs=1` | `exact job size and order (stub, NOT test 17 itself)` |
| 17_stub | ignore reverseJobs | FAIL | FAIL | `jobs=5` | `exact job size and order (stub, NOT test 17 itself)` |
| 1 | Philox | PASS | PASS | `official_bad=0, random_bad=0` | `0 mismatches (3 official + 4096 random)` |
| 22 | RIGHT Test 22 (26 refusals/scopes + filler) | PASS | PASS | `failures=[]` | `all refusals and scopes enforced` |
| 22 | missing energy refusal | FAIL | FAIL | `[{'name': 'energy_9', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing NaN refusal | FAIL | FAIL | `[{'name': 'start_energy_nan', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | square checked only along x | FAIL | FAIL | `[{'name': 'beam10_face_0_14_0', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | square checked only on + side | FAIL | FAIL | `[{'name': 'beam10_face_n14_0_0', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing device-lost check | FAIL | FAIL | `[{'name': 'device_destroyed', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | error scope ignored | FAIL | FAIL | `[{'name': 'scope_validation', 'refused': False}]` | `all refusals and scopes enforced` |
| 2 | Decimal unit() | PASS | PASS | `u(0)=5.96046448e-08, u(max)=0.99999994` | `exact 2^-24 and 1 - 2^-24` |
| 3 | Math of the card | PASS | PASS | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | log relative error 0.00001 | FAIL | FAIL | `log_unit_abs_mid=6.95e-06, log_unit_ulp_out=168, log_energy_ulp=169, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | sine wrong by 0.001 | FAIL | FAIL | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=0.001, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | log [0.5,2] abs error 0.00001 | FAIL | FAIL | `log_unit_abs_mid=1.02e-05, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | log energies [10,512] error | FAIL | FAIL | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=169, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | exp error | FAIL | FAIL | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=5.59e+03, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | cosine wrong by 0.001 | FAIL | FAIL | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=0.001, div_ulp=1.96, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | division error | FAIL | FAIL | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.68e+03, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | inverseSqrt error | FAIL | FAIL | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.68e+03` | `device_test.ts limits` |
| 4 | Table | PASS | PASS | `tab_bad=0, half=0.00032%, e10=0.00001%, e512=0.00013%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 5 | Dose counter | PASS | PASS | `all exact` | `all 6 sub-checks exact` |
| 6 | Photon numbers | PASS | PASS | `size=4194304, bad=0` | `size=4194304, bad=0` |
| 7 | Start square | PASS | PASS | `outside=0, chi2=114.86` | `outside=0; chi2<180.8` |

## 2026-12-25 18:11 · A limit changed, decided by Sabian: `log` in test 3

- **What happened:** the RTX 3050 failed test 3 the first time it ran (`results/tests/stub_t3_20261225_173625.json`): `log` is up to 3.33 ULP off, the limit was 3. Everything else in test 3 is inside its limit.
- **Not a mistake in the test:** Claude measured it again with a separate page, for all 8,388,608 values of `unit`. The same 3.325 ULP, worst at x = 0.38824457. 1,254 values are above 3, all with a logarithm between -1 and -0.5. For the energies the worst is 1.9.
- **Cause, as far as we can see:** `log2(x)` times ln 2 gives exactly the same numbers, so the card or Chrome very likely calculates `log` that way. `log2` alone stays at 2.28.
- **What it does to the dose:** the average path gets shorter by 0.000008%. If every value were 4 ULP off, the dose in the last slice would change by at most 0.00014%. B1 allows 1%.
- **Decision (Sabian, 25 Dec 2026): 4 ULP instead of 3, only for `log` outside 0.5 to 2.** The 3 comes from the WebGPU standard, not from what the dose needs. A wrong `log` from section 9.4 is 168 ULP off, so the test still catches it.
- **To be honest about it:** this limit was loosened after seeing a result. It happened before the tests were locked and before any comparison with Geant4, and B1 itself doesn't change.
- **Step 1, counted from the result files by Claude, not from the report:** the last `selftest` has 132 checks, all as expected (25 right versions pass, 107 wrong ones fail). The last `stub` run on the card: everything passes with the new limit, and all wrong versions are caught. The file with the FAIL of test 3 is kept.
- **For the orchestrator and the checker:** in the throwaway copy, `b1`, `hidden` and `again` were only tried up to their refusal, although the prompt says as far as they go without an engine. With ten made-up finished runs and a made-up tag, `b1` should get all the way to the comparison, because it only does missing runs. Worth trying before the lock, because this command decides B1. (Sabian's answers to the four questions for step 1: `selftest` and `stub` save result files, the wrong versions of test 3 run in Chrome, the commands are tried with made-up files in a throwaway copy, small stand-ins for the missing engine).

## 2026-12-25 19:20 · Step 1, try 2 · tester, Gemini Helium, high
- Prompt: step-01_v4
- Result: PASS
- Numbers:
  - `selftest` (commit `93bd245`): **160 version checks, 0 wrong versions passed (limit 0), 0 wrong answers of `b1_statistics.py` (limit 0, 8 cases)** → `results/tests/selftest_summary_20261225_192042.json`
  - `stub` (commit `93bd245`, `nvidia`/`ampere`, driver `610.91`, Chrome `159.0.8154.113`, `engine.js` SHA-256 `4a618be1558427e69d583a34d2ffd12954662d3306b9254240cfeafec658e6b1`): **all 10 small tests PASS (Test 1 secret seed `3126190529`, Test 3 `log_unit_ulp_out=3.33` <= 4 ULP), all 9 Test 3 mutants FAIL, Test 17 stub right PASS & both mutants FAIL, Test 22 right PASS (26+1) & all 26 mutants FAIL** → `results/tests/stub_*_20261225_190633.json` (never counts as an engine pass)
  - `tsc -p .`: **0 errors** (exit `0`)
- Files changed: `tests/TESTS.csv`, `tests/b1_statistics.py`, `tests/checks.py`, `tests/harness.ts`, `tests/reference.py`, `tests/run.py`, `tests/stub/engine.ts`, `tests/wrong_versions.py`, `results/tests/*_20261225_1905*.json`, `results/tests/*_20261225_190633.json`, `results/tests/*_20261225_192042.json`, `LOG.md`, `AI_MISTAKES.md`. Nothing changed in `engine/`, `METHODOLOGY.md`, `B1_TEST.md`, `geant4-reference/`, `LOCK.csv`, `tests/device_test.ts`, `tests/shaders/`. No tags set, no push.
- Commands:
  - `~/.local/bin/micromamba run -n webdose python -u tests/run.py selftest` → `selftest: 160 version checks, slipped=0, b1_stats_wrong=0 -> PASS`, exit `0` (commit `93bd245`, 14m4s)
  - `~/.local/bin/micromamba run -n webdose python -u tests/run.py stub` → all PASS/mutants FAIL, exit `0` (commit `93bd245`, 53s)
  - `~/.local/bin/micromamba run -n webdose tsc -p .` → exit `0`
  - Throwaway verification (`build/test_step1_v4.py`, inside `build/tmp_step1_v4_test` and `build/tmp_step1_v4_copy`, deleted afterwards, nothing copied from `results/`): **ALL 25 CHECKS PASSED** (`lock 1`, `lock 2`, `lock_check_no_tag_refused`, `copy`, `photons_per_job_missing_fails`, `b1_no_tag_refused`, `b1_uncommitted_refused`, `b1_changed_file_refused`, `b1_normal_set_and_a0-2_tag`, `b1_same_10_runs_refused`, `b1_last_slice_1.2pct_fail`, `b1_noise_rule_fail`, `b1_breaks_92_fails`, `b1_missing_run3_starts_only_3`, `hidden_normal_pass`, `hidden_same_10_refused`, `hidden_missing_run7_starts_only_7`, `results_tests_no_b1_hidden_leaks`, `small`, `again_t1_random`, `quick_empty_shader`, `big_empty_shader`, `full_empty_shader`, `again_t18_empty_shader`, `page`).
- Failed on the way:
  1. First throwaway script run stopped on `b1 normal` because synthetic `results/b1/geant4/` wasn't committed under tag `engine-v0.1-a0-2` (proved `git status --porcelain` refusal works).
  2. Second throwaway script run caught a **real bug** in `tests/run.py` + `tests/b1_statistics.py`: `cmd_b1` passed `expected_beam_cm=10.0` into `check_metadata_match`, which looked for `beam_cm` inside Geant4 B1 files (section 11.1 says `beam_cm` is only in hidden-case Geant4 files). Fixed with `check_g4_beam_cm=False` for `b1`.
  3. Third throwaway script run hit a path mismatch in the throwaway stand-in `engine.ts` (`./layout.json` from `/build/engine/engine.js` returned 404 HTML; fixed to `../../engine/...` in the throwaway script) and missing bindings in the throwaway empty `engine.wgsl` (fixed to declare dummy reads of bindings 0–3).
  4. Fourth throwaway script run caught `ZeroDivisionError` in `tests/checks.py` (`check_test20_six_axes`, plus unguarded `out.photons <= 0` in `check_test9_no_hit`, `check_test12_hits`, `check_test13_cutoff`) when an empty shader returns zero counters. Fixed all 4 to return FAIL instead of crashing, and skipped the 14M Python reference simulation in `run.py` when `decoded['9'].photons <= 0`.
  5. First `stub` run on `c87463c` timed out in Chrome because `tests/stub/engine.ts` clamped `safeJobSize = Math.max(1, 0)` for the `photonsPerJob_0` mutant, launching 5M sequential jobs. Fixed in `4b255da` (cap loop to 1 job for stub photon/job-count skip mutants).
  6. Second `stub` run on `4b255da` caught 25/26 Test 22 mutants; `beam1_on_side_face` (`face=[15,0,15], beamSize=1`) was still caught by the overlapping square-bounds check. Fixed in `93bd245` by skipping square bounds for that mutant.
- Limits that cannot fail alone (noted per item 3):
  - Test 9: `chi2 < 82.0` cannot fail against `exp(-0.0961871 z)` without `max_bin_diff > 100` against 64-bit Python (which matches the exact physics).
  - Test 11a: `phi chi2 < 89.9` cannot fail on fixed `phi` inputs without `comp <= 0.001` against 64-bit Python also failing.
  - Test 8: `start` shift also shifts `place = start + path * dir`; `path` and `place` are each also isolated separately via post-run record mutations.
- Not checked (never run against a real engine):
  - Real-engine execution of `small`, `quick`, `big`, `full`, `again`, `serve`, `page`, `b1`, and `hidden` has not run yet because `engine/` isn't built.
  - `serve` was updated to call `_ensure_clean_for_chrome()` and `_rebuild_ts()`, but wasn't left running interactively in Chrome.
  - `b1` / `hidden` saving a real finished `run_*.json` (after passing 9.2) has not run yet because the stand-in shader is empty.
  - `big` stopping when `job_time_s > 0.5` was not triggered with a real >0.5s GPU shader (stand-in took `0.0780s`).
  - `again` for passing engine tests (`8`, `9`, `11b`, `12`, `13`, `15b`, `15c`, `16`, `17`, `18`, `20`, `22`) and `again_new` for Tests `8` and `18` after a PASS have not run yet.
  - Driver shader cache cannot be cleared by Chrome's fresh `--user-data-dir` profile (section 4).
- Questions / note for builder & planning chat:
  - `METHODOLOGY.md` §7.6 says `engine.ts` loads `layout.json`, `functions.wgsl`, `engine.wgsl`, and `table.json` with `fetch` relative to `import.meta.url`. Because `tsc` emits JS to `build/engine/engine.js`, `./layout.json` 404s unless the builder fetches `../../engine/...` (or copies them). Worth clarifying before step 4/5.
- Time: 40 min · Usage: before unknown, after unknown, cost unknown
- Next: Sabian pushes, then checker (step 2) compares `tests/` line by line with sections 7, 9 and 11.

### Step 1 try 2 — Items 1 to 16 verification table

| Item | Status | Section | How verified |
|---|---|---|---|
| 1. Test 15 c) 24-bit photon number (`added=False`) | done | 9.4, 9.3 | `selftest` (`selftest_t15c_20261225_192042.json`): FAIL caught |
| 2. Test 15 b) right + wrong versions for each limit | done | 9.3 | `selftest` (`selftest_t15b_20261225_192042.json`): right PASS + 9 isolated mutants FAIL |
| 3. Every limit of 9.2 and 9.3 has a wrong version | done | 9.2, 9.3 | `selftest` (160 checks) + `stub` (9 Test 3 + 26 Test 22 mutants), 0 slipped; coupled limits noted above |
| 4. `b1_statistics.py` `same_run_ten_times` in `selftest` | done | 11.1, 8 | `selftest_summary_20261225_192042.json`: FAIL caught (`duplicate slice_counts`) |
| 5. `b1` finished (status, newest tag, missing runs in 1 Chrome, 9.2, §6, comparison JSON, 2 lines) | done | 10, 11.1–11.4 | Throwaway repo: all 7 table cases + `a0-2` tag + `run_3` seed `1000003` + 0 digits in `results/tests/` |
| 6. `hidden` finished (missing runs, seeds 3900000..9, PASS/FAIL per slice) | done | 10, 11.1, 13 | Throwaway repo: normal PASS (31 lines), 10x same refused, missing `run_7` seed `3900007`, 0 digits |
| 7. `big` measures 1 job via `onSubmittedWorkDone()`, stops >0.5 s | done | 7.5 | Throwaway repo: `big_job_time_*.json` written (`0.0780s`, PASS) before big runs |
| 8. `photons_per_job` strict from `engine/constants.csv` (no default) | done | 7.5, 1.7 | Throwaway repo: missing row raises error (`rc=1`) |
| 9. `full`: fresh Chrome profile + WG 32/128 info-only | done | 9.3 (17) | Throwaway repo: `full_t14_17_fresh_*.json` and `full_t17_wg_info_*.json` created |
| 10. Every engine run checks jobs, shader hash, settings, presence | done | 9.1 | `_verify_engine_run_meta` called in `quick`, `big`, `full`, `again`, `b1`, `hidden`; verified in throwaway runs |
| 11. Result files include seed, shader hash, random inputs; Test 1 secret seed | done | 4, 9.1, 10, 9.3 | `TESTS.csv` row 1 = `secret`; `stub_t1` seed `3126190529`; throwaway `small_t1`, `big_t18` verified |
| 12. `again` re-runs single test with saved seed/inputs + new random if pass | done | 10 | Throwaway repo: `again_t1_random` (`3398920057` -> `4078231246`), `again_t18_empty_shader` |
| 13. `serve` deletes `build/engine`, `build/tests`, runs `tsc`, checks clean | done | 9.1 | Updated `cmd_serve()` to call `_ensure_clean_for_chrome()` and `_rebuild_ts()` (interactive run not checked) |
| 14. Lock check stops if no lock tag or missing `commit.txt` | done | 10, 3 | Throwaway repo: `lock_check_no_tag_refused` (`rc=1`), `copy` writes `commit.txt` |
| 15. Extra sentence-by-sentence audit fixes | done | 3, 4, 7.5, 9–11, 13 | Fixed: `check_g4_beam_cm=False` for B1, `ArrayBufferView` in `wrapDevice`, per-filter `pushErrorScope` tracking, `slice_counts` required in `check_engine_runs_list`, `page` zero-expected check, `ZeroDivisionError` guards in `checks.py` |
| 16. Throwaway verification with stand-in engine | done | 10, 11, 13 | 25/25 throwaway checks passed inside `build/tmp_step1_v4_*`, deleted afterwards |

### Step 1 try 2 `b1_statistics.py` synthetic self-test (`20261225_192042`)

| Case | Expected | Got | Check | Note |
|---|---|---|---|---|
| equal_runs | PASS | PASS | OK | `total_diff=0.0012%` |
| last_slice_1.2pct_off | FAIL | FAIL | OK | `last_low=1.160%` |
| 29_slices | FAIL | FAIL | OK | `['run[0]:slice_keV: expected length 30, got 29']` |
| 9_runs | FAIL | FAIL | OK | `['expected 10 runs each, got 9 and 10']` |
| nan_value | FAIL | FAIL | OK | `['run[0]:slice_keV: contains NaN or Inf']` |
| empty_file | FAIL | FAIL | OK | `load_json_strict must reject empty file` |
| same_run_ten_times | FAIL | FAIL | OK | `['engine[1]: duplicate slice_counts', 'engine[2]: duplicate slice_counts']` |
| div_by_max_distinguished | PASS | PASS | OK | `right=False wrong_by_max=True wrong_last_diff=0.197%` |

### Step 1 try 2 `selftest` — all §9.2 and §9.3 checks (160 checks, `20261225_192042`)

| Test | Version | Added | Expected | Got | Measured | Limit |
|---|---|---|---|---|---|---|
| 10 | RIGHT reference | False | PASS | PASS | `chi2=59.34, e_rel=0.000016%, bad_ok=0` | `chi2<111.1; e_rel<=0.0005%; bad_ok=0` |
| 10 | u1 and u2 from same word | False | FAIL | FAIL | `chi2=30947542.09, e_rel=0.000016%, bad_ok=0` | `chi2<111.1; e_rel<=0.0005%; bad_ok=0` |
| 10 | gives up after 8 tries | False | FAIL | FAIL | `chi2=869624.03, e_rel=0.000016%, bad_ok=336000` | `chi2<111.1; e_rel<=0.0005%; bad_ok=0` |
| 10 | new energy off 0.001% | True | FAIL | FAIL | `chi2=59.34, e_rel=0.001023%, bad_ok=0` | `chi2<111.1; e_rel<=0.0005%; bad_ok=0` |
| 10 | 1 of 16M returns ok=False | True | FAIL | FAIL | `chi2=59.34, e_rel=0.000016%, bad_ok=1` | `chi2<111.1; e_rel<=0.0005%; bad_ok=0` |
| 11a | RIGHT reference | False | PASS | PASS | `dot=0.000001, comp=0.000000, chi2=53.62` | `dot<=0.0005; comp<=0.001; chi2<89.9` |
| 11a | turns as if always along z | False | FAIL | FAIL | `dot=2.000000, comp=2.000000, chi2=53.57` | `dot<=0.0005; comp<=0.001; chi2<89.9` |
| 11a | g is always 1 | False | FAIL | FAIL | `NaN/Inf` | `dot<=0.0005; comp<=0.001; chi2<89.9` |
| 11a | cosine dot off 0.001 | True | FAIL | FAIL | `dot=0.001001, comp=0.044700, chi2=53.21` | `dot<=0.0005; comp<=0.001; chi2<89.9` |
| 11a | phi only in half circle | True | FAIL | FAIL | `dot=0.000001, comp=1.999999, chi2=1000061.30` | `dot<=0.0005; comp<=0.001; chi2<89.9` |
| 11a | phi shifted 0.01 rad (comp only) | True | FAIL | FAIL | `dot=0.000001, comp=0.010000, chi2=53.16` | `dot<=0.0005; comp<=0.001; chi2<89.9` |
| 11b | RIGHT reference | False | PASS | PASS | `max_err=0.000000 (949 photons)` | `dot<=0.0005` |
| 11b | turns as if always along z | True | FAIL | FAIL | `max_err=0.517341 (949 photons)` | `dot<=0.0005` |
| 12 | RIGHT reference | False | PASS | PASS | `compton=4.29952 (0.021%), pe=0.11341 (0.014%), left=188.418 (0.019%)` | `compton<=0.12%; pe<=0.4%; left<=0.11%` |
| 12 | photoelectric x 1.5 | False | FAIL | FAIL | `compton=4.19844 (2.371%), pe=0.13564 (19.576%), left=187.027 (0.719%)` | `compton<=0.12%; pe<=0.4%; left<=0.11%` |
| 12 | same word for path and type | False | FAIL | FAIL | `compton=4.51317 (4.948%), pe=0.08930 (21.273%), left=189.922 (0.817%)` | `compton<=0.12%; pe<=0.4%; left<=0.11%` |
| 12 | compton off 0.2% | True | FAIL | FAIL | `compton=4.30812 (0.179%), pe=0.11341 (0.014%), left=188.418 (0.019%)` | `compton<=0.12%; pe<=0.4%; left<=0.11%` |
| 12 | photoelectric off 0.5% | True | FAIL | FAIL | `compton=4.29952 (0.021%), pe=0.11398 (0.486%), left=188.418 (0.019%)` | `compton<=0.12%; pe<=0.4%; left<=0.11%` |
| 12 | escaped energy off 0.2% | True | FAIL | FAIL | `compton=4.29952 (0.021%), pe=0.11341 (0.014%), left=188.795 (0.219%)` | `compton<=0.12%; pe<=0.4%; left<=0.11%` |
| 13 | RIGHT reference | False | PASS | PASS | `share=0.307172 (0.058%)` | `within 0.8% of 0.306993` |
| 13 | cutoff fixed at 10 keV | False | FAIL | FAIL | `share=0.000000 (100.000%)` | `within 0.8% of 0.306993` |
| 13 | cutoff 5% too high | False | FAIL | FAIL | `share=0.324230 (5.615%)` | `within 0.8% of 0.306993` |
| 14 | RIGHT reference | False | PASS | PASS | `OK` | `all 6 rules exact` |
| 14 | lowest 8 bits of deposit cut off | False | FAIL | FAIL | `energy 135227939911936+79100490996400 != 214328473600000` | `all 6 rules exact` |
| 14 | dose picture one slice too deep | False | FAIL | FAIL | `picture slice mismatch at slices [0, 1, 2, 3, 4]` | `all 6 rules exact` |
| 14 | error word nonzero | True | FAIL | FAIL | `error words nonzero: [1, 0, 0, 0, 0, 0, 0, 0, 0]` | `all 6 rules exact` |
| 14 | finished mismatch | True | FAIL | FAIL | `finished 99999 != 100000` | `all 6 rules exact` |
| 14 | photon sum mismatch | True | FAIL | FAIL | `photon_sum 4999950001 != 4999950000` | `all 6 rules exact` |
| 14 | endings mismatch | True | FAIL | FAIL | `endings 11365+0+88636 != 100000` | `all 6 rules exact` |
| 14 | first_hits+no_hit mismatch | True | FAIL | FAIL | `first_hits+no_hit 94407+5649 != 100000` | `all 6 rules exact` |
| 14 | header seed mismatch | True | FAIL | FAIL | `seed 2001401 != 2001400` | `all 6 rules exact` |
| 14 | header run_number mismatch | True | FAIL | FAIL | `run_number 2 != 1` | `all 6 rules exact` |
| 14 | header photons mismatch | True | FAIL | FAIL | `photons 100001 != 100000` | `all 6 rules exact` |
| 14 | 0xDEADBEEF filler left | True | FAIL | FAIL | `0xDEADBEEF filler left in reading buffer` | `all 6 rules exact` |
| 15_static | right 9 checks in engine.wgsl | True | PASS | PASS | `9/9 exact` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+0u | False | FAIL | FAIL | `8/9 exact; bad: check(in_range(E, 10.0, 512.0), W_ERRORS + 0u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+1u | False | FAIL | FAIL | `8/9 exact; bad: check(in_range(m.x + m.y, 0.09, 6.0), W_ERRORS + 1u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+2u | False | FAIL | FAIL | `8/9 exact; bad: check(in_range(path, 0.0, 1000.0), W_ERRORS + 2u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+3u | False | FAIL | FAIL | `8/9 exact; bad: check(k >= 0 && k <= 29 && bx >= 0 && bx <= 29 && by >= 0 && by <= 29, W_ERRORS + 3u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+4u | False | FAIL | FAIL | `8/9 exact; bad: check(s.ok, W_ERRORS + 4u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+5u | False | FAIL | FAIL | `8/9 exact; bad: check(in_range(s.energy, 1.0, E), W_ERRORS + 5u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+6u | False | FAIL | FAIL | `8/9 exact; bad: check(in_range(t.w, 0.99, 1.01), W_ERRORS + 6u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+7u | False | FAIL | FAIL | `8/9 exact; bad: check(in_range(dot(t.xyz, t.xyz), 0.9999, 1.0001), W_ERRORS + 7u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | missing check W_ERRORS+8u | False | FAIL | FAIL | `8/9 exact; bad: check(false, W_ERRORS + 8u) (count=0)` | `each of 9 calls exactly once` |
| 15_static | duplicate check W_ERRORS+0u | True | FAIL | FAIL | `8/9 exact; bad: check(in_range(E, 10.0, 512.0), W_ERRORS + 0u) (count=2)` | `each of 9 calls exactly once` |
| 15a | RIGHT reference | False | PASS | PASS | `got=[5, 5, 5, 5, 5, 5, 5, 5, 5]` | `all 9 words exact` |
| 15a | one counter never goes up | False | FAIL | FAIL | `got=[5, 5, 5, 5, 0, 5, 5, 5, 5]` | `all 9 words exact` |
| 15a | check lets NaN through | False | FAIL | FAIL | `got=[4, 4, 4, 4, 4, 4, 4, 4, 4]` | `all 9 words exact` |
| 15a | boundary strict inequality | True | FAIL | FAIL | `got=[7, 7, 7, 7, 7, 7, 7, 7, 7]` | `all 9 words exact` |
| 15a | check ignores infinity | True | FAIL | FAIL | `got=[3, 3, 3, 3, 3, 3, 3, 3, 3]` | `all 9 words exact` |
| 15b | RIGHT reference | False | PASS | PASS | `OK` | `E=5->1000; T=5->1000; dir=1.2->700..950 & fin+w=1000` |
| 15b | E=5: w2260=999 | True | FAIL | FAIL | `E=5: w2260=999 fin=0 dose=0` | `E=5->1000; T=5->1000; dir=1.2->700..950 & fin+w=1000` |
| 15b | E=5: finished=1 | True | FAIL | FAIL | `E=5: w2260=1000 fin=1 dose=0` | `E=5->1000; T=5->1000; dir=1.2->700..950 & fin+w=1000` |
| 15b | E=5: dose nonzero | True | FAIL | FAIL | `E=5: w2260=1000 fin=0 dose=1` | `E=5->1000; T=5->1000; dir=1.2->700..950 & fin+w=1000` |
| 15b | T=5: w2261=999 | True | FAIL | FAIL | `T=5: w2261=999 fin=0 dose=0` | `E=5->1000; T=5->1000; dir=1.2->700..950 & fin+w=1000` |
| 15b | T=5: finished=1 | True | FAIL | FAIL | `T=5: w2261=1000 fin=1 dose=0` | `E=5->1000; T=5->1000; dir=1.2->700..950 & fin+w=1000` |
| 15b | T=5: dose nonzero | True | FAIL | FAIL | `T=5: w2261=1000 fin=0 dose=1` | `E=5->1000; T=5->1000; dir=1.2->700..950 & fin+w=1000` |
| 15b | dir=1.2: w2266=699 (fin=301) | True | FAIL | FAIL | `dir=1.2: w2266=699 fin=301` | `E=5->1000; T=5->1000; dir=1.2->700..950 & fin+w=1000` |
| 15b | dir=1.2: w2266=951 (fin=49) | True | FAIL | FAIL | `dir=1.2: w2266=951 fin=49` | `E=5->1000; T=5->1000; dir=1.2->700..950 & fin+w=1000` |
| 15b | dir=1.2: finished+w2266=999 | True | FAIL | FAIL | `dir=1.2: w2266=800 fin=199` | `E=5->1000; T=5->1000; dir=1.2->700..950 & fin+w=1000` |
| 15c | RIGHT reference | False | PASS | PASS | `0.0000%` | `L1/sum <= 0.5%` |
| 15c | photon number through 32-bit float | False | FAIL | FAIL | `11.8735%` | `L1/sum <= 0.5%` |
| 15c | photon number cut to 24 bits | False | FAIL | FAIL | `3.1084%` | `L1/sum <= 0.5%` |
| 16 | x and y swapped in profiles | False | FAIL | FAIL | `16a:F 16b:F 16c:P 16d:F \| z=5 mean_x=-0.979 not in [1,2.6]; z=5 mean_y=1.954 not in [-1.6,-0.3]; z=15 mean_x=-0.957 not in [1,2.6]; z=15 mean_y=1.723 not in [-1.6,-0.3]; z=25 mean_x=-0.846 not in [1,2.6]; z=25 mean_y=1.933 not in [-1.6,-0.3]` | `starts/hits in [-3,7]x[-6,4]; mean x in [1,2.6] y in [-1.6,-0.3]` |
| 16 | x mirrored | False | FAIL | FAIL | `16a:F 16b:P 16c:P 16d:F \| start out of range x=[-7.00,3.00] y=[-6.00,4.00]; start missing tails max_x=3.00 min_y=-6.00; first hit out of range x=[-7.00,3.00] y=[-6.00,4.00]` | `starts/hits in [-3,7]x[-6,4]; mean x in [1,2.6] y in [-1.6,-0.3]` |
| 16 | dose one slice too deep | False | FAIL | FAIL | `16a:P 16b:F 16c:F 16d:F \| slice != first_hits * 125829120; profile sum mismatch at slice 5; profile wrong bin at slice 5 (px[16]=6927522201600, py[13]=6927522201600, sl=9545522872320); profile sum mismatch at slice 15; profile wrong bin at slice 15 (px[16]=276320747520, py[13]=276320747520, sl=377361530880); profile sum mismatch at slice 25; profile wrong bin at slice 25 (px[16]=9185525760, py[13]=9185525760, sl=15602810880); picture not all in x bin 16` | `exact sums, x bin 16, y bin 13` |
| 16 | x profile one bin off | False | FAIL | FAIL | `16a:F 16b:F 16c:P 16d:F \| z=5 mean_x=2.938 not in [1,2.6]; z=15 mean_x=2.686 not in [1,2.6]; z=25 mean_x=2.846 not in [1,2.6]` | `starts/hits in [-3,7]x[-6,4]; mean x in [1,2.6] y in [-1.6,-0.3]` |
| 16 | side profiles from next slice | False | FAIL | FAIL | `16a:P 16b:F 16c:P 16d:F \| profile sum mismatch at slice 5; profile wrong bin at slice 5 (px[16]=5066887004160, py[13]=5066887004160, sl=6927522201600); profile sum mismatch at slice 15; profile wrong bin at slice 15 (px[16]=207743877120, py[13]=207743877120, sl=276320747520); profile sum mismatch at slice 25; profile wrong bin at slice 25 (px[16]=7172259840, py[13]=7172259840, sl=9185525760)` | `exact sums, x bin 16, y bin 13` |
| 16 | dose picture one x bin off (clamped) | False | FAIL | FAIL | `16a:P 16b:F 16c:F 16d:F \| picture not all in x bin 16` | `exact sums, x bin 16, y bin 13` |
| 16 | profiles with 3 cm instead of 2 | False | FAIL | FAIL | `16a:P 16b:P 16c:F 16d:F \| side profiles not all 0` | `profiles=0; picture in x bin 17` |
| 16 | photoelectric energy missing in profiles | False | FAIL | FAIL | `16a:P 16b:F 16c:P 16d:F \| profile sum mismatch at slice 5; profile wrong bin at slice 5 (px[16]=3948895272960, py[13]=3948895272960, sl=6927522201600); profile sum mismatch at slice 15; profile wrong bin at slice 15 (px[16]=156908912640, py[13]=156908912640, sl=276320747520); profile sum mismatch at slice 25; profile wrong bin at slice 25 (px[16]=4781506560, py[13]=4781506560, sl=9185525760)` | `exact sums, x bin 16, y bin 13` |
| 16 | cutoff energy missing in profiles | False | FAIL | FAIL | `16a:P 16b:F 16c:P 16d:P \| profile sum mismatch at slice 5; profile wrong bin at slice 5 (px[16]=2978626928640, py[13]=2978626928640, sl=6927522201600); profile sum mismatch at slice 15; profile wrong bin at slice 15 (px[16]=119411834880, py[13]=119411834880, sl=276320747520); profile sum mismatch at slice 25; profile wrong bin at slice 25 (px[16]=4404019200, py[13]=4404019200, sl=9185525760)` | `exact sums, x bin 16, y bin 13` |
| 16 | slice of first hit used for all later hits | False | FAIL | FAIL | `16a:P 16b:P 16c:P 16d:F \| slices=26.7075%, profiles=16.2906%, picture=26.9779%` | `slices<=0.1%; profiles<=0.5%; picture<=0.5%` |
| 16 | x and y bin of first hit used for all later hits | False | FAIL | FAIL | `16a:P 16b:P 16c:P 16d:F \| slices=0.0000%, profiles=24.7422%, picture=34.1311%` | `slices<=0.1%; profiles<=0.5%; picture<=0.5%` |
| 16a | RIGHT reference | False | PASS | PASS | `OK` | `starts/hits in [-3,7]x[-6,4]; mean x in [1,2.6] y in [-1.6,-0.3]` |
| 16a | missing tails (max_x <= 5) | True | FAIL | FAIL | `start missing tails max_x=4.90 min_y=-6.00` | `starts/hits in [-3,7]x[-6,4]; mean x in [1,2.6] y in [-1.6,-0.3]` |
| 16a | first hit x out of range | True | FAIL | FAIL | `first hit out of range x=[2.00,12.00] y=[-6.00,4.00]` | `starts/hits in [-3,7]x[-6,4]; mean x in [1,2.6] y in [-1.6,-0.3]` |
| 16a | y profile one bin off | True | FAIL | FAIL | `z=5 mean_y=0.008 not in [-1.6,-0.3]; z=15 mean_y=-0.013 not in [-1.6,-0.3]; z=25 mean_y=0.094 not in [-1.6,-0.3]` | `starts/hits in [-3,7]x[-6,4]; mean x in [1,2.6] y in [-1.6,-0.3]` |
| 16b | RIGHT reference | False | PASS | PASS | `OK` | `exact sums, x bin 16, y bin 13` |
| 16b | pe+cutoff != sum(first_hits) | True | FAIL | FAIL | `pe+cutoff != sum(first_hits)` | `exact sums, x bin 16, y bin 13` |
| 16b | left != no_hit | True | FAIL | FAIL | `left=75 != no_hit=74` | `exact sums, x bin 16, y bin 13` |
| 16b | x profile wrong bin | True | FAIL | FAIL | `profile wrong bin at slice 5 (px[16]=0, py[13]=6927522201600, sl=6927522201600); profile wrong bin at slice 15 (px[16]=0, py[13]=276320747520, sl=276320747520); profile wrong bin at slice 25 (px[16]=0, py[13]=9185525760, sl=9185525760)` | `exact sums, x bin 16, y bin 13` |
| 16b | y profile wrong bin | True | FAIL | FAIL | `profile wrong bin at slice 5 (px[16]=6927522201600, py[13]=0, sl=6927522201600); profile wrong bin at slice 15 (px[16]=276320747520, py[13]=0, sl=276320747520); profile wrong bin at slice 25 (px[16]=9185525760, py[13]=0, sl=9185525760)` | `exact sums, x bin 16, y bin 13` |
| 16c | RIGHT reference | False | PASS | PASS | `OK` | `profiles=0; picture in x bin 17` |
| 16d | RIGHT reference | False | PASS | PASS | `slices=0.0000%, profiles=0.0000%, picture=0.0000%` | `slices<=0.1%; profiles<=0.5%; picture<=0.5%` |
| 16d | slice energy scaled 0.2% | True | FAIL | FAIL | `slices=0.2000%, profiles=0.0000%, picture=0.0000%` | `slices<=0.1%; profiles<=0.5%; picture<=0.5%` |
| 16d | profile energy scaled 0.6% | True | FAIL | FAIL | `slices=0.0000%, profiles=0.6000%, picture=0.0000%` | `slices<=0.1%; profiles<=0.5%; picture<=0.5%` |
| 16d | picture energy scaled 0.6% | True | FAIL | FAIL | `slices=0.0000%, profiles=0.0000%, picture=0.6000%` | `slices<=0.1%; profiles<=0.5%; picture<=0.5%` |
| 17s | RIGHT reference | False | PASS | PASS | `all identical` | `all counters and record identical (except run_number)` |
| 17s | dose added in float32 per job | False | FAIL | FAIL | `rev: 34 result words differ (first=0)` | `all counters and record identical (except run_number)` |
| 17s | job number used in random numbers | False | FAIL | FAIL | `J/2: 2156 result words differ (first=0)` | `all counters and record identical (except run_number)` |
| 17s | record differs | True | FAIL | FAIL | `J/2: record differs` | `all counters and record identical (except run_number)` |
| 18 | RIGHT reference | False | PASS | PASS | `unreachable=0, chi2=23.62 (df=20)` | `unreachable=0; chi2<65.42 (df=20)` |
| 18 | distance taken along z instead of beam | False | FAIL | FAIL | `unreachable=0, chi2=853911.75 (df=20)` | `unreachable=0; chi2<65.42 (df=20)` |
| 18 | unreachable slice has 1 hit | True | FAIL | FAIL | `unreachable_hits=1` | `unreachable=0; chi2 p>=1e-6` |
| 1 | RIGHT reference | False | PASS | PASS | `official_bad=0, random_bad=0` | `0 mismatches (3 official + 4096 random)` |
| 1 | 7 rounds instead of 10 | False | FAIL | FAIL | `official_bad=3, random_bad=4096` | `0 mismatches (3 official + 4096 random)` |
| 1 | two key steps swapped | False | FAIL | FAIL | `official_bad=3, random_bad=4096` | `0 mismatches (3 official + 4096 random)` |
| 1 | 1 official word bit flipped | True | FAIL | FAIL | `official_bad=1, random_bad=0` | `0 mismatches (3 official + 4096 random)` |
| 1 | 1 random word bit flipped | True | FAIL | FAIL | `official_bad=0, random_bad=1` | `0 mismatches (3 official + 4096 random)` |
| 20 | RIGHT reference | False | PASS | PASS | `worst c=0.032%, p=0.058%, l=0.028%` | `compton<=0.17%; pe<=0.6%; left<=0.17%` |
| 20 | box ends at x=14 instead of 15 | False | FAIL | FAIL | `worst c=9.749%, p=9.316%, l=17.145% (+x: c=0.605% p=0.157% l=1.372%; -x: c=9.749% p=9.316% l=17.145%)` | `compton<=0.17%; pe<=0.6%; left<=0.17%` |
| 20 | -z photoelectric off 1% | True | FAIL | FAIL | `worst c=0.032%, p=1.058%, l=0.028% (-z: c=0.004% p=1.058% l=0.028%)` | `compton<=0.17%; pe<=0.6%; left<=0.17%` |
| 20 | +x compton off 0.3% | True | FAIL | FAIL | `worst c=0.333%, p=0.058%, l=0.028% (+x: c=0.333% p=0.027% l=0.021%)` | `compton<=0.17%; pe<=0.6%; left<=0.17%` |
| 20 | +y escaped energy off 0.3% | True | FAIL | FAIL | `worst c=0.032%, p=0.058%, l=0.295% (+y: c=0.019% p=0.018% l=0.295%)` | `compton<=0.17%; pe<=0.6%; left<=0.17%` |
| 2 | RIGHT reference | False | PASS | PASS | `u(0)=5.96046448e-08, u(max)=0.99999994` | `exact 2^-24 and 1 - 2^-24` |
| 2 | without +0.5 | False | FAIL | FAIL | `u(0)=0, u(max)=0.999999881` | `exact 2^-24 and 1 - 2^-24` |
| 2 | u(0) wrong only | True | FAIL | FAIL | `u(0)=0, u(max)=0.99999994` | `exact 2^-24 and 1 - 2^-24` |
| 2 | u(max) wrong only | True | FAIL | FAIL | `u(0)=5.96046448e-08, u(max)=1` | `exact 2^-24 and 1 - 2^-24` |
| 4 | RIGHT reference | False | PASS | PASS | `tab_bad=0, half=0.00015%, e10=0.00000%, e512=0.00010%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 4 | row not kept to 254 (log +2 ULP, oob=0) | False | FAIL | FAIL | `tab_bad=0, half=0.00041%, e10=0.00015%, e512=100.00000%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 4 | photoelectric x 1.5 | False | FAIL | FAIL | `tab_bad=0, half=50.00022%, e10=50.00001%, e512=50.00015%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 4 | no straight line between rows | False | FAIL | FAIL | `tab_bad=0, half=3.23601%, e10=0.00000%, e512=4.24418%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 4 | Klein-Nishina formula instead of table | False | FAIL | FAIL | `tab_bad=0, half=45.94948%, e10=45.50764%, e512=0.40307%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 4 | one table entry corrupted | True | FAIL | FAIL | `tab_bad=1, half=0.00050%, e10=0.00000%, e512=0.00010%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 4 | mu at 10 keV off 0.05% | True | FAIL | FAIL | `tab_bad=0, half=0.00015%, e10=0.05000%, e512=0.00010%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 4 | mu halfway off 0.005% | True | FAIL | FAIL | `tab_bad=0, half=0.00514%, e10=0.00000%, e512=0.00010%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 5 | RIGHT reference | False | PASS | PASS | `all exact` | `all 6 sub-checks exact` |
| 5 | no carry to high word | False | FAIL | FAIL | `0xffffffff+1=0; 3x=2134886912; one=3347116913!=71780052303410033; mod30 mismatch` | `all 6 sub-checks exact` |
| 5 | 0xffffffff+1 wrong | True | FAIL | FAIL | `0xffffffff+1=0` | `all 6 sub-checks exact` |
| 5 | 0+0 wrong | True | FAIL | FAIL | `0+0=1` | `all 6 sub-checks exact` |
| 5 | 3x2143284736 wrong | True | FAIL | FAIL | `3x=6429854207` | `all 6 sub-checks exact` |
| 5 | one-counter sum off by 1 | True | FAIL | FAIL | `one=71780052303410032!=71780052303410033` | `all 6 sub-checks exact` |
| 5 | mod-30 counter off by 1 | True | FAIL | FAIL | `mod30 mismatch` | `all 6 sub-checks exact` |
| 5 | 4096 jobs off by 1 | True | FAIL | FAIL | `jobs=4095` | `all 6 sub-checks exact` |
| 6 | RIGHT reference | False | PASS | PASS | `size=4194304, bad=0` | `every counter 0..4194303 == 1` |
| 6 | end of job not checked | False | FAIL | FAIL | `size=4194304, bad=1312` | `every counter 0..4194303 == 1` |
| 6 | photon number off by 1 | True | FAIL | FAIL | `size=4194304, bad=1` | `every counter 0..4194303 == 1` |
| 6 | size mismatch (4194303) | True | FAIL | FAIL | `size=4194303, bad=-1` | `every counter 0..4194303 == 1` |
| 7 | RIGHT reference | False | PASS | PASS | `outside=0, chi2=114.86` | `outside=0; chi2<180.8` |
| 7 | beam 10.2 cm wide | False | FAIL | FAIL | `outside=38820, chi2=1609.18` | `outside=0; chi2<180.8` |
| 7 | x and y from same word | False | FAIL | FAIL | `outside=0, chi2=9000189.72` | `outside=0; chi2<180.8` |
| 7 | beam 10.01 cm wide (bounds only) | True | FAIL | FAIL | `outside=1992, chi2=120.25` | `outside=0; chi2<180.8` |
| 8 | RIGHT reference | False | PASS | PASS | `8a:PASS(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8b:PASS(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8c:PASS(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0)` | `all 3 beams within limits` |
| 8 | same word for path and type | False | FAIL | FAIL | `8a:FAIL(life_diff=112, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| life_diff=112>20) \| 8b:FAIL(life_diff=651, start=0.00e+00, path_r=0.002, place_r=0.002, cos=9.99e-01, dir=9.99e-01, slice_bad=0, type_bad=489 \| type_bad=489; cos=0.999246>0.00001; dir=0.999246>0.001; life_diff=651>20) \| 8c:PASS(life_diff=5, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | same word for type and turn angle | False | FAIL | FAIL | `8a:FAIL(life_diff=477, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.90e+00, slice_bad=0, type_bad=0 \| dir=1.90184>0.001; life_diff=477>20) \| 8b:FAIL(life_diff=163, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.97e+00, slice_bad=0, type_bad=0 \| dir=1.96939>0.001; life_diff=163>20) \| 8c:FAIL(life_diff=534, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.79e+00, slice_bad=0, type_bad=0 \| dir=1.79397>0.001; life_diff=534>20)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | same word for path and turn angle | False | FAIL | FAIL | `8a:FAIL(life_diff=468, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.96e+00, slice_bad=0, type_bad=0 \| dir=1.96357>0.001; life_diff=468>20) \| 8b:FAIL(life_diff=160, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.99e+00, slice_bad=0, type_bad=0 \| dir=1.99082>0.001; life_diff=160>20) \| 8c:FAIL(life_diff=526, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.83e+00, slice_bad=0, type_bad=0 \| dir=1.83274>0.001; life_diff=526>20)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | same word for type and turn angle from step 2 on | False | FAIL | FAIL | `8a:FAIL(life_diff=429, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| life_diff=429>20) \| 8b:FAIL(life_diff=159, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| life_diff=159>20) \| 8c:FAIL(life_diff=387, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| life_diff=387>20)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | turn angle only from 0 to pi | False | FAIL | FAIL | `8a:FAIL(life_diff=471, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.99e+00, slice_bad=0, type_bad=0 \| dir=1.99016>0.001; life_diff=471>20) \| 8b:FAIL(life_diff=162, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.96e+00, slice_bad=0, type_bad=0 \| dir=1.96361>0.001; life_diff=162>20) \| 8c:FAIL(life_diff=512, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.85e+00, slice_bad=0, type_bad=0 \| dir=1.84566>0.001; life_diff=512>20)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | vacuum treated as water | False | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=853.050, cos=0.00e+00, dir=1.86e-07, slice_bad=1, type_bad=0 \| place_ratio=853.0496>1; slice_bad=1) \| 8b:FAIL(life_diff=2, start=0.00e+00, path_r=0.002, place_r=2520.105, cos=0.00e+00, dir=1.86e-07, slice_bad=1, type_bad=0 \| place_ratio=2520.1053>1; slice_bad=1) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=861.301, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| place_ratio=861.3013>1)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | 0.0001 cm added to every flight | False | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=9.747, place_r=9.747, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| path_ratio=9.7475>1; place_ratio=9.7475>1) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=9.923, place_r=9.923, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| path_ratio=9.9231>1; place_ratio=9.9231>1) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=9.748, place_r=8.442, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| path_ratio=9.7475>1; place_ratio=8.4416>1)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | tilted beam starts straight in front of face | False | FAIL | FAIL | `8a:PASS(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8b:PASS(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8c:FAIL(life_diff=11, start=4.08e-02, path_r=0.004, place_r=3979.424, cos=9.92e-01, dir=9.22e-01, slice_bad=20, type_bad=5 \| start=0.0408251>0.00001; place_ratio=3979.4242>1; slice_bad=20; type_bad=5; cos=0.991717>0.00001; dir=0.922015>0.001)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | beam width always 10 cm if > 0 | False | FAIL | FAIL | `8a:PASS(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8b:FAIL(life_diff=1, start=3.00e+00, path_r=0.002, place_r=279300.410, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| start=2.99668>0.00001; place_ratio=279300.4095>1) \| 8c:FAIL(life_diff=212, start=4.99e+00, path_r=0.004, place_r=422053.227, cos=0.00e+00, dir=1.86e-07, slice_bad=59, type_bad=59 \| start=4.99446>0.00001; place_ratio=422053.2272>1; slice_bad=59; type_bad=59; life_diff=212>20)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | beam width never above 10 cm | False | FAIL | FAIL | `8a:PASS(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8b:PASS(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8c:FAIL(life_diff=212, start=4.99e+00, path_r=0.004, place_r=422053.227, cos=0.00e+00, dir=1.86e-07, slice_bad=59, type_bad=59 \| start=4.99446>0.00001; place_ratio=422053.2272>1; slice_bad=59; type_bad=59; life_diff=212>20)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | beam width never below 10 cm | False | FAIL | FAIL | `8a:PASS(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8b:FAIL(life_diff=1, start=3.00e+00, path_r=0.002, place_r=279300.410, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| start=2.99668>0.00001; place_ratio=279300.4095>1) \| 8c:PASS(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | Compton hit not counted at cutoff | False | FAIL | FAIL | `8a:PASS(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8b:PASS(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| sum(w14)=2742 != compton+pe=2510)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | start shifted 0.001 cm | True | FAIL | FAIL | `8a:FAIL(life_diff=0, start=1.00e-03, path_r=0.004, place_r=97.468, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| start=0.00100005>0.00001; place_ratio=97.4684>1) \| 8b:FAIL(life_diff=0, start=1.00e-03, path_r=0.002, place_r=99.235, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| start=0.00100005>0.00001; place_ratio=99.2354>1) \| 8c:FAIL(life_diff=0, start=1.00e-03, path_r=0.004, place_r=97.515, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| start=0.0010004>0.00001; place_ratio=97.5149>1)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | record place shifted 0.01 cm | True | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=974.754, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| place_ratio=974.7535>1) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=992.307, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| place_ratio=992.3067>1) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=974.777, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| place_ratio=974.7767>1)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | record path shifted 0.01 cm | True | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=974.754, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| path_ratio=974.7543>1) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=992.308, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| path_ratio=992.3076>1) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=974.754, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| path_ratio=974.7544>1)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | record slice off by 1 | True | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=939, type_bad=0 \| slice_bad=939) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=1000, type_bad=0 \| slice_bad=1000) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=890, type_bad=0 \| slice_bad=890)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | record type flipped | True | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=939 \| type_bad=939) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=1000 \| type_bad=1000) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=890 \| type_bad=890)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | record cosine biased 0.001 | True | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=1.00e-03, dir=1.86e-07, slice_bad=0, type_bad=0 \| cos=0.00100005>0.00001) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=1.00e-03, dir=1.86e-07, slice_bad=0, type_bad=0 \| cos=0.00100005>0.00001) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=1.00e-03, dir=1.86e-07, slice_bad=0, type_bad=0 \| cos=0.001>0.00001)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | record dir biased 0.01 | True | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.00e-02, slice_bad=0, type_bad=0 \| dir=0.0100002>0.001) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.00e-02, slice_bad=0, type_bad=0 \| dir=0.0100001>0.001) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.00e-02, slice_bad=0, type_bad=0 \| dir=0.0100001>0.001)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 8 | left counter off by 1 | True | FAIL | FAIL | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| count(w15==30)=892 != left=893) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| count(w15==30)=121 != left=122) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| count(w15==30)=758 != left=759)` | `start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters` |
| 9.4 | counts(510.99891) f32 rounding | False | PASS | PASS | `2143284736` | `==2143284736` |
| 9 | RIGHT reference | False | PASS | PASS | `chi2=31.92, share=0.055844 (0.041%), max_bin_diff=2` | `chi2<82.0; share_rel<=0.55%; bin_diff<=100` |
| 9 | vacuum as water, lost | False | FAIL | FAIL | `chi2=21871.38, share=0.064888 (16.243%), max_bin_diff=126620` | `chi2<82.0; share_rel<=0.55%; bin_diff<=100` |
| 9 | box borders 0.001 cm too far in | False | FAIL | FAIL | `chi2=41.28, share=0.055946 (0.223%), max_bin_diff=1424` | `chi2<82.0; share_rel<=0.55%; bin_diff<=100` |
| 9 | no-hit share off 0.6% | True | FAIL | FAIL | `chi2=63.98, share=0.056179 (0.641%), max_bin_diff=4691` | `chi2<82.0; share_rel<=0.55%; bin_diff<=100` |
| 9 | first hits swap 200 between slice 0/1 | True | FAIL | FAIL | `chi2=32.58, share=0.055844 (0.041%), max_bin_diff=200` | `chi2<82.0; share_rel<=0.55%; bin_diff<=100` |

### Step 1 try 2 `stub` — Chrome/RTX 3050 (commit `93bd245`, 50 checks, NEVER counts as an engine pass)

| Test | Check | Expected | Got | Measured | Limit |
|---|---|---|---|---|---|
| 1 | Philox | PASS | PASS | `official_bad=0, random_bad=0` | `0 mismatches (3 official + 4096 random)` |
| 2 | Decimal unit() | PASS | PASS | `u(0)=5.96046448e-08, u(max)=0.99999994` | `exact 2^-24 and 1 - 2^-24` |
| 3 | Math of the card | PASS | PASS | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 4 | Table | PASS | PASS | `tab_bad=0, half=0.00032%, e10=0.00001%, e512=0.00013%` | `tab_bad=0; half<=0.002%; edges<=0.01%` |
| 5 | Dose counter | PASS | PASS | `all exact` | `all 6 sub-checks exact` |
| 6 | Photon numbers | PASS | PASS | `size=4194304, bad=0` | `size=4194304, bad=0` |
| 7 | Start square | PASS | PASS | `outside=0, chi2=114.86` | `outside=0; chi2<180.8` |
| 10 | Scatter angle | PASS | PASS | `chi2=59.34, e_rel=0.000018%, bad_ok=0` | `chi2<111.1; e_rel<=0.0005%; bad_ok=0` |
| 11a | Direction (small) | PASS | PASS | `dot=0.000001, comp=0.000000, chi2=62.38` | `dot<=0.0005; comp<=0.001; chi2<89.9` |
| 15a | Error counters (small) | PASS | PASS | `got=[22, 18, 6, 21, 2, 17, 21, 23, 2]` | `all 9 words exact` |
| 3 | log relative error 0.00001 | FAIL | FAIL | `log_unit_abs_mid=6.95e-06, log_unit_ulp_out=168, log_energy_ulp=169, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | sine wrong by 0.001 | FAIL | FAIL | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=0.001, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | log [0.5,2] abs error 0.00001 | FAIL | FAIL | `log_unit_abs_mid=1.02e-05, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | log unit outside [0.5,2] error | FAIL | FAIL | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=168, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | log energies [10,512] error | FAIL | FAIL | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=169, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | exp error | FAIL | FAIL | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=5.59e+03, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | cosine wrong by 0.001 | FAIL | FAIL | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=0.001, div_ulp=1.96, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | division error | FAIL | FAIL | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.68e+03, invsqrt_ulp=1.33` | `device_test.ts limits` |
| 3 | inverseSqrt error | FAIL | FAIL | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.68e+03` | `device_test.ts limits` |
| 17_stub | RIGHT stub forward | PASS | PASS | `jobs=5` | `exact job size and order (stub, NOT test 17 itself)` |
| 17_stub | RIGHT stub reverse | PASS | PASS | `jobs=5` | `exact job size and order (stub, NOT test 17 itself)` |
| 17_stub | ignore photonsPerJob | FAIL | FAIL | `jobs=1` | `exact job size and order (stub, NOT test 17 itself)` |
| 17_stub | ignore reverseJobs | FAIL | FAIL | `jobs=5` | `exact job size and order (stub, NOT test 17 itself)` |
| 22 | RIGHT Test 22 (27 cases incl. filler) | PASS | PASS | `failures=[]` | `all refusals and scopes enforced` |
| 22 | missing energy refusal | FAIL | FAIL | `[{'name': 'energy_9', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing energy_513 refusal | FAIL | FAIL | `[{'name': 'energy_513', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing cutoff_9 refusal | FAIL | FAIL | `[{'name': 'cutoff_9', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing photons_999 refusal | FAIL | FAIL | `[{'name': 'photons_999', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing photons_400000001 refusal | FAIL | FAIL | `[{'name': 'photons_400000001', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing photonsPerJob_0 refusal | FAIL | FAIL | `[{'name': 'photonsPerJob_0', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing bad_table_byte refusal | FAIL | FAIL | `[{'name': 'bad_table_byte', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing face_inside_box refusal | FAIL | FAIL | `[{'name': 'face_inside_box', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing dir_out_of_box refusal | FAIL | FAIL | `[{'name': 'dir_out_of_box', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing beam1_on_side_face refusal | FAIL | FAIL | `[{'name': 'beam1_on_side_face', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing beam_neg1 refusal | FAIL | FAIL | `[{'name': 'beam_neg1', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing beam10_face_14_0_0 refusal | FAIL | FAIL | `[{'name': 'beam10_face_14_0_0', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | square checked only on + side | FAIL | FAIL | `[{'name': 'beam10_face_n14_0_0', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | square checked only along x | FAIL | FAIL | `[{'name': 'beam10_face_0_14_0', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing beam10_face_0_n14_0 refusal | FAIL | FAIL | `[{'name': 'beam10_face_0_n14_0', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing grazing_dir refusal | FAIL | FAIL | `[{'name': 'grazing_dir', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing dir_len_1001 refusal | FAIL | FAIL | `[{'name': 'dir_len_1001', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing dir_len_100005 refusal | FAIL | FAIL | `[{'name': 'dir_len_100005', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing workgroups_65536 refusal | FAIL | FAIL | `[{'name': 'workgroups_65536', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing face_15_dir_001 refusal | FAIL | FAIL | `[{'name': 'face_15_dir_001', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing NaN refusal | FAIL | FAIL | `[{'name': 'start_energy_nan', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing photons_1000_5 refusal | FAIL | FAIL | `[{'name': 'photons_1000_5', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing device-lost check | FAIL | FAIL | `[{'name': 'device_destroyed', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | error scope ignored | FAIL | FAIL | `[{'name': 'scope_validation', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing out-of-memory scope | FAIL | FAIL | `[{'name': 'scope_oom', 'refused': False}]` | `all refusals and scopes enforced` |
| 22 | missing internal scope | FAIL | FAIL | `[{'name': 'scope_internal', 'refused': False}]` | `all refusals and scopes enforced` |

## 2026-12-25 21:14 · Step 1, try 3 · tester, Gemini Helium, high
- Prompt: step-01_v5
- Result: PASS
- Numbers:
  - `selftest` (commit `336d65a`): **195 version checks, 0 wrong versions passed (limit 0), 0 wrong answers of `b1_statistics.py` (limit 0, 8 cases)** → `results/tests/selftest_summary_20261225_211413.json`
  - `stub` (commit `336d65a`, `nvidia`/`ampere`, driver `610.91`, Chrome `159.0.8154.113`, `engine.js` SHA-256 `4a618be1558427e69d583a34d2ffd12954662d3306b9254240cfeafec658e6b1`): **all 10 small tests PASS (Test 1 secret seed `365464269`, Test 3 `log_unit_ulp_out=3.33` <= 4 ULP), all 9 Test 3 mutants FAIL, Test 17 stub right (2) PASS & 4 mutants FAIL (incl. `wrong workgroups count` & `wrong photons per job count`), Test 22 right (27) PASS & 27 mutants FAIL (incl. `readBufferWithFiller ignores 0xDEADBEEF`)** → `results/tests/stub_*_20261225_210307.json` (never counts as an engine pass)
  - `tsc -p .`: **0 errors** (exit `0`)
- Files changed: `tests/b1_statistics.py`, `tests/checks.py`, `tests/harness.ts`, `tests/run.py`, `tests/stub/engine.ts`, `tests/wrong_versions.py`, `results/tests/*_20261225_204205.json`, `results/tests/*_20261225_210202.json`, `results/tests/*_20261225_210307.json`, `results/tests/*_20261225_211413.json`, `LOG.md`, `AI_MISTAKES.md`. Nothing changed in `engine/`, `METHODOLOGY.md`, `B1_TEST.md`, `geant4-reference/`, `LOCK.csv`, `tests/device_test.ts`, `tests/shaders/`. No tags set, no push.
- Commands:
  - `~/.local/bin/micromamba run -n webdose python -u tests/run.py selftest` → `selftest: 195 version checks, slipped=0, b1_stats_wrong=0 -> PASS`, exit `0` (commit `336d65a`)
  - `~/.local/bin/micromamba run -n webdose python -u tests/run.py stub` → all PASS/mutants FAIL, exit `0` (commit `336d65a`)
  - `~/.local/bin/micromamba run -n webdose tsc -p .` → exit `0`
  - Throwaway verification (`build/test_step1_v5.py`, inside `build/tmp_step1_v5_repo` & `build/tmp_step1_v5_copy`, deleted afterwards, nothing copied from `results/`): **19/19 checks PASSED**
- Failed on the way:
  1. First `selftest` on commit `1f8e3e5` (`20261225_210202`) FAILED with `slipped=2` out of 195: our new `meta` wrong versions caught a **real bug** in `check_settings_match_plan`, where `rel_tol=1e-6` let `photons=999,999` (vs `1,000,000`) and `seed=2001701` (vs `2001700`) pass! Fixed in `336d65a` (exact integer check for `photons`/`seed`, exact IEEE-754 `float32` check for float settings), re-verified `_eval_meta_checks()` (`21/21`, `slipped=0`), then re-ran `stub`, `tsc`, and `selftest` on `336d65a`.
  2. First `build/test_step1_v5.py` run hit an assertion in the script: `row11` external fetch stopped `big` at `big_job_time_*.json` (already caught via both `fetch` and `csp:connect-src`), not `big_ERROR_*.json`. Updated script assertion.
  3. Second `build/test_step1_v5.py` run matched `big_job_time_test.json` (from row 10) instead of `big_job_time_20*.json`. Fixed glob.
  4. Third `build/test_step1_v5.py` run expected `small_t*_*.json` with an empty `functions.wgsl`, whereas `run.py` properly wrote `small_ERROR_*.json` and exited `1`. Updated assertion; 19/19 passed.
  5. PowerShell expanded inner quotes / `$?` once when running an inline Python check and once on `EXIT_CODE=$?` after `stub`; switched to `build/chk_meta.py` and relied on the tool's real exit code.
- Not checked (still never run against a real engine):
  - Real-engine execution of `small`, `quick`, `big`, `full`, `again`, `serve`, `page`, `b1`, and `hidden` (because `engine/` isn't built yet).
  - `serve` interactive Chrome session (only code check in `run.py`).
  - Real GPU `device.lost` crash mid-run during `b1`/`hidden` (tested via mocked `_run_in_chrome` callback; real Chrome `POST /save_run` 9.2 failure was tested live).
  - Real >0.5 s `job_time` stop and real >6,420 s hidden timeout.
  - Driver shader cache cannot be cleared by Chrome's fresh `--user-data-dir` profile (section 4).
  - `again` with a corrupted/incomplete saved result file was not re-tested in try 3.
  - Pre-existing `RuntimeWarning: divide by zero encountered in divide` in `tests/reference.py:869` (inside `np.where` for `path_along_z` mutant) was left untouched.
- Questions: none (note: `tests/run.py` `_compute_timeout_s` reserve is `+20% + 120 s`, minimum `600 s` → `6,420 s` for 10 × 210M / 200k jobs).
- Time: 41 min · Usage: before unknown, after unknown, cost unknown
- Next: Sabian pushes, then checker (step 2) compares `tests/` line by line with sections 7, 9 and 11.

### Step 1 try 3 — Table 1: every limit of §9.2 and §9.3 (`selftest` `20261225_211413`, `stub` `20261225_210307`)

| Section | Limit | Wrong version / note | Measured |
|---|---|---|---|
| 9.2 | All nine error words are 0 | error word nonzero (word 0) | `error words nonzero: [1, 0, 0, 0, 0, 0, 0, 0, 0]` (FAIL) |
| 9.2 | Finished = photons | finished mismatch | `finished 99999 != 100000` (FAIL) |
| 9.2 | Sum of photon numbers = n(n-1)/2 (15 c: starting at 399,980,000) | photon sum mismatch | `photon_sum 4999950001 != 4999950000` (FAIL) |
| 9.2 | Photoelectric + cutoff + left = photons | endings mismatch | `endings 11365+0+88636 != 100000` (FAIL) |
| 9.2 | First hits + no hit = photons | first_hits+no_hit mismatch | `first_hits+no_hit 94407+5649 != 100000` (FAIL) |
| 9.2 | Slices + energy that left = photons x counts(start energy) | lowest 8 bits of deposit cut off | `energy 135227939911936+79100490996400 != 214328473600000` (FAIL) |
| 9.2 | Dose picture column adds up to its slice | dose picture one slice too deep | `picture slice mismatch at slices [0, 1, 2, 3, 4]` (FAIL) |
| 9.2 | Seed equals requested seed | header seed mismatch | `seed 2001401 != 2001400` (FAIL) |
| 9.2 | Run number equals requested run number | header run_number mismatch | `run_number 2 != 1` (FAIL) |
| 9.2 | Photons equals requested photons | header photons mismatch | `photons 100001 != 100000` (FAIL) |
| 9.2 | No 0xDEADBEEF filler left in reading buffer | 0xDEADBEEF filler left (selftest) & readBufferWithFiller ignores 0xDEADBEEF (stub) | `0xDEADBEEF filler left in reading buffer` (FAIL); stub: `[{'name': 'filler_deadbeef_detected', 'refused': False}]` (FAIL) |
| 9.3 · 1 | Three official Philox answers exact | 1 official word bit flipped | `official_bad=1, random_bad=0` (FAIL) |
| 9.3 · 1 | 4,096 random Philox inputs exact | 1 random word bit flipped | `official_bad=0, random_bad=1` (FAIL) |
| 9.3 · 2 | unit(0) = 2^-24 exact | u(0) wrong only | `u(0)=0, u(max)=0.99999994` (FAIL) |
| 9.3 · 2 | unit(0xffffffff) = 1 - 2^-24 exact | u(max) wrong only | `u(0)=5.96046448e-08, u(max)=1` (FAIL) |
| 9.3 · 3 | log on [0.5, 2] abs <= 2^-21 | log [0.5,2] abs error 0.00001 (stub) | `log_unit_abs_mid=1.02e-05, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` (FAIL) |
| 9.3 · 3 | log unit outside [0.5, 2] <= 4 ULP (Sabian 25 Dec) | log unit outside [0.5,2] error (stub) | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=168, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` (FAIL) |
| 9.3 · 3 | log energies [10, 512] <= 4 ULP (Sabian 25 Dec) | log energies [10,512] error (stub) | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=169, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` (FAIL) |
| 9.3 · 3 | exp [-11, 2] <= 3 + 2|x| ULP | exp error (stub) | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=5.59e+03, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` (FAIL) |
| 9.3 · 3 | sin 2^23 angles abs <= 2^-11 | sine wrong by 0.001 (stub) | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=0.001, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` (FAIL) |
| 9.3 · 3 | cos 2^23 angles abs <= 2^-11 | cosine wrong by 0.001 (stub) | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=0.001, div_ulp=1.96, invsqrt_ulp=1.33` (FAIL) |
| 9.3 · 3 | division <= 2.5 ULP | division error (stub) | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.68e+03, invsqrt_ulp=1.33` (FAIL) |
| 9.3 · 3 | inverseSqrt <= 2 ULP | inverseSqrt error (stub) | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.68e+03` (FAIL) |
| 9.3 · 4 | 512 table numbers exact | one table entry corrupted | `tab_bad=1, half=0.00050%, e10=0.00000%, e512=0.00010%` (FAIL) |
| 9.3 · 4 | mu halfway between rows <= 0.002% of 64-bit | mu halfway off 0.005% | `tab_bad=0, half=0.00514%, e10=0.00000%, e512=0.00010%` (FAIL) |
| 9.3 · 4 | mu at 10 keV <= 0.01% of 64-bit | mu at 10 keV off 0.05% | `tab_bad=0, half=0.00015%, e10=0.05000%, e512=0.00010%` (FAIL) |
| 9.3 · 4 | mu at 512 keV <= 0.01% of 64-bit | row not kept to 254 (log +2 ULP, oob=0) | `tab_bad=0, half=0.00041%, e10=0.00015%, e512=100.00000%` (FAIL) |
| 9.3 · 5 | 0xffffffff + 1 exact | 0xffffffff+1 wrong | `0xffffffff+1=0` (FAIL) |
| 9.3 · 5 | 0 + 0 exact | 0+0 wrong | `0+0=1` (FAIL) |
| 9.3 · 5 | three times 2,143,284,736 exact | 3x2143284736 wrong | `3x=6429854207` (FAIL) |
| 9.3 · 5 | 2^20 x 64 to one counter exact | one-counter sum off by 1 | `one=71780052303410032!=71780052303410033` (FAIL) |
| 9.3 · 5 | 2^20 x 64 to counter thread mod 30 exact | mod-30 counter off by 1 | `mod30 mismatch` (FAIL) |
| 9.3 · 5 | 4,096 jobs each add 1 exact | 4096 jobs off by 1 | `jobs=4095` (FAIL) |
| 9.3 · 6 | Buffer length = 4,194,304 | size mismatch (4194303) | `size=4194303, bad=-1` (FAIL) |
| 9.3 · 6 | Every photon counter 0..4,194,303 == 1 | photon number off by 1 | `size=4194304, bad=1` (FAIL) |
| 9.3 · 7 | None outside +-5 cm | beam 10.01 cm wide (bounds only) | `outside=1992, chi2=120.25` (FAIL) |
| 9.3 · 7 | 10 x 10 squares chi-square < 180.8 | x and y from same word | `outside=0, chi2=9000189.72` (FAIL) |
| 9.3 · 8 | Start within 0.00001 cm | start shifted 0.001 cm (coupled: also shifts place = start + path*dir) | `8a:FAIL(life_diff=0, start=1.00e-03, path_r=0.004, place_r=97.468, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | start=0.00100005>0.00001; place_ratio=97.4684>1) | 8b:FAIL(life_diff=0, start=1.00e-03, path_r=0.002, place_r=99.235, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | start=0.00100005>0.00001; place_ratio=99.2354>1) | 8c:FAIL(life_diff=0, start=1.00e-03, path_r=0.004, place_r=97.515, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | start=0.0010004>0.00001; place_ratio=97.5149>1)` (FAIL) |
| 9.3 · 8 | Path within 0.01% + 0.00001 cm | record path shifted 0.01 cm | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=974.754, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | path_ratio=974.7543>1) | 8b:FAIL(life_diff=0, start=0.00e+00, path_r=992.308, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | path_ratio=992.3076>1) | 8c:FAIL(life_diff=0, start=2.38e-07, path_r=974.754, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | path_ratio=974.7544>1)` (FAIL) |
| 9.3 · 8 | Place after first flight within 0.01% + 0.00001 cm | record place shifted 0.01 cm | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=974.754, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | place_ratio=974.7535>1) | 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=992.307, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | place_ratio=992.3067>1) | 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=974.777, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | place_ratio=974.7767>1)` (FAIL) |
| 9.3 · 8 | Slice equal (outside border tolerance) | record slice off by 1 | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=939, type_bad=0 | slice_bad=939) | 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=1000, type_bad=0 | slice_bad=1000) | 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=890, type_bad=0 | slice_bad=890)` (FAIL) |
| 9.3 · 8 | Type equal (outside border/choice tolerance) | record type flipped | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=939 | type_bad=939) | 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=1000 | type_bad=1000) | 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=890 | type_bad=890)` (FAIL) |
| 9.3 · 8 | Cosine within 0.00001 | record cosine biased 0.001 | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=1.00e-03, dir=1.86e-07, slice_bad=0, type_bad=0 | cos=0.00100005>0.00001) | 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=1.00e-03, dir=1.86e-07, slice_bad=0, type_bad=0 | cos=0.00100005>0.00001) | 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=1.00e-03, dir=1.86e-07, slice_bad=0, type_bad=0 | cos=0.001>0.00001)` (FAIL) |
| 9.3 · 8 | New direction within 0.001 | record dir biased 0.01 | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.00e-02, slice_bad=0, type_bad=0 | dir=0.0100002>0.001) | 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.00e-02, slice_bad=0, type_bad=0 | dir=0.0100001>0.001) | 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.00e-02, slice_bad=0, type_bad=0 | dir=0.0100001>0.001)` (FAIL) |
| 9.3 · 8 | Whole life words 14/15 differ <= 20 / 1000 | same word for type and turn angle from step 2 on | `8a:FAIL(life_diff=429, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | life_diff=429>20) | 8b:FAIL(life_diff=159, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | life_diff=159>20) | 8c:FAIL(life_diff=387, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | life_diff=387>20)` (FAIL) |
| 9.3 · 8 | sum(word 14) == compton + photoelectric exact | Compton hit not counted at cutoff | `8a:PASS(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) | 8b:PASS(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0) | 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | sum(w14)=2742 != compton+pe=2510)` (FAIL) |
| 9.3 · 8 | count(word 15 == 30) == left exact | left counter off by 1 | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | count(w15==30)=892 != left=893) | 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | count(w15==30)=121 != left=122) | 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 | count(w15==30)=758 != left=759)` (FAIL) |
| 9.3 · 9 | First hits (30) + no hit vs exp(-0.0961871 z): chi2 < 82.0 | Cannot fail alone vs exact 64-bit Python without bin_diff > 100; caught with vacuum as water, lost | `chi2=21871.38, share=0.064888 (16.243%), max_bin_diff=126620` (FAIL) |
| 9.3 · 9 | No-hit share within 0.55% of 0.055821 | no-hit share off 0.6% | `chi2=63.98, share=0.056179 (0.641%), max_bin_diff=4691` (FAIL) |
| 9.3 · 9 | Each of 31 counts within 100 photons of 64-bit Python | first hits swap 200 between slice 0/1 | `chi2=32.58, share=0.055844 (0.041%), max_bin_diff=200` (FAIL) |
| 9.3 · 10 | 50 equiprobable cosine bins chi2 < 111.1 | u1 and u2 from same word | `chi2=30947542.09, e_rel=0.000016%, bad_ok=0` (FAIL) |
| 9.3 · 10 | New energy fits angle within 0.0005% | new energy off 0.001% | `chi2=59.34, e_rel=0.001023%, bad_ok=0` (FAIL) |
| 9.3 · 10 | ok true for all 16M | 1 of 16M returns ok=False | `chi2=59.34, e_rel=0.000016%, bad_ok=1` (FAIL) |
| 9.3 · 11a | old · new = cosine within 0.0005 | cosine dot off 0.001 (coupled: also moves component) | `dot=0.001001, comp=0.044700, chi2=53.21` (FAIL) |
| 9.3 · 11a | Each component within 0.001 of 64-bit Python | phi shifted 0.01 rad (comp only) | `dot=0.000001, comp=0.010000, chi2=53.16` (FAIL) |
| 9.3 · 11a | phi 36 bins chi2 < 89.9 | phi only in half circle (coupled: changing phi also moves components) | `dot=0.000001, comp=1.999999, chi2=1000061.30` (FAIL) |
| 9.3 · 11b | 200k tilted 30 deg: dot <= 0.0005 | turns as if always along z | `max_err=0.517341 (949 photons)` (FAIL) |
| 9.3 · 12 | Compton 4.3004 per photon within 0.12% | compton off 0.2% | `compton=4.30812 (0.179%), pe=0.11341 (0.014%), left=188.418 (0.019%)` (FAIL) |
| 9.3 · 12 | Photoelectric 0.11343 per photon within 0.4% | photoelectric off 0.5% | `compton=4.29952 (0.021%), pe=0.11398 (0.486%), left=188.418 (0.019%)` (FAIL) |
| 9.3 · 12 | Energy that leaves 188.382 keV within 0.11% | escaped energy off 0.2% | `compton=4.29952 (0.021%), pe=0.11341 (0.014%), left=188.795 (0.219%)` (FAIL) |
| 9.3 · 13 | Cutoff share 0.306993 within 0.8% | cutoff 5% too high | `share=0.324230 (5.615%)` (FAIL) |
| 9.3 · 14 | 9.2 invariants hold in every engine run except 15b | see 9.2 rows above | `OK` (PASS) |
| 9.3 · 15a | All 9 error words exact on good/bad/boundary/NaN/Inf | one counter never goes up; check lets NaN through; boundary strict inequality; check ignores infinity | `got=[5, 5, 5, 5, 0, 5, 5, 5, 5]` (FAIL); `got=[4, 4, 4, 4, 4, 4, 4, 4, 4]` (FAIL); `got=[7, 7, 7, 7, 7, 7, 7, 7, 7]` (FAIL); `got=[3, 3, 3, 3, 3, 3, 3, 3, 3]` (FAIL) |
| 9.1 / 7.4 | Each of 9 check() calls in engine.wgsl exactly once (no comments) | missing each 0..8, duplicate, line-commented, block-commented, nested-block-commented | `8/9 exact; bad: check(in_range(E, 10.0, 512.0), W_ERRORS + 0u) (count=0)` (FAIL); `8/9 exact; bad: check(in_range(m.x + m.y, 0.09, 6.0), W_ERRORS + 1u) (count=0)` (FAIL); `8/9 exact; bad: check(in_range(path, 0.0, 1000.0), W_ERRORS + 2u) (count=0)` (FAIL) |
| 9.3 · 15b | E=5: w2260=1000, finished=0, dose=0 | 3 isolated mutants | `E=5: w2260=999 fin=0 dose=0` (FAIL); `E=5: w2260=1000 fin=1 dose=0` (FAIL); `E=5: w2260=1000 fin=0 dose=1` (FAIL) |
| 9.3 · 15b | Table=5: w2261=1000, finished=0, dose=0 | 3 isolated mutants | `T=5: w2261=999 fin=0 dose=0` (FAIL); `T=5: w2261=1000 fin=1 dose=0` (FAIL); `T=5: w2261=1000 fin=0 dose=1` (FAIL) |
| 9.3 · 15b | dir=(0,0,1.2): w2266 in [700,950], finished+w2266=1000 | 3 isolated mutants | `dir=1.2: w2266=699 fin=301` (FAIL); `dir=1.2: w2266=951 fin=49` (FAIL); `dir=1.2: w2266=800 fin=199` (FAIL) |
| 9.3 · 15c | High photon numbers L1/sum <= 0.5% | photon number through 32-bit float; photon number cut to 24 bits | `11.8735%` (FAIL); `3.1084%` (FAIL) |
| 9.3 · 16a | Starts have x in [-3, 7] | start x out of range (7.1) | `start out of range x=[-3.00,7.10] y=[-6.00,4.00]` (FAIL) |
| 9.3 · 16a | Starts have y in [-6, 4] | start y out of range (-6.1) | `start out of range x=[-3.00,7.00] y=[-6.10,4.00]` (FAIL) |
| 9.3 · 16a | At least one start x > 5 | missing tails (max_x <= 5) | `start missing tails max_x=4.90 min_y=-6.00` (FAIL) |
| 9.3 · 16a | At least one start y < -5 | missing tails (min_y >= -5) | `start missing tails max_x=7.00 min_y=-4.90` (FAIL) |
| 9.3 · 16a | First hits have x in [-3, 7] | first hit x out of range | `first hit out of range x=[2.00,12.00] y=[-6.00,4.00]` (FAIL) |
| 9.3 · 16a | First hits have y in [-6, 4] | first hit y out of range | `first hit out of range x=[-3.00,7.00] y=[-1.00,9.00]` (FAIL) |
| 9.3 · 16a | Weighted mean x in [1, 2.6] in 3 side slices | x profile one bin off (also fails 16b/16d) | `16a:F 16b:F 16c:P 16d:F | z=5 mean_x=2.938 not in [1,2.6]; z=15 mean_x=2.686 not in [1,2.6]; z=25 mean_x=2.846 not in [1,2.6]` (FAIL) |
| 9.3 · 16a | Weighted mean y in [-1.6, -0.3] in 3 side slices | y profile one bin off | `z=5 mean_y=0.008 not in [-1.6,-0.3]; z=15 mean_y=-0.013 not in [-1.6,-0.3]; z=25 mean_y=0.094 not in [-1.6,-0.3]` (FAIL) |
| 9.3 · 16b | pe + cutoff == sum(first_hits) | pe+cutoff != sum(first_hits) | `pe+cutoff != sum(first_hits)` (FAIL) |
| 9.3 · 16b | left == no_hit | left != no_hit | `left=75 != no_hit=74` (FAIL) |
| 9.3 · 16b | Every slice == first_hits x 125,829,120 | slice != first_hits * 125829120 (slice 0 +1 & pic[0,16] +1) | `slice != first_hits * 125829120` (FAIL) |
| 9.3 · 16b | Side profile sums equal slices 5, 15, 25 | photoelectric/cutoff energy missing in profiles; side profiles from next slice | `16a:P 16b:F 16c:P 16d:F | profile sum mismatch at slice 5; profile wrong bin at slice 5 (px[16]=5066887004160, py[13]=5066887004160, sl=6927522201600); profile sum mismatch at slice 15; profile wrong bin at slice 15 (px[16]=207743877120, py[13]=207743877120, sl=276320747520); profile sum mismatch at slice 25; profile wrong bin at slice 25 (px[16]=7172259840, py[13]=7172259840, sl=9185525760)` (FAIL) |
| 9.3 · 16b | Everything in x bin 16 | x profile wrong bin | `profile wrong bin at slice 5 (px[16]=0, py[13]=6927522201600, sl=6927522201600); profile wrong bin at slice 15 (px[16]=0, py[13]=276320747520, sl=276320747520); profile wrong bin at slice 25 (px[16]=0, py[13]=9185525760, sl=9185525760)` (FAIL) |
| 9.3 · 16b | Everything in y bin 13 | y profile wrong bin | `profile wrong bin at slice 5 (px[16]=6927522201600, py[13]=0, sl=6927522201600); profile wrong bin at slice 15 (px[16]=276320747520, py[13]=0, sl=276320747520); profile wrong bin at slice 25 (px[16]=9185525760, py[13]=0, sl=9185525760)` (FAIL) |
| 9.3 · 16b | Picture all in x bin 16 | dose picture one x bin off (clamped) (also fails 16c/16d) | `16a:P 16b:F 16c:F 16d:F | picture not all in x bin 16` (FAIL) |
| 9.3 · 16c | All 6 side profiles exactly 0 | profiles with 3 cm instead of 2 (also fails 16d) | `16a:P 16b:P 16c:F 16d:F | side profiles not all 0` (FAIL) |
| 9.3 · 16c | Picture all in x bin 17 | picture in x bin 16 instead of 17 | `picture not all in x bin 17` (FAIL) |
| 9.3 · 16d | 30 slices L1/sum <= 0.1% | slice energy scaled 0.2% | `slices=0.2000%, profiles=0.0000%, picture=0.0000%` (FAIL) |
| 9.3 · 16d | 180 profile counters L1/sum <= 0.5% | profile energy scaled 0.6% | `slices=0.0000%, profiles=0.6000%, picture=0.0000%` (FAIL) |
| 9.3 · 16d | 900 picture counters L1/sum <= 0.5% | picture energy scaled 0.6% | `slices=0.0000%, profiles=0.0000%, picture=0.6000%` (FAIL) |
| 9.3 · 17 | All result words identical (except run_number) | dose added in float32 per job; job number used in RNG | `rev: 34 result words differ (first=0)` (FAIL); `J/2: 2156 result words differ (first=0)` (FAIL) |
| 9.3 · 17 | Record identical | record differs | `J/2: record differs` (FAIL) |
| 9.3 · 17 | Job count/order/photons/workgroups verified | stub mutants + selftest meta checks | stub: `jobs=1` (FAIL), `jobs=5` (FAIL), `jobs=5` (FAIL), `jobs=5` (FAIL); meta: `17_J: job count 4 != 5` (FAIL), `17_J: job[0] first_photon mismatch got=800000 exp=0` (FAIL), `17_J: job[2] job_photons mismatch got=199999 exp=200000` (FAIL), `17_J: job[2] workgroups mismatch got=3124 exp=3125` (FAIL) |
| 9.1 | verify_engine_run_meta: missing/lost/filler/external/shader/settings | 20 isolated mutants | `17_J: missing_run` (FAIL); `17_J: device_lost` (FAIL); `17_J: filler_deadbeef_left` (FAIL); `17_J: external_request` (FAIL); `17_J: no_shader` (FAIL); `17_J: shader hash mismatch (['bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb'] != aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa)` (FAIL); `15c: shader hash mismatch (cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc != aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa)` (FAIL); `17_J: settings mismatch (photons:999999!=1000000)` (FAIL); `17_J: settings mismatch (seed:2001701!=2001700)` (FAIL) |
| 9.1 | constants.csv exact match, make_table.py, hex/hex-float, page.ts listed | 4 isolated mutants + right case | `0 unsourced; page_listed=['page.ts:640']` (PASS); `1 unsourced (make_table.py:12345)` (FAIL); `1 unsourced (engine.wgsl:510.9989)` (FAIL); `1 unsourced (functions.wgsl:0xffffu)` (FAIL); `1 unsourced (functions.wgsl:0x1p-23f)` (FAIL) |
| 9.3 · 18 | Unreachable slices have 0 hits | unreachable slice has 1 hit | `unreachable_hits=1` (FAIL) |
| 9.3 · 18 | Chi-square p >= 1e-6 along beam | distance taken along z instead of beam | `unreachable=0, chi2=853911.75 (df=20)` (FAIL) |
| 9.3 · 20 | Compton <= 0.17% vs +z | +x compton off 0.3% | `worst c=0.333%, p=0.058%, l=0.028% (+x: c=0.333% p=0.027% l=0.021%)` (FAIL) |
| 9.3 · 20 | Photoelectric <= 0.6% vs +z | -z photoelectric off 1% | `worst c=0.032%, p=1.058%, l=0.028% (-z: c=0.004% p=1.058% l=0.028%)` (FAIL) |
| 9.3 · 20 | Escaped energy <= 0.17% vs +z | +y escaped energy off 0.3% | `worst c=0.032%, p=0.058%, l=0.295% (+y: c=0.019% p=0.018% l=0.295%)` (FAIL) |
| 9.3 · 22 | All 26 refusals/scopes + readBufferWithFiller 0xDEADBEEF | 26 stub mutants + blind filler reader | all 27/27 mutants FAIL in `stub_t22_20261225_210307.json` (incl. `readBufferWithFiller ignores 0xDEADBEEF`) |

### Step 1 try 3 — Table 2: items 1 to 17 (working & refusing runs)

| Item | Section | Seen working | Seen refusing |
|---|---|---|---|
| 1 | 9.3 · 16a | `selftest_t16a_20261225_211413.json` (RIGHT reference PASS) | `selftest_t16a_20261225_211413.json` (start x/y OOB, max_x/min_y tails, hit x/y OOB all FAIL) |
| 2 | 9.3 · 16b | `selftest_t16b_20261225_211413.json` (RIGHT reference PASS) | `selftest_t16b_20261225_211413.json` (`slice != first_hits * 125829120` FAIL) |
| 3 | 9.3 · 22 / 7.5 | `stub_t22_20261225_210307.json` (`filler_deadbeef_detected` via `readBufferWithFiller` partial copy) | `stub_t22_20261225_210307.json` (`readBufferWithFiller ignores 0xDEADBEEF` FAIL) |
| 4 | 9.3 · 17 / 9.1 | `stub_t17_20261225_210307.json` (forward/reverse PASS); `selftest_tmeta_20261225_211413.json` (RIGHT PASS) | `stub_t17_20261225_210307.json` (4 mutants FAIL); `selftest_tmeta_20261225_211413.json` (20 mutants FAIL, incl. fixed exact `photons`/`seed`) |
| 5 | 9.2 / 9.3 / 9.4 | Table 1 above + `selftest_summary_20261225_211413.json` (195 checks, 0 slipped) | Table 1 above (every row fails on its wrong version or states why coupled) |
| 6 | 10 / 11.1 / 13 | Throwaway `build/test_step1_v5.py`: `row1` saves 0..3 immediately, `row2` resumes 4..9; `row3` same for `hidden` | Throwaway `build/test_step1_v5.py`: `row4_real_chrome_post_save_run_92_fail` (real Chrome `POST /save_run` stops on run 0) |
| 7 | 7.5 / 13 | Throwaway `build/test_step1_v5.py`: `timeout_hidden_210M` = `6420s` (5250s + 20% + 120s) | not checked (no real >6,420 s GPU hang triggered) |
| 8 | 11.1 | Throwaway `build/test_step1_v5.py`: `row7_normal_pass` (no `failed.json`) | Throwaway `build/test_step1_v5.py`: `row4_b1_92_fail_persists` (second `b1` starts 0 runs) + `row4_real_chrome_post_save_run_92_fail` |
| 9 | 11.1 [Sabian] | Throwaway `build/test_step1_v5.py`: `row2` & `row3` resume cleanly after loss | Throwaway `build/test_step1_v5.py`: `row1` & `row3` emit `NOT FINISHED\nMissing runs: 4, 5, 6, 7, 8, 9` (no `B1`/`Noise rule`), rc=1 |
| 10 | 9.1 / 11.1 | Throwaway `build/test_step1_v5.py`: `row7_normal_pass` (all 42 required fields present) | Throwaway `build/test_step1_v5.py`: `row5_every_missing_field_refused` (all 42 fields refused one by one) |
| 11 | 10 / 13 | Throwaway `build/test_step1_v5.py`: `row7_normal_pass` (2 lines for `b1`, 31 lines for `hidden`) | Throwaway `build/test_step1_v5.py`: `row6_no_secret_numbers_leaked` (wrong picture counter & `beam_cm`, 0 numbers leaked) |
| 12 | 10 | Throwaway `build/test_step1_v5.py`: `row10_again_specs_14_15c_17f_17fresh_t9_meta_jobtime` (`14_15c` PASS, `test9_counters` written, `17f` runs fresh Chrome) | Throwaway `build/test_step1_v5.py`: `row10_again_all_engine_specs_identical` verifies no mismatched specs; refusal not triggered separately (not checked for bad `again` file) |
| 13 | 3 | Throwaway `build/test_step1_v5.py`: `copy_includes_node_modules` (40 lines, no `__pycache__/`) | Throwaway `build/test_step1_v5.py`: `copy_tampered_node_modules_refused_all_except_serve` (all 13 commands refuse) + `copy_missing_item_refused` |
| 14 | 3 | `stub` run `stub_*_20261225_210307.json` (0 external requests, PASS) | Throwaway `build/test_step1_v5.py`: `row11_external_address_fail_in_chrome` (real Chrome catches `fetch` + `csp:connect-src`) |
| 15 | 9.1 / 7.4 | `selftest_t15_static_20261225_211413.json` (`right 9 checks in engine.wgsl` PASS) | `selftest_t15_static_20261225_211413.json` (line/block/nested-block commented checks all FAIL) |
| 16 | 9.1 [Sabian] | `selftest_tconstants_20261225_211413.json` (RIGHT PASS with `make_table.py`, `0xffff`, `0x1p-23f`, `page.ts:640` listed) | `selftest_tconstants_20261225_211413.json` (`make_table.py`, `510.9989`, `0xffff`, `0x1p-23f` all FAIL) |
| 17 | 10 / 11 / 13 [Sabian] | Throwaway `build/test_step1_v5.py`: 19/19 checks PASS (deleted afterwards) | Throwaway `build/test_step1_v5.py`: every refusal row above passed; real-Chrome `small`/`quick`/`big`/`full`/`page` verified |

## 2026-12-26 00:46 · Step 1, try 4 · tester, Gemini Helium, high
- Prompt: step-01_v6
- Result: PASS
- Numbers:
  - `selftest` (commit `72381ae`): **204 version checks, 0 wrong versions passed (limit 0), 0 wrong answers of `b1_statistics.py` (limit 0, 8 cases)** → `results/tests/selftest_summary_20261226_004538.json`
  - `stub` (commit `72381ae`, `nvidia`/`ampere`, driver `610.91`, Chrome `159.0.8154.113`, `engine.js` SHA-256 `4a618be1558427e69d583a34d2ffd12954662d3306b9254240cfeafec658e6b1`): **all 10 small tests PASS (Test 1 secret seed `2077834040`, Test 3 `log_unit_ulp_out=3.33` <= 4 ULP, Test 11a from Python binary blobs `dot=0.000001, comp=0.000000, chi2=53.62`), and Chrome stub wrong versions FAIL for Test 3 (9), Test 6 (3), Test 7 (3), Test 10 (4), Test 11a (5), Test 17 (4; right 2 PASS), and Test 22 (27; right 27 PASS)** → `results/tests/stub_*_20261226_003257.json` (never counts as an engine pass)
  - `tsc -p .`: **0 errors** (exit `0`)
  - Throwaway matrix (`build/test_step1_v6.py`, own `git init` and tags in `build/`, nothing copied from `results/`, deleted afterwards, commit `b8bff80`): **21/21 passed, 0 failed** (exit `0`). Separate live Chrome RTX 3050 uncaptured-error check (`build/test_uncaptured_chrome.py`, commit `b8bff80`, deleted afterwards): **`REAL_CHROME_UNCAPTURED_CHECK: PASS`** (`saved=['run_0.json', 'run_1.json']`, `failed_json=False`, `rules=['uncaptured_error']`).
  - Note on `stub` runs retained in `results/tests/`: `001519` (commit `7467f7e`), `002356` (commit `b8bff80`), and `003257` (commit `72381ae`, final). All earlier result files are kept untouched.
- Files changed: `tests/b1_statistics.py`, `tests/checks.py`, `tests/harness.ts`, `tests/run.py`, `tests/wrong_versions.py` (`5 files changed, 1039 insertions(+), 512 deletions(-)` from `3a2ee57` to `72381ae`), `results/tests/*_20261226_001519.json`, `results/tests/*_20261226_002356.json`, `results/tests/*_20261226_003257.json`, `results/tests/*_20261226_004538.json`, `LOG.md`, `AI_MISTAKES.md`. Nothing changed in `engine/`, `METHODOLOGY.md`, `B1_TEST.md`, `geant4-reference/`, `LOCK.csv`, `tests/device_test.ts`, `tests/shaders/`, or `results/b1/`. No tags set in the real repo, no push.
- Job time measurement (item 10): `wrapDevice` in `tests/harness.ts` sets `trackJobTiming` to record `submitStartMs = performance.now()` on the compute job's `queue.submit()` and `submitDonePromise = origOnDone().then(() => performance.now())` when `queue.onSubmittedWorkDone()` resolves. `job_time_s` measures only GPU job execution, excluding file fetch, SHA-256 verification, shader compilation, and pipeline creation. Verified in throwaway `big` with a 700 ms setup delay: `job_time_s=0.0329s` (`PASS`).
- Commands:
  - `~/.local/bin/micromamba run -n webdose python tests/run.py stub` (commit `72381ae`) → all 10 small tests PASS, all stub mutants FAIL (tests 3, 6, 7, 10, 11a, 17, 22), exit `0`
  - `~/.local/bin/micromamba run -n webdose python tests/run.py selftest` (commit `72381ae`) → `selftest: 204 version checks, slipped=0, b1_stats_wrong=0 -> PASS`, exit `0`
  - `~/.local/bin/micromamba run -n webdose tsc -p .` (commit `72381ae`) → 0 errors, exit `0`
  - Throwaway `build/test_step1_v6.py` (commit `b8bff80`, deleted afterwards) → `SUMMARY: 21/21 passed, 0 failed`, exit `0`
  - Throwaway `build/test_uncaptured_chrome.py` (commit `b8bff80`, deleted afterwards) → `REAL_CHROME_UNCAPTURED_CHECK: PASS`, exit `0`
- Failed on the way:
  1. Initial `_NUM_LITERAL_RE` in `tests/checks.py` let `[0-9a-zA-Z_]*` swallow the `p` exponent marker in `0x1p-23f`, emitting `UNPARSEABLE:0x1p` and `23f` (3/12 slipped in `build/quick_chk.py`). Fixed by placing the hex-float branch `0[xX][0-9a-fA-F_]+(?:\.[0-9a-fA-F_]*)?[pP][+-]?[0-9a-zA-Z_]*` first; re-run gave `12/12, slipped=0`.
  2. First `build/test_step1_v6.py` run failed cases `3a`/`3b`/`4` with `g4_check_runs_py_failed` because the synthetic Geant4 JSONs omitted required fields (`n_electron_steps`, `n_other`, `border_energy_keV`, `compton_model`, `photoelectric_model`, `water_g_cm3`) and used identical `absorbed_keV`/`n_compton`. Fixed the synthetic generator to match `geant4-reference/check_runs.py`.
  3. Inspecting raw `build/test_step1_v6.py` output caught a real bug in `tests/run.py` `_run_single_engine_again`: `again_new` for `14_8*`/`meta_8*` and `14_18`/`meta_18` did not read `inputs["secret8"]` or `inputs["startEnergy"]`/`face`/`direction` back when `"settings"` was absent, so the GPU ran with a different random seed/energy than saved in JSON. Fixed in commit `b8bff80`, tightened throwaway assertions to check exact match against logged JSON, and re-ran (`21/21 passed, 0 failed`).
  4. First `build/test_uncaptured_chrome.py` run failed `run_0` with `rule_92:energy_conservation_mismatch` because the throwaway stand-in WGSL used 32-bit `n * e_c` (`1000 * 2143284736` overflowed `u32`). Updated the stand-in WGSL to accumulate with `add64`; re-run passed (`REAL_CHROME_UNCAPTURED_CHECK: PASS`).
  5. First `selftest` run on commit `b8bff80` crashed with `UnboundLocalError: cannot access local variable '_check_t8_clone'` in `tests/wrong_versions.py` because the new `start shifted 0.001 cm (record only)` call was placed 2 lines above `def _check_t8_clone`. Moved the definition above it (commit `72381ae`) and re-ran `stub`, `selftest`, and `tsc -p .` (all exit `0`).
  6. Note: `tests/run.py` `edit_file` batch failed once on overlapping targets (fixed by widening context before reapplying), and PowerShell quote escaping broke inline Python checks (worked around with helper scripts in `build/`).
- Not checked (still never run against a real engine):
  - Real-engine execution of `small`, `quick`, `big`, `full`, `again`, `serve`, `page`, `b1`, and `hidden` (because `engine/` is not built yet).
  - `serve` interactive Chrome session.
  - Real GPU `device.lost` crash mid-run during `b1`/`hidden` (tested via throwaway mock callback; real Chrome `uncapturederror` mid-run was tested live on RTX 3050).
  - Real >0.5 s `job_time_s` stop and real >6,420 s hidden timeout.
  - Driver shader cache cannot be cleared by Chrome's fresh `--user-data-dir` profile (section 4).
  - `again` with a corrupted/incomplete saved result file.
  - Pre-existing harmless `tests/reference.py:869: RuntimeWarning: divide by zero encountered in divide` (inside `np.where` for `path_along_z` mutant).
  - Note: `step-01_v6` did not require re-testing `lock 1` / `lock 2` beyond the throwaway matrix; in `build/test_step1_v6.py`, `small`, `quick`, `big`, `full`, `copy`, and `page` were re-run (`quick`/`big`/`full` exited `1` on the empty stand-in shader, `copy` exited `0` with 41 lines, `page` exited `0`).
- Questions: none
- Time: 43 min · Usage: before unknown, after unknown, cost unknown
- Next: Sabian pushes, then Orchestrator (checks step 1 try 4 and moves to step 2 checker).

### Step 1 try 4 — Test 9 coupling calculations (why `chi2 < 82.0` and `no_hit share` cannot fail alone)

With `N = 14,000,000` photons, `mu = 0.0961871`, `no_hit_share = 0.055821`, and measured right-reference `chi2_ref = 31.92` (`selftest_t9_20261226_004538.json`):

1. **`chi2 < 82.0` cannot fail alone while `max_bin_diff <= 100`:**
   - Expected counts across the 30 slices + 1 no-hit bin (`exp_k = N * (exp(-mu*k) - exp(-mu*(k+1)))`, `exp_no_hit = N * exp(-30*mu) = 781,487.85`): smallest bin is slice 29 with `exp_min = 78,902.95`.
   - `sum_i (100^2 / exp_i) = 1.317656`.
   - By the triangle inequality on the Pearson residual vector, if every bin differs from 64-bit Python by at most `100`, then `chi2_max <= (sqrt(31.92) + sqrt(1.317656))^2 = (5.6498 + 1.1479)^2 = 46.21 << 82.0`.
2. **`no_hit share within 0.55%` cannot fail alone while `max_bin_diff <= 100`:**
   - `0.55%` of `14,000,000 * 0.055821 = 781,494.00` expected no-hit photons is `4,298.2` photons (`>> 100`, the `max_bin_diff` limit).

### Step 1 try 4 — Table 1: every limit of §9.2 and §9.3 (`selftest` `20261226_004538`, `stub` `20261226_003257`, commit `72381ae`)

| Section | Limit | Isolated wrong version / calculation | Measured (all limits of that test) |
|---|---|---|---|
| 9.2 | All nine error words are 0 | error word nonzero | `error words nonzero: [1, 0, 0, 0, 0, 0, 0, 0, 0]` (FAIL) |
| 9.2 | Finished = photons | finished mismatch | `finished 99999 != 100000` (FAIL) |
| 9.2 | Sum of photon numbers = n(n-1)/2 (15 c: from 399,980,000) | photon sum mismatch | `photon_sum 4999950001 != 4999950000` (FAIL) |
| 9.2 | Photoelectric + cutoff + left = photons | endings mismatch | `endings 11365+0+88636 != 100000` (FAIL) |
| 9.2 | First hits + no hit = photons | first_hits+no_hit mismatch | `first_hits+no_hit 94407+5649 != 100000` (FAIL) |
| 9.2 | Slices + energy that left = photons x counts(start energy) | lowest 8 bits of deposit cut off | `energy 135227939911936+79100490996400 != 214328473600000` (FAIL) |
| 9.2 | Dose picture column adds up to its slice | dose picture one slice too deep | `picture slice mismatch at slices [0, 1, 2, 3, 4]` (FAIL) |
| 9.2 | Seed equals requested seed | header seed mismatch | `seed 2001401 != 2001400` (FAIL) |
| 9.2 | Run number equals requested run number | header run_number mismatch | `run_number 2 != 1` (FAIL) |
| 9.2 | Photons equals requested photons | header photons mismatch | `photons 100001 != 100000` (FAIL) |
| 9.2 | No 0xDEADBEEF filler left in reading buffer | 0xDEADBEEF filler left (selftest) & readBufferWithFiller ignores 0xDEADBEEF (stub) | `0xDEADBEEF filler left in reading buffer` (FAIL); stub: `[{'name': 'filler_deadbeef_detected', 'refused': False}]` (FAIL) |
| 9.3 · 1 | Three official Philox answers exact | 1 official word bit flipped | `official_bad=1, random_bad=0` (FAIL) |
| 9.3 · 1 | 4,096 random Philox inputs exact | 1 random word bit flipped | `official_bad=0, random_bad=1` (FAIL) |
| 9.3 · 2 | unit(0) = 2^-24 exact | u(0) wrong only | `u(0)=0, u(max)=0.99999994` (FAIL) |
| 9.3 · 2 | unit(0xffffffff) = 1 - 2^-24 exact | u(max) wrong only | `u(0)=5.96046448e-08, u(max)=1` (FAIL) |
| 9.3 · 3 | log on [0.5, 2] abs <= 2^-21 | log [0.5,2] abs error 0.00001 (stub) | `log_unit_abs_mid=1.02e-05, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` (FAIL) |
| 9.3 · 3 | log unit outside [0.5, 2] <= 4 ULP (Sabian 25 Dec) | log unit outside [0.5,2] error (stub) | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=168, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` (FAIL) |
| 9.3 · 3 | log energies [10, 512] <= 4 ULP (Sabian 25 Dec) | log energies [10,512] error (stub) | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=169, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` (FAIL) |
| 9.3 · 3 | exp [-11, 2] <= 3 + 2\|x\| ULP | exp error (stub) | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=5.59e+03, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` (FAIL) |
| 9.3 · 3 | sin 2^23 angles abs <= 2^-11 | sine wrong by 0.001 (stub) | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=0.001, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33` (FAIL) |
| 9.3 · 3 | cos 2^23 angles abs <= 2^-11 | cosine wrong by 0.001 (stub) | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=0.001, div_ulp=1.96, invsqrt_ulp=1.33` (FAIL) |
| 9.3 · 3 | division <= 2.5 ULP | division error (stub) | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.68e+03, invsqrt_ulp=1.33` (FAIL) |
| 9.3 · 3 | inverseSqrt <= 2 ULP | inverseSqrt error (stub) | `log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.68e+03` (FAIL) |
| 9.3 · 4 | 512 table numbers exact | one table entry corrupted | `tab_bad=1, half=0.00050%, e10=0.00000%, e512=0.00010%` (FAIL) |
| 9.3 · 4 | mu halfway between rows <= 0.002% of 64-bit | mu halfway off 0.005% | `tab_bad=0, half=0.00514%, e10=0.00000%, e512=0.00010%` (FAIL) |
| 9.3 · 4 | mu at 10 keV <= 0.01% of 64-bit | mu at 10 keV off 0.05% | `tab_bad=0, half=0.00015%, e10=0.05000%, e512=0.00010%` (FAIL) |
| 9.3 · 4 | mu at 512 keV <= 0.01% of 64-bit | row not kept to 254 (log +2 ULP, oob=0) | `tab_bad=0, half=0.00041%, e10=0.00015%, e512=100.00000%` (FAIL) |
| 9.3 · 5 | 0xffffffff + 1 exact | 0xffffffff+1 wrong | `0xffffffff+1=0` (FAIL) |
| 9.3 · 5 | 0 + 0 exact | 0+0 wrong | `0+0=1` (FAIL) |
| 9.3 · 5 | three times 2,143,284,736 exact | 3x2143284736 wrong | `3x=6429854207` (FAIL) |
| 9.3 · 5 | 2^20 x 64 to one counter exact | one-counter sum off by 1 | `one=71780052303410032!=71780052303410033` (FAIL) |
| 9.3 · 5 | 2^20 x 64 to counter thread mod 30 exact | mod-30 counter off by 1 | `mod30 mismatch` (FAIL) |
| 9.3 · 5 | 4,096 jobs each add 1 exact | 4096 jobs off by 1 | `jobs=4095` (FAIL) |
| 9.3 · 6 | Buffer length = 4,194,304 | size mismatch (4194303) (selftest & stub) | selftest: `size=4194303, bad=-1` (FAIL); stub: `size=4194303, bad=0` (FAIL) |
| 9.3 · 6 | Every photon counter 0..4,194,303 == 1 | photon number off by 1 (selftest & stub) | selftest: `size=4194304, bad=1` (FAIL); stub: `size=4194304, bad=1` (FAIL) |
| 9.3 · 7 | None outside +-5 cm | beam 10.01 cm wide (bounds only) (selftest & stub) | selftest: `outside=1992, chi2=120.25` (FAIL); stub: `outside=1992, chi2=120.25` (FAIL) |
| 9.3 · 7 | 10 x 10 squares chi-square < 180.8 | x and y from same word (selftest & stub) | selftest: `outside=0, chi2=9000189.72` (FAIL); stub: `outside=0, chi2=9000189.72` (FAIL) |
| 9.3 · 8 | Start within 0.00001 cm | start shifted 0.001 cm (record only) | `8a:FAIL(life_diff=0, start=1.00e-03, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| start=0.00100005>0.00001) \| 8b:FAIL(life_diff=0, start=1.00e-03, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| start=0.00100005>0.00001) \| 8c:FAIL(life_diff=0, start=1.00e-03, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| start=0.0010004>0.00001)` (FAIL, isolated) |
| 9.3 · 8 | Path within 0.01% + 0.00001 cm | record path shifted 0.01 cm | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=974.754, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| path_ratio=974.7543>1) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=992.308, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| path_ratio=992.3076>1) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=974.754, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| path_ratio=974.7544>1)` (FAIL, isolated) |
| 9.3 · 8 | Place after first flight within 0.01% + 0.00001 cm | record place shifted 0.01 cm | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=974.754, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| place_ratio=974.7535>1) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=992.307, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| place_ratio=992.3067>1) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=974.777, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| place_ratio=974.7767>1)` (FAIL, isolated) |
| 9.3 · 8 | Slice equal (outside border tolerance) | record slice off by 1 | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=939, type_bad=0 \| slice_bad=939) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=1000, type_bad=0 \| slice_bad=1000) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=890, type_bad=0 \| slice_bad=890)` (FAIL, isolated) |
| 9.3 · 8 | Type equal (outside border/choice tolerance) | record type flipped | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=939 \| type_bad=939) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=1000 \| type_bad=1000) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=890 \| type_bad=890)` (FAIL, isolated) |
| 9.3 · 8 | Cosine within 0.00001 | record cosine biased 0.001 | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=1.00e-03, dir=1.86e-07, slice_bad=0, type_bad=0 \| cos=0.00100005>0.00001) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=1.00e-03, dir=1.86e-07, slice_bad=0, type_bad=0 \| cos=0.00100005>0.00001) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=1.00e-03, dir=1.86e-07, slice_bad=0, type_bad=0 \| cos=0.001>0.00001)` (FAIL, isolated) |
| 9.3 · 8 | New direction within 0.001 | record dir biased 0.01 | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.00e-02, slice_bad=0, type_bad=0 \| dir=0.0100002>0.001) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.00e-02, slice_bad=0, type_bad=0 \| dir=0.0100001>0.001) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.00e-02, slice_bad=0, type_bad=0 \| dir=0.0100001>0.001)` (FAIL, isolated) |
| 9.3 · 8 | Whole life words 14/15 differ <= 20 / 1000 | same word for type and turn angle from step 2 on | `8a:FAIL(life_diff=429, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| life_diff=429>20) \| 8b:FAIL(life_diff=159, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| life_diff=159>20) \| 8c:FAIL(life_diff=387, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| life_diff=387>20)` (FAIL, isolated) |
| 9.3 · 8 | sum(word 14) == compton + photoelectric exact | Compton hit not counted at cutoff | `8a:PASS(life_diff=0, ...) \| 8b:PASS(life_diff=0, ...) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| sum(w14)=2742 != compton+pe=2510)` (FAIL, isolated) |
| 9.3 · 8 | count(word 15 == 30) == left exact | left counter off by 1 | `8a:FAIL(life_diff=0, start=0.00e+00, path_r=0.004, place_r=0.004, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| count(w15==30)=892 != left=893) \| 8b:FAIL(life_diff=0, start=0.00e+00, path_r=0.002, place_r=0.002, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| count(w15==30)=121 != left=122) \| 8c:FAIL(life_diff=0, start=2.38e-07, path_r=0.004, place_r=0.082, cos=0.00e+00, dir=1.86e-07, slice_bad=0, type_bad=0 \| count(w15==30)=758 != left=759)` (FAIL, isolated) |
| 9.3 · 9 | First hits (30) + no hit vs exp(-0.0961871 z): chi2 < 82.0 | Can't fail alone (see calculation above: `chi2_max = 46.21 << 82.0` while `max_bin_diff <= 100`). Caught by `vacuum as water, lost` | `chi2=21871.38, share=0.064888 (16.243%), max_bin_diff=126620` (FAIL) |
| 9.3 · 9 | No-hit share within 0.55% of 0.055821 | Can't fail alone (see calculation above: `0.55%` = `4,298.2` photons `>> 100`). Caught by `no-hit share off 0.6%` | `chi2=63.98, share=0.056179 (0.641%), max_bin_diff=4691` (FAIL) |
| 9.3 · 9 | Each of 31 counts within 100 photons of 64-bit Python | first hits swap 200 between slice 0/1 | `chi2=32.58, share=0.055844 (0.041%), max_bin_diff=200` (FAIL, isolated) |
| 9.3 · 10 | 50 equiprobable cosine bins chi2 < 111.1 | u1 and u2 from same word (selftest & stub) | selftest: `chi2=30947542.09, e_rel=0.000016%, bad_ok=0` (FAIL); stub: `chi2=30947542.09, e_rel=0.000018%, bad_ok=0` (FAIL, isolated) |
| 9.3 · 10 | New energy fits angle within 0.0005% | new energy off 0.001% (selftest & stub) | selftest: `chi2=59.34, e_rel=0.001023%, bad_ok=0` (FAIL); stub: `chi2=59.34, e_rel=0.001025%, bad_ok=0` (FAIL, isolated) |
| 9.3 · 10 | ok true for all 16M | 1 of 16M returns ok=False/false (selftest & stub) | selftest: `chi2=59.34, e_rel=0.000016%, bad_ok=1` (FAIL); stub: `chi2=59.34, e_rel=0.000018%, bad_ok=1` (FAIL, isolated) |
| 9.3 · 11a | old · new = cosine within 0.0005 | old dot new off 0.0008 (dot only) (selftest & stub) | selftest: `dot=0.000801, comp=0.000800, chi2=53.62` (FAIL); stub: `dot=0.000801, comp=0.000800, chi2=53.62` (FAIL, isolated) |
| 9.3 · 11a | Each component within 0.001 of 64-bit Python | phi shifted 0.01 rad (comp only) (selftest & stub) | selftest: `dot=0.000001, comp=0.010000, chi2=53.16` (FAIL); stub: `dot=0.000001, comp=0.010000, chi2=53.16` (FAIL, isolated) |
| 9.3 · 11a | phi 36 bins chi2 < 89.9 | phi + 0.0009*cos(18*phi)/s (chi2 only) (selftest & stub) | selftest: `dot=0.000001, comp=0.000900, chi2=326.53` (FAIL); stub: `dot=0.000001, comp=0.000900, chi2=326.53` (FAIL, isolated) |
| 9.3 · 11b | 200k tilted 30 deg: dot <= 0.0005 | turns as if always along z | `max_err=0.517341 (949 photons)` (FAIL) |
| 9.3 · 12 | Compton 4.3004 per photon within 0.12% | compton off 0.2% | `compton=4.30812 (0.179%), pe=0.11341 (0.014%), left=188.418 (0.019%)` (FAIL, isolated) |
| 9.3 · 12 | Photoelectric 0.11343 per photon within 0.4% | photoelectric off 0.5% | `compton=4.29952 (0.021%), pe=0.11398 (0.486%), left=188.418 (0.019%)` (FAIL, isolated) |
| 9.3 · 12 | Energy that leaves 188.382 keV within 0.11% | escaped energy off 0.2% | `compton=4.29952 (0.021%), pe=0.11341 (0.014%), left=188.795 (0.219%)` (FAIL, isolated) |
| 9.3 · 13 | Cutoff share 0.306993 within 0.8% | cutoff 5% too high | `share=0.324230 (5.615%)` (FAIL) |
| 9.3 · 14 | 9.2 invariants hold in every engine run except 15b | see 9.2 rows above | `OK` (PASS) |
| 9.3 · 15a | All 9 error words exact on good/bad/boundary/NaN/Inf | one counter never goes up; check lets NaN through; boundary strict inequality; check ignores infinity | `got=[5, 5, 5, 5, 0, 5, 5, 5, 5]` (FAIL); `got=[4, 4, 4, 4, 4, 4, 4, 4, 4]` (FAIL); `got=[7, 7, 7, 7, 7, 7, 7, 7, 7]` (FAIL); `got=[3, 3, 3, 3, 3, 3, 3, 3, 3]` (FAIL) |
| 9.1 / 7.4 | Each of 9 check() calls in engine.wgsl exactly once (no comments) | missing 0..8, duplicate, line/block/nested-block commented | `8/9 exact; bad: check(...) (count=0)` / `(count=2)` (FAIL) |
| 9.3 · 15b | E=5: w2260=1000, finished=0, dose=0 | 3 isolated mutants | `w2260=999 fin=0 dose=0` (FAIL); `w2260=1000 fin=1 dose=0` (FAIL); `w2260=1000 fin=0 dose=1` (FAIL) |
| 9.3 · 15b | Table=5: w2261=1000, finished=0, dose=0 | 3 isolated mutants | `w2261=999 fin=0 dose=0` (FAIL); `w2261=1000 fin=1 dose=0` (FAIL); `w2261=1000 fin=0 dose=1` (FAIL) |
| 9.3 · 15b | dir=(0,0,1.2): w2266 in [700,950], finished+w2266=1000 | 3 isolated mutants | `w2266=699 fin=301` (FAIL); `w2266=951 fin=49` (FAIL); `w2266=800 fin=199` (FAIL) |
| 9.3 · 15c | High photon numbers L1/sum <= 0.5% | photon number through 32-bit float; photon number cut to 24 bits | `11.8735%` (FAIL); `3.1084%` (FAIL) |
| 9.3 · 16a | Starts have x in [-3, 7] | start x out of range (7.1) | `start out of range x=[-3.00,7.10] y=[-6.00,4.00]` (FAIL, isolated) |
| 9.3 · 16a | Starts have y in [-6, 4] | start y out of range (-6.1) | `start out of range x=[-3.00,7.00] y=[-6.10,4.00]` (FAIL, isolated) |
| 9.3 · 16a | At least one start x > 5 | missing tails (max_x <= 5) | `start missing tails max_x=4.90 min_y=-6.00` (FAIL, isolated) |
| 9.3 · 16a | At least one start y < -5 | missing tails (min_y >= -5) | `start missing tails max_x=7.00 min_y=-4.90` (FAIL, isolated) |
| 9.3 · 16a | First hits have x in [-3, 7] | first hit x out of range | `first hit out of range x=[2.00,12.00] y=[-6.00,4.00]` (FAIL, isolated) |
| 9.3 · 16a | First hits have y in [-6, 4] | first hit y out of range | `first hit out of range x=[-3.00,7.00] y=[-1.00,9.00]` (FAIL, isolated) |
| 9.3 · 16a | Weighted mean x in [1, 2.6] in 3 side slices | x profile one bin off | `z=5 mean_x=2.938; z=15 mean_x=2.686; z=25 mean_x=2.846` (FAIL) |
| 9.3 · 16a | Weighted mean y in [-1.6, -0.3] in 3 side slices | y profile one bin off | `z=5 mean_y=0.008; z=15 mean_y=-0.013; z=25 mean_y=0.094` (FAIL, isolated) |
| 9.3 · 16b | pe + cutoff == sum(first_hits) | pe+cutoff != sum(first_hits) | `pe+cutoff != sum(first_hits)` (FAIL, isolated) |
| 9.3 · 16b | left == no_hit | left != no_hit | `left=75 != no_hit=74` (FAIL, isolated) |
| 9.3 · 16b | Every slice == first_hits x 125,829,120 | slice != first_hits * 125829120 | `slice != first_hits * 125829120` (FAIL, isolated) |
| 9.3 · 16b | Side profile sums equal slices 5, 15, 25 | profile sum missing 1 count (sum only) | `profile sum mismatch at slice 5` (FAIL, isolated — no `wrong bin`) |
| 9.3 · 16b | Everything in x bin 16 | x profile wrong bin | `profile wrong bin at slice 5 (px_other=1, py_other=0); slice 15 (px_other=1, py_other=0); slice 25 (px_other=1, py_other=0)` (FAIL, isolated) |
| 9.3 · 16b | Everything in y bin 13 | y profile wrong bin | `profile wrong bin at slice 5 (px_other=0, py_other=1); slice 15 (px_other=0, py_other=1); slice 25 (px_other=0, py_other=1)` (FAIL, isolated) |
| 9.3 · 16b | Picture all in x bin 16 | picture wrong x bin (bin 15 instead of 16) | `picture not all in x bin 16 (other_bins=1)` (FAIL, isolated) |
| 9.3 · 16c | All 6 side profiles exactly 0 | profiles with 3 cm instead of 2 | `side profiles not all 0` (FAIL) |
| 9.3 · 16c | Picture all in x bin 17 | picture in x bin 16 instead of 17 | `picture not all in x bin 17` (FAIL, isolated) |
| 9.3 · 16d | 30 slices L1/sum <= 0.1% | slice energy scaled 0.2% | `slices=0.2000%, profiles=0.0000%, picture=0.0000%` (FAIL, isolated) |
| 9.3 · 16d | 180 profile counters L1/sum <= 0.5% | profile energy scaled 0.6% | `slices=0.0000%, profiles=0.6000%, picture=0.0000%` (FAIL, isolated) |
| 9.3 · 16d | 900 picture counters L1/sum <= 0.5% | picture energy scaled 0.6% | `slices=0.0000%, profiles=0.0000%, picture=0.6000%` (FAIL, isolated) |
| 9.3 · 17 | All result words identical (except run_number) | dose added in float32 per job; job number used in RNG | `rev: 34 result words differ (first=0)` (FAIL); `J/2: 2156 result words differ (first=0)` (FAIL) |
| 9.3 · 17 | Record identical | record differs | `J/2: record differs` (FAIL, isolated) |
| 9.3 · 17 | Job count/order/photons/workgroups verified | stub mutants + selftest meta checks | stub: `jobs=1`, `jobs=5` (3x FAIL); meta: `job count 4 != 5`, `first_photon mismatch`, `job_photons mismatch`, `workgroups mismatch` (FAIL) |
| 9.1 | verify_engine_run_meta: missing/lost/filler/external/shader/settings | 20 isolated mutants | all 20/20 FAIL (`selftest_tmeta_20261226_004538.json`) |
| 9.1 | constants.csv exact match, `.5`, `5.`, `1_000_000`, `4294967296n`, hex/hex-float, unparseable FAIL, `f32`/`vec3`/`i32`/`u32` ignored | 3 RIGHT + 9 isolated FAIL | all 12/12 OK (`selftest_tconstants_20261226_004538.json`) |
| 9.3 · 18 | Unreachable slices have 0 hits | unreachable slice has 1 hit | `unreachable_hits=1` (FAIL, isolated) |
| 9.3 · 18 | Chi-square p >= 1e-6 along beam | distance taken along z instead of beam | `unreachable=0, chi2=853911.75 (df=20)` (FAIL, isolated) |
| 9.3 · 20 | Compton <= 0.17% vs +z | +x compton off 0.3% | `worst c=0.333%, p=0.058%, l=0.028%` (FAIL, isolated) |
| 9.3 · 20 | Photoelectric <= 0.6% vs +z | -z photoelectric off 1% | `worst c=0.032%, p=1.058%, l=0.028%` (FAIL, isolated) |
| 9.3 · 20 | Escaped energy <= 0.17% vs +z | +y escaped energy off 0.3% | `worst c=0.032%, p=0.058%, l=0.295%` (FAIL, isolated) |
| 9.3 · 22 | All 26 refusals/scopes + readBufferWithFiller 0xDEADBEEF | 27 stub mutants | all 27/27 FAIL (`stub_t22_20261226_003257.json`) |

### Step 1 try 4 — Table 2: items 1 to 13 (working & refusing runs)

| Item | Section | Seen working | Seen refusing |
|---|---|---|---|
| 1 | 9.3 · 8 / 9.4 | `selftest_t8_20261226_004538.json` (RIGHT reference PASS) | `selftest_t8_20261226_004538.json` (`start shifted 0.001 cm (record only)`: only `start=1.00e-03>0.00001` fails) |
| 2 | 9.3 · 11a / 9.4 | `selftest_t11a_20261226_004538.json` & `stub_t11a_20261226_003257.json` (PASS) | `selftest_t11a_20261226_004538.json` & `stub_t11a_mutants_20261226_003257.json` (`old dot new off 0.0008 (dot only)`: `dot=0.000801, comp=0.000800, chi2=53.62`) |
| 3 | 9.3 · 11a / 9.4 | `selftest_t11a_20261226_004538.json` & `stub_t11a_20261226_003257.json` (PASS) | `selftest_t11a_20261226_004538.json` & `stub_t11a_mutants_20261226_003257.json` (`phi + 0.0009*cos(18*phi)/s (chi2 only)`: `dot=0.000001, comp=0.000900, chi2=326.53`) |
| 4 | 9.3 · 16b / 9.4 | `selftest_t16b_20261226_004538.json` (RIGHT reference PASS) | `selftest_t16b_20261226_004538.json` (`profile sum missing 1 count (sum only)`, `x profile wrong bin`, `y profile wrong bin`, `picture wrong x bin` each isolated) |
| 5 | 9.2 / 9.3 / 9.4 | Table 1 + Test 9 coupling calculation above (`selftest_summary_20261226_004538.json`, 204 checks, 0 slipped) | Table 1 above (every limit fails alone or has explicit calculation) |
| 6 | 9.3 · 4 / 10 | Throwaway `build/test_step1_v6.py`: `small` with right `engine/table.bin` (`rc=0, t4=PASS`); `stub` uses `water.csv` (`stub_t4_20261226_003257.json`) | Throwaway `build/test_step1_v6.py`: `small` with 1 changed number in `table.bin` (`rc=1, t4=FAIL`) and missing `table.bin` (`rc=1`) |
| 7 | 5 / 9.3 · 6, 7, 10, 11a | `stub_t{6,7,10,11a}_20261226_003257.json` (PASS, single source of truth in `checks.py`) | `stub_t{6,7,10,11a}_mutants_20261226_003257.json` (all 15/15 Chrome stub mutants FAIL: t6=3, t7=3, t10=4, t11a=5) |
| 8 | 9.3 · 11a / 9.1 | `stub_t11a_20261226_003257.json` (binary blobs served from Python with `planned_seed(11)`, `makeRng` removed: `dot=0.000001, comp=0.000000, chi2=53.62`) | `stub_t11a_mutants_20261226_003257.json` (5/5 FAIL on the same Python binary inputs) |
| 9 | 9.1 | `selftest_tconstants_20261226_004538.json` (RIGHT: `f32`/`vec3`/`i32`/`u32` ignored, `1.` allowed, `page.ts:640` listed) | `selftest_tconstants_20261226_004538.json` (`.5`, `5.`, `1_000_000`, `4294967296n`, `0xffffu`, `0x1p-23f`, `UNPARSEABLE:0xZZ` all FAIL) |
| 10 | 7.5 | Throwaway `build/test_step1_v6.py`: `big` with 700 ms setup delay recorded `job_time_s=0.0329s` (`PASS`) | not checked (no real >0.5 s GPU job time triggered) |
| 11 | 11.1 [Sabian] | Throwaway `build/test_step1_v6.py`: made-up `b1` (`rc=0, B1: PASS / Noise rule: PASS`), `hidden` (`rc=0, 31 lines`), resume after `shader_hash_mismatch` & `device_lost` preserves SHA-256 of earlier runs | Throwaway `build/test_step1_v6.py`: wrong GPU (`NOT FINISHED | Error: wrong_gpu | Missing runs: 0..9`, `fj=False`), `shader_hash_mismatch` (`fj=False`), `uncaptured_error` (`fj=False`), `device_lost` (`fj=False`), run 3 breaks 9.2 (`fj=True`, 2nd run starts 0 jobs) |
| 12 | 7.5 | Throwaway `build/test_uncaptured_chrome.py` (real Chrome RTX 3050): runs 0 and 1 saved normally before fault | Throwaway `build/test_uncaptured_chrome.py` (`saved=['run_0.json', 'run_1.json']`, run 2 not saved, `rules=['uncaptured_error']`, `failed_json=False`) |
| 13 | 10 | Throwaway `build/test_step1_v6.py`: `again` on `14_8b`, `14_18`, `8a`, `18` ran exact same inputs then new random inputs matching logged JSON (`14_8b`: `c0=(4200001, 30.0), c1=(342699349, 30.0)`; `14_18`: `c0=(2001800, 123.4), c1=(2001800, 255.57)`) | not checked (bad/corrupted `again` file refusal not separately tested in try 4) |

## 2026-12-26 07:34 · Step 1, try 5 · tester, Gemini Neon, high
- Prompt: step-01_v7
- Result: PASS
- Rules built: §4 (NVIDIA card, charger, visible window), §7.5 (stop on uncaptured error / lost card / undecodable result without partial dose), §9.1 (settings checked first; NaN/non-finite is FAIL; clean `engine`/`tests` before Chrome), §9.2 (all invariants including seed/run_number/photons/finished/filler), §9.3–§9.4 (wrong versions and limits), §10 (one file per test, `lock 1` / `lock 2`), §11.1 (`b1` 9.2 failure fails whole attempt via `failed.json`; `[Sabian]` 9.2 wins when both meta and 9.2 fail), §11.2 (`b1_statistics.py` 0 wrong answers), §13 (`hidden` 9.2 failure).
- Numbers:

| What | Measured | Limit | Result file |
|---|---|---|---|
| Wrong versions that get through their test (`selftest`, 204 checks) | 0 | 0 | `results/tests/selftest_summary_20261226_073300.json` |
| Wrong answers of `b1_statistics.py` on made-up data (8 cases) | 0 | 0 | `results/tests/selftest_summary_20261226_073300.json` |
| `stub` small tests on `nvidia`/`ampere` (driver `610.91`, Chrome `159.0.8154.113`, `engine.js` SHA-256 `4a618be1558427e69d583a34d2ffd12954662d3306b9254240cfeafec658e6b1`) | 10/10 PASS (worst Test 3: `log_unit_ulp_out=3.33 <= 4`) | all PASS (`counts_as_pass: false`) | `results/tests/stub_t*_20261226_072016.json` |
| `stub` wrong versions caught (tests 2, 3, 6, 7, 10, 11a, 17, 22) | 58/58 FAIL (t2=1, t3=10, t6=3, t7=3, t10=4, t11a=6, t17=4 + 2 right PASS, t22=27 + 27 right PASS), 0 slipped | 0 slipped | `results/tests/stub_*_mutants_20261226_072016.json`, `stub_t17_20261226_072016.json`, `stub_t22_20261226_072016.json` |
| `tsc -p .` | 0 errors (exit `0`) | 0 errors | stdout |
| Throwaway 10-case matrix (`build/tmp_v7_repo`, deleted afterwards) | 10/10 PASS | 10/10 PASS | see table below |

- Files changed: `tests/b1_statistics.py`, `tests/checks.py`, `tests/harness.ts`, `tests/reference.py`, `tests/run.py`, `tests/wrong_versions.py` (committed as `dbccdd7`), `results/tests/*_20261226_072016.json`, `results/tests/*_20261226_073300.json`, `LOG.md`, `AI_MISTAKES.md`. Nothing changed in `tests/device_test.ts`, `tests/shaders/`, `tests/TESTS.csv`, `engine/`, `METHODOLOGY.md`, `B1_TEST.md`, `geant4-reference/`, `results/b1/`, or `LOCK.csv`. No tags set in the real repo, no push.
- Commands (all three "done when" run from committed `dbccdd7`):
  - `~/.local/bin/micromamba run -n webdose python tests/run.py selftest; echo $?` → `selftest: 204 version checks, slipped=0, b1_stats_wrong=0 -> PASS`, exit `0`
  - `~/.local/bin/micromamba run -n webdose python tests/run.py stub; echo $?` → all 10 small tests PASS (Test 1 secret seed `109062825`), all wrong versions of tests 2, 3, 6, 7, 10, 11a, 17, and 22 FAIL in their own result files (including the 3 new non-finite mutants: `u(0)=NaN/Inf, u(max)=NaN/Inf`; `log_unit_abs_mid=NaN/Inf, log_unit_ulp_out=NaN/Inf, log_energy_ulp=NaN/Inf`; `NaN/Inf`), exit `0`
  - `~/.local/bin/micromamba run -n webdose tsc -p .; echo $?` → 0 errors, exit `0`
- Failed on the way:
  1. First run of throwaway `build/test_step1_v7.py` failed cases 5–7 with `Error: tsc_error` because stand-in `engine.ts` declared `const FAULT = "..."` (TS2367 on comparisons against other string literals). Changed to `const FAULT: string = "..."`.
  2. Second run of throwaway `build/test_step1_v7.py` failed cases 5–9 with `harness_error` because stand-in `engine.ts` fetched `layout.json` from `new URL("./", import.meta.url)` (`/build/engine/`) instead of `new URL("../../engine/", import.meta.url)`, and failed case 10 with WGSL parse error `value nan cannot be represented as 'f32'` on constant `bitcast<f32>(0x7fc00000u)`. Fixed the stand-in fetch URL and switched WGSL NaN expressions in both `tests/harness.ts` and `build/test_step1_v7.py` to runtime bitcasts (`bitcast<f32>((x & 0u) | 0x7fc00000u)` / `var nan_bits: u32 = 0x7fc00000u; bitcast<f32>(nan_bits)`). Re-run passed 10/10.
- Not checked:
  - Real-engine execution of `small`, `quick`, `big`, `full`, `again`, `serve`, `page`, `b1`, and `hidden` (`engine/` is not built yet).
  - Throwaway `b1` with a corrupted/undecodable `result_b64` or with a settings-only mismatch where §9.2 holds (code path inspected in `on_save_run`, not separately executed in Chrome).
  - Driver shader cache cannot be cleared by Chrome's fresh `--user-data-dir` profile (§4).
  - Pre-existing harmless `tests/reference.py:834: RuntimeWarning: divide by zero encountered in divide` inside `np.where` for the Test 18 `path_along_z` mutant.
- Questions: none
- Time: 26 min · Usage: before used unknown, after used 17% (remaining 83%), cost unknown
- Next: Sabian pushes, then Orchestrator checks step 1 try 5 and moves to step 2 (checker).

### Step 1 try 5 — Items 1 to 5 (changes, seen working, seen refusing)

| Item | What changed | Seen working | Seen refusing |
|---|---|---|---|
| 1 | `tests/run.py` `on_save_run` now compares §9.1 metadata first (`_verify_engine_run_meta`), then decodes complete `result_b64`/`record_b64` (undecodable → `NOT FINISHED` / `decode_error`), then checks all §9.2 invariants (`check_run_invariants`) before deciding so §9.2 wins over metadata errors and writes `failed.json`; metadata-only errors while §9.2 holds still yield `NOT FINISHED` without `failed.json`; `deviceLost`, `uncapturedError`, `externalViolation` still return `NOT FINISHED` without `failed.json`; no run numbers printed or written to `results/tests/`. | Throwaway case 8 (2nd `b1` run completes runs 3–9 with 0–2 untouched, `B1: PASS`, rc `0`). | Throwaway cases 5 (`b1` wrong seed in settings & result → `failed.json`, 2nd run starts 0 runs), 6 (`b1` missing job → `failed.json`), 7 (`hidden` wrong seed → `failed.json`), 8 (1st run wrong shader hash with §9.2 holding → `NOT FINISHED`, no `failed.json`), 9 (`b1` uncaptured error in run 2 → runs 0–1 saved, `NOT FINISHED` 2–9, no `failed.json`). |
| 2 | `tests/checks.py` added `_as_float`, `_as_int_strict`, and `check_test3_summary`, made `check_test2_unit`, `check_test6_summary`, `check_test7_summary`, `check_test10_summary`, `check_test11a_summary`, `check_settings_match_plan`, and `check_test16a_axes` handle `None`/non-finite without crashing; `tests/run.py` updated `_verify_small_results`, `cmd_stub` (added `stub_t2_mutants` and safe judgment for `t2`/`t3`/`t6`/`t7`/`t10`/`t11a`), `_run_job_time_check`, and `cmd_page` to treat JSON `null`/non-finite as per-test FAIL without crashing; `tests/harness.ts` extracted `runTest2`, added post-readback non-finite fallback (`forceNonFinite` / `forceNonFiniteReadback`), and added stub wrong versions for test 2 (`unit returns non-finite (NaN)`), test 3 (`log returns non-finite (NaN)`), and test 11a (`turn returns non-finite (NaN)`). `tests/device_test.ts` untouched. | `stub` on `dbccdd7`: all 10 small tests PASS (`stub_t*_20261226_072016.json`), `selftest` 204/204 PASS (`selftest_summary_20261226_073300.json`). | `stub` on `dbccdd7`: `stub_t2_mutants_20261226_072016.json` (`u(0)=NaN/Inf, u(max)=NaN/Inf` FAIL), `stub_t3_mutants_20261226_072016.json` (`log_*=NaN/Inf` FAIL), `stub_t11a_mutants_20261226_072016.json` (`NaN/Inf` FAIL); throwaway case 10 (`small` with non-finite `turn`: `small_t11a` FAIL with `NaN/Inf`, all 9 other small tests saved PASS, rc `1`). |
| 3 | Removed `_add64_sim`, `cos_bias`, `phi_half` (in `_eval_t11a`), `Any`, unused `per_bin`, and fixed the mutant-6 comment in `tests/wrong_versions.py`; removed `load_water_grid_exact`, `mul_high_16`, `start_shift_x`, and `drop_cutoff_if_unused` in `tests/reference.py`; removed `adapter` and unused `extraCase` fields from `runTest22Suite` in `tests/harness.ts`; removed unused imports in `tests/run.py`, `tests/checks.py`, and `tests/b1_statistics.py`. | `tsc -p . --noUnusedLocals --noUnusedParameters --noEmit` (0 unused in `tests/`), AST import check (0 unused in `tests/*.py`), `selftest` (204 checks, rc `0`), `stub` (rc `0`). | Not applicable (cleanup; verified no regressions via `selftest` and `stub`). |
| 4 | Verified all 10 throwaway cases in `build/tmp_v7_repo` (own `git init`, tags, synthetic Geant4 files passing `check_runs.py`, stand-in `engine/`, nothing from `results/`), then deleted `build/tmp_v7_repo` and `build/test_step1_v7.py`. | Cases 1, 3, 8 (2nd run) PASS (see table below). | Cases 2, 4, 5, 6, 7, 8 (1st run), 9, 10 refused/failed as specified (see table below). |
| 5 | Checked charger (`BatteryStatus = 2`, 100%), committed `tests/` changes (`dbccdd7`), ran `tsc -p .`, `stub`, and `selftest` from committed files on RTX 3050 with visible Chrome windows. | `tsc -p .` (rc `0`), `stub` (rc `0`), `selftest` (rc `0`). | Clean-repo check verified by throwaway case 4 (`LOCK.csv verification failed`). |

### Step 1 try 5 — Item 4 throwaway verification (`build/tmp_v7_repo`, live Chrome RTX 3050, deleted afterwards)

| Case | Shortened real output |
|---|---|
| `lock 1` | `rc=0`, `lock 1 wrote 11 entries to tests/LOCK.csv` (all non-lock2 `tests/` files + `METHODOLOGY.md`, `B1_TEST.md`, `water.csv`; excludes `harness.ts`, `harness.html`, `device_test.ts`, `shaders/`, `LOCK.csv`) |
| `lock 2` after 1 changed byte in `lock 1` file | `rc=1`, `lock 2 failed: lock 1 file changed or missing: tests/checks.py`, `LOCK.csv` byte-identical |
| `lock 2` without that change | `rc=0`, `lock 2 updated tests/LOCK.csv to 23 entries`, all 11 old lines identical, 12 lock-2 files added |
| `small` after 1 changed byte in locked file | `rc=1`, `RuntimeError: LOCK.csv verification failed: changed: tests/device_test.ts` |
| `b1`, run 3 wrong seed in settings & result, then `b1` again | 1st: `rc=1`, `B1: FAIL / Noise rule: FAIL`, stderr `b1 failed: run 3: rule_92:seed_mismatch`, `failed.json` written, runs 0–2 saved; 2nd: `rc=1`, `B1: FAIL / Noise rule: FAIL`, 0 new runs started |
| `b1`, one job missing in run 3 (`finished != photons`) | `rc=1`, `B1: FAIL / Noise rule: FAIL`, stderr `b1 failed: run 3: rule_92:finished_mismatch`, `failed.json` written, runs 0–2 saved |
| `hidden` (`510.99891` keV, `10` cm), run 3 wrong seed in settings & result | `rc=1`, `FAIL`, stderr `hidden failed: run 3: rule_92:seed_mismatch`, `failed.json` written, runs 0–2 saved |
| `b1`, wrong shader hash in run 3 (9.2 holds), then `b1` again without mistake | 1st: `rc=1`, `NOT FINISHED / Error: shader_hash_mismatch / Missing runs: 3, 4, 5, 6, 7, 8, 9`, no `failed.json`; 2nd: `rc=0`, `B1: PASS / Noise rule: FAIL`, runs 0–2 SHA-256 & commit unchanged, only runs 3–9 ran (10 saved) |
| `b1`, uncaptured error during run 2 | `rc=1`, `NOT FINISHED / Error: uncaptured_error / Missing runs: 2, 3, 4, 5, 6, 7, 8, 9`, no `failed.json`, saved `['run_0.json', 'run_1.json']` (run 2 not saved) |
| `small`, `turn` gives non-finite value | `rc=1`, 10 result files saved (`small_t*.json`), `t11a=('FAIL', 'NaN/Inf')`, all 9 other small tests PASS |

## 2026-12-26 07:50 · Step 1, tries 2 to 5 · decisions by Sabian, written down by Claude in the planning chat

**Why step 1 went back four times.** The orchestrator compared the tests with `METHODOLOGY.md` after every try:

| Try | Commit | What was wrong |
|---|---|---|
| 1 | `4e20255` | `run.py b1` never started our ten runs, and the noise rule was calculated but not used. The photon number cut to 24 bits and test 15 b) had no wrong version |
| 2 | `a8d22c9` | `b1` lost finished runs in a crash, and a failed attempt could be repeated. Some limits never failed alone |
| 3 | `3a2ee57` | No test read `engine/table.bin`, so a wrong table from the builder would have passed. Tests 6, 7, 10 and 11 a) had a second set of rules that was never tried with a mistake |
| 4 | `ea3980b` | A run that broke 9.2 and had another error too counted as `NOT FINISHED`. A NaN from the card crashed `run.py` without a result file |

**Decided by Sabian:**

| Date | Question | Answer |
|---|---|---|
| 25 Dec | Name of the file with the B1 comparison | `results/b1/comparison_attempt_<n>.json`, never overwritten |
| 25 Dec | How the noise rule is shown | its own PASS or FAIL line, no numbers on the screen or in `results/tests/` |
| 25 Dec | Our runs stop for another reason than a rule of 9.2 (card lost, wrong shader hash, ...) | `NOT FINISHED`, finished runs stay, only the missing ones run again |
| 26 Dec | A run breaks a rule of 9.2 and has another error too | the attempt has failed, the same for `hidden` |
| 26 Dec | Who is the tester | Gemini Neon high from try 5 on, before that Gemini Helium high |

**Changed in `METHODOLOGY.md`:** section 9.4, row 4 said "test 3 allows 3". It's 4 since 25 Dec (section 9.3). Only that number changed, before the lock.

**Try 5, checked by Claude from the result files, no test was run again:** 204 checks in `selftest`, 30 right versions pass, 174 wrong ones fail. They're the same 204 as in try 4, with the same limits. No locked file, no `engine/` file and no older result file changed.

**For the prompt of steps 4 and 5:** the built `engine.js` is in `build/engine/`, so `engine.ts` has to load its files from `../../engine/`. Two stand-in engines of the tester failed on that. Section 7.6 allows it (relative to `import.meta.url`).

**Next:** the orchestrator judges try 5.

## 2026-12-26 07:58 WIB · Step 2, try 1 · checker, GPT-6, effort unknown
- Prompt: step-02_v1
- Result: FAIL
- Reviewed commit `32c77ba`. Clean at entry. `git diff --stat dbccdd7 HEAD -- tests engine` printed nothing.
- Hold the lock. In particular, B1 can run the comparison again without recording it, and a complete result that violates 9.2 can be discarded as resumable when another error occurs.
- Files changed: LOG.md, AI_MISTAKES.md and the 48 result files identified below. No fixes, tags or locks.
- Commands from the reviewed commit, with `~/.local/bin/micromamba run -n webdose` and shell exit codes:

| What | Measured | Limit | Evidence |
|---|---|---|---|
| Differences | 34 including 4 suspected (4, 5, 30, 34) | 0 | numbered table below |
| `tsc -p .` | no output, exit 0 | 0 | terminal |
| `python tests/run.py selftest` | 204 version checks, slipped=0, b1_stats_wrong=0 -> PASS, exit 0 | 0 escapes, 0 wrong answers | results/tests/selftest_summary_20261226_081401.json and 29 selftest_t* files at 081401. Counted 30 expected passes, 174 expected failures and 8 statistics cases |
| `python tests/run.py stub` | 10/10 small PASS, 58/58 wrong versions FAIL, exit 0 | all, zero escapes | 18 results/tests/stub_*_20261226_081538.json files, all counts_as_pass=false |
| GPU math | log_unit_ulp_out=3.33, log_energy_ulp=1.87, div_ulp=1.96, invsqrt_ulp=1.33 | 4, 4, 2.5, 2 | stub_t3_20261226_081538.json |

Chrome 159.0.8154.113, nvidia ampere, driver 610.91. Battery status 2 at 100%. WebDose window observed Normal, IsOffscreen=False. Test 1 seed 4179743315, official_bad=0, random_bad=0. The wrong-version totals by test (2,3,6,7,10,11a,17,22) were 1+10+3+3+4+6+4+27. Test 17 had two right controls and 22 had 27 right cases. These runs test the test suite only.

- Failed on the way: two quoting errors in scratch calculation launches and an incomplete JavaScript function extract in the ULP probe. Corrected the invocations. No project test was restarted. P834 emitted a divide-by-zero warning in the deliberately wrong z-distance model because NumPy evaluates the unused division too.
- Questions: please confirm the suspected items before changing requirements. In particular, should the 0.12% investigation threshold be reported separately per side?
- Time: 18 min · Usage: before used unknown, after used 43% (57% remaining), cost unknown
- Next: Sabian pushes the review. Orchestrator routes corrections to the tester before a new checker review. No first lock yet.

### Independent calculations

Scratch scripts in ignored build/ used the following inputs. No B1 files were opened.

- Chi-square upper-tail probability 10^-6 for 99, 30, 49 and 35 degrees of freedom gives 180.792015, 82.044143, 111.135905 and 89.946741. The four strict cutoffs match to one decimal. Test 18 uses the merged count minus one.
- Test 9 with p = exp(-0.0961871) gives 14M × p^k × (1-p) for each k and 14M × p^30 for no hit. First and last expected hits 1283883.183 and 78902.949, no hit 781487.855, share 0.0558205610. Total 14M. In selftest_t9_20261226_081401.json the 0.6% mutation gives 0.641% and 4691 photons, failing both. The only chi-square failure (21871.38) also fails both other limits. Neither has isolated coverage.
- Index sums n(2f+n-1)/2 with (f,n) = (0,14000000) and (399980000,20000) give 97999993000000 and 7999799990000. Rounded start energy × 2^22 gives 2143284736, hence 30005986304000000 counts. Test 16b gives 30 × 2^22 = 125829120 per hit, total input 125829120000000. Floor then add 15 gives bins 16 and 13, and 17 for 16c.
- Synthetic only. For i=0..9, k=0..29 use (k+1) × exp(rate × (i-4.5)), rates 0.0002 and 0.0003. Independent log means, sample variances, Welch df and inverse t gave 31/31 inside. Scaling only the last column of the first group by 1.012 gave 30/31 inside, with total still inside. Maximum endpoint discrepancy 4.32e-15 or less across both cases. Noise ratio 4/9 correctly trips the separate rule even when all intervals pass.

### Differences

All references are to the reviewed commit. Under `tests/`, R = run.py, C = checks.py, P = reference.py, W = wrong_versions.py, B = b1_statistics.py, H = harness.ts and D = device_test.ts. The number after a letter is the source line. “Checked” includes direct calculations and deterministic branch traces. A trace does not claim a live B1 run.

| # | File and line | Methodology, exact excerpt | What the code does | Dose or verdict effect | Evidence | Smallest fix |
|---|---|---|---|---|---|---|
|1|R2494–2517, B615–617|11.4 Every comparison of our slice doses with Geant4's. The test program writes each one down.|The existence check follows compare_b1.|attempt count|checked by control flow. A second invocation with ten valid files computes 31 more intervals before refusing the existing file. Two comparisons, one record.|Refuse before comparison and reserve the attempt exclusively.|
|2|H1581–1607, R2304–2339|11.1 One check of 9.2 fails: the whole attempt has failed.|An uncaptured error, loss or external request after complete readback blocks posting the buffers. The receiver also returns early. Same for hidden.|attempt verdict|checked by branch trace. A complete wrong seed plus an uncaptured error takes H1590 before H1602. Zero invariant checks and no failure marker. Metadata-only conflicts do reach R2338.|Judge available complete results for 9.2 first, never save dose on errors. Keep incomplete reads resumable.|
|3|B78–82,386–390,584–607,129–141|11.1 Any difference: FAIL, before a dose is read.|Both sides inspect slice values before metadata. Numeric tolerances admit unequal data.|eligibility|checked. Ten synthetic rows per side, 510.99891 vs 510.9989101, gave zero metadata errors. Delta 1e-7 is below 5.11e-7.|Compare exact input fields first, then inspect dose.|
|4|R2460–2494, B233–241,368–414|11.1 only from committed code|Resume trusts existing engine files by name. Nonempty commit and shader strings suffice. The first run supplies the comparison hash on an all-saved restart.|can mix engines|suspected for resumed data, checked by trace. With 9 existing files under hash A and one new under B, zero cross-hash checks. The tag diff checks the current tree only.|Validate saved shader and built JS against tagged inputs and verify relevant paths at each saved commit, allowing log commits.|
|5|B318–337,457–466,615–617|11.1 the exact counts as text in `slice_counts`|Conservation uses counts but the interval uses an independent energy array. No equality check on reload.|can change B1|suspected for damaged files, checked by calculation. Multiplying one column of saved energies by 1.012 leaves every count check unchanged. Synthetic comparison below changes verdict.|Verify saved energies against integer counts divided by 4194304 before analysis.|
|6|P957–1031|7.4 Compton + 1;  s = scatter(photon, step, E)|Compton increments after the scatter and both length checks.|error diagnostics|checked. One Compton rejected by word 2266 gets filtered at P993 before P1031, so adds 0 instead of 1.|Count entering Compton photons before scatter.|
|7|H1131–1194, R1337,1906,2271|7.5 the caller picks it with `crypto.getRandomValues`, a new one for every call|Python picks engine run numbers. Test 22 spreads one base number across all cases.|run identity|checked. 26 calls from one draw. Regular specs use secrets.randbits instead of the required browser API.|Draw per call in the browser and retain the requested number independently.|
|8|H116–142,1305–1347|7.5 three error scopes (validation, out-of-memory, internal) around buffers, pipelines and every submit|Direct launches and readback submit without scopes. The proxy intercepts existing scope calls only.|can miss errors|checked. Direct test 15 dispatch plus two copies have three submits and zero scope triples.|Scope harness-owned GPU operations and check loss after mapping.|
|9|H1527–1561, R1450–1491|9.3 test 14 9.2 holds in every engine run of the other tests, except 15 b).|Timing calls the engine and destroys both buffers without checking results. Any nonempty list of jobs qualifies.|can pass bad timing or counters|checked. Two jobs of J/2 instead of one J can time only the first. Zero invariant evaluations.|Verify one job and its settings, read and check both buffers after timing.|
|10|H218–249,304–306, C374–405|9.1 Before any dose is looked at, the program compares energy, beam, face, direction, cutoff and photon number of the run with the plan.|Only the first settings block survives. Only the last x dispatch size survives per submit.|can change dose|checked. For 14M/200k = 70 jobs, 69 later beam widths are invisible. Dispatch (3125,2,1) records 3125 instead of 6250.|Compare each submitted uniform and the complete dispatch list.|
|11|C477–485,1052–1054,1138–1163|9.2 In the dose picture, every column adds up to its slice|Unsigned 64-bit sums wrap before comparison.|can hide invalid dose|checked. Added 2^63 to each of two empty cells in one column. Extra 2^64 passed check_run_invariants. B333 uses Python integers correctly.|Use unbounded integer sums for exact checks.|
|12|C220–227|9.1 each of the nine calls of `check` from 7.4 is there exactly once, spaces aside.|Substring counting accepts another function name.|can miss absent guard|checked. All nine source expressions match the plan. Replacing only check(false with precheck(false still passed.|Match whole identifiers before removing spaces.|
|13|C121–150,240–250|9.1 A number in the code of `engine/` that isn't in `constants.csv` or `layout.json` is a FAIL.|Comment stripping treats string contents as comments.|can hide constants|checked. A quoted http://localhost followed on the same TS line by const x=98765 gave no findings with allowed set {0,1,2}.|Respect strings when scanning comments.|
|14|W230–238,865, R996–1005|9.1 Secret seeds: `run.py` draws one from 4,000,000 to 4,294,967,295 at test time and saves it in the result file.|Selftest writes formula seeds for secret cases.|reproduction|checked. Test 1 discards its random seed and reports 2000100. Test 8 uses fixed 4123456 and reports 2000800.|Record the actual shared input seed for each group.|
|15|C570–582,849–866, R831–835|9.1 A missing test, a skipped test, an empty file, a NaN, or a check that can't run is a FAIL|Incomplete summaries can pass.|false pass|checked. Test 10 accepted only 511 keV with chi-square 50, zero energy error and zero bad flags. Test 3 accepted pass=true and one unrelated finite metric.|Require all named metrics and all four distinct energies.|
|16|R1040–1079,1094–1119|9.4 Every test has to pass with the right reference and fail with each wrong version in its row.|Missing mutant groups can pass.|false pass|checked. With 3, 17 and 22 mutant lists absent each defaults to [] and all([]) is true. Other groups require only one entry.|Verify the exact required case names before counting outcomes.|
|17|C752–784, R655–677|9.1 a NaN, or a check that can't run is a FAIL|Record floats are screened only on selected rows. No-hit zero fields are skipped.|bad records pass|checked. For the selftest 8a seed 4123456, replacing photon 12 word 10 with NaN still passed. Section 7.2 says “0 if none”.|Check all float fields for finiteness and enforce absent-scatter zeros before tolerance masks.|
|18|C732–749, P847–860,1021–1024|9.3 test 8 from the record, against 64-bit Python.|Expected values are reloaded from packed float32 words even when full precision is available.|boundary verdict|checked. Around 16 cm a float32 step is 2^-19 cm. Rounding can move the reference by almost 2^-20 cm before applying the tolerance.|Keep separate full-precision expected fields.|
|19|C835–846, H565–587|9.3 test 10 50 equally likely bins from the formula|Right-endpoint integration shifts the bin edges.|small statistical bias|checked. Independent quadrature at 511 keV gives expected first and last populations 80006.46 and 79993.76 instead of 80000 each.|Invert a high precision integral and share the edges.|
|20|C955–956, H706–716|9.3 test 11 Turn angle around the old direction is even: 36 bins, chi-square below 89.9.|An extra cosine cutoff excludes nonpolar samples.|can change histogram|checked. unit(0) gives cosine -1+2^-23, with a defined azimuth but absolute cosine above 0.999999.|Exclude only undefined poles.|
|21|C1158–1164, R1392|9.3 test 16 **c)** the same at x = 2.1, y = -2.1|Only empty profiles and picture bin 17 are checked. Common first-hit and ending rules of b are absent.|can hide wrong slice|checked. Moving one first hit from slice 0 to 1 kept 9.2 and 16c green despite a 125829120-count mismatch.|Share the b ending and slice checks with c.|
|22|H1166,1492|9.3 test 22 `face` (15, 0, 0) with direction (0, 0, 1)|The case uses z=15.|misses invalid edge|checked. Planned point touches two faces. Actual point touches only x=15 and tests tangency instead.|Exercise the specified edge and target its mutant.|
|23|H1193–1200|9.3 test 22 `run()` gives an error and no buffers|Cleanup exceptions count as refusals.|false pass|checked by trace. Resolving with an empty object throws at result.destroy(), setting refused=true even though run resolved.|Only catch rejection of run itself.|
|24|tests/TESTS.csv:26, C1325–1328|9.3 test 18 Chi-square with false alarm chance 1 in a million, for the number of bins minus 1.|CSV lists p<1e-6 as a passing limit.|documentation only|checked. A statistic below the critical value has upper-tail p>1e-6. The executable uses the correct side.|Correct the CSV inequality.|
|25|W952–956, C815–823|9.4 every single limit in 9.3 needs at least one wrong version that fails on exactly that limit.|Test 9 lacks isolated share and chi-square failures.|coverage|checked. A 0.55% relative change at 0.055821 times 14M is 4298.217 photons, far above the 100-photon limit. The 0.6% mutation also fails the bin check. There is no isolated chi-square failure either.|Test individual predicates independently and verify which one failed.|
|26|R1527–1541,1553|9.3 test 3 One value outside: this card gives no dose|A failed small suite is appended to results but execution continues into the engine suite.|dose after device failure|checked by flow. A test 3 failure gives rc_small=1, followed by the engine launch in quick and full. The final exit is still nonzero.|Return on failure before engine dispatch.|
|27|R956–959,2460,2483–2490|11.1 Run `b1` again: it only does the runs that aren't finished|A final name is created before serialization finishes. Any existing name is treated as finished.|can block recovery|checked by trace. An interruption after exclusive open leaves a zero-byte file. It is never listed as missing and fails to load on every restart. Same path for hidden.|Publish complete files atomically without replacing prior results.|
|28|W485–502, R852–867|9.3 test 15 the counters go up by exactly the right number, tried with `check` for all nine words|The 15a selftest copies one energy predicate into nine slots, with a different expected vector from the GPU test.|coverage|checked. The synthetic vector expects 5 for every word. The real list has two zero bit patterns, so the final word expects 2. The right/wrong selftest never exercises this rule.|Exercise each predicate with the actual list and per-word expected counts.|
|29|H1305–1316,1360–1369, C327–328|9.1 The harness makes the device, gives it to `run()`, notes every shader and job, and copies the buffers itself.|Direct 15b/c jobs report planned metadata instead of observing the dispatch.|can hide wrong launch|checked. For 15c, 313 groups are reported from the spec even if the actual dispatch changes. No wrapper is installed until H1371.|Observe direct settings, shader and dispatch through the same recorder.|
|30|B635–646|11.3 Look for a cause above 0.12%|The only noise magnitude saved is the combined interval standard error.|diagnostic only|suspected. Equal independent 0.07% standard errors yield sqrt(2) × 0.07% = 0.099% combined. The planning target in section 13 is per side.|Report each side separately alongside the combined error and flag above 0.12%.|
|31|R655–662, H1372–1387|7.5 `BigInt(high) * 4294967296n + BigInt(low)`. Save as text.|Whole runs send raw bytes and reconstruct counters in Python instead of using the specified browser conversion.|none for valid words|checked. hi=1, lo=0 produces 4294967296 by either method. Only H931 uses the prescribed conversion for test 5.|Exercise the browser conversion on engine counters and verify against raw words.|
|32|H1312–1316,975–977|7.2 `STORAGE`, `COPY_SRC`|The harness adds COPY_DST to result and record for direct runs and writes zeros.|none expected|checked. Two extra writes on direct runs make the usage flags differ from the table.|Use the listed flags and fresh zeroed storage.|
|33|D22–32,266–288|9.3 test 3 1 ULP = distance between 32-bit numbers at the exact answer.|Spacing is measured after rounding the magnitude to float32.|can accept wrong log|checked. Unit index 3085996 gives x=0.3678794503211975. Absolute log is 0.999999975128387, rounding to 1. Spacing below 1 is 2^-24 but D31 uses 2^-23. A hypothetical log of -(1+2^-22) is 4.417 ULP away yet scores 2.209. This is a limit error, not a measured GPU failure.|Use the exponent of the unrounded magnitude.|
|34|R2448–2457,2473–2479,2506–2511|11.4 `results/tests/` and `LOG.md` only get PASS or FAIL|The incomplete path writes missing indices and error details into results/tests. Failure paths also print rule details to stderr.|reporting only|suspected for the incomplete path, checked by flow. R2188–2190 constructs three lines instead of a status. Sabian requires the missing list on screen, not in the public result file. No dose is shown.|Separate recovery output from status-only files and restrict failure output to the two decided lines.|

### Outside sections 7, 9 and 11

- §4 “Saved with every run” — R214–227 and H1422–1427 allow unknown driver or a reduced user agent. Checked the two fallback branches. Preserve the exact versions or report missing evidence. The driver shader cache was not checked.
- §5 “A small test shader = the same `const` lines + `functions.wgsl`, unchanged + its own few lines.” H770 inserts an extra LF. One additional byte changes the hash. Compare the assembled bytes against the planned concatenation. No expected dose effect.
- §10 “all 1112 counters equal those of test 9 for seed 2000900” — R2135–2166 uses the newest counter file even if failed and only tests seed reservation. Halving photons and doubling both plotted arrays preserves every equality. Verify seed, 14M photons, successful reference and matching counters.
- §10 “first lock” and “second lock” — R321–339 silently omits missing required files. R1214–1228 validates entries against the working CSV only, so deleting an entry from that CSV before lock 2 leaves it unchecked. Require the complete list and verify the previous lock against its tag for a normal second lock.
- §10 “Each command prints the same text on the screen as in the file.” R170–175,998–1006 print paths only for selftest details. R1316 uses a file name as the test 3 shader hash. Record the actual hashes and the same output.
- §13 “an energy from 50 to 511 keV and a beam width from 1 to 28 cm” — R2542–2570 accepts any finite pair at argument validation, e.g. 40 and 29. Tag existence and engine equality alone do not establish that B1 passed under that tag. Check the chosen ranges and tag evidence. No hidden run was started.

### Not caught, for Sabian

These are limits of the prescribed examples. They do not add to the count.

- 1–7 test individual functions. Correct Philox and unit endpoints do not guarantee distinct words in the loop. A function wrong only between sampled table points, or a square reflected about x=0, can pass its own test. A permutation of all valid photon numbers leaves every test 6 bin equal to one.
- 8 only records the first thousand lifetimes. A record with the wrong photon identifier in word 0 can evade its comparison. A defect confined to later photons can evade it too. 9 tests first flights, not later energy placement.
- 10–13 check scattering marginals, initial rotations and aggregate rates. Correlation between different photons or later-hit position errors need not change these. A cutoff wrong only at another threshold can escape test 13.
- 14 permits an equal and opposite redistribution between picture cells in a slice. 15c tests a specific high-index interval. 16d checks a different beam and only aggregate relative errors. A defect limited to intermediate IDs and another beam can survive those checks.
- 17 permits a reproducibly wrong result. 18 examines one random direction and first hits. 20 cannot see an x/y image transpose that preserves the compared totals. 22 does not enumerate every §7.5 refusal, e.g. fractional seed or job size, or an infinite cutoff. Check those in step 8.

### Comparison by rule

Line references below use the same key as the findings. The last column gives the finding number, or fits for the rule checked. Cross-cutting issues in 9.1 and 9.2 also apply to individual tests.

| Rule | Implementation and checks | Result |
|---|---|---|
|7.1|P119–171, H75–114, tests/stub/functions.wgsl:7–20. 16 words including padding, gap by normal|fits|
|7.2|P39–59,190–207,702–710,748–754,843–878,904–954,1011–1024, H116–142,1310–1338, tests/stub/functions.wgsl:28–31. Result, record and group 0. Group 1 in shaders below|32|
|7.3|P214–520, tests/stub/functions.wgsl:33–156. High word, Philox vectors and keys, unit, draws, bounds, jobs, start, log interpolation, 128 trials, basis, normalization, bins, counts and carry|fits|
|7.4 lines 1–11|P535–568,702–916. Exact job ranges stand in for invocation guard. Random block 0, checks 0–3, open x/y, half-open z, no hit, escape and first-hit record|fits|
|7.4 lines 12–20|P920–1057. Type, scatter, checks 4–8, angle, cutoff, counts difference, finish and hit cap|6|
|7.4 deposit, finish, records|P635–710,748–754,847–878,911–954,1011–1048. Profiles 5/15/25, orthogonal 2 cm gates, photon sum, all 16 words|fits|
|7.5|H69–142,156–354,1124–1216,1299–1388,1443–1448,1527–1649. tests/stub/engine.ts:51–208,214–299 covers refusal predicates and empty jobs. R230–245,1427–1491 timing, R655–677 readback|7–10,22–23,26,29,31|
|7.6|engine/layout.json:1–5, engine/engine.ts:1–12, P39–59, H63–67. All 21 entries and exports. Real loaders deferred|fits|
|9.1 seeds and inputs|C105–114, R463–486,694–702,1333–1424,2058–2102. Secret range inclusive, fixed runs, independent expectations|14|
|9.1 plan, missing checks, failure exit|C342–446, R746–870,1112–1119,1573–1585,1777,1956–1963|2,9–10,15–17,26,29|
|9.1 constants and nine calls|C33–43,117–303, R1522–1525,1756–1776. Nine strings equal section 7.4. Page list reported separately|12–13|
|9.1 rebuild, hashes and jobs|R305–308,433–453,1011–1019,1282–1301,1496–1519,2105–2121,2249–2258. H156–354, C323–405|9–10,29|
|9.2 all six rows|C449–504, R1573–1610,1962–1987,2337–2362, B243–337. Error shape and zeros, finished, index sum, endings, first hits, counts, picture sums, three headers and filler|2,9,11|
|9.3 test 1|R694–702,760–771, H776–812, shaders/t01_philox:2–15, C506–541. 3+4096 vectors × 4|fits|
|2|H387–421, shaders/t02_unit:2–10, C543–568. Both endpoints exact|fits|
|3|D4–43,45–245,247–386, H1458–1461, C570–584. Four chunks of 2^21, four million random cases, log/exp/trig/division/inverse square root|15,26,33|
|4|P89–108, R248–256,1288–1313, H820–865, shaders/t04_mu:2–15, C586–620. 512 exact, 255 midpoint pairs ≤0.002%, endpoints ≤0.01%|fits|
|5|H868–945, shaders/t05_add64:3–34, R796–814, C622–653. Carry, zero, triple, 67108864 additions twice, 4096 submits|fits|
|6|H424–466, shaders/t06_photon_number:2–12, C655–683. 42 jobs, last 94304, counts exactly one|fits|
|7|H468–523, shaders/t07_start_point:2–11, C685–711. Inclusive ±5, 100 bins, strict chi-square|fits|
|8|R1382–1384,1613–1621, C714–802. Three beams, record tolerances, exclusions, ≤20 lifetime discrepancies and two exact identities|17–18|
|9|R1412,1692–1711, C804–833. Strict chi-square, inclusive share and 100-photon limits, 1112 strings|fits|
|10|H525–618, shaders/t10_scatter:2–11, C835–899. Four energies, step 1, 4M each, energy ≤0.0005%, all ok|15,19|
|11|R259–302,1385, H621–762, shaders/t11_turn:2–19, C901–993. Nine directions, near -z, endpoints, 200k tilted, dot and component limits|20|
|12|R1413,1713–1716, C59–64,995–1018. Three inclusive relative limits|fits|
|13|R1414,1718–1721, C65–66,1020–1034. 100 keV, 0.306993 ±0.8% relative|fits|
|14|R1583–1585,1610,1756–1777, C449–504. Separate 14 lines for decoded runs except 15b|9,11|
|15|R707–717,844–869,1386–1389,1628–1638, shaders/t15a_errors:4–40, C1036–1082. Nine words, three deliberate errors, inclusive 700–950, 20k high IDs ≤0.5%|8,11,29,32|
|16|R1390–1392,1640–1657, C1084–1197. Shift, point bins, six profiles, picture and three inclusive L1 limits|11,21|
|17|R1394–1404,1588–1610,1659–1690, C1199–1221. Three sizes, reverse, fresh browser, 32/128 separately, omit run number only|10|
|18|R471–486,1415,1723–1728, C1223–1337. Uniform sphere, dominant axis, side z=15.5, ordered merging below 20, unreachable zero, no-hit separate|24|
|20|R1416–1421,1730–1735, C1339–1382. Six faces at centres, side z=15, +z reference and three relative limits|fits|
|22|H1124–1216, R1737–1754. Checked 26 calls including all four square signs, 65536 workgroups, destroyed device, scopes and partial copy|7,22–23|
|9.4 reference modes|P151–171,327–374,391–480,535–537, W782–809. Round uniforms first, then float32 vs float64|6,18|
|9.4 row 1|W230–256,812–817. Seven rounds, swapped steps and separate bit flips|14|
|2|W819–830, H1018–1020. Missing half and individual endpoints|fits|
|3|H1102–1121, R1040–1053. Shader injection for both specified errors and individual limits|15–16,33|
|4|W259–280,833–840, P330–372. Index 255, +2 ULP, photoelectric scaling, no interpolation, analytic and individual limits|fits|
|5|W282–342,843–850. Missing carry and each sum|fits|
|6|W345–362,853–856, H1027–1039. Missing tail guard, offset and size|fits|
|7|W364–370,859–862, H1047–1049. Width and correlated coordinates|fits|
|8|W757–778,865–909, P608–622,757–777,808–821,1027–1031. All 12 listed changes, three widths and record perturbations|14,17–18|
|9|W925–928,949–956. Vacuum loss, inset, share and bin changes|25|
|10|W372–389,959–963, H1059–1062. Correlated trials, eight tries, energy and ok|15,19|
|11|W391–483,965–977, H1091–1096. Fixed axis, wrong sign and separate dot/component/angle changes|20|
|12|W929–931,980–986. Table, reused word and three isolated changes|fits|
|13|W932–934,989–991. Fixed and scaled cutoffs|fits|
|14|W994–1007, P637–660. Clear eight bits, shift picture, header and sum changes|11|
|15|W485–527,1010–1048. Dead word, NaN, synthetic check omissions, individual 15b limits, float and truncated photon index|28|
|16|W1050–1106. Swaps, mirror, slice, bins, widths, missing profile energies, first-hit reuse and L1 mutations|21|
|17|W1109–1119, H1233–1296. Float accumulation, job-dependent draws, ignored order and size with empty jobs|10,16|
|18|W915,935–936,1121–1125. 100 keV, (0.6,0,0.8), z distance and unreachable hit|fits|
|20|W939–941,1127–1141. x=14 and three independent metric changes|fits|
|22|H1470–1510,1218–1231. Refusal omissions, x-only and plus-only, scopes, filler|16,22–23|
|11.1|R141–145,375–391,878–959,2232–2517, B54–414,620–623, geant4-reference/check_runs.py:4–24. Tags, paths, seeds, 10×14M, headers, profiles, exact counts, missing runs, duplicate and noise checks|1–5,27|
|11.2|B417–466,615–617,655–679,682–822. Logs, sample variances, unequal-variance df, 97.5th percentile, strict ±1%, 31 intervals, eight synthetic cases|fits|
|11.3|B469–564,626–651. Average log difference and t, spread, 180 bin t values, symmetry ratios and half-height, no hits, interactions and leakage|30|
|11.4|R1703–1777,2415–2539. Test 12 logging, status output, persistence, attempt protection|1,2,27,34|


### Not checked

No real engine exists yet. No live small, quick, big, full, page, B1 or hidden run, no lock or tag operations, no crash injection in Chrome. The B1 paths were reviewed statically with synthetic numerical checks only. The reference and harness comparisons cover the listed rules. I did not independently execute every failure branch or prove absence of additional defects. The driver cache and continuous foreground visibility were not measured.

Differences left: 34

## 2026-12-26 08:26 · Step 2, try 1 · decisions by Sabian, written down by Claude in the planning chat

- **No lock yet.** Astra found 34 differences. Claude checked 13 of them, and all 13 are real: 11, 12, 15 and 33 by running code, 1, 2, 9, 10, 16, 21, 22, 26 and 27 by reading it. The other 21 weren't checked a second time.
- For 33: only 2 of the 8,388,608 `unit` values are affected.

| Question | Sabian's answer |
|---|---|
| Which points get fixed? | all of them, also the 6 under "Outside sections 7, 9 and 11", except 25 and 34 |
| 25: chi-square and share in test 9 never fail alone | stays. They can't, see the calculation in step 1, try 4. Now written in section 9.4 |
| 34: `NOT FINISHED` with the missing runs in `results/tests/` | stays, decided on 25 Dec. Now written in section 11.4 |
| 30: is the 0.12% noise warning per side? | yes, each side separately. Now written in section 11.3. It's only a warning |
| What does Astra check next? | the fixes and the changed code, not everything from zero |

**Changed in `METHODOLOGY.md`:** only these three places, before the lock. No limit changed.

**Next:** the orchestrator writes the fix prompt for the tester (Gemini Neon high), then Astra checks the fixes.

## 2026-12-26 21:25 · Step 2, try 2 · tester, Gemini Neon, high
- Prompt: step-02_v4
- Result: PASS
- Numbers:

| What | Measured | Limit | Result file |
|---|---|---|---|
| `selftest` wrong versions passed | `0` (`267` checks total; all `204` prior checks intact + `63` new) | `0` | `results/tests/selftest_summary_20261226_212508.json` |
| `b1_statistics.py` wrong answers | `0` (`14` synthetic cases, all `ok: true`) | `0` | `results/tests/selftest_summary_20261226_212508.json` |
| `stub` Chrome/RTX 3050 right tests | `11/11 PASS` (`nvidia`/`ampere`, driver `610.91`, Chrome `159.0.8154.113`; worst Test 3 metric `log_unit_ulp_out=3.33` <= `4`) | all pass (`counts_as_pass: false`) | `results/tests/stub_*_20261226_211401.json` |
| `stub` wrong versions passed | `0` (`63` mutants: all `58` prior + `5` new; `0` name errors) | `0` | `results/tests/stub_*_20261226_211401.json` |
| `tsc -p .` | `0` errors | `0` errors | command exit `0` |
| `selftest` / `stub` stdout == saved files | `98,640 == 98,640` bytes (`selftest`), `33,150 == 33,150` bytes (`stub`), `0` missing | byte-for-byte match | verified on `97e5cce` |

- Files changed: `tests/TESTS.csv` (point 24 only), `tests/device_test.ts` (point 33 only), `tests/b1_statistics.py`, `tests/checks.py`, `tests/harness.ts`, `tests/reference.py`, `tests/run.py`, `tests/stub/engine.ts`, `tests/wrong_versions.py`, `results/tests/selftest_*_20261226_212508.json` (32 files), `results/tests/stub_*_20261226_211401.json` (19 files), `LOG.md`, `AI_MISTAKES.md`. Nothing changed in `engine/`, `METHODOLOGY.md`, `B1_TEST.md`, `geant4-reference/`, `LOCK.csv`, or `results/b1/`. Points 25 and 34 left untouched per Sabian's 26 Dec 2026 decision. No tags set, no push.
- Commands (from committed code `97e5cce`):
  - `~/.local/bin/micromamba run -n webdose tsc -p .; echo $?` → `0` errors, exit `0`
  - `~/.local/bin/micromamba run -n webdose python tests/run.py stub; echo $?` → 11/11 right PASS (`nvidia`/`ampere`, driver `610.91`, Chrome `159.0.8154.113`, Test 3 `log_unit_ulp_out=3.33`, Test 3 new mutant `log at unit 3085996 gives -(1 + 2^-22)` FAIL at `4.42`), 63/63 mutants FAIL, `0` name errors, exit `0`
  - `~/.local/bin/micromamba run -n webdose python tests/run.py selftest; echo $?` → `selftest: 267 version checks, slipped=0, b1_stats_wrong=0 -> PASS`, exit `0`
  - Throwaway verification inside `build/` (independent `git init` + tags, nothing copied from `results/`, deleted afterwards): `15/15` cases PASS (`lock 1`/`lock 2` positive & 3 negative, `b1` clean + repeat refusal + wrong saved hash + mid-write crash & resume + 4 error-priority cases, `hidden` unpassed tag & range refusals + error-priority, `quick` Test 3 FAIL abort, `big` two half-size jobs FAIL at `job_time`, `page` wrong seed & FAIL counter file), plus E2 extra-newline throwaway check (`rc=1`, `shader hash mismatch`).
- Failed on the way:
  1. Initial throwaway harness script (`build/test_step2_v4.py`, deleted) needed `check_runs.py` fields on synthetic Geant4 files, `photons_per_job = 2_000_000` (avoiding `> 65535` workgroups), an avalanche hash in the stand-in shader (avoiding duplicate synthetic slice counts), and parentheses around WGSL `^`. None of these were bugs in `tests/`.
  2. Initial E2 throwaway script forgot to copy `.gitignore` into the temp dir, so `tests/__pycache__/` tripped the clean-tree check; adding `.gitignore` resolved it.
  3. On commit `4862e32`, `selftest` passed (`267` checks, `0` slipped) and `stub` passed (`63` mutants, `0` slipped), but inspecting `selftest` stdout showed one progress line from `tests/wrong_versions.py` (`running 24 full 14M-photon simulations across 8 workers...`) still going to `stdout` instead of `stderr`. Moved it to `sys.stderr` in `97e5cce` and re-ran all three "done when" commands cleanly.
- Not checked:
  - No real `engine/` exists yet; live real-engine runs of `small`, `quick`, `big`, `full`, `again`, `serve`, `page`, `b1`, and `hidden` have not run against the real engine.
  - Driver shader cache clearing and continuous foreground window visibility cannot be enforced programmatically by `run.py`.
- Questions: none
- Time: 62 min active (paused 09:35–20:37 for laptop shutdown; started 09:21, finished 21:25) · Usage: before unknown, after unknown, cost unknown
- Next: Sabian pushes, then checker (Astra) reviews the fixes and changed code before step 3 (lock).

### Step 2 try 2 — Point-by-point verification table (A to F)

| Point | What changed (file and line) | Run showing it work and refuse |
|---|---|---|
| 1 | `tests/run.py:2858-2860,2924-2926`: check `comp_path.exists()` before Geant4 check, running, or `compare_b1`, and again before comparing | Throwaway `b1` clean (`rc=0`, `comparison_attempt_0.json` written) then `b1` again (`rc=1`, `b1 refused: comparison file already exists (never overwritten)`, file unchanged, nothing compared) |
| 2 | `tests/harness.ts:1540-1590,1748-1830`, `tests/run.py:2668-2820`: post complete readback together with any GPU/external error; `on_save_run` checks 9.2 first from raw words (`failed.json` if broken; `NOT FINISHED` without `failed.json` or saving if 9.2 holds or incomplete, incl. `[Sabian]` filler + GPU error); same for `hidden` | Throwaway: `b1` run 3 wrong seed + uncaptured → `rc=1`, `failed.json`, 2nd run `rc=1` with 0 runs started; `hidden` same → `rc=1`, `FAIL`, `failed.json`; `b1` run 3 9.2 holds + uncaptured → `rc=1`, `NOT FINISHED` 3..9, no `failed.json`, run 3 unsaved; `b1` run 3 filler + uncaptured (`[Sabian]`) → `rc=1`, `NOT FINISHED` 3..9, no `failed.json`; `b1` `device.destroy()` before readback → `rc=1`, `NOT FINISHED` 3..9, no `failed.json` |
| 3 | `tests/b1_statistics.py:60-90,93-152,600-632`: removed `slice_keV` inspection from `check_geant4_folder`; `check_metadata_match` compares energy, cutoff, photons, slice mass (and `beam_cm` in hidden) exact with no tolerance; `compare_b1` runs it before reading any slice values | `results/tests/selftest_summary_20261226_212508.json`: `metadata_exact_before_slices` (`ok: true`, `engine[0]_vs_g4[0]: metadata_mismatch:photon_energy_keV` before slices) and `hidden_beam_cm_exact` (`ok: true`, `g4[3]: metadata_mismatch:beam_cm`) |
| 4 | `tests/b1_statistics.py:34,382-460,600-646`, `tests/run.py:2829-2837,2928-2956,3082-3105`: added `engine_js_sha256` to required B1 strings; `cmd_b1` and `cmd_hidden` always compute committed hashes and pass `expected_shader_sha256`/`expected_engine_js_sha256` to `compare_b1` even with 0 missing runs (no `failed.json`) | `results/tests/selftest_summary_20261226_212508.json` (`saved_shader_hash_mismatch`, `saved_engine_js_hash_mismatch` both `ok: true`) + throwaway `b1` 10 saved runs with 1 wrong `shader_sha256` (`rc=1`, `b1 pre-comparison failed: engine[5]: shader_hash_mismatch`, no comparison file, no `failed.json`) |
| 5 | `tests/b1_statistics.py:346-352,429-435`: exact check `float(slice_keV[k]) == int(slice_counts[k]) / 4194304` in `check_b1_engine_92` and `check_engine_runs_list` | `results/tests/selftest_summary_20261226_212508.json`: `slice_keV_counts_mismatch` (`ok: true`, `engine[0]: slice_keV_counts_mismatch:slice_29`) |
| 6 | `tests/reference.py:964,1041-1042`: increment `compton += int(ph.size)` at Step 13 before `scatter_vec` and checks 4–7; `skip_compton_at_cutoff` subtracts cutoff ends at Step 16 | `results/tests/selftest_t15b_20261226_212508.json` (`Compton counted before scatter/turn checks (point 6)` PASS: `compton=1229, w2266=823`) and `results/tests/selftest_t8_20261226_212508.json` (`Compton hit not counted at cutoff` FAIL, `ok: true`) |
| 7 | `tests/harness.ts:100-104,1327-1370,1504-1565`, `tests/checks.py:620-690`, `tests/run.py:1630-1690,2668-2740`: browser draws fresh `randomRunNumber()` via `crypto.getRandomValues` per `run()`, direct start, `job_time`, and Test 22 case; returns `requested_run_number`; 9.2 checks against it | `results/tests/selftest_tmeta_20261226_212508.json` (`requested_run_number` mismatch/missing FAIL, `ok: true`) + `results/tests/stub_t17_20261226_211401.json` / `stub_t22_20261226_211401.json` (live browser draws PASS) |
| 8 | `tests/harness.ts:151-177,204-228,880-1285,1287-1315,1504-1580`, `tests/run.py:911-935,1235-1248`: wrapped harness buffers/pipelines/submits (small tests, direct 15 b)/c), readbacks, `job_time`, Test 22 filler) in 3 error scopes and checked `isDeviceLost` after every `mapAsync` | `results/tests/stub_harness_mutants_20261226_211401.json` (`harness submit with out-of-bounds copy caught by error scopes` FAIL with validation error, `ok: true`) + `results/tests/selftest_tmeta_20261226_212508.json` (`scopeError`/`deviceLost` FAIL, `ok: true`) |
| 9 | `tests/harness.ts:1748-1815`, `tests/checks.py:775-852`, `tests/run.py:1722-1780`: `job_time` reads back buffers after timing, sends full result/record/`counters_text`/meta; `judge_job_time_result` enforces 1 exact job of `photons_per_job`, settings, shader hash, `<=0.5s`, `counters_text`, and 9.2 | `results/tests/selftest_tjob_time_20261226_212508.json` (`5/5` checks: right PASS; two half-size jobs, `>0.5s`, broken 9.2, `counters_text` mismatch all FAIL) + throwaway `big` with two half-size jobs (`rc=1`, `big_job_time=FAIL`) |
| 10 | `tests/harness.ts:231-355`, `tests/checks.py:620-765`, `tests/stub/engine.ts`: record full `settings` and full `(x, y, z)` dispatch list per job; `verify_engine_run_meta` checks every job's `first_photon`, `job_photons`, single dispatch with `y==1, z==1`, and all planned settings | `results/tests/stub_t17_20261226_211401.json` (`wrong workgroups y dimension` and `wrong settings in later job` both FAIL, `ok: true`) + `results/tests/selftest_tmeta_20261226_212508.json` (all job-dispatch/settings mutants FAIL, `ok: true`) |
| 11 | `tests/checks.py:860-925,1470-1505,1560-1660`: replaced numpy `uint64` sums with unbounded Python `int` sums across 9.2, 15 b), 16 b), and 16 c) | `results/tests/selftest_t14_20261226_212508.json`, `selftest_t15b_20261226_212508.json`, `selftest_t16b_20261226_212508.json`, `selftest_t16c_20261226_212508.json` (2^64-wrap mutants all FAIL, `ok: true`) |
| 12 | `tests/checks.py:486-515`: token-boundary matching `(?<![A-Za-z0-9_.])` for `check` calls in `check_engine_wgsl_checks` | `results/tests/selftest_t15_static_20261226_212508.json` (`precheck(...)` fake call FAIL, `ok: true`) |
| 13 | `tests/checks.py:296-415`: string-aware `_strip_ts_comments` (double, single, template strings incl. `${...}`) and `_strip_py_comments` (single, double, triple quotes) so `//`/`/*`/`#` inside strings do not hide code while strings remain scanned for numbers | `results/tests/selftest_tconstants_20261226_212508.json` (`19/19` checks: TS double/single/template string + Python `#` in string hiding a banned number all FAIL, `ok: true`) |
| 14 | `tests/wrong_versions.py:1110-1575`, `tests/run.py:1128-1174`: `run_all_selftests()` returns per-group `group_meta` with real `seed` and `inputs`; `cmd_selftest` writes them to every `selftest_t*.json` | `results/tests/selftest_t1_20261226_212508.json` (`seed: 1922104638`, `inputs.t1_secret_seed: 1922104638`), `results/tests/selftest_t8_20261226_212508.json` (`seed: 4123456`, `inputs.secret8: 4123456`) |
| 15 | `tests/checks.py:953-982,1278-1315`: `check_test3_summary` requires exact 8 named `worst` keys (all finite, within limits); `check_test10_summary` requires exact 4 distinct energies `[511, 200, 60, 20]` once each | `results/tests/selftest_t3_20261226_212508.json` (`missing div_ulp metric`, `unknown metric` FAIL) and `results/tests/selftest_t10_20261226_212508.json` (`only 511 keV`, `duplicate 511 keV` FAIL) |
| 16 | `tests/checks.py:163-179`, `tests/run.py:100-175,1180-1325`: canonical `STUB_*` expected case-name tuples enforced via `verify_expected_case_names` (missing/duplicate/unknown → FAIL) | `results/tests/selftest_tmeta_20261226_212508.json` (`missing`, `duplicate`, `unknown` case name all FAIL) + `results/tests/stub_*_20261226_211401.json` (`name_errors: []`, `63/63` mutants FAIL) |
| 17 | `tests/checks.py:1111-1165`: check all float words (`1..7`, `10..13`) finite and words `10..13 == 0` when `word 9 != 1` on all rows before any exclusion mask | `results/tests/selftest_t8_20261226_212508.json` (`NaN in word 10 of non-scattered photon`, `nonzero word 10 on non-scattered photon` both FAIL, `ok: true`) |
| 18 | `tests/reference.py:529,758,863,967,1033,1140`, `tests/checks.py:1111-1210`: `simulate(..., record_step1_debug=True)` returns full 64-bit `start`, `path1`, `place1`, `cos1`, `dir1`; `check_test8_record` compares against 64-bit fields | `results/tests/selftest_t8_20261226_212508.json` (`RIGHT reference` PASS; `uses 64-bit expectation not float32 record` FAIL, `ok: true`) |
| 19 | `tests/checks.py:1249-1276`, `tests/harness.ts:620-690`, `tests/run.py:855-880`: exact 64-bit `kn_cdf_edges` via `scipy.integrate.quad` + `brentq`, shared by `checks.py` and sent in `plan.t10_edges` to `harness.ts` | `results/tests/selftest_t10_20261226_212508.json` (`8/8` checks, `0` slipped) + `results/tests/stub_t10_20261226_211401.json` (`chi2=58.52`, PASS) + `stub_t10_mutants_20261226_211401.json` (`4/4` FAIL) |
| 20 | `tests/checks.py:1395-1405`, `tests/harness.ts:760-780`: exclude only exact poles `|cos| == 1` (changed `< 0.999999` to `< 1.0`) | `results/tests/selftest_t11a_20261226_212508.json` (`cos=0.9999995` mutant FAIL, `ok: true`) + `results/tests/stub_t11a_20261226_211401.json` (PASS, `chi2=53.62`) + `stub_t11a_mutants_20261226_211401.json` (`6/6` FAIL) |
| 21 | `tests/checks.py:1603-1660`: `check_test16c_point` now also enforces `pe+cutoff == sum(first_hits)`, `left == no_hit`, `slice[k] == first_hits[k] * 125_829_120`, and non-17 picture bins == 0 | `results/tests/selftest_t16c_20261226_212508.json` (`6/6` checks: right PASS, moved first hit & ending mismatches FAIL, `ok: true`) |
| 22 | `tests/harness.ts:1352,1726`, `tests/stub/engine.ts`: Test 22 `face_15_dir_001` uses `face: [15, 0, 0]`, `direction: [0, 0, 1]` and its mutant skips this refusal | `results/tests/stub_t22_20261226_211401.json` (`face_15_dir_001` refused=true on right; `missing face_15_dir_001 refusal` FAIL, `ok: true`) |
| 23 | `tests/harness.ts:1380-1410,1733`, `tests/stub/engine.ts`: only catch throws/rejections from `runFn()` itself; added mutant where `run()` resolves without buffers | `results/tests/stub_t22_20261226_211401.json` (`run() resolves without buffers` FAIL, `energy_9: refused=False`, `ok: true`) |
| 24 | `tests/TESTS.csv:26`: changed `chi2 p<1e-6` to `chi2 p>1e-6` (only change in `TESTS.csv`) | `results/tests/selftest_t18_20261226_212508.json` (right PASS `chi2=23.62`, wrong FAIL `chi2=853911.75`) |
| 26 | `tests/run.py:1825-1840`: `_run_engine_suite` checks `t3_passed` from `_run_small_suite` and immediately returns `1` before starting any engine run | Throwaway `quick` with Test 3 `log` limit set to `0` → `rc=1`, `small_t3=FAIL`, `0` engine runs started |
| 27 | `tests/run.py:320-346,2770-2960,3085-3110`: atomic non-overwriting `_save_text_exclusive`/`_save_json_exclusive` (write hidden temp file, `fsync`, publish via `os.link`) used for every file written by `b1` and `hidden` | Throwaway `b1` stopped during run 3 write, then resumed → `rc=0`, runs `0..2` SHA-256 unchanged, runs `3..9` completed cleanly |
| 28 | `tests/checks.py:114-141`, `tests/wrong_versions.py:610-690`: shared `T15A_BITS` (25 values) and `expected_t15a_counts` (`[22, 18, 6, 21, 2, 17, 21, 23, 2]`); 15 a) selftest exercises all 9 real checks with wrong versions for every word | `results/tests/selftest_t15a_20261226_212508.json` (`14/14` checks: right PASS `[22, 18, 6, 21, 2, 17, 21, 23, 2]`, all 9 word mutants + NaN/Inf/strict-boundary FAIL, `ok: true`) + `stub_t15a_20261226_211401.json` (PASS) |
| 29 | `tests/harness.ts:1504-1565`, `tests/checks.py:620-690`: direct starts (`skip_run_wrapper`) go through `wrapDevice` so shaders, uniforms, and dispatches are observed by the same recorder as `run()` | `results/tests/selftest_tmeta_20261226_212508.json` (direct-start wrong shader/dispatch/settings mutants FAIL, `ok: true`) |
| 30 | `tests/b1_statistics.py:478-496,675-697`: `welch_log_ci` returns per-side `se_a`/`se_b`; `compare_b1` records `engine_slice_noise`, `g4_slice_noise`, `max_engine_slice_noise`, `max_g4_slice_noise`, and `>0.12%` warning lists in comparison diagnostics only | `results/tests/selftest_summary_20261226_212508.json` (`per_side_noise_warning_0_12pct`, `ok: true`, `pass=True eng_warn=[29] g4_warn=[]`) + throwaway `b1` `comparison_attempt_0.json` verified |
| 31 | `tests/harness.ts:179-192,1550-1580,1780-1805`, `tests/checks.py:181-205`, `tests/run.py:1650-1695,2700-2765`: harness computes all 1,112 counters via `BigInt(high) * 4294967296n + BigInt(low)` as text; Python verifies exact equality against raw words (in `b1`/`hidden` after checking 9.2 from raw words) | `results/tests/selftest_tmeta_20261226_212508.json` (`counters_text` missing/short/off-by-1/int all FAIL, `ok: true`), `selftest_tjob_time_20261226_212508.json` (`counters_text` mismatch FAIL), and live `stub` / throwaway `b1` runs PASS |
| 32 | `tests/harness.ts:1515-1518`, `tests/stub/engine.ts`: removed `COPY_DST` and zero-writes from direct-start `result` and `record` buffers (`STORAGE | COPY_SRC` only) | Live `stub` + throwaway direct-start runs PASS with `STORAGE | COPY_SRC`; `COPY_DST` absent so any write fails WebGPU validation under Point 8 scopes |
| 33 | `tests/device_test.ts:21-37` (only change in file), `tests/harness.ts:1276`: `ulp32(exact)` extracts float64 exponent bits via `DataView` without rounding to float32 first; added Test 3 mutant returning `-(1 + 2^-22)` at `unit` index `3,085,996` (`0x3ebc5ab2`) | `results/tests/stub_t3_20261226_211401.json` (RTX 3050 PASS, `log_unit_ulp_out=3.33 <= 4`) + `results/tests/stub_t3_mutants_20261226_211401.json` (`log at unit 3085996 gives -(1 + 2^-22)` FAIL at `4.42 > 4`, `ok: true`) |
| E1 | `tests/run.py:387-412`, `tests/harness.ts:1644-1662`, `tests/checks.py:143-160`: `_driver_version()` raises on missing/`unknown`; harness requires full 4-part Chrome version from `userAgentData.getHighEntropyValues(['fullVersionList'])` (no fallback); `validate_chrome_version` rejects `x.0.0.0` | `results/tests/selftest_tmeta_20261226_212508.json` (`159.0.0.0`, `unknown` Chrome, `unknown` driver all FAIL, `ok: true`) + `stub` saved `driver: "610.91"`, `chrome: "159.0.8154.113"` |
| E2 | `tests/harness.ts:883`, `tests/run.py:887-900,921`: removed extra `\n` in `prefix = layoutConsts(plan.layout) + plan.functions_wgsl`; `_check_small_shader_hash` checks SHA-256 of every small shader against the files | Live `stub` (`10/10` small shaders PASS hash check) + throwaway E2 test restoring `+ "\n"` in `harness.ts` (`rc=1`, `shader hash mismatch`) |
| E3 | `tests/run.py:2480-2555`: `cmd_page` requires strict int `seed == 2000900`, `photons == 14_000_000`, and latest `test9_counters_*.json` with `status == "PASS"` | Throwaway `page`: wrong seed (`rc=1`), `status == "FAIL"` counter file (`rc=1`), right sanity (`rc=0`) |
| E4 | `tests/run.py:55-82,1466-1510`: `cmd_lock("1")` and `cmd_lock("2")` enforce complete required file sets (11 + 12 extra) and verify all lock-1 entries remain in `LOCK.csv`; refuse with `LOCK.csv` untouched on any gap | Throwaway: `lock 1` (real `engine/` only, 11 entries, no `LOCK.csv` self-entry) + `lock 2` (23 entries) both `rc=0`; 3 negative cases (missing lock-1 file, missing lock-2 file, deleted lock-1 row from `LOCK.csv`) all `rc=1` with `LOCK.csv` unchanged |
| E5 | `tests/run.py:349-369,1128-1174`, `tests/harness.ts:1593-1620`, `tests/wrong_versions.py:1305`: `_emit_and_save` prints exact file text for `selftest` and `stub` (progress lines on `stderr` only); `runDeviceTestWithHashes` records real SHA-256 of all 5 Test 3 shaders (`shader_sha256` + `shader_hashes`) | `selftest` stdout byte-for-byte `==` saved JSON files (`98,640 == 98,640`), `stub` stdout `==` saved JSON files (`33,150 == 33,150`); `results/tests/stub_t3_20261226_211401.json` has 64-hex `shader_sha256` and 5 `shader_hashes` |
| E6 | `tests/run.py:2977-3040`: `cmd_hidden` enforces `50 <= energy <= 511`, `1 <= width <= 28`, `1000 <= photons <= 400_000_000` (without printing any number) and verifies a passed B1 comparison exists for `<tag>` in `results/b1/` | Throwaway `hidden`: unpassed tag (`rc=1`), energy `40` (`rc=1`), width `29` (`rc=1`), zero numbers printed |
| F | `tests/b1_statistics.py:792`, `tests/run.py`: removed unused `tmp_dir` parameter of `run_selftest()`, `_expected_jobs_for_spec`, `_write_result_file`, and unused aliases; audited all `tests/` Python & TS files for unused symbols | `tsc -p . --noUnusedLocals --noUnusedParameters --noEmit` (`0` errors) and AST unused-symbol audit (`0` unused across `tests/*.py`) |

## 2026-12-27 00:18 · Step 2, try 2 · check by Claude in the planning chat

Read from the saved files. Nothing was run again.

| What | Found |
|---|---|
| `selftest` | 267 checks, all right: 39 right versions pass, 228 wrong versions fail. All 204 checks of the last run are still there |
| `stub` | 63 of 63 wrong versions fail. All of the last run are still there |
| Limits | none changed. The new list of test 3 limits in `tests/checks.py` has the same numbers as `tests/device_test.ts` |
| Files | only `tests/`, new files in `results/tests/`, `LOG.md` and `AI_MISTAKES.md`. No older result file changed, no older log line changed |

- Not checked: the 15 throwaway cases (their files are deleted), and whether each of the 32 fixes is right. Astra checks the fixes.
- **Still open, for Sabian:** if the card is lost, or there's an uncaptured error, and the filler `0xDEADBEEF` is still there, the tests now say `NOT FINISHED`. Section 9.2 counts filler as a broken rule, section 11.1 says to run `b1` again after a lost card. The prompt proposed this, his answer isn't written down yet.

## 2026-12-27 00:57 · Step 2, try 2 · checker, second check · GPT-6, effort unknown
- Prompt: step-02_v5
- Result: FAIL
- Checked 7f294ac, clean at entry, descendant of e7bf589. `git diff --stat 97e5cce HEAD -- tests engine` printed nothing. Read the 328c298..97e5cce tests diff and surrounding paths. No engine or test changes. Hold step 3.
- Sabian confirmed on 27 Dec in this chat that filler with loss or a WebGPU error means incomplete. Planning chat will update the methodology and log. A complete result still has to pass §9.2 first.
- Commands under `~/.local/bin/micromamba run -n webdose`, shortened from stdout, stderr and result files.

| What | Measured | Limit | Evidence |
|---|---|---|---|
| Differences | 12 | 0 | Findings below, 9 partial fixes plus 3 new |
| tsc -p . | no output, exit 0 | exit 0 | terminal |
| python tests/run.py selftest | selftest: 267 version checks, slipped=0, b1_stats_wrong=0 -> PASS, exit 0 | 0 escapes and 0 wrong statistics | results/tests/selftest_summary_20261227_005007.json and 31 group files. 39 expected passes, 228 expected failures, 14 statistics cases correct |
| python tests/run.py stub | 10 small PASS, 27 right refusal cases passed, 2 job controls passed, 63/63 wrong versions FAIL, exit 0 | all, 0 escapes | 19 results/tests/stub_*_20261227_005102.json and 005103 files. Every file disclaims an engine pass |
| GPU log, energy log, division, inverse sqrt | 3.33, 1.87, 1.96, 1.33 ULP | 4, 4, 2.5, 2 | stub_t3_20261227_005102.json |

Chrome 159.0.8154.113, nvidia ampere, driver 610.91. AC online. Sampled harness windows Normal and IsOffscreen=False at 00:51:12. Compared multisets of test, name and expected result with 20261226_081401 and 081538. All 204 selftest cases and all 58 previous GPU wrong versions retained. No existing limit loosened or planned seed replaced in this diff. Saved JSON contents matched stdout (98640 and 33150 bytes respectively). These are checks on the tests only.

### Previous findings

R, C, B, H, P, W and D refer to tests/run.py, checks.py, b1_statistics.py, harness.ts, reference.py, wrong_versions.py and device_test.ts respectively. Lines are for the reviewed commit. S and G refer to this check's selftest and stub result files. The two approved exceptions stay. Each half fix counts once in its own section.

| # | Status | Evidence |
|---|---|---|
|1|half fixed|R2856–60,2923–61. Sequential repeat refused. See interrupted comparison below.|
|2|half fixed|H1564–88,1839–81 R2685–2776. See complete, incomplete and missing request evidence below.|
|3|fixed|B93–144,619–45. In synthetic arrays an extra 0.0000001 in energy, cutoff or mass with invalid slices returned only the matching metadata error. S also rejected unequal hidden width.|
|4|half fixed|B233–37,399–406 R2885,2936. Saved shader and built JS mismatches refused. Saved commit unchecked.|
|5|fixed|B339–51,421–34. Multiplying one saved value by 1.012 with unchanged counts failed before statistics. Equality uses integer counts / 4194304 even without expected seeds.|
|6|fixed|P963–67,1041–43. Read increment before scatter and all four exits. S15b counts 1229 Compton including 823 rejected at 2266. S8 catches omission at cutoff.|
|7|fixed|H100–104,1378,1473–77,1501–05,1565,1780 R1632 C641–48. Per-call browser draws including 26 refusal calls, direct starts, timing and reversed jobs. S meta rejects missing and changed request.|
|8|half fixed|H151–225,1287–1308,1505–56. Direct dispatch and both copies now scoped, map loss checked. G harness caught 32 bytes into 16. Test 3 remains outside.|
|9|fixed|H1778–1819 C775–825 R1735–90. S job_time rejects two halves, 0.51 s, bad finished and text mismatch. Live split below.|
|10|half fixed|H280–333,386–91 C667–762. G17 rejects later width change in a full write and y=2. S meta rejects z=2 and two dispatches. Partial write and missing fields below.|
|11|fixed|C852–869,1495–1502,1571–1620. S14 two extra 2^63 cells fail, as do S15b and S16b/c variants. Python integer sums preserve the extra 18446744073709551616.|
|12|half fixed|C475–493. precheck and _check fail, but πcheck and écheck pass.|
|13|half fixed|C296–354,507–516. Plain quoted URL followed by 98765 flagged. Regex variant below. S constants also covers Python and template quotes.|
|14|half fixed|W269–79,1130,1189–1204 R1159–74. Actual inputs saved for both secret groups. S1 seed 3113166507, S8 still fixed at 4123456.|
|15|fixed|C953–82,1278–1314. Single unrelated test 3 metric rejected, also missing and extra metrics. S10 rejects only 511 and duplicated 511.|
|16|half fixed|R1208–1344 C163–79. Passing empty lists to the actual name check yielded 11, 8 and 28 missing cases for 3, 17 and 22. S also rejects duplicate and unknown names.|
|17|fixed|C1117–40. Replayed seed 4123456 with photon 12 word 10 and separately 13 set to NaN. Both failed finiteness and no-scatter zeros. S also caught finite nonzero.|
|18|fixed|P758–61,863–66,1033–37,1143–49 C1145–1195. All five floating expectations now use double arrays. Half a float32 step at 16 is 2^-20. S8 shifted reference probe failed as required.|
|19|fixed|C1249–76 R863–74 H641–714. Independent inversion below, shared edges and unchanged 4 million per energy.|
|20|fixed|C1397 H815. Read both masks. 1−2^-23 is included, ±1 excluded. S11a biased near-pole azimuth fails and uniform passes.|
|21|fixed|C1603–24. S16c moved one first hit, violating two slices by 125829120 each. Both ending mutations and wrong picture bin fail.|
|22|fixed|H1352,1726 tests/stub/engine.ts:158. Read (15,0,0) along +z. G22 refuses the edge and catches the omitted refusal.|
|23|fixed|H1380–95,1733 tests/stub/engine.ts:81. G22 catches empty resolution. Cleanup exceptions no longer become refusals.|
|24|fixed|tests/TESTS.csv:26 C1781–89. Upper tail decreases, statistic below critical means p above 10^-6. S18 wrong distance fails.|
|25|approved exception|C1212–45 W1313–20. S9 still checks all three. 0.0055 × 0.055821 × 14M = 4298.217, already above 100. §9.4 allows coupling.|
|26|fixed|R1827–39. Zero log limit in copy stopped quick at test 3, before engine mode.|
|27|fixed|R320–40,2794. Interruption before link and resume below. Final names appear only after flush and fsync. Same writer for hidden.|
|28|fixed|C114–141 W526–575 H1124–1151. Recalculation below. S15a rejects all nine individual changes, NaN, infinity, strict bounds and dead counter.|
|29|fixed|H1505–62 C600–606,649–711. Read direct path through recorder. 20000/64 rounds up to 313. S meta rejects direct wrong shader and y. Shared recorder limits under 10.|
|30|fixed|B457–82,675–698. sqrt(sample log variance / 10) per side. S warns only on engine index 29. My reversed synthetic probe warned only on reference index 29. Two 0.07% sides combine to 0.098995% without warning.|
|31|fixed|H179–86,1570–81 C181–93 R1893–1903,2765–71. 1 × 4294967296 + 0 = 4294967296. S meta verifies larger values and rejects absent, short, numeric or off-by-one text. Live synthetic runs exercise all 1112.|
|32|fixed|H1510–16 tests/stub/engine.ts:242–49. Read direct and stub flags. Two extra writes gone, both fresh buffers STORAGE plus COPY_SRC only.|
|33|fixed|D19–28 H1276. Independent calculation and compiled function agree below. G3 mutant fails at 4.42 ULP.|
|34|approved exception|R2563–70,2902–11. Synthetic interrupted run reports missing indices and error kind without dose. §11.4 permits this.|
|E1|fixed|R387–402 H1644–62 C143–60. S rejects 159.0.0.0 and unknown versions. G reports full versions.|
|E2|fixed|H883 R487–90,887–900. My test 2 SHA-256 matched with direct concatenation and failed with one extra LF. Nine file-based shaders and separate device math.|
|E3|fixed|R2481–2547. Wrong seed, halved photons and failed reference refused. See separate §7.5 format issue.|
|E4|half fixed|R491–517,1466–1510. All required missing cases refused. Replacing a hash still works.|
|E5|half fixed|R349–69,1159–74,1382–1407 H1593–1610. Stdout matched saved files and right test 3 has five hashes. Mutant files use control hashes.|
|E6|fixed|R2975–3026. Missing pass and four out-of-range calls refused. Inclusive bounds read.|

### Independent throwaway cases

Separate git init, local locks and tags under build/, with a synthetic engine, empty compute work and generated reference files. No real results copied. Ran the command handlers and observed Chrome plans, callbacks and comparison calls. Deleted both copies. The fault injections were confined to those copies.

| Case | Observed |
|---|---|
|1 completed B1 then repeat|Synthetic pass, exit 0. Repeat exit 1, unchanged SHA-256, no run or comparison call.|
|2 B1 wrong seed plus uncaptured event on 3, repeat|FAIL twice, exit 1 twice, failed.json and only 0–2 saved. No second browser launch.|
|2 hidden wrong seed plus event|FAIL, exit 1, failed.json, only 0–2 saved.|
|2 correct §9.2 plus event on 3|NOT FINISHED, uncaptured_error, missing 3–9, exit 1, no failed.json or run 3.|
|2 device destroyed on 3|NOT FINISHED, device_lost, missing 3–9, exit 1, no marker.|
|2 filler variants|With event, NOT FINISHED 3–9 without marker. Alone FAIL with marker. Both exit 1.|
|4 ten saved with wrong hash|Run 5 shader_hash_mismatch, FAIL exit 1, no intervals or comparison file.|
|9 big|Two jobs of 100000. job count 2 != 1, exit 1 even though 0.0497 s and §9.2 OK.|
|26 quick|Only small mode launched. LOG_ULP_LIMIT=0 in copy, test 3 FAIL at 3.33 and quick_t3_abort FAIL, exit 1.|
|27 write interrupted|Raised after 11687 of 23374 bytes of run 3. NOT FINISHED 3–9, exit 1. Restart plan exactly 3–9, exit 0. Hashes and modification times of 0–2 unchanged.|
|page|Seed 2000901, 7M photons and FAIL counter reference separately returned FAIL 1. Valid control PASS 0.|
|lock 1 then 2|Original engine folder. Both 0. Independently matched paths and SHA-256 for 11 then 23 entries, no self-entry.|
|missing required file at each lock and missing CSV row at lock 2|Missing TESTS.csv, missing t01_philox.wgsl, missing wrong_versions.py row. Each 1, CSV unchanged or still absent.|
|hidden refusals|Unpassed tag, energies 40 and 511.01, widths 29 and 0.99 each exit 1. No argument values printed.|

### Differences with sections 7, 9 and 11

| # | File and line | Methodology, exact words | What the code does | Changes the dose? | Checked or suspected | Smallest fix |
|---|---|---|---|---|---|---|
|1|R2923–2963|11.4 “Every comparison of our slice doses with Geant4's. The test program writes each one down.”|Existence checks precede analysis, exclusive publication follows it.|Attempt accounting|checked. Injected interruption at comparison publication after 31 intervals, then retried. Two calculations, one saved comparison. Two callers also have no reservation.|Reserve a durable attempt record exclusively before calculation and stop on unresolved reservations.|
|2|R2721–28|11.1 “One check of 9.2 fails: the whole attempt has failed.”|Missing requested run number exits before independently decidable checks on complete buffers.|Attempt verdict|checked. Wrong seed in run 3 plus missing request metadata returned resumable despite a known seed mismatch.|Evaluate every available invariant and persist definite violations before handling missing request evidence.|
|4|B233–237,399–406 R2847–54,2928–39|11.1 “only from committed code”|Validates two hashes but accepts an invented saved commit.|Provenance, potentially mixes inputs|checked. One of ten saved commits replaced with 64 c characters (git verification exit 128) still reached comparison. The hashes cover JS and shader, not table, tests or inputs.|Resolve each saved commit and compare required paths to the tag, allowing log-only commits.|
|8|D100–145,149–188,195–236 H1593–1601|7.5 “three error scopes (validation, out-of-memory, internal) around buffers, pipelines and every submit” and “checks after `mapAsync` that the device wasn't lost”|Device math uses the proxy without scopes or local loss checks.|Can invalidate card qualification|checked by source count. Three submit sites, four map calls, zero scope pushes and zero device.lost in D. H just records shaders here. The final harness check is later.|Scope these operations and verify loss after mapping inside the shared device test.|
|10|H280–333 C676–702,732–750|9.1 “Before any dose is looked at, the program compares energy, beam, face, direction, cutoff and photon number of the run with the plan.” and “a check that can't run is a FAIL”|Only complete 64-byte writes update the recorded settings. Missing evidence can also pass.|Yes, wrong beam|checked. Compiled wrapper with a byte-backed mock queue, five jobs of 200000. Writing one float at byte 24 after the final settings block made the actual width 8, recorded 10, zero errors. Removing gap or unused from last job also gave zero errors.|Track byte updates to the bound uniform or refuse unsupported writes. Require all checked fields and consistent dispatch evidence.|
|12|C472–494|9.1 “each of the nine calls of `check` from 7.4 is there exactly once, spaces aside.”|The identifier boundary is ASCII only.|Missing guard may pass|checked. Replaced only the ninth call with πcheck or écheck. Both gave nine matches with only eight true calls.|Recognize WGSL identifier continuations including Unicode.|
|13|C296–354,507–516|9.1 “A number in the code of `engine/` that isn't in `constants.csv` or `layout.json` is a FAIL.”|A quote in a regex changes string state.|Can hide a dose constant|checked. `const r = /"/; const u = "http://localhost"; const x = 98765;` returned [] with only 0,1,2 allowed. Removing the regex exposed 98765.|Use TypeScript tokenization with regex context.|
|14|W1188–1204 R1159–74,1663–75|9.1 “Secret seeds: `run.py` draws one from 4,000,000 to 4,294,967,295 at test time and saves it in the result file.”|Selftest 8 records a fixed literal even though the engine suite draws one.|Coverage only|checked. W assigns 4123456 with zero draws, same as previous review and this S8. All three beams share it.|Draw once per selftest group and save it. Keep the same draw across that group's mutants.|
|16|R1208–1334|9.1 “A missing test, a skipped test, an empty file, a NaN, or a check that can't run is a FAIL”|Names alone can satisfy the mutant inventory. An empty result becomes the expected failure.|False suite pass|checked by isolating cmd_stub aggregation with a passing control. Empty groups refused. With all names present but empty small mutant results and no test 3 worst values, exit 0.|Require evidence of execution and failure on the intended condition separately from invalid or missing output.|
|35|R2501–2538|7.5 “1,112 numbers as text”|page coerces the values with int and str.|Format and precision risk|checked. 1112 JSON numbers against 1112 reference strings gave PASS just like the text control.|Require decimal strings before conversion.|
|36|B181–190,419–433|11.1 “the slice counts of any two runs differ” and “the exact counts as text”|Duplicate keys compare spellings, numeric inputs accepted too.|Can admit repeated data|checked. Two equal synthetic vectors with 30 leading zeros added, one per string in the second vector, returned zero errors. Their integer difference sums to zero.|Require text and compare tuples of parsed integers.|
|37|R932–945 H1593–1610|9.1 “No job, or a shader whose hash doesn't fit the committed files: FAIL.”|Test 3 verifies hash format and list length only.|Can accept a different device test|checked. Substituted the same 64 a characters for all five hashes and the combined hash. With metrics on the limits the result passed.|Compare observed hashes with the five committed sources.|
### Three questions and independent calculations

- C680,738,748. Missing gap and unused lose the only evidence for those settings on later jobs, counted under 10. Dropping dispatches also passes. H322–330 derives x/y/z only for a single dispatch, so intact scalar fields retain the single-dispatch evidence. A conflicting y=2 in the list went unnoticed. Require consistency, no separate point for redundant data.
- C296. The regex example is a real difference, 13. S constants lists page.ts:640 without failing it. R2087 passes the list on for step 8.
- D4–11,279–339,360,377 and C94–103,953–982 agree. Both use strict greater-than for failure, including exp error divided by 3 + 2 times absolute x. All eight Python metrics together exactly at their limits passed. Raising each separately by one float64 step failed eight of eight.
- Test 10. Integrated the §7.3 cosine density with 48-point Gauss–Legendre quadrature and inverted cumulative mass by 60 bisections, independent of quad and brentq. Across 50 bins per energy, maximum edge deviations at 511, 200, 60, 20 keV were 4.25e-15, 3.24e-15, 1.06e-15, 1.59e-15 or less. Worst expected population error over all 200 bins was below 7.89e-9 photon relative to 4000000/50 = 80000.
- Test 15a. Independently unpacked 25 bit patterns with struct, compared to rounded inclusive bounds and counted integer failures and zeros. Words 0–8 gave [22,18,6,21,2,17,21,23,2]. Exact extra boundary checks add zero. S and G agree.
- Test 3. Independent frexp exponent minus 24 and compiled ulp32 both gave 2^-24, 2^-23, 2^-23, 2^-22 immediately below and at 1 and 2 respectively. The planted log at unit 3085996 is 4.4172764234 ULP away.

### Outside sections 7, 9 and 11

| # | File and line | Methodology, exact words | Evidence and effect | Smallest fix |
|---|---|---|---|---|
|E4|R1480–1509|10 “first checks that every file of the first lock still fits”|checked. After tests-locked, appended LF to TESTS.csv and replaced its working CSV hash. Normal lock 2 returned 0 with 23 entries. Can change the locked tests.|Compare the first lock against its tag on normal promotion, preserving the authorized re-lock flow.|
|E5|R1343,1382–1407 H1276–84|10 “one file per test to `results/tests/`: test, seed, numbers, limits, PASS or FAIL, commit, shader hash, card, driver, Chrome version.”|checked. G3 right and mutant files both use 48d17154… despite changed shader and 3.33 vs 4.42 ULP. Traceability only.|Record each actual variant hash and label the control hash.|
|E7|R1775,2149–54,2214–28|10 “the same test with the seed and inputs from that file”|checked. again with big_t14_job_time from the split case and seed 2000900 raised Unsupported run id. Cannot replay this new result.|Route 14_job_time to the timing handler with saved settings.|

### Not caught, for Sabian

The first review's sampling limitations still apply. Identical results across job sizes cannot prove the physics right. The first thousand records cannot cover later photons. Only the selected ten reference files were used even with an extra synthetic run_49 present. It never entered the comparison.

### Not checked

No real engine or real B1 or hidden data, driver cache clearing, continuous foreground visibility or physical power loss. Tested interruption with injected I/O exceptions. The partial uniform write used the compiled proxy and a mock queue. The omitted request field and incomplete mutant payloads were injected at the receiver. No full step 8 audit.

- Files changed: LOG.md, AI_MISTAKES.md and 51 new result files described above. No real tags or locks.
- Failed on the way: WSL quoting and option errors in scratch launches, omitted cutoff in a synthetic preflight, and two invalid initial interruption triggers. “interrupt” matched “err” and the comparison trigger compared relative and absolute paths. Corrected and verified both in a fresh copy. P841 warned on a zero denominator in the deliberately wrong test 18 model because NumPy evaluates the unused branch. No failed project command or reseeding.
- Questions: none. Sabian confirmed the crash rule.
- Time: 26 min · Usage: before used unknown, remaining unknown, after used unknown, remaining unknown, cost unknown
- Next: Sabian pushes. Orchestrator prepares the tester fix before another checker review. No first lock.

Differences left: 12

## 2026-12-27 02:34 · Step 2, try 3 · tester, Gemini Neon, high
- Prompt: `step-02_v6`
- Result: PASS
- Numbers:

| What | Measured | Limit | Result file |
|---|---|---|---|
| Wrong versions passing `selftest` (9.4 + added) | 0 / 334 checks | 0 | `results/tests/selftest_summary_20261227_023310.json` |
| `b1_statistics.py` wrong answers (11.2) | 0 / 24 cases | 0 | `results/tests/selftest_summary_20261227_023310.json` |
| Wrong versions passing `stub` on `nvidia` (Ampere, driver `610.91`, Chrome `159.0.8154.113`) | 0 / 73 wrong versions (all 73 failed on intended condition) | 0 | `results/tests/stub_t2_mutants_20261227_021556.json`, `stub_t3_mutants_20261227_021556.json`, `stub_t6_mutants_20261227_021556.json`, `stub_t7_mutants_20261227_021556.json`, `stub_t10_mutants_20261227_021556.json`, `stub_t11a_mutants_20261227_021556.json`, `stub_harness_mutants_20261227_021556.json`, `stub_t17_20261227_021556.json`, `stub_t22_20261227_021556.json` |
| Test 3 worst right-GPU metric (`log_unit_ulp_out`) | `3.33` ULP (`div_ulp=1.96`, `log_energy_ulp=1.87`, `invsqrt_ulp=1.33`, `exp_ulp_ratio=0.609`, `cos_abs=3.98e-7`, `sin_abs=3.45e-7`, `log_unit_abs_mid=1.74e-7`) | `<= 4.0` ULP (all 8 metrics within limit) | `results/tests/stub_t3_20261227_021556.json` |
| Test 1, 2, 4, 5, 6, 7, 10, 11a, 15a, 22 right (stub, NOT an engine pass) | All PASS (T7 `chi2=114.86<180.8`, T10 `chi2=58.52<111.1`, T11a `chi2=53.62<89.9`, T22 27/27 refused) | Section 9.3 limits | `results/tests/stub_t*_20261227_021556.json` |
| Point 14 Test 8 20-seed check | 20/20 PASS (right passed, 23/23 wrong versions failed on every drawn seed) | 0 slipped | Scratch run (table below) |
| TypeScript compile (`tsc -p .`) | 0 errors | 0 errors | stdout/exit `0` |

- Point-by-point summary (all 16 points: rule, change, checker example + own attack vectors, proof):

| Point | Rule (own words) | What changed (file and line) | Checker example + >=2 own attack vectors | Proof (result file or shortened output) |
|---|---|---|---|---|
| 1 | Every B1 comparison attempt must leave an exclusive start reservation in `results/b1/` after pre-checks pass and before the first Welch interval, with no doses; an unresolved reservation refuses future `b1` runs without comparing, running, or modifying files. `b1` only (not `hidden`). | `tests/b1_statistics.py:623,671-672` (`on_before_intervals` hook); `tests/run.py:3064-3165` (exclusive `O_CREAT|O_EXCL` `comparison_started_attempt_<n>.json`, refusal if present without `comparison_attempt_<n>.json`). | Checker: crash after intervals before saving comparison, then rerun `b1`; simultaneous double `b1` launch. Own: (1) pre-check failure must NOT invoke `on_before_intervals` (`b1_statistics.py:992-996`); (2) verified reservation JSON contains only `attempt`, `tag`, `commit`, `date` (no dose keys); (3) verified second `b1` makes 0 comparison calls and changes 0 files. | Throwaway rows 2–4 below (`start_exists=True comp_exists=False rows=[31]`; `rc=1 cmp_calls=0 files_unchanged=True`; `rcs=[1, 0]`); `selftest_summary_20261227_023310.json` (`on_before_intervals_order: PASS`). |
| 2 | In `b1` and `hidden`, `on_save_run` must evaluate every checkable §9.2 rule first; any broken rule fails the attempt (`failed.json`), while missing prerequisites with no broken §9.2 rule return `NOT FINISHED` without saving or writing `failed.json`. Filler + GPU/lost error remains `NOT FINISHED` (Sabian, 27 Dec). | `tests/checks.py:1304-1430` (`decode_result_only_b64`, `decode_record_b64`, `check_run_invariants` flags `check_run_number`/`check_filler`); `tests/run.py:2804-2960` (`on_save_run` checks checkable §9.2 first, then missing prerequisites). | Checker: wrong seed + missing `requested_run_number` (`b1` + `hidden`); valid run + missing `requested_run_number`; wrong seed + missing record. Own: (1) valid result + missing record -> `NOT FINISHED`; (2) valid result + missing `fillerFound` -> `NOT FINISHED`; (3) filler + `deviceLost` -> `NOT FINISHED` vs filler alone (even without record) -> `failed.json`. | Throwaway rows 11–18 below (every case matched expected `FAIL`/`failed.json` or `NOT FINISHED` with 0 Chrome runs on retry after `failed.json`). |
| 4 | Every saved B1/hidden run's `commit` must be hex-only, resolve to one unique commit in this repo, and have zero diff against the attempt's tag on `B1_PATHS` (`b1`) or `engine/` (`hidden`), while allowing log-only commits in between. | `tests/b1_statistics.py:393,412-421,622,654` (`commit_validator`); `tests/run.py:3017-3048,3159,3323` (`_make_commit_validator`). | Checker: made-up commit in `b1` and `hidden`; real commit where `engine/table.bin` differed. Own: (1) non-hex ref `'HEAD'` -> `invalid_commit_hex`; (2) nonexistent 40-hex commit -> `commit_not_found_or_ambiguous`; (3) real commit with `engine/table.bin` diff in `hidden` -> `commit_paths_differ_from_tag`; (4) clean 2-commit log-only split passes. | Throwaway rows 1, 5–10 below; `selftest_summary_20261227_023310.json` (`saved_commit_validator_rejected: PASS`). |
| 36 | All exact counts in B1/hidden runs must be canonical ASCII decimal text (`0` or `[1-9][0-9]*`, no sign/space/underscore/leading zero/Unicode digit), and duplicate-run `slice_counts` comparison compares parsed integers, not raw strings. | `tests/b1_statistics.py:185-193,441-470` (`_parse_count_int`, integer-tuple duplicate check); `tests/checks.py:118-123` (`parse_canonical_uint_str`). | Checker: equal `slice_counts` with leading zeros (`0005`); plain JSON int in `slice_counts`. Own: `00`, `+5`, ` 5`, `1_000`, Unicode digit `٥`, trailing newline `5\n`. | Throwaway rows 11–12 (`b1 pre-comparison failed: engine[1]: missing_or_invalid_slice_counts`); `selftest_tmeta_20261227_023310.json` (8 canonical-text checks, all ok); `selftest_summary_20261227_023310.json` (`b1_statistics` cases). |
| 8 | `device_test.ts` itself must wrap buffer/pipeline setup and every submit in all 3 WebGPU error scopes (`validation`, `out-of-memory`, `internal`) and check `device.lost` after every `mapAsync`, returning `{pass: false, worst}` on any error while keeping its return shape, limits, inputs, seed, and 5 shaders unchanged. | `tests/device_test.ts:101-130,358-490` (`isDeviceLost`, `runInErrorScopes` around setup and every submit, `isDeviceLost` at start, after every `mapAsync`, and at end); `tests/harness.ts:1472-1580` (3 `device_test.ts` error/lost tests in `runStubHarnessScopeMutant`). | Checker: submit validation error inside `device_test.ts`; device lost during `mapAsync` in `device_test.ts`. Own: (1) invalid buffer usage during `device_test.ts` buffer creation caught by error scopes; (2) harness out-of-bounds copy submit error caught; (3) verified all 5 shader SHA-256 hashes in `device_test.ts` remain byte-for-byte identical to `HEAD`. | `results/tests/stub_harness_mutants_20261227_021556.json` (4/4 FAIL as expected, `status: PASS`); `results/tests/stub_t3_20261227_021556.json` (`PASS`). |
| 10 | Harness must prove every job's exact 64-byte settings buffer came from one full 64-byte write at offset 0 into the bound buffer; any partial/offset write, copy/clear/mapping, second uniform buffer, or `dispatchWorkgroupsIndirect` is a FAIL. Python requires `gap`, `unused`, and matching `dispatches` in every job and `actual_settings`. | `tests/harness.ts:231-585,1760-1820` (strict uniform/bindGroup/copy/clear/map/indirect recorder in `wrapDevice` + 7 new `17_stub` attacks); `tests/checks.py:978-1205` (strict `gap`, `unused`, `dispatches`, `recorderError` checks); `tests/stub/engine.ts` (7 uniform/indirect variants). | Checker: 4-byte partial write at offset 24 changing beam width; missing `gap`/`unused` in last job; missing `dispatches` or conflicting `y=2`. Own: (1) non-zero offset write; (2) `copyBufferToBuffer` into uniform; (3) `clearBuffer` on uniform; (4) second uniform buffer; (5) `mappedAtCreation` uniform; (6) `dispatchWorkgroupsIndirect`; (7) missing `gap`/`unused` in `actual_settings`. | `results/tests/stub_t17_20261227_021556.json` (15/15: 2 right PASS, 13 mutants FAIL with exact `recorder_error`/`mismatch`); `results/tests/selftest_tmeta_20261227_023310.json` (6 new `gap`/`unused`/`dispatches` checks, all ok). |
| 37 | Every command running Test 3 must derive the 5 shader SHA-256 hashes and combined hash directly from committed `tests/device_test.ts` in Python and reject any missing, extra, or altered hash. | `tests/checks.py:125-175` (`extract_device_test_shader_hashes`, `check_test3_shader_hashes`); `tests/run.py:834-875` (wired into `_verify_small_results` for `small`/`quick`/`big`/`full`/`again`/`stub`). | Checker: 64-`a` fake hashes for all 5 shaders and combined hash. Own: (1) missing 5th shader hash; (2) extra 6th shader hash; (3) 1 altered shader hash; (4) altered combined hash. | `results/tests/selftest_t3_20261227_023310.json` (all 5 Point 37 checks ok); `results/tests/stub_t3_20261227_021556.json` (committed hash `48d17154...` verified PASS). |
| 38 | Harness must explicitly send `fillerFound` (where filler is used, including Test 5), `deviceLost`, `scopeError`/`scopeErrors`, `uncapturedError`, and `recorderError` on every run/small test/job_time; missing or wrong type is FAIL (`b1`/`hidden` per Point 2). | `tests/harness.ts` (explicit status fields on `t1`/`t4`/`t5`/`t15a`/`t3_right`, engine runs, `job_time`, top-level payload; `t5` now passes `fillerFound`); `tests/checks.py:956-1040` (`check_small_status_fields`, strict checks in `verify_engine_run_meta`, `judge_job_time_result`); `tests/run.py:834-985,2804-2960`. | Checker/audit: omitted `fillerFound` defaulting to `False` via `bool(data.get(...))`; Test 5 dropping `fillerFound`. Own: (1) missing `fillerFound`/`deviceLost`/`scopeError`/`uncapturedError`/`recorderError` in engine run; (2) wrong types (`0`, `'false'`, `False` for `scopeError`); (3) missing `fillerFound`/`deviceLost`/`scopeErrors` in small tests; (4) missing `fillerFound` in `b1`. | `results/tests/selftest_tmeta_20261227_023310.json` (11 Point 38 checks, all ok); Throwaway row 16 (`Error: missing_filler_status`); `results/tests/stub_t5_20261227_021556.json` (`PASS`). |
| 12 | WGSL `check(...)` static counter must respect full WGSL Unicode identifier characters (UAX #31 `XID_Continue`, including combining marks like `e`+U+0301) and `.` member boundary so only standalone `check` counts. | `tests/checks.py:790-810` (`_is_wgsl_ident_continue_or_dot` using `("a" + ch).isidentifier()` + `.`). | Checker: `πcheck(...)` and `écheck(...)`. Own: (1) decomposed `e` + U+0301 `check(...)`; (2) CJK prefix `中check(...)`; (3) member call `obj.check(...)`. | `results/tests/selftest_t15_static_20261227_023310.json` (all 20 checks ok, incl. `pi-check`, `e-acute-check`, `e+U+0301`, `CJK`, `obj.check`). |
| 13 | TypeScript comment stripper in `check_engine_constants` must tokenize regex literals (`/` and quotes inside `[...]`, `\/`, after `return`/`(`/`,`/`=`, inside `${...}`), keep division `/` and `/=` as division, keep comment numbers free, search numbers inside strings/regexes, and fail on doubt/unterminated literals. | `tests/checks.py:392-545` (regex-aware `_strip_ts_comments`, unterminated literal error reporting in TS/WGSL/Py strippers). | Checker: `const r = /"/; const u = "http://localhost"; const x = 98765;`. Own: (1) `/` and quotes inside `[...]`; (2) escaped `\/` + quote; (3) regex after `return`, `(`, `,`, inside `${...}`; (4) unsourced number inside regex literal; (5) unterminated regex fails safely; (6) `/` and `/=` divisions keep trailing comment free. | `results/tests/selftest_tconstants_20261227_023310.json` (10 new Point 13 checks, all ok; 29/29 total). |
| 14 | `selftest` must draw a fresh secret seed in `[4,000,000, 4,294,967,295]` at each start for Test 8, use it for the right reference and all Test 8 wrong versions, save it, and every wrong version must fail independent of seed. | `tests/wrong_versions.py:1256-1385` (`run_t8_selftests` draws `4_000_000 + secrets.randbelow(...)`, finds needed photon indices dynamically). | Checker: fixed seed `4123456` in `selftest`. Own: (1) 20 independent drawn seeds in scratch run (all 20/20 right PASS, 23/23 wrong versions FAIL); (2) verified committed `selftest` saved drawn seed `253731563` (`!= 4123456`). | 20-seed table below; `results/tests/selftest_t8_20261227_023310.json` (`seed=253731563`, 24/24 ok). |
| 16 | Every `stub` wrong version only counts as caught if its result is complete, finite (NaN only where intended), fails on its intended condition, has exact expected Test 22 refusal(s) missing across all 27 cases, and for Test 3 differs from committed hashes in >=1 shader. | `tests/checks.py:2238-2720` (`STUB_T*_MUTANT_SPECS`, `judge_stub_*`); `tests/harness.ts` (full 27-case Test 22 mutants, full Test 17 recorded runs); `tests/run.py:1143-1390`. | Checker: empty small mutant results and empty Test 3 `worst` passing `stub`. Own: (1) Test 3 mutant with unchanged committed hashes; (2) Test 3 mutant failing wrong metric; (3) Test 3 mutant with unexpected NaN; (4) empty T2/T6/T7/T10/T11a mutants; (5) Test 22 mutant with only 1 case or extra unrefused case. | `results/tests/selftest_tmeta_20261227_023310.json` (13 Point 16 checks, all ok); `results/tests/stub_*_20261227_021556.json` (73/73 wrong versions `ok: true`, `judge_errors: []`). |
| 35 | `page` must require all 1,112 entries in `counters` to be canonical ASCII decimal text (same rule as Point 36), rejecting plain numbers and non-canonical text. | `tests/run.py:2602-2655` (`cmd_page` checks `parse_canonical_uint_str` on all 1,112 counters). | Checker: plain JSON integers in `counters` accepted by `page`. Own: (1) 1 plain integer among 1,112; (2) leading-zero string `'0005'` in `counters`; (3) all canonical text passes. | Throwaway rows 19–21 below (`PASS`, `FAIL`, `FAIL`); `selftest_tmeta_20261227_023310.json` (canonical uint checks). |
| E4 | Before `harness-locked` exists, `lock 2` must refuse if no `tests-locked*` tag exists or if `tests/LOCK.csv` differs from the newest `tests-locked*` tag; when `harness-locked` exists, the authorized re-lock flow (`lock 1` -> `lock 2` -> commit -> new tag) stays working. | `tests/run.py:1456-1535` (`_tag_sort_key` + `cmd_lock("2")` checks `tests-locked*` tag when `harness-locked` absent). | Checker: tamper with locked file + update `LOCK.csv` before `lock 2`. Own: (1) `lock 2` with no `tests-locked*` tag refused; (2) clean `lock 1` -> tag `tests-locked` -> `lock 2` succeeds; (3) with `harness-locked`: change test -> `lock 1` -> `lock 2` -> tag `tests-locked-2` accepted by `small`. | Throwaway rows 22–27 below (all 6 lock/re-lock cases passed). |
| E5 | `stub` mutant files must save each mutant's actual `shader_sha256` (and `shader_hashes` for Test 3) while labeling the right shader separately as `control_shader_sha256`. | `tests/harness.ts` (computes and returns actual `shader_sha256`/`shader_hashes` per mutant); `tests/run.py:1175-1370` (saves `control_shader_sha256` at group level and per-mutant `shader_sha256`). | Checker: Test 3 right and mutant files both reported control hash `48d17154...`. Own: verified all 11 Test 3 mutants + shader-mutating T2/T6/T7/T10/T11a mutants have `shader_sha256 != control_shader_sha256`, while non-shader mutants (e.g. T6 size, T7 beam width, T22) match `control_shader_sha256`. | `results/tests/stub_t3_mutants_20261227_021556.json` (`control_shader_sha256: 48d17154...`, mutant 1: `4c634432...`, etc.), `stub_t{2,6,7,10,11a}_mutants_20261227_021556.json`. |
| E7 | `again` must handle `..._t14_job_time_...json` and `..._job_time_...json` (re-measuring 1 job with saved settings and `photons_per_job`) and know every test name emitted by `small`, `quick`, `big`, and `full`. | `tests/run.py:2114-2240` (`all_emittable_suite_test_names`, `resolve_again_route`, `job_time`/`14_job_time`/`meta_job_time` replay with saved settings & `photons_per_job`); `tests/run.py:1066-1095` (E7 checks in `cmd_selftest`). | Checker: `again` on `..._t14_job_time_...json` failed with `Unsupported run id`. Own: (1) `again` on `..._job_time_...json` with saved `photons_per_job=100000` and seed `2000900`; (2) automated check of all 89 emittable `small`/`quick`/`big`/`full` test names; (3) unknown IDs (`unknown_test`, `14_bogus`, `meta_bogus`) refused. | Throwaway rows 28–29 (`rc1=0 rc2=0 plans=[('job_time', 100000, 100000), ('job_time', 100000, 100000)]`); `results/tests/selftest_tagain_20261227_023310.json` (89/89 routed, 3/3 bogus refused). |

- Point 14: 20 drawn Test 8 seeds (scratch script in `build/`, deleted after run):

| # | Drawn seed | Right ref | Wrong versions failed | Slipped |
|---|---|---|---|---|
| 1 | 2752299780 | PASS | 23 / 23 | 0 |
| 2 | 3695856714 | PASS | 23 / 23 | 0 |
| 3 | 193669507 | PASS | 23 / 23 | 0 |
| 4 | 1647089994 | PASS | 23 / 23 | 0 |
| 5 | 3289680768 | PASS | 23 / 23 | 0 |
| 6 | 2609566280 | PASS | 23 / 23 | 0 |
| 7 | 946989416 | PASS | 23 / 23 | 0 |
| 8 | 1739231946 | PASS | 23 / 23 | 0 |
| 9 | 3599498848 | PASS | 23 / 23 | 0 |
| 10 | 846330302 | PASS | 23 / 23 | 0 |
| 11 | 1125783540 | PASS | 23 / 23 | 0 |
| 12 | 4072191474 | PASS | 23 / 23 | 0 |
| 13 | 1508037563 | PASS | 23 / 23 | 0 |
| 14 | 297847254 | PASS | 23 / 23 | 0 |
| 15 | 1478207167 | PASS | 23 / 23 | 0 |
| 16 | 2535970060 | PASS | 23 / 23 | 0 |
| 17 | 2428578474 | PASS | 23 / 23 | 0 |
| 18 | 2347846031 | PASS | 23 / 23 | 0 |
| 19 | 2257024756 | PASS | 23 / 23 | 0 |
| 20 | 3697267970 | PASS | 23 / 23 | 0 |

- Throwaway-copy matrix (separate `git init` in `build/`, stand-in `engine/`, synthetic Geant4 files, nothing copied from real `results/`, deleted afterwards):

| # | Point | Case | Observed result (shortened) |
|---|---|---|---|
| 1 | — | `b1` clean: runs 0–4 at C1, runs 5–9 at C2 with log-only commit between | PASS (`rc=0`, `B1: PASS`, `Noise rule: PASS`, reservation keys `['attempt', 'commit', 'date', 'tag']`) |
| 2 | 1 | `b1` interrupted after intervals, before comparison saved | PASS (`rc=1`, `start_exists=True`, `comp_exists=False`, `rows=[31]`) |
| 3 | 1 | Second `b1` after unresolved reservation | PASS (`rc=1`, `b1 refused: comparison already started for this attempt (unresolved reservation)`, `cmp_calls=0`, `files_unchanged=True`) |
| 4 | 1 | Two simultaneous `b1` starts on 10 saved runs | PASS (`rcs=[1, 0]`, 1 comparison succeeds, 1 refuses) |
| 5 | 4 | `b1` run 5 with made-up commit | PASS (`b1 pre-comparison failed: engine[5]: invalid_commit_hex`, no comparison/start/`failed.json`) |
| 6 | 4 | `b1` run 5 with real commit where `engine/table.bin` differed | PASS (`b1 pre-comparison failed: engine[5]: commit_paths_differ_from_tag`) |
| 7 | 4 | `b1` run 5 with non-hex ref `'HEAD'` | PASS (`b1 pre-comparison failed: engine[5]: invalid_commit_hex`) |
| 8 | 4 | `b1` run 5 with nonexistent 40-hex commit | PASS (`b1 pre-comparison failed: engine[5]: commit_not_found_or_ambiguous`) |
| 9 | 4 | `hidden` run 4 with made-up 40-hex commit | PASS (`hidden pre-comparison failed: engine[4]: commit_not_found_or_ambiguous`) |
| 10 | 4 | `hidden` run 4 with real commit where `engine/table.bin` differed | PASS (`hidden pre-comparison failed: engine[4]: commit_paths_differ_from_tag`) |
| 11 | 36 | `b1` duplicate `slice_counts` with leading zeros (`0005`) | PASS (`b1 pre-comparison failed: engine[1]: missing_or_invalid_slice_counts`) |
| 12 | 36 | `b1` plain int in `slice_counts` | PASS (`b1 pre-comparison failed: engine[2]: missing_or_invalid_slice_counts`) |
| 13 | 2 | `b1` run 3 wrong seed + missing `requested_run_number`, then second `b1` | PASS (`b1 failed: run 3: rule_92:seed_mismatch`, `failed.json` written, `calls=1`; second `b1` refuses with `calls=0`) |
| 14 | 2 | `hidden` run 3 wrong seed + missing `requested_run_number` | PASS (`hidden failed: run 3: rule_92:seed_mismatch`, `failed.json` written, `rc=1`) |
| 15 | 2 | `b1` run 3 missing `requested_run_number`, all else valid | PASS (`NOT FINISHED`, `Error: missing_requested_run_number`, `Missing runs: 3..9`, no `failed.json`, run 3 unsaved) |
| 16 | 2 | `b1` run 3 wrong seed + missing record | PASS (`b1 failed: run 3: rule_92:seed_mismatch`, `failed.json` written, `rc=1`) |
| 17 | 2 | `b1` run 3 valid result + missing record; valid result + missing `fillerFound` | PASS (`NOT FINISHED`, `Error: decode_error` / `Error: missing_filler_status`, no `failed.json`) |
| 18 | 2 | `b1` [Sabian 27 Dec] filler + `deviceLost` vs filler alone (no record) | PASS (`NOT FINISHED` / `Error: device_lost` when lost; `rule_92:filler_left` + `failed.json` when alone) |
| 19 | 35 | `page` with all 1,112 canonical decimal strings | PASS (`rc=0`) |
| 20 | 35 | `page` with 1 plain int in `counters` | PASS (`rc=1`) |
| 21 | 35 | `page` with 1 leading-zero string in `counters` | PASS (`rc=1`) |
| 22 | E4 | `lock 1` succeeds | PASS (`lock 1 wrote 11 entries to tests/LOCK.csv`) |
| 23 | E4 | `lock 2` without any `tests-locked*` tag | PASS (`lock 2 refused: no tests-locked tag found`, `LOCK.csv` unchanged) |
| 24 | E4 | `lock 2` after tampering locked file + updating `LOCK.csv` | PASS (`lock 2 refused: tests/LOCK.csv differs from tag tests-locked`, `LOCK.csv` unchanged) |
| 25 | E4 | `lock 2` after clean `tests-locked` tag | PASS (`lock 2 updated tests/LOCK.csv to 23 entries`, `rc=0`) |
| 26 | E4 | Re-lock with `harness-locked`: change locked test -> `lock 1` -> `lock 2` -> `tests-locked-2` | PASS (`rc=0`) |
| 27 | E4 | Lock verifier accepts `tests-locked-2` afterwards | PASS (`newest=tests-locked-2`) |
| 28 | E7 | `again` knows all 89 emittable `small`/`quick`/`big`/`full` test names | PASS (`count=89`, `errs=[]`) |
| 29 | E7 | `again` on `big_job_time` and `big_t14_job_time` | PASS (`rc1=0 rc2=0`, both re-ran `job_time` with saved `seed=2000900` and `photons_per_job=100000`) |

- Files changed: `tests/b1_statistics.py`, `tests/checks.py`, `tests/device_test.ts`, `tests/harness.ts`, `tests/run.py`, `tests/stub/engine.ts`, `tests/wrong_versions.py`, `LOG.md`, `AI_MISTAKES.md`, and new result files in `results/tests/` (`selftest_*_20261227_021118.json`, `stub_*_20261227_021251.json`, `stub_*_20261227_021556.json`, `selftest_*_20261227_023310.json`). (`tests/TESTS.csv` unchanged; all text remains accurate.)
- Commands (from committed `0a0cfab`):
  - `~/.local/bin/micromamba run -n webdose tsc -p .; echo $?` -> 0 errors, exit `0`.
  - `~/.local/bin/micromamba run -n webdose python tests/run.py stub; echo $?` -> 19 JSON files (`stub_*_20261227_021556.json`, stdout == files exact match), all right tests PASS on `nvidia` (`ampere`, driver `610.91`, Chrome `159.0.8154.113`), all 73/73 wrong versions FAIL on intended condition, exit `0`.
  - `~/.local/bin/micromamba run -n webdose python tests/run.py selftest; echo $?` -> 33 JSON files (`selftest_*_20261227_023310.json`, stdout == files exact match), `selftest: 334 version checks, slipped=0, b1_stats_wrong=0 -> PASS`, exit `0`.
- Failed on the way:
  1. Initial `tests/harness.ts` `copyBufferToBuffer` wrapper hit `TS2322` due to WebGPU's 3-arg/5-arg overloads; fixed by branching on `typeof args[1] === "number"`.
  2. First `build/test_step2_v6.py` run failed `g4_check_runs_py_failed` because synthetic Geant4 fixture omitted 6 required fields checked by `geant4-reference/check_runs.py`; added them and re-ran cleanly (0 failures).
  3. First `cmd_selftest` E7 addition imported `Outcome` instead of `MutantOutcome`; fixed before running (`13bd516`).
  4. First `stub` run on commit `13bd516` (`stub_*_20261227_021251.json`, kept intact) exited `1` because 4 of our new Point 16 strict judges caught real spec/isolation mismatches: `STUB_T2_MUTANT_SPECS` expected only `u0` NaN when the NaN `unit()` mutant makes both `u0` and `umax` NaN; `STUB_T3_MUTANT_SPECS` omitted `log_energy_ulp` from the NaN `log()` mutant's 3 log metrics; two Test 22 refusal-skip variants leaked into sibling refusals (`beam1_on_side_face` skipped z-face square checks, and `face_15_dir_001` loosened `perp` check for `grazing_dir`). Fixed all 4 root causes in commit `0a0cfab` and re-ran `tsc`, `stub`, and `selftest` (all passed with exit `0`).
- Not checked: No real engine (`engine/` is placeholder), no real B1/hidden runs or real `results/b1/` files touched, no real `LOCK.csv` or git tags created (Sabian's step 3), no physical power loss (interruption tested via injected I/O exception).
- Questions: none
- Time: 66 min · Usage: before used unknown (remaining unknown), after used 23% (remaining 77%), cost unknown
- Next: Sabian pushes, then Orchestrator writes the checker's third review prompt (checker, model/effort per role) before locking the tests.

## 2026-12-27 03:44 · Step 2, before the third check · decisions by Sabian, written down by Claude in the planning chat

| Question | Sabian's answer |
|---|---|
| The card is lost or WebGPU gives an error, and the filler `0xDEADBEEF` is still there. Failed, or not finished? | `NOT FINISHED`, the run is done again. Filler left without such an error: the attempt has failed. This closes the open point of 27 Dec 00:18 |
| Does every difference have to be gone before the lock? | no. Everything that could let a wrong engine pass, or that makes a test say something it didn't measure, has to be fixed, limit 0. A difference that only matters with unusual text in the code of `engine/` may stay, if it's listed and step 8 searches for it. Not sure: it has to be fixed |

**Why the second one changed:** the first check found 34 differences, the second 12, and after the tester's fix the orchestrator still found 5 gaps and 2 leftovers, although every own check had passed. So "no difference left" only shows what one checker noticed. And a swapped planted mistake counted the same as a rare line end in a comment.

**When:** before the third check, and before any engine code or any comparison of our engine with Geant4. But after the second check, so the differences found so far were known. For that reason the running fix (step-02_v8) stays as it is: nothing is taken out of it.

**How we got there:** five AI advisors with different ways of thinking and five anonymous reviews, all the same model (Claude), so that isn't five independent opinions.

**Changed in `METHODOLOGY.md`:**
- section 10, step 2: which differences have to be fixed and which may stay
- section 9.1: the code files of `engine/` are plain ASCII and have no regular expressions, so most of those strange cases can't happen. Section 10, step 8: the checker searches for them
- section 9.2 and 11.1: the lost card

No limit changed, and no test or planted mistake is gone.

**For the third check:** the fixes and the changed code, and also one full read of the files of the first lock with one question: could a wrong engine pass because of this? The counts 34, 12 and the next one can't be compared, because each check looks at something else.

**Plan:** still something that has to be fixed after a fourth check: stop, Sabian decides, and that part is written again in its simplest form. First lock planned for 31 Dec. That's a plan, never a reason to lock.

**Still open, for Sabian:** the two rules of `b1` in step-02_v8 (a comparison that was started but never finished, and files that changed between a saved run and the tag).

## 2026-12-27 08:26 · Step 2, before the third check · two more decisions by Sabian, written down by Claude in the planning chat

Closes the open point of the entry before this one. The tester already built both rules (step-02_v6).

| Question | Sabian's answer |
|---|---|
| `b1` finds "comparison started", but no finished comparison | `b1` refuses and compares nothing again. Sabian decides what counts. Now in section 11.4 |
| One of the files in the list of 11.1 differs between the commit of a saved run and the tag | `b1` compares nothing, Sabian decides. For the hidden case the same, only for `engine/`. Now in section 11.1 |

No limit changed.

## 2026-12-27 23:11 · Step 2, try 4 · tester, Gemini Helium, high
- Prompt: `step-02_v8`
- Result: PASS
- Numbers:

| What | Measured | Limit | Result file |
|---|---|---|---|
| Wrong versions passing `selftest` (9.4 + added) | 0 / 360 checks | 0 | `results/tests/selftest_summary_20261227_231106.json` |
| `b1_statistics.py` wrong answers (11.2) | 0 / 24 cases | 0 | `results/tests/selftest_summary_20261227_231106.json` |
| Wrong versions passing `stub` on `nvidia` (`ampere`, driver `610.91`, Chrome `159.0.8154.113`) | 0 / 74 wrong versions (all 74 failed on intended condition) | 0 | `results/tests/stub_harness_mutants_20261227_225336.json`, `stub_t17_20261227_225336.json`, `stub_t22_20261227_225336.json`, `stub_t{2,3,6,7,10,11a}_mutants_20261227_225336.json` |
| Test 3 worst right-GPU metric (`log_unit_ulp_out`) | `3.33` ULP (`log_energy_ulp=1.87`, `exp_ulp_ratio=0.609`, `log_unit_abs_mid=1.74e-07`) | `<= 4.0` ULP (all 8 metrics within limit) | `results/tests/stub_t3_20261227_225336.json` |
| Test 1, 2, 4, 5, 6, 7, 10, 11a, 15a, 22 right (stub, NOT an engine pass) | All PASS (T7 `chi2=114.86<180.8`, T10 `chi2=58.52<111.1`, T11a `chi2=53.62<89.9`, T22 27/27 refused) | Section 9.3 limits | `results/tests/stub_t*_20261227_225336.json` |
| Point 14 Test 8 20-seed check | 20/20 PASS (right PASS, 23/23 wrong failed, all `p18` failed on `place_ratio` only with `f32=PASS`) | 0 slipped | Table below (scratch script deleted) |
| TypeScript compile (`tsc -p .`) | 0 errors | 0 errors | stdout/exit `0` |

- Six parts fixed:

| Part | Point | What changed (file and line) | Proof (result file or shortened output) |
|---|---|---|---|
| 1 | 14 | `tests/wrong_versions.py:1400-1461`: removed the `start` shift `else` fallback for `"uses 64-bit expectation not float32 record"`. Loops all 1,000 photons of beam 8 a), tests `np.float32` neighbors at both edges of the f32 place limit, verifies the mutated record fails against 64-bit **only** on `place_ratio` and passes against 32-bit expectations (`p18_dbg32`), and fails `selftest` loudly if none is found. Audited all other `else:` branches in `tests/wrong_versions.py` (only lines 376, 385, 481, 558 — none is a fallback mistake under the same name). | `results/tests/selftest_t8_20261227_231106.json` (`seed=2260284373`, `idx=1, cand=22.4693089, f32=PASS | ... | place_ratio=1.0002>1`, 24/24 ok) + 20-seed table below |
| 2 | 16 | `tests/checks.py:2291-2339,2648-2745`: `STUB_HARNESS_MUTANT_SPECS` and `judge_stub_harness_mutant` now require `deviceLost` (bool) and `scopeErrors` (list of non-empty strings) on all 4 entries, strict prefix matching (`stub_bad_submit[validation]:` for case 1, `validation:` for cases 2 & 4), empty `shader_hashes` for case 1, and non-empty committed `shader_hashes` for cases 2–4. `STUB_T17_CASE_SPECS` and `judge_stub_t17_case` now require each recorder mutant's own `recorder_error:<exact message>`. `tests/harness.ts:1490-1635`: all 4 harness mutant entries send `deviceLost`, `scopeErrors`, and `shader_hashes`. `tests/run.py:1235-1255`: records `deviceLost`, `scopeErrors`, and shader count in `stub_harness_mutants`. `tests/wrong_versions.py:1199-1236`: added 13 new `selftest` checks (4 right harness + 7 refused harness + 1 right / 1 refused `clearBuffer` recorder). | `results/tests/selftest_tmeta_20261227_231106.json` (all 13 new Point 16 checks `ok=true`); `results/tests/stub_harness_mutants_20261227_225336.json` (4/4 `ok=true`, `judge_errors=[]`); `results/tests/stub_t17_20261227_225336.json` (16/16 `ok=true`, `judge_errors=[]`) |
| 3 | 38 | `tests/harness.ts:1797-1823`: replaced hardcoded `fillerFound: false` in `runStubTest17Checks` with real `readBufferWithFiller` readback of both `result` and `record`, propagating `fillerFound`, `deviceLost`, and `scopeErrors` from both readbacks. Checked rest of `tests/harness.ts` for hardcoded status flags: only line 214 remains (the intentional `ignoreFiller` Test 22 mutant) and lines 1980–1982 (initial `payload` fields set to `null` before being populated). | `results/tests/stub_t17_20261227_225336.json` (16/16 cases executed real readback, 2 right PASS, 14 mutants FAIL on intended condition) |
| 4 | 10 | `tests/harness.ts:412-414,475-485`: added exact uniform buffer usage check (`UNIFORM | COPY_DST` only) and wrapped `copyTextureToBuffer` to record `copyTextureToBuffer_into_uniform_buffer`. `tests/stub/engine.ts:29,274-280,365-368,386`: added a stub variant that writes 4 bytes to a texture and copies it into the settings buffer at byte 24 on the last job. `tests/harness.ts:1836` and `tests/checks.py:2330` register and require `recorder_error:copyTextureToBuffer_into_uniform_buffer`. | `results/tests/stub_t17_20261227_225336.json` (`"copyTextureToBuffer into uniform buffer"`: `status=FAIL`, `ok=true`, `meta_errors=["17_stub: recorder_error (copyTextureToBuffer_into_uniform_buffer)"]`) |
| 5 | 13 | `tests/checks.py:356,381-385,421,459,487-490,547-550`: added `_TS_LINE_ENDS` (U+000A, U+000D, U+2028, U+2029), `_TS_STRING_LINE_ENDS` (U+000A, U+000D so U+2028/U+2029 remain valid inside `'`/`"` strings), `_WGSL_LINE_ENDS` (U+000A..U+000D, U+0085, U+2028, U+2029), and `for_await` handling in `_TS_CTRL_PAREN_KEYWORDS` so a regex after `for await (...)` is recognized. `tests/wrong_versions.py:780-810`: added 13 new `selftest` checks covering `for await` regex, TS/WGSL Unicode line terminators, CR/VT/FF, U+2028/U+2029 inside TS strings, and regex ending at U+2028. | `results/tests/selftest_tconstants_20261227_231106.json` (all 13 new Point 13 checks `ok=true`) |
| 6 | leftovers | `tests/b1_statistics.py:15` (and 11 call sites): removed duplicate `_CANONICAL_UINT_RE` / `_parse_count_int` and unused `import re`, importing `parse_canonical_uint_str` from `tests/checks.py`. `tests/harness.ts:257,390-393`: removed unused `mappedAtCreation` field from `bufferMeta` (kept the `uniform_buffer_mappedAtCreation` check on `desc.mappedAtCreation`). | `grep` confirmed 0 `_parse_count_int`/`_CANONICAL_UINT_RE` left in `tests/*.py`; `selftest_summary_20261227_231106.json` (`b1_stats_wrong=0`); `stub_t17_20261227_225336.json` (`"mappedAtCreation uniform buffer"` `ok=true`) |

- Point 14: 20 drawn Test 8 seeds (scratch script in `build/`, deleted after run):

| # | Drawn seed | Right ref | Wrong versions failed | `uses 64-bit expectation not float32 record` (`p18`) |
|---|---|---|---|---|
| 1 | 758526573 | PASS | 23 / 23 | `idx=0, cand=4.57863903, f32=PASS, place_ratio=1.0002>1` |
| 2 | 1516075551 | PASS | 23 / 23 | `idx=0, cand=6.15575409, f32=PASS, place_ratio=1.0002>1` |
| 3 | 2426724537 | PASS | 23 / 23 | `idx=10, cand=6.09054899, f32=PASS, place_ratio=1.0001>1` |
| 4 | 2798372686 | PASS | 23 / 23 | `idx=0, cand=6.67656326, f32=PASS, place_ratio=1.0002>1` |
| 5 | 414905296 | PASS | 23 / 23 | `idx=5, cand=13.8039389, f32=PASS, place_ratio=1.0002>1` |
| 6 | 1824586974 | PASS | 23 / 23 | `idx=4, cand=1.67618597, f32=PASS, place_ratio=1.0000>1` |
| 7 | 2318441306 | PASS | 23 / 23 | `idx=0, cand=4.54035711, f32=PASS, place_ratio=1.0003>1` |
| 8 | 1351850743 | PASS | 23 / 23 | `idx=0, cand=29.1829929, f32=PASS, place_ratio=1.0001>1` |
| 9 | 2393995217 | PASS | 23 / 23 | `idx=1, cand=18.4631691, f32=PASS, place_ratio=1.0001>1` |
| 10 | 2549011746 | PASS | 23 / 23 | `idx=6, cand=9.296772, f32=PASS, place_ratio=1.0002>1` |
| 11 | 925101085 | PASS | 23 / 23 | `idx=5, cand=4.89326, f32=PASS, place_ratio=1.0002>1` |
| 12 | 3453622674 | PASS | 23 / 23 | `idx=1, cand=15.3349133, f32=PASS, place_ratio=1.0000>1` |
| 13 | 1077121019 | PASS | 23 / 23 | `idx=0, cand=14.4069767, f32=PASS, place_ratio=1.0001>1` |
| 14 | 1222570847 | PASS | 23 / 23 | `idx=9, cand=3.39269376, f32=PASS, place_ratio=1.0002>1` |
| 15 | 2770166295 | PASS | 23 / 23 | `idx=4, cand=36.3700142, f32=PASS, place_ratio=1.0003>1` |
| 16 | 654581379 | PASS | 23 / 23 | `idx=0, cand=13.8333626, f32=PASS, place_ratio=1.0002>1` |
| 17 | 3426804053 | PASS | 23 / 23 | `idx=0, cand=7.3014884, f32=PASS, place_ratio=1.0002>1` |
| 18 | 3660150966 | PASS | 23 / 23 | `idx=2, cand=2.01753116, f32=PASS, place_ratio=1.0005>1` |
| 19 | 2438328603 | PASS | 23 / 23 | `idx=6, cand=18.5196781, f32=PASS, place_ratio=1.0001>1` |
| 20 | 1999542205 | PASS | 23 / 23 | `idx=0, cand=1.58310628, f32=PASS, place_ratio=1.0003>1` |

- Files changed: `tests/b1_statistics.py`, `tests/checks.py`, `tests/harness.ts`, `tests/run.py`, `tests/stub/engine.ts`, `tests/wrong_versions.py` (committed `3bb6f79`), plus result files in `results/tests/` (`stub_*_20261227_225336.json`, `selftest_*_20261227_231106.json`), `LOG.md`, and `AI_MISTAKES.md`. (`tests/TESTS.csv` unchanged.)
- Commands (from committed `3bb6f79`):
  - `~/.local/bin/micromamba run -n webdose tsc -p .; echo $?` -> 0 errors, exit `0`.
  - `~/.local/bin/micromamba run -n webdose python tests/run.py stub; echo $?` -> 19 JSON files (`stub_*_20261227_225336.json`), `nvidia` `ampere`, driver `610.91`, Chrome `159.0.8154.113`, 74/74 wrong versions caught, exit `0`.
  - `~/.local/bin/micromamba run -n webdose python tests/run.py selftest; echo $?` -> 33 JSON files (`selftest_*_20261227_231106.json`), `selftest: 360 version checks, slipped=0, b1_stats_wrong=0 -> PASS`, exit `0`. (Pre-existing `reference.py:841` RuntimeWarning from deliberate test 18 mutant unchanged.)
- Failed on the way:
  1. One `edit_file` call on `tests/b1_statistics.py` had overlapping target strings and applied nothing; split cleanly into two edits.
  2. Two inline `wsl -- bash -lc` invocations hit PowerShell quote stripping; moved commands into `build/` scripts (deleted afterwards).
  3. No project test or compile command failed.
- Not checked: No real engine (`engine/` is placeholder), no real B1/hidden runs or real `results/b1/` files touched, no `LOCK.csv` or git tags created (Sabian's step 3). Note: the exact `uniform_buffer_usage_invalid` check in `wrapDevice` was added and verified by code inspection/compile, without adding a separate `QUERY_RESOLVE` stub mutant beyond what the prompt asked.
- Questions: none
- Time: 24 min · Usage: before used unknown (remaining unknown), after used 5% (remaining 95%), cost unknown
- Next: Sabian pushes, then Orchestrator prepares the checker's third review before locking the tests.

## 2026-12-27 23:38 · Step 2, before the third check · full read by 8 agents, and decisions by Sabian, written down by Claude in the planning chat

**What was done:** six Claude agents each read one part of the tests (copy of commit 607fb0f, before step-02_v8), with one question: could a wrong engine, or a test that didn't measure anything, still end in PASS? Two more agents then tried to prove every point wrong. Nothing ran in Chrome or on the card.

**Result:** 27 gaps, 21 confirmed, 6 partly. The agents found none that lets a wrong dose into B1. The reference gave exactly the same numbers as a second version that one agent wrote from sections 7.3 and 7.4 (9 cases). Claude in the planning chat didn't run their scripts again. All eight are the same kind of AI as the one that wrote the methodology, so this doesn't replace the third check by Astra.

**Sabian: 24 get fixed in one round, then the third check.**

| No. | Gap | Where the rule is now |
|---|---|---|
| 1, 2 | the check for unsourced numbers only reads four file names, and a row without a source counts as sourced | 9.1 |
| 3 | not clear if `gap` comes from the rounded numbers | 7.1 |
| 6 | `page` accepts an old `dose.json` and an old result of test 9 | 10 |
| 7 | after a new `lock 1` without `lock 2`, the harness isn't locked and nobody says so | 10, step 5b |
| 8 | `hidden` works out the noise check, but doesn't show it | 13 |
| 9 | an answer from an old Chrome window counts as the new one | 9.1 |
| 10 | a `run()` that throws away errors after a submit passes test 22 | 9.3, 9.4 |
| 11, 12, 24 | the harness only knows one form of the bind group, one order of the steps and one name of the entry point, and the methodology didn't say which | 7.4, 7.5 |
| 13 | for one planted mistake the harness writes the NaN itself | 9.1 |
| 14, 21 | test 15 b) doesn't see a stopped photon that goes on, or a wrong length in `turn` | 9.3, 9.4 |
| 15 | test 22 doesn't try every refusal of 7.5 | 9.3 |
| 16, 17, 23 | three planted mistakes aren't quite what their name says | 9.4 |
| 18, 19 | no wrong version fails only on the type in test 8, and only on the average x in 16 a) | 9.4 |
| 20 | nobody checks the photon number in the record | 9.3 |
| 22 | side profiles that lose their first or last bin pass 16 d) | 9.3 |
| 25 | nobody calls `shaderText()` | 9.1 |
| 27 | step 8 doesn't look at the page after an error | 10, step 8 |

**These three stay, because nothing wrong gets through in the end:**
- 4: `mu` without its row limits passes test 4. From 10 to 511 keV it gives exactly the same values. The checker compares `mu` with 7.3 in step 8.
- 5: `floor(x + 15)` instead of the rule in 7.3 passes `quick`, but `big` almost surely stops it (chance to miss it: about 1 in 7,000, calculated). Step 8 also searches for it.
- 26: a forgotten constant for the workgroup size passes one line of test 17, but `full` fails.

**Also decided (27 Dec, 23:28, in the orchestrator chat):** the answer of the test program itself is missing the run number that was asked for, whether filler was found, or a readable record, and no rule of 9.2 is broken: the run is `NOT FINISHED`. Now in 11.1.

**Changed in `METHODOLOGY.md`:** only the sections in the table, and 11.1. No limit is looser. New checks came in: more refusals, the edge bins, the photon number in the record, and in 15 b) the other counters and words 14 and 15.

**The tester is Gemini Helium high again,** since step-02_v8 (Sabian, 27 Dec). Claude looked at that round from the saved files: 360 checks in `selftest` and 74 wrong versions in `stub`, all right, none of the older ones gone, no limit changed.

## 2026-12-30 10:43 · Step 2, try 5 · tester, Gemini Helium, high
- Prompt: `step-02_v11`
- Result: PASS
- Numbers:

| What | Measured | Limit | Result file |
|---|---|---|---|
| Wrong versions passing `selftest` (9.4 + added) | 0 / 397 checks | 0 | `results/tests/selftest_summary_20261230_104324.json` |
| `b1_statistics.py` wrong answers (11.2) | 0 / 24 cases | 0 | `results/tests/selftest_summary_20261230_104324.json` |
| Wrong versions passing `stub` on `nvidia` (`ampere`, driver `610.91`, Chrome `159.0.8154.113`) | 0 / 85 wrong versions + 2 bad `shaderText()` cases (all caught on intended condition; all 3 NaN mutants produced genuine GPU `NaN` with zero harness injection) | 0 | `results/tests/stub_t22_20261230_101556.json`, `stub_shader_text_20261230_101556.json`, `stub_t{2,3,6,7,10,11a}_mutants_20261230_101556.json`, `stub_harness_mutants_20261230_101556.json`, `stub_t17_20261230_101556.json` |
| Test 3 worst right-GPU metric (`log_unit_ulp_out`) | `3.33` ULP (`log_energy_ulp=1.87`, `exp_ulp_ratio=0.609`, `log_unit_abs_mid=1.74e-07`) | `<= 4.0` ULP (all 8 metrics within limit) | `results/tests/stub_t3_20261230_101556.json` |
| Test 1, 2, 4, 5, 6, 7, 10, 11a, 15a, 22 right (stub, NOT an engine pass) | All PASS (T7 `chi2=114.86<180.8`, T10 `chi2=58.52<111.1`, T11a `chi2=53.62<89.9`, T22 37/37 refused) | Section 9.3 limits | `results/tests/stub_t*_20261230_101556.json` |
| Gap 16/18/20 Test 8 20-seed check | 20/20 PASS (right PASS, 24/24 wrong failed on every seed) | 0 slipped | Table below |
| Throwaway-copy matrix (Gaps 1 `page`, 6, 7, 8, 9) | 15/15 PASS | all expected | Table below |
| TypeScript compile (`tsc -p .`) | 0 errors | 0 errors | stdout/exit `0` |

- Note on existing Test 22 mutants whose expected unrefused sets grew (Gaps 10 & 15):
  - `"missing NaN refusal"`: now misses `start_energy_nan`, `cutoff_nan`, `beam_size_nan`, `dir_nan` (4 cases; `cutoff_inf` remains refused).
  - `"error scope ignored"`: now misses all 6 scope cases (`scope_{validation,oom,internal}_{setup,after_submit}`).
  - `"missing out-of-memory scope"`: now misses `scope_oom_setup`, `scope_oom_after_submit`.
  - `"missing internal scope"`: now misses `scope_internal_setup`, `scope_internal_after_submit`.
  - `"run() resolves without buffers"`: now misses all 36 non-filler cases (37 minus `filler_deadbeef_detected`).

- All 20 code gaps fixed (gaps 4, 5, 11, 12, 24, 26, 27 untouched as instructed):

| Gap | What changed (file and line) | Proof (result file or shortened output) |
|---|---|---|
| 1 | `tests/checks.py:930-1045` (`check_engine_constants` recursively scans all `.ts`/`.wgsl`/`.html`/`.py` under `engine/`; strips HTML comments; lists `page.ts` & `index.html` without PASS/FAIL; requires 5 core files when `require_core_files=True`, plus `page.ts` & `index.html` when `require_page_files=True`). `tests/run.py:1853,2670` (`full` and `page` pass `require_page_files=True`). | `selftest_tconstants_20261230_104324.json` (`engine/limits.ts`, `engine/sub/helper.ts`, 5 missing core files, `page.ts`/`index.html` allowed for `quick` and failed for `page`/`full`, all `ok=true`); throwaway rows below (`page without page.ts` / `index.html`) |
| 2 | `tests/checks.py:851-873,965-1009` (`EXPECTED_LAYOUT_76` exact name/int/order/no-dup check; `constants.csv` rejects any row missing `name`, `value`, or `source`, or with unparseable value). | `selftest_tconstants_20261230_104324.json` (3 bad `constants.csv` rows + 4 bad `layout.json` variants, all `ok=true`) |
| 3 | `tests/reference.py:151-170` (`RunSettings.rounded_f32` computes `gap` from unrounded `self.face`/`self.direction`, then rounds `gap` to float32). `tests/wrong_versions.py:1329-1343` (selftest for `0.11547005` and refusal of `0.11547006`). | Spot check `gap=0.11547005`; `selftest_tmeta_20261230_104324.json` (3 gap-3 checks, all `ok=true`) |
| 6 | `tests/run.py:521,1560-1615,2660-2790` (`cmd_copy` writes `commit_time:<epoch>` of last commit touching `engine/` into `commit.txt`; `cmd_page` checks `test9_counters` `shader_sha256` & `engine_js_sha256` match current, saves `dose_time`/`dose_mtime`/`dose_sha256`, refuses `dose.json` older than `engine/` commit in repo and clean copy, refuses `commit.txt` without `commit_time`). | Throwaway rows 1–8 below (all 8 PASS) |
| 7 | `tests/run.py:504-550,1462-1475` (`_verify_lock_and_copy` stops if `harness-locked` exists and any lock-2 file is missing from `LOCK.csv`; `cmd_lock("1")` prints reminder to run `lock 2` next). | Throwaway rows 11–12 below (PASS) |
| 8 | `tests/run.py:3455-3472` (`cmd_hidden` prints `Noise rule: PASS` or `Noise rule: FAIL` after the slice lines, and on `pre_errors`, not on `NOT FINISHED`, without numbers or changing exit code). | Throwaway rows 13–14 below (`lines=32, first=PASS, last=Noise rule: PASS/FAIL, has_digits=False, rc=0`) |
| 9 | `tests/run.py:642-730` (`_run_in_chrome` generates fresh `run_token` per start, passes `?token=` to `harness.html`, requires matching `X-Webdose-Token` via `secrets.compare_digest` on `/save_run` and `/result`, returns 403 without disturbing ongoing run). `tests/harness.ts:11,2260,2342` (sends `X-Webdose-Token` on both POSTs). | Throwaway row 15 below (all 4 forged POSTs `403`, real window `200`, `saved=[{'real': 1}]`, `got={'ok': True, 'who': 'real_window'}`) |
| 10 | `tests/harness.ts:231-275,550-600,1713-1760` (`wrapDevice` tracks `submitCount` and captures `callPhase` synchronously on `popErrorScope` call; exposes `injectedScopeError()`; `runTest22Suite` injects each scope kind once during setup and once after submit, failing if error never consumed). `tests/stub/engine.ts` (added variant discarding errors after submit and 3 individual after-submit skips). `tests/checks.py:2535-2628` (4 new T22 mutants + updated existing scope mutants). | `results/tests/stub_t22_20261230_101556.json` (all 6 scope cases right refused; 3 single after-submit mutants + combined `"ignores error scopes after submit"` + updated existing mutants all `ok=true`) |
| 13 | `tests/harness.ts` (removed `forceNonFinite` and `forceNonFiniteReadback` from `wrapDevice`, `runTest2`, `runTest11a`, `runStubSmallMutants`, `runStubTest3Mutants`; `grep` confirmed zero NaN injection left). | `results/tests/stub_t2_mutants_20261230_101556.json` (`u(0)=NaN/Inf, u(max)=NaN/Inf`), `stub_t3_mutants_20261230_101556.json` (`log_unit_abs_mid=NaN/Inf, log_unit_ulp_out=NaN/Inf, log_energy_ulp=NaN/Inf`), `stub_t11a_mutants_20261230_101556.json` (`NaN/Inf`) — all genuine GPU NaNs, all `ok=true` |
| 14 | `tests/checks.py:2019-2110` (`check_test15b_engine` checks all 8 other error words == 0 in all 3 runs, all 1,112 counters and words 2224..2259 == 0 in runs 1 & 2, and exact `slices + left == finished * counts(E)` in run 3 using Python ints). `tests/reference.py:635,1010` (`continue_after_w2266`). `tests/wrong_versions.py:1870-1915` (isolated wrong versions). | `results/tests/selftest_t15b_20261230_104324.json` (right `w2266=823, fin=177, life_diff=0`; not stopped `other_errs={2267: 823}`; other error words `2261`/`2262`, counters `1110`/`1111`, `compton=1`/`left=1`, `energy_diff=1`, all `ok=true`) |
| 15 | `tests/harness.ts:1707-1725` (7 new Test 22 cases: `cutoff_nan`, `cutoff_inf`, `beam_size_nan`, `dir_nan`, `seed_1_5`, `photons_per_job_1000_5`, `face_15_0_40`, 37 total). `tests/stub/engine.ts` (7 individual skips). `tests/checks.py:2535-2646` (`STUB_T22_RIGHT_CASES`, `STUB_T22_MUTANT_SPECS`, `verify_test22_right_result`). `tests/run.py` (`stub`, `quick`, `full`, `again` all call `verify_test22_right_result`). `tests/TESTS.csv` updated. | `results/tests/stub_t22_20261230_101556.json` (37/37 right refused, 39/39 mutants `ok=true`); `selftest_tmeta_20261230_104324.json` (37-case helper accepts right, rejects 1 missing and 1 unrefused) |
| 16 | `tests/reference.py:774,870-960` (`vacuum_as_water` starts first flight at `p - gap * d` with normal step-1 RNG, no extra draw; record start unchanged; non-lost step-1 vacuum hits skip `first_hits`/dose/`ok_idx` and continue; `vacuum_lost` loses them in step 9). | `results/tests/selftest_t8_20261230_104324.json` (`place_ratio` ~8900 on all 3 beams) + 20-seed table below; `selftest_t9_20261230_104324.json` (`PASS` caught) |
| 17 | `tests/reference.py` (removed `px = -px` when `mirror_x`, leaving only `bx = 29 - bx`). `tests/wrong_versions.py:1962` (verifies `16a:F 16b:F 16c:F 16d:F`). | `results/tests/selftest_t16_20261230_104324.json` (`"x mirrored"`: `16a:F 16b:F 16c:F 16d:F`, `ok=true`) |
| 18 | `tests/reference.py` (`record_flip_type` flips only type 2 -> 1). `tests/wrong_versions.py:1508-1529` (verifies every failing beam fails only on `type_bad`). | `results/tests/selftest_t8_20261230_104324.json` (`8b:FAIL(... | type_bad=401)`, `8a`/`8c` PASS) + 20-seed table below |
| 19 | `tests/wrong_versions.py:1933-1936` (added `"x profile one bin off"` for 16 a) alone, asserting only `mean_x=` errors). | `results/tests/selftest_t16a_20261230_104324.json` (`z=5 mean_x=2.938; z=15 mean_x=2.686; z=25 mean_x=2.846`, `ok=true`) |
| 20 | `tests/checks.py` (`check_test8_record` verifies `record[:, 0] == 0..999` exact). `tests/wrong_versions.py:253,1530` (new `"record without the photon number"`). `tests/TESTS.csv` updated. | `results/tests/selftest_t8_20261230_104324.json` (`word0_bad=999` on all 3 beams, `ok=true`) + 20-seed table below |
| 21 | `tests/reference.py:387,430-440,634,1006` (`turn_vec` `use_length` mutant: `w = length`, `xyz = n / length`). `tests/checks.py:2019-2110` (`check_test15b_engine` takes `ref_d12` 64-bit reference and requires `life_diff <= 20`). `tests/run.py` (both call sites pass `ref_d12`). `tests/TESTS.csv` updated. | `results/tests/selftest_t15b_20261230_104324.json` (`"turn uses length instead of length^2"`: `w2266=782, fin=218, life_diff=41>20`, `ok=true`) |
| 22 | `tests/checks.py:2236-2250` (`check_test16d_vs_f64` fails if any of 180 side-profile counters is 0 while Python's isn't). `tests/wrong_versions.py:255,1979-1985` (first/last bin lost mutants). `tests/TESTS.csv` updated. | `results/tests/selftest_t16d_20261230_104324.json` (first bin: `profiles=0.1911%, zero_prof_bad=6`; last bin: `profiles=0.2250%, zero_prof_bad=6`; both `slices=0, picture=0`, both `ok=true`) |
| 23 | `tests/b1_statistics.py:941-973` (`underscore` and `unicode_digit` preserve the exact numeric value of `slice_counts[0]`; all 7 format tests assert `missing_or_invalid_slice_counts`). | `results/tests/selftest_summary_20261230_104324.json` (all 7 `slice_counts_*_rejected` cases `ok=true` with `missing_or_invalid_slice_counts`) |
| 25 | `tests/harness.ts:1635-1652,2091-2093,2180` (`verifyShaderText` called before first run in `mode === "engine"`, aborting on mismatch/error; 3 cases run in `stub`). `tests/checks.py:2648-2668` (`judge_stub_shader_text_checks`). `tests/run.py` (saves `stub_shader_text`). | `results/tests/stub_shader_text_20261230_101556.json` (`errors=[]`, right `ok=true`, extra LF `ok=false` mismatch, throws `ok=false` threw, `status=PASS`) |

- Gap 16/18/20: 20 drawn Test 8 seeds (scratch script in `build/`, deleted after run):

| # | Drawn seed | Right ref | Wrong failed | `vacuum treated as water` | `record type flipped` | `record without the photon number` |
|---|---|---|---|---|---|---|
| 1 | 2247836852 | PASS | 24 / 24 | 8a:`place_ratio=9940.19; slice_bad=111; life=30`; 8b:`9982.02; 97; 96`; 8c:`9940.19; 82; 31` | 8b:`type_bad=455` | 8a/8b/8c:`word0_bad=999` |
| 2 | 2541672940 | PASS | 24 / 24 | 8a:`8972.55; slice=91`; 8b:`9668.61; 109; 102`; 8c:`8972.55; 88; type=2; 29` | 8b:`type_bad=418` | 8a/8b/8c:`word0_bad=999` |
| 3 | 1850405185 | PASS | 24 / 24 | 8a:`9142.81; 90; type=2; 21`; 8b:`9727.04; 107; 100`; 8c:`9142.81; 92; type=1; 24` | 8b:`type_bad=429` | 8a/8b/8c:`word0_bad=999` |
| 4 | 3928673038 | PASS | 24 / 24 | 8a:`9654.79; 102; 25`; 8b:`9894.11; 122; 105`; 8c:`9654.79; 106; type=3; 31` | 8b:`type_bad=436` | 8a/8b/8c:`word0_bad=999` |
| 5 | 4087904997 | PASS | 24 / 24 | 8a:`8976.55; 92`; 8b:`9670.00; 116; 89`; 8c:`8976.54; 72; 28` | 8b:`type_bad=430` | 8a/8b/8c:`word0_bad=999` |
| 6 | 3905074799 | PASS | 24 / 24 | 8a:`7920.97; 93; type=1`; 8b:`9271.61; 123; 100`; 8c:`7920.97; 89; 34` | 8b:`type_bad=411` | 8a/8b/8c:`word0_bad=999` |
| 7 | 1077883295 | PASS | 24 / 24 | 8a:`7594.48; 89`; 8b:`9134.04; 129; 136`; 8c:`7594.48; 109; type=4; 34` | 8b:`type_bad=428` | 8a/8b/8c:`word0_bad=999` |
| 8 | 391308765 | PASS | 24 / 24 | 8a:`9968.19; 101; 24`; 8b:`9990.46; 109; 96`; 8c:`9968.19; 102; 39` | 8b:`type_bad=452` | 8a/8b/8c:`word0_bad=999` |
| 9 | 1073945233 | PASS | 24 / 24 | 8a:`9978.30; 106; type=1`; 8b:`9993.49; 138; 108`; 8c:`9978.30; 104; type=1; 33` | 8b:`type_bad=442` | 8a/8b/8c:`word0_bad=999` |
| 10 | 1526157793 | PASS | 24 / 24 | 8a:`8995.48; 108; type=1; 26`; 8b:`9676.57; 120; 108`; 8c:`8995.48; 107; type=1; 42` | 8b:`type_bad=427` | 8a/8b/8c:`word0_bad=999` |
| 11 | 3877922644 | PASS | 24 / 24 | 8a:`9012.38; 111; type=1; 22`; 8b:`9682.41; 119; 94`; 8c:`9012.38; 102; 36` | 8b:`type_bad=415` | 8a/8b/8c:`word0_bad=999` |
| 12 | 39554879 | PASS | 24 / 24 | 8a:`9892.78; 104; type=2`; 8b:`9967.66; 134; 109`; 8c:`9892.78; 102; type=1; 29` | 8b:`type_bad=423` | 8a/8b/8c:`word0_bad=999` |
| 13 | 1597162860 | PASS | 24 / 24 | 8a:`8003.75; 98; 23`; 8b:`9305.33; 114; 106`; 8c:`8003.75; 96; type=3; 36` | 8b:`type_bad=423` | 8a/8b/8c:`word0_bad=999` |
| 14 | 3876511716 | PASS | 24 / 24 | 8a:`9683.54; 90; 25`; 8b:`9903.13; 111; 99`; 8c:`9683.54; 104; 35` | 8b:`type_bad=432` | 8a/8b/8c:`word0_bad=999` |
| 15 | 457342209 | PASS | 24 / 24 | 8a:`6529.73; 77`; 8b:`8627.59; 121; 95`; 8c:`6529.73; 74; type=1; 31` | 8a:`type_bad=1`; 8b:`type_bad=420`; 8c:`type_bad=1` | 8a/8b/8c:`word0_bad=999` |
| 16 | 1254571361 | PASS | 24 / 24 | 8a:`7219.36; 94; type=1; 27`; 8b:`8966.32; 104; 110`; 8c:`7219.36; 84; 36` | 8b:`type_bad=440` | 8a/8b/8c:`word0_bad=999` |
| 17 | 1913985530 | PASS | 24 / 24 | 8a:`9793.82; 103; 27`; 8b:`9937.38; 124; 107`; 8c:`9793.82; 91; type=1; 38` | 8b:`type_bad=441` | 8a/8b/8c:`word0_bad=999` |
| 18 | 3685762286 | PASS | 24 / 24 | 8a:`9730.50; 103; 27`; 8b:`9917.78; 111; 89`; 8c:`9730.50; 107; type=2; 40` | 8b:`type_bad=447` | 8a/8b/8c:`word0_bad=999` |
| 19 | 472858379 | PASS | 24 / 24 | 8a:`9477.24; 111; 27`; 8b:`9837.58; 116; 104`; 8c:`9477.24; 105; type=3; 35` | 8b:`type_bad=426` | 8a/8b/8c:`word0_bad=999` |
| 20 | 2117428427 | PASS | 24 / 24 | 8a:`8621.94; 100; 27`; 8b:`9543.45; 105; 94`; 8c:`8621.94; 99; type=2; 39` | 8b:`type_bad=444` | 8a/8b/8c:`word0_bad=999` |

- Throwaway-copy matrix (separate `git init` in `build/`, stand-in `engine/`, synthetic Geant4 files, nothing copied from real `results/`, deleted afterwards):

| # | Gap | Case | Observed result (shortened) |
|---|---|---|---|
| 1 | 6 | `page` repo valid `dose.json` + current `t9` | PASS (`rc=0`, `dose_time=2026-12-30T09:35:32`, `sha=7e2648f94975...`) |
| 2 | 6 | `page` clean copy valid `dose.json` + current `t9` | PASS (`rc=0`, `dose_time=2026-12-30T09:35:32`, `sha=7e2648f94975...`) |
| 3 | 6 | `t9` wrong `shader_sha256` | PASS (`rc=1`, `latest test9_counters shader_sha256 missing or differs from current shader`) |
| 4 | 6 | `t9` wrong `engine_js_sha256` | PASS (`rc=1`, `latest test9_counters engine_js_sha256 missing or differs from current engine.js`) |
| 5 | 6 | `t9` missing hashes | PASS (`rc=1`, `latest test9_counters shader_sha256 missing or differs from current shader`) |
| 6 | 6 | `dose.json` older than `engine/` commit (repo) | PASS (`rc=1`, `dose.json is older than the last commit that changed engine/`) |
| 7 | 6 | `dose.json` older than `engine/` commit (clean copy) | PASS (`rc=1`, `dose.json is older than the last commit that changed engine/`) |
| 8 | 6 | `commit.txt` without `commit_time` | PASS (`rc=1`, `commit.txt missing valid commit_time`) |
| 9 | 1 | `page` without `page.ts` | PASS (`rc=1`, `constants check failed: 1 error(s) (missing_required:page.ts)`) |
| 10 | 1 | `page` without `index.html` | PASS (`rc=1`, `constants check failed: 1 error(s) (missing_required:index.html)`) |
| 11 | 7 | `harness-locked` exists, `lock 1` without `lock 2` stops `small` | PASS (`lock 1` printed `run lock 2 next`, `small` exited `1`) |
| 12 | 7 | `lock 2` after `lock 1` passes lock check | PASS (`rc=0`, `LOCK_OK`) |
| 13 | 8 | `hidden` noise fits (`noisy=False`) | PASS (`rc=0`, 32 lines, first=`PASS`, last=`Noise rule: PASS`, `has_digits=False`) |
| 14 | 8 | `hidden` noise doesn't fit (`noisy=True`) | PASS (`rc=0`, 32 lines, first=`PASS`, last=`Noise rule: FAIL`, `has_digits=False`) |
| 15 | 9 | Forged POSTs to `/save_run` and `/result` (no token & old token) while running | PASS (`save_no_tok=403`, `save_old_tok=403`, `res_no_tok=403`, `res_old_tok=403`, `save_right=200`, `res_right=200`, `saved=[{'real': 1}]`, `got={'ok': True, 'who': 'real_window'}`) |

- Files changed: `tests/TESTS.csv`, `tests/b1_statistics.py`, `tests/checks.py`, `tests/harness.ts`, `tests/reference.py`, `tests/run.py`, `tests/stub/engine.ts`, `tests/wrong_versions.py` (commits `fde8dda`, `2c67585`), plus result files in `results/tests/` (`stub_*_20261230_094848.json`, `stub_*_20261230_101556.json`, `selftest_*_20261230_104324.json`), `LOG.md`, and `AI_MISTAKES.md`.
- Commands (from committed `2c67585`):
  - `~/.local/bin/micromamba run -n webdose tsc -p .; echo $?` -> 0 errors, exit `0`.
  - `~/.local/bin/micromamba run -n webdose python tests/run.py stub; echo $?` -> 20 JSON files (`stub_*_20261230_101556.json`), `nvidia` `ampere`, driver `610.91`, Chrome `159.0.8154.113`, 85/85 wrong versions + 2 bad `shaderText()` cases caught, exit `0`.
  - `~/.local/bin/micromamba run -n webdose python tests/run.py selftest; echo $?` -> 33 JSON files (`selftest_*_20261230_104324.json`), `selftest: 397 version checks, slipped=0, b1_stats_wrong=0 -> PASS`, exit `0`. (Pre-existing `reference.py:834` RuntimeWarning from deliberate test 18 mutant unchanged.)
- Failed on the way:
  1. First throwaway fixture runs missed `root.mkdir()`, `.gitignore`, synthetic `constants.csv` entries for `engine.wgsl`, Geant4 `check_runs.py` fields, `eng_obj` geometry fields, `_win_temp_profile` mock, and gave identical variance to `g4` and `eng` for the noisy case; fixed the fixture only and re-ran cleanly (15/15 PASS).
  2. First `selftest` run on commit `fde8dda` crashed near the end at `tests/wrong_versions.py:1342` (`TypeError: object of type 'CheckResult' has no len()` on the new Gap 3 check), and `stub` output showed cosmetic wording `"all other 27 cases present and refused"` in `tests/run.py:1305`. Fixed both in commit `2c67585` (`e_g3_ok.passed` / `e_g3_bad.passed` and `all 37 cases present and all others refused`), dry-checked `constants` (60/60), `meta` (120/120), `b1_stats` (24/24), then re-ran `tsc`, `stub`, and `selftest` (all exit `0`).
  3. Notice `stub_*_20261230_094848.json` (from `fde8dda`, also passed) are kept intact as well.
- Not checked: No real engine (`engine/` is placeholder), no real B1/hidden runs or real `results/b1/` files touched, no `LOCK.csv` or git tags created (Sabian's step 3). Note: `verifyShaderText` in `mode === "engine"` was tested in `stub` via `stub_shader_text` and verified by code/compile; it will first run against the real `engine/engine.ts` in step 5.
- Questions: none
- Time: 79 min · Usage: before used unknown (remaining unknown), after used 16% (remaining 84%), cost unknown
- Next: Sabian pushes, then Orchestrator prepares the checker's third review before locking the tests.

## 2026-12-30 11:30 · Step 2, try 6 · tester, Gemini Helium, high
- Prompt: `step-02_v12`
- Result: PASS
- Numbers:

| What | Measured | Limit | Result file |
|---|---|---|---|
| Wrong versions passing `selftest` (9.4 + added) | 0 / 402 checks | 0 | `results/tests/selftest_summary_20261230_113022.json` |
| `b1_statistics.py` wrong answers (11.2) | 0 / 24 cases | 0 | `results/tests/selftest_summary_20261230_113022.json` |
| Wrong versions passing `stub` on `nvidia` (`ampere`, driver `610.91`, Chrome `159.0.8154.113`) | 0 / 85 wrong versions + 3/3 `shaderText()` checks PASS | 0 | `results/tests/stub_*_20261230_111016.json` |
| Test 3 worst right-GPU metric (`log_unit_ulp_out`) | `3.33` ULP (`log_energy_ulp=1.87`, `exp_ulp_ratio=0.609`, `log_unit_abs_mid=1.74e-07`) | `<= 4.0` ULP | `results/tests/stub_t3_20261230_111016.json` |
| Test 1, 2, 4, 5, 6, 7, 10, 11a, 15a, 22 right (stub, NOT an engine pass) | All PASS (T7 `chi2=114.86`, T10 `chi2=58.52`, T11a `chi2=53.62`, T22 37/37 refused, `right_errors=[]`) | Section 9.3 limits | `results/tests/stub_t*_20261230_111016.json` |
| Throwaway `hidden` output matrix (Part 1) | 6 / 6 PASS, no dose/diff/energy/width numbers | All 6 expected | Table below (deleted afterwards) |
| TypeScript compile (`tsc -p .`) | 0 errors | 0 errors | exit `0` |

- Four parts fixed:

| Part | What changed (file and line, commit `be40f60`) | Proof (result file or shortened output) |
|---|---|---|
| 1 (Gap 8) | `tests/run.py:3388,3394,3421,3431` (`cmd_hidden`): added `Noise rule: FAIL\n` after `FAIL\n` in all 4 remaining FAIL paths (`failed.json`, bad Geant4, rule 9.2 broken, unreadable saved run). `NOT FINISHED` and exit codes unchanged. | Throwaway matrix below (6/6 PASS; all 4 FAIL cases emit `['FAIL', 'Noise rule: FAIL']`, `rc=1`, zero digits) |
| 2 (Gap 2) | `tests/checks.py:983-986` (`check_engine_constants`): removed `unparseable_value` FAIL; non-numeric values in complete `constants.csv` rows simply allow no number. `tests/wrong_versions.py:739-757`: added 3 selftest checks. | `results/tests/selftest_tconstants_20261230_113022.json` (`-15` PASS `0 error(s)`, `water.csv` SHA-256 PASS `0 error(s)`, `abc` + `98765` in `engine.ts` FAIL `1 error(s) (engine.ts:98765)`) |
| 3 (Gap 1) | `tests/checks.py:889-896`: removed `_strip_html_comments` (originally `889-907`); HTML files now keep raw text (`stripped, scan_errs = text, []`). `tests/wrong_versions.py:689`: `"RIGHT constants"` now requires `index.html:888` listed. `tests/wrong_versions.py:759-780`: added 2 selftest checks. | `results/tests/selftest_tconstants_20261230_113022.json` (`RIGHT constants` `html_listed=['index.html:888', 'index.html:320']`, `index.html` script trap PASS `html_listed=['index.html:98765']`, `other.html` script trap FAIL `1 error(s) (other.html:98765)`) |
| 4 (Leftovers) | `tests/run.py`: removed `on_server_ready` (from `2c67585` lines `648,729-730`) and duplicate `t22_right_name_errs` (from `2c67585` lines `1281-1284,1466`). `tests/checks.py:2992` and `tests/wrong_versions.py:1393`: changed `27 cases` to `37 cases`. | `results/tests/stub_t22_20261230_111016.json` (`right_name_errors` absent, `right_pass=True`, `right_errors=[]`, `n_right=37`, `n_mut=39`); `results/tests/selftest_tmeta_20261230_113022.json` (`limit=all 37 cases required`, `ok=True`) |

- Throwaway copy matrix for Part 1 (separate `git init` in `build/`, tag `engine-v0.1-a0`, synthetic `engine/` and synthetic Geant4 files, nothing copied from real `results/`, temp dirs deleted afterwards with `leftover temp dirs: []`):

| # | Case | Observed output |
|---|---|---|
| 1 | `failed.json` exists already | PASS (`rc=1`, `lines=['FAIL', 'Noise rule: FAIL']`, zero digits in stdout, no digits in stderr) |
| 2 | Geant4 file fails `check_runs.py` | PASS (`rc=1`, `lines=['FAIL', 'Noise rule: FAIL']`, zero digits in stdout) |
| 3 | run breaks a rule of 9.2 | PASS (`rc=1`, `lines=['FAIL', 'Noise rule: FAIL']`, zero digits in stdout) |
| 4 | saved run unreadable (`{not json`) | PASS (`rc=1`, `lines=['FAIL', 'Noise rule: FAIL']`, zero digits in stdout) |
| 5 | card lost (`NOT FINISHED`) | PASS (`rc=1`, `lines=['NOT FINISHED', 'Error: device_lost', 'Missing runs: 8, 9']`, no `Noise rule` line, no energy/width/photons values) |
| 6 | ten good runs whose noise fits | PASS (`rc=0`, `32` lines, first=`PASS`, last=`Noise rule: PASS`, zero digits in stdout) |

- Part 4 search across all of `tests/` (`.py`, `.ts`, `.wgsl`, `.html`, `.csv`, excluding `__pycache__`):
  - Searched for: `on_server_ready`, `t22_right_name_errs`, `_strip_html_comments`, `verify_expected_case_names`, `EXPECTED_LAYOUT_76`, `STUB_T22_RIGHT_CASES`, `verify_test22_right_result`, `judge_stub_shader_text_checks`; unused imports/functions/constants across `tests/*.py` and `tests/*.ts` (AST + regex) and names added/changed in `git diff fde8dda^..HEAD -- tests/`; old counts (`27`, `28`, `33`, `36`, `73`, `74`, `334`, `360`) paired with keywords (`case`, `refusal`, `mutant`, `check`, `version`, `wrong`, `right`, `entry`, `file`, `line`, `test`, `all`, `exact`, `only`, `scope`), plus phrases matching `all (other )?<N> cases`, `<N> refusals`, `<N> mutants`, `<N> wrong versions`, `<N> version checks`.
  - Found:
    1. Fixed in this commit: `tests/run.py` (`on_server_ready`, `t22_right_name_errs`), `tests/checks.py:3014` (old `27 cases`), `tests/wrong_versions.py:1350` (old `27 cases`), and `_strip_html_comments` removed in Part 3.
    2. **Not modified (outside allowed files):** `tests/harness.ts:2111` still prints `setStatus("Running Test 22 (right + all 28 full-suite stub mutants)...");` — there are `39` mutants in `STUB_T22_MUTANT_SPECS`.
    3. No other unused helpers/vars added since `fde8dda` (only `from __future__ import annotations` and inherited `SimpleHTTPRequestHandler` method overrides `log_message`/`do_POST` flagged by the heuristic).

- Files changed: `tests/run.py`, `tests/checks.py`, `tests/wrong_versions.py` (commit `be40f60`), plus result files in `results/tests/` (`stub_*_20261230_111016.json`, `selftest_*_20261230_113022.json`), `LOG.md`, and `AI_MISTAKES.md`.
- Commands (from committed `be40f60`):
  - `~/.local/bin/micromamba run -n webdose tsc -p .; echo $?` -> 0 errors, exit `0`.
  - `~/.local/bin/micromamba run -n webdose python tests/run.py stub; echo $?` -> 20 JSON files (`stub_*_20261230_111016.json`), `nvidia` `ampere`, driver `610.91`, Chrome `159.0.8154.113`, 85/85 wrong versions + 3/3 `shaderText()` cases PASS, exit `0`.
  - `~/.local/bin/micromamba run -n webdose python tests/run.py selftest; echo $?` -> 33 JSON files (`selftest_*_20261230_113022.json`), `selftest: 402 version checks, slipped=0, b1_stats_wrong=0 -> PASS`, exit `0`. (Pre-existing `reference.py:834` RuntimeWarning from deliberate test 18 mutant unchanged.)
- Failed on the way:
  1. First run of throwaway `build/test_hidden_v12.py` failed case 6 because the synthetic `make_eng_run` fixture omitted `"slices": 30` and `"gap_cm": 0.1` (`hidden pre-comparison failed: missing_field:slices/gap_cm`); added those two fields to the fixture and re-ran cleanly (6/6 PASS).
  2. One inline `python3 -c` summary attempt hit bash quoting error; moved to `build/sum_results.py` and deleted afterwards.
  3. Notice in `build/test_hidden_v12.py`, the diagnostic print string `re.search(r'\\d', out)` had a double backslash, while the actual assertion `check_no_forbidden_numbers(out, err)` used `not re.search(r"\d", out)` and verified zero digits on cases 1–4 and 6.
- Not checked: No real engine (`engine/` is placeholder), no real B1/hidden runs or real `results/b1/` files touched, no `LOCK.csv` or git tags created (Sabian's step 3). Note on section 4 environment: `Win32_Battery` reported `BatteryStatus=2` (AC plugged in, 100%) before `stub`, **but Sabian noted afterwards that Windows low battery mode was on during `stub` and the start of `selftest` (turned off at 11:21)**, and other apps were running on the laptop during `selftest`. `stub` gave identical right-GPU numbers to try 5 (`log_unit_ulp_out=3.33`, 85/85 mutants caught). `tests/harness.ts:2111` still has stale status text `"28 full-suite stub mutants"` (actually 39); left untouched because `harness.ts` is not in the allowed file list.
- Questions: none (if you want a clean `stub` re-run with low battery mode off and nothing else running, let me know).
- Time: 27 min · Usage: before used unknown (remaining unknown), after used 22% (remaining 78%), cost unknown
- Next: Sabian pushes, then Orchestrator prepares the checker's third review before locking the tests.

## 2026-12-30 12:00 · Step 2, before the third check · three old texts, written down by Claude in the planning chat

The prompt maker and the orchestrator found three places in `METHODOLOGY.md` that didn't say yet what Sabian decided on 27 Dec. Claude missed them then. No new rule, no limit changed.

| Section | Now |
|---|---|
| 3 | `copy` also writes the time of the last commit that changes `engine/` into `commit.txt`, because `page` needs it in a clean copy |
| 9.2, last row | "Two cases are different, see 11.1" instead of "One exception: a lost card" |
| 11.1, second case | "a readable result or record" instead of "a readable record" |

## 2026-12-30 12:21 · Step 2, before the third check · decision by Sabian, written down by Claude in the planning chat

**Question:** does the engine write words 14 and 15 of the record (number of hits, and where the photon ended) after an error?

**Sabian: no, both stay 0.** Now in section 7.4. The reference already works like this, so no test changes. An engine that writes them fails test 15 b) (tried by the orchestrator: 823 of 1,000 photons differ, the limit is 20). It never changes the dose, because a run with an error gives no dose.

## 2026-12-31 16:11 · Step 2, try 3 · checker, third check · GPT-6, effort unknown

- Prompt: step-02_v13
- Result: FAIL
- Hold the first lock. I propose 16 required corrections in §§7, 9 and 11 and one scanner exception for Sabian to decide. Three further findings are listed separately. In the most serious case, a failed record read kept a known 9.2 violation from reaching the attempt handler.
- Checked feefde6, clean on entry, descendant of ea8e96a. `git diff --stat be40f60 HEAD -- tests engine` was empty. Confirmed the four required methodology updates. Read the 7f294ac methodology changes, all 3791 additions and 1000 deletions in the 97e5cce..be40f60 tests diff with the surrounding files, and every first-lock test file. No prescribed limit or planned seed was loosened. The changed mutants do not all isolate their targets.
- Commands under `~/.local/bin/micromamba run -n webdose`, shortened. JSON evidence under `results/tests/`.

| What | Measured | Limit | Evidence |
|---|---|---|---|
| Required differences | 16 | 0 | Findings below |
| tsc -p . | no diagnostics, exit 0 | 0 | terminal |
| python tests/run.py selftest | selftest: 402 version checks, slipped=0, b1_stats_wrong=0 -> PASS, exit 0 | 0 escapes, 0 statistics errors | selftest_summary_20261231_160835.json, 24/24 statistics answers correct, plus 32 groups |
| python tests/run.py stub | 10 small PASS, 37/37 refusals, 2 job controls, 85/85 wrong versions caught, shaderText control and both errors as expected, exit 0 | all, 0 escapes | 20 stub_*_20261231_161040.json files |
| GPU log unit, log energy, division, inverse sqrt | 3.33, 1.87, 1.96, 1.33 ULP | 4, 4, 2.5, 2 | stub_t3_20261231_161040.json |
| GPU square, scatter, turn | 114.86, 58.52, 53.62 | below 180.8, 111.1, 89.9 | stub_t7, t10 and t11a, same timestamp |
| Group 8 | seed 4021983866, boundary photon 1, f32 PASS, f64 place ratio 1.0001 | place ratio ≤1 for correct reference | selftest_t8_20261231_160835.json |

Chrome 159.0.8154.113, nvidia ampere, driver 610.91. Sabian confirmed charger and window availability. All 20 stub files disclaim an engine pass. H2111 says 28 while G22 contains 39 wrong versions. Compared multisets of test, name and expected outcome against 20261227_005007 and 005102–005103. Retained 267/267 selftest cases and 63/63 GPU wrong versions, normalizing only the approved RIGHT constants rename. Captured stdout included every JSON file, 145455 and 66890 bytes respectively before the exit lines. Rebuilt the 17 small mutant shader inputs and 11 device math variants from compiled code, derived all five component hashes per math variant and checked the common stub shader. All 83 hash comparisons including two controls matched. The four scope probes log shader lists separately.

Used a separate git repository, tags, first and second locks and a clean copy under build/. Generated a stand-in engine and synthetic Geant4-format files from scratch. No results copied into the fixture. Used actual command handlers, Git and check_runs.py. For repeated synthetic cases I reused hashes from a fresh fixture build and substituted controlled browser replies, a local HTTP client or a mock WebGPU device for hardware. The three required commands above ran unmodified. Only the real stub used Chrome and the card. All scratch copies removed after verification.

### Earlier findings and the 27 gaps

Line numbers refer to the checked commit under `tests/`. R = run.py, B = b1_statistics.py, C = checks.py, W = wrong_versions.py, P = reference.py, H = harness.ts, D = device_test.ts, S = stub/engine.ts. A and G mean this run's selftest and stub JSON groups. “Run” includes controlled fault injection as described above.

| Point | Verdict | Proof |
|---|---|---|
| 1 | fixed | R235–249,3183–91,3254–88 B657–64. Run, raised OSError publishing the finished comparison after 31 interval calls. Start marker present, no comparison. Retry exited 1 with still 31 calls and identical file hashes and mtimes. Two simultaneous callers on ten saved runs returned 1 and 0, 31 calls total. |
| 2 | half fixed | R2942–3072. Run in both commands, bad seed on 3 plus absent request or record wrote failed.json, saved only 0–2, retry 1 with zero extra launches. Valid result without request, filler status or record gave NOT FINISHED 3–9, no marker. Filler plus loss likewise, filler alone permanent FAIL. H1954–55 can still discard the result before this code. |
| 4 | fixed | R3138–63,3280,3444 B400–407. Run with ten saved runs in both commands. Forty c characters and a real different table commit each gave 0 intervals. Mixing tag and log-only commits gave 31. Read the full path list R206–210, hidden only engine. |
| 8 | fixed | D99–136,159–216,231–287,304–354,374–510 H1495–1589. Read all three filters around setup and submit, loss after mapping. G harness returned false on bad submit, bad buffer and destroy during mapping. |
| 10 | half fixed | H318–350,389–535 C1135–1206. G17 caught the 4-byte patch at 24 and texture copy. Run, removing gap, unused or dispatches from job 5 failed, as did y=2 versus scalar y=1. Usage probe below. Encoded work is still counted without submission. |
| 12 | fixed | C798–839. Run, plain ninth call 9/9, πcheck and écheck each 8/9 with W_ERRORS+8u count 0. A15_static also covers combining marks and member access. |
| 13 | half fixed | C383–86,456–519,548–56,588–617. Run, quote in regex then URL, regex after for await, and U+2028 after // in TS and WGSL all reported 98765. Two division cases below still returned empty lists. |
| 14 | fixed | W1477–1500,1580–1647,1742–44 R1146–59. Three extra group runs saved seeds 3905609665, 1209727646, 2019544899 in scratch. Each 25/25 outcomes correct. Indices 2, 0, 3 passed with f32 expectations and failed only place_ratio in f64. No fallback to another defect. |
| 16 | half fixed | C2658–3021 R1199–1351. A meta rejected empty outputs, missing scopeErrors or shader_hashes and a different recorder error. Run, a recorder message alone or nonnumeric values masquerading as NaNs can still count. |
| 35 | fixed | R2722–56 C120–124. Run, 1,112 JSON numbers rejected, same values as strings accepted in both copies. |
| 36 | fixed | B420–432 C120–124. Run, padded repeat and numeric count rejected before intervals. Canonical repeats compared as integer tuples. The parser is separate from gap 23. |
| 37 | fixed | C127–173 R879–896. Run through small verifier with correct combined hash and five copies of a fake hash failed, correct five passed. |
| 38 | half fixed | C1059–77,1095–1115 R2942–3072. Run, missing and integer 123 for each of the five engine statuses gave ten metadata refusals. Both attempt handlers returned NOT FINISHED 3–9 without a marker for otherwise valid data. Top-level small test status still unchecked. |
| E4 | fixed | R1487–1546. Run, first lock 11 entries. No tag and modified TESTS.csv plus its matching CSV hash both refused. Clean promotion 23. After harness-locked the complete re-lock, commit and next tests tag passed verification and copy. |
| E5 | fixed | H1322–1469,1834–48,2160–68 R1211–14,1237–38,1263,1291,1326. G and hash reconstruction above. Cases without shaders report the empty list. |
| E7 | fixed | R2215–16,2273–95,2590–93. Run, again on big_t14_job_time requested exactly one 100000-photon job at seed 2000900 despite J=200000. Synthetic readback passed. No real engine timing claimed. |
| Gap 1 | half fixed | C924–933,988–1018 R1887–88,2661. Run, 98765 failed in limits.ts and more/test.ts. A constants rejected each missing core file. Page rejected each missing page file. Script with HTML comment delimiters listed 98765 for index.html and failed for other.html. Empty files below. |
| Gap 2 | half fixed | C947–986 W727–797. A constants rejected missing name, value or source and four layout variations, accepted complete -15 and hash rows. abc left only engine.ts:98765. Run, JSON null missed by this check. |
| Gap 3 | fixed | P119–133,151–170 C1231–41. Rounded 0.1/(√3/2) gives 0.11547005, dividing after rounding the direction gives 0.11547006. A meta accepted only the former. |
| Gap 4 | approved to stay | H1098–1105 P349–74 W332–352. A4 and scratch with +2 ULP and zero out of bounds gave 100% at 512, 0.00041% halfway and 0.00015% at 10. Ordinary samples need not expose the missing clamp. |
| Gap 5 | approved to stay | P307–308 C2150–91. Calculated at x = −2^-22, floor(x)+15 = 14 but f32(x+15) rounds to 15. The two point cases lack that input. Step 8 searches the source. |
| Gap 6 | half fixed | R1589–1601,2651–2797. Run, valid file passed both locally and in copy. Wrong shader, wrong JS, both hashes missing and stale mtime failed in both. Missing commit_time failed in copy. A matching file can still come from a run violating 9.2. |
| Gap 7 | fixed | R542–52. Run, tagged first-only re-lock with harness-locked present. Small stopped before Chrome with the missing lock 2 list. Full promotion passed. |
| Gap 8 | fixed | R3381–3462. Run, valid and threefold synthetic noise ended with Noise rule PASS and FAIL respectively. Marker, bad Geant4 seed, 9.2 violation, unreadable saved JSON and invalid commit each gave FAIL plus Noise rule FAIL. NOT FINISHED had no noise line. No physical values in these outputs. |
| Gap 9 | fixed | R654,688–719 H11,2300,2382. Two local HTTP starts with different tokens. Absent and previous token gave 403 on both routes with no callback. Current token gave 200, one save per start. |
| Gap 10 | fixed | H549–570,1715–21,1737–58 S269–281. Read synchronous phase and filter match. G22 caught all three individual ignored post-submit errors and the combined variant. |
| Gap 11 | documented | H426–440,490–519 S325–328. Read group 0 binding 0 buffer form as specified in 7.5. |
| Gap 12 | documented | H318–350,520–529 S377–417. Read the write, encode, submit sequence. See point 10 on evidence of submission. |
| Gap 13 | fixed | H667–71,950–54,1335–45,1410–22,1439–66 D393–97,438–41. Read GPU bit patterns in all three, no host mutation. G2, G3 and G11a reported nonfinite results. JSON alone cannot distinguish NaN from infinity. |
| Gap 14 | half fixed | C2008–2083 W1902–35. Run, all 1112 single counter changes rejected in E=5, eight other errors rejected in direction case. With energy kept consistent, 699 and 951 failed only range, 700 and 950 passed. Sum 999 alone failed. Three supplied mutations are coupled. |
| Gap 15 | fixed for case coverage | C2513–51,2607–23 R1275,2141–42,2302–03. Run, 37 single omissions and 37 single false refusals rejected. Injected missing filler case or accepted energy_9 into stub, quick, full and again, all eight T22 verdicts FAIL. Separate isolation issue below. |
| Gap 16 | fixed | P759–778,870–915,935–946,1058–69. Run, all 1000 first positions changed on each beam for all three extra seeds, words 0–4 unchanged. Same first draw, vacuum hits excluded from box deposits. T9 uses the loss branch. |
| Gap 17 | fixed | P750–53,900–01 W2005–08. Read, only bx becomes 29−bx. A16 gave 16a:F 16b:F 16c:F 16d:F. |
| Gap 18 | fixed | P951,966–68 W1551–72. Only 2 becomes 1. No first scatter is removed. Run, type_bad=414 alone on beam b of the committed run, as enforced by the reason check. |
| Gap 19 | fixed | P706–10 W1975–79. A16a isolated x offset gave only mean_x errors, 2.938, 2.686 and 2.846 > 2.6. |
| Gap 20 | fixed | C1622–26 W253–54,1573. Zeroing the column gives 999 mismatches per beam, since photon 0 already has 0. |
| Gap 21 | fixed | P430–38,1006–27 C2062–75. Run, control 823 errors and 177 finished, life_diff 0. Continuing gave only 823 extra errors at 2267. Length gave only 41 > 20 life differences. Injected 20 passed, 21 failed. |
| Gap 22 | fixed | C2211–19 W255–60,2021–25. A16d, each dropped edge lost six counters. Profile errors 0.1911% and 0.2250% stayed under 0.5%, so zero_prof_bad alone caught them. |
| Gap 23 | half fixed | B941–975. Run, correct-value underscore and Unicode variants each gave only missing_or_invalid_slice_counts. The supplied fixture still changes the value. |
| Gap 24 | documented | H1890 S321–24. Read the entry point main, as specified in 7.4. |
| Gap 25 | half fixed | H1635–52,2192–2212,2246–60. Compiled harness with mock device, extra LF and thrown error each gave one shaderText call and zero run calls in engine mode. Timing skipped the check. |
| Gap 27 | documented | Methodology §10 step 8 requires clearing the drawing after failure. Manual check deferred until there is a page. |

### From Chrome to the verdict

R856–999 checks the requested small results, including their hashes and local status. R1943–2001 and R2425–2484 check engine job metadata, decode 2272 and 16000 words, compare all 1112 strings and run 9.2 except 15b. R2003–2172 and R2485–2569 combine the test verdicts. Read in both directions against §§7, 9 and 11. Examples here are independent faults, not additional requirements.

| Rule | Wrong answer or engine considered | Where it stops, or finding |
|---|---|---|
| 9.1 | Changed width on job 5, or a response from yesterday's browser | H330–347 C1174–92 R690–93. Also 10, 13, 38 and gaps 1, 2, 25. |
| 9.2 | Two picture cells add 2^63 each, or last photon number repeated | C1333–75 uses Python integers. Expected sums 97999993000000 and 7999799990000. See 2 and 39. |
| 1 | Swapped output lanes on random inputs | R800–808,904–908 C1393–1413, W303–329. Three official and 4096 random vectors, all words. |
| 2 | Endpoints interchanged | H646–671 C1424–1448. Exact 2^-24 and 1−2^-24. |
| 3 | Division error 2.6 ULP or falsified shader | D469–488 C1451–77,150–172. Eight metrics and five ordered hashes. See 38. |
| 4 | Table halves exchanged | P89–108 H1098–1144 C1487–1506. All 512 bit patterns, 255 midpoints and both ends. |
| 5 | Extra carry when adding zero | H1193–1239 R934–52 C1527–39. 2^32, zero, 6429854208, two 67108864-add totals and 4096. |
| 6 | Dropped last partial job | H706–726 C1550–62. 41 full jobs plus 94304, every counter one. |
| 7 | All starts confined to central four squares | H772–794 C1580–86. Expected 10000 per square, chi-square below 180.8. |
| 8 | Wrong first direction component by 0.002 far from all exclusions | P843–862,974–77,1031–49 C1622–1704. First-step masks, finite floats, exact word 0, lifetime and counter checks. |
| 9 | Shift 250 hits between adjacent interior slices | C1721–41. 31 bins, chi-square below 82, share within 0.55%, max deviation 100. Point 25 remains allowed, 0.055821 × 0.0055 × 14M = 4298.217. See gap 6. |
| 10 | One photon outside cosine domain, or energy scaled at 60 keV only | H826–883 C1753–1813. Four unique energies, 50 bins and relative error 0.000005. See 40. |
| 11a | Azimuth bias confined to the near −z sample | H972–1017 C1902–17. See 41. |
| 11b | Dot product just outside 0.0005 using uniform direction | C1920–31 R2017,2507. See 42. |
| 12 | Escaped energy 190 keV per photon | C1942–55. Relative error about 0.86% > 0.11%. Independent Compton and photoelectric limits. |
| 13 | 31.5% end at cutoff | C1967–73. Relative error about 2.61% > 0.8%. |
| 14 | Wrong sum of first hits by one, otherwise correct | C1350–52 R1966–68,2001,2445–46. Separate invariant verdict. |
| 15a | One error counted in the neighboring word | H1288–1317 C194–209,1983–86. Exact nine totals from 25 input words plus boundary checks. |
| 15b | Missing escaped energy of one finished photon | C2057–75 compares against 177 × 2143284736 for the control. See gap 14. |
| 15c | Start numbering at 0 | H1897–1925 C1040–45,1341–46,2087–91. Header plan, sum and L1 at most 0.5%. |
| 16a | First hits missing even though starts are present | C2102–32. See 43. |
| 16b | All y energy in bin 12 | C2143–66. Bin 13 required, sums independently checked. |
| 16c | One count in a side profile | C2176–91. Zero exactly, picture in bin 17, also both endings and first hits × 125829120 as Sabian requested. |
| 16d | Energy redistributed among picture cells with slice unchanged, L1 0.6% | C2202–20. Limits 0.1%, 0.5%, 0.5% and no missing positive profile cells. |
| 17 | First record changes after restart | R1736–46,1970–2001,2052–83 C2231–44. Compare all words except 2270 and every record bit. 32/128 agreement informational. See 10. |
| 18 | A first hit in a slice beyond the side wall | R593–608 C2255–2360. Largest component selects entry, unreachable count must be zero. Merge expected counts below 20 along ray, keep no hit separate, df = bins − 1. |
| 20 | Only −y loses 1% of escaped energy | R1758–63 C2371–2405. Six distinct planned seeds and all five comparisons with +z. |
| 22 | One name duplicated to mask a missing refusal | H1683–1778 C232–47,2607–23. Exact names and true booleans. See 44. |
| 11.1 | Different cutoff at equal slice totals or a repeated run | B95–145,372–443,620–47 R3210–28. Exact metadata before dose, canonical counts, seeds, paths, noise. See 2 and 39. |
| 11.2 | Narrow interval crossing only the lower limit | B447–85,660–64. Log variance /10 with 9 degrees per side, Welch df, 0.975 quantile, both strict inequalities on all 31. |
| 11.3 | Only one side exceeds 0.12% | B524–596,666–707. Separate warnings, profile, spread and hit diagnostics outside the interval verdict. |
| 11.4 | Retry interrupted comparison | R3183–91,3254–88 B659–64. Point 1. Point 34 allowed, only missing indices and error kind on NOT FINISHED. |

### Differences with sections 7, 9 and 11

Proposed classifications under §10. Sabian decides. Each partial fix appears once, even when several examples expose the same fault.

| # | File and line | Methodology, exact words | What the code does and calculation | Changes the dose? | Checked or suspected | Smallest fix | Kind | Lock |
|---|---|---|---|---|---|---|---|---|
| 2 | H1954–65,2257–70,2298–2307 | 11.1 “Then every rule of 9.2 that can still be checked is checked first.” | After a readable all-zero result, reject only the record map. Finished 0 ≠ requested 200000. Compiled harness posted only /result with an error, zero /save_run messages. R3110–11 therefore allows retry instead of recording the known failure. | Attempt can be repeated | checked | Forward a readable result and its status even if reading the record fails. | has to be fixed | second |
| 10 | H353–378,449–540 | 9.1 “notes every shader and job” and “No job, or a shader whose hash doesn't fit the committed files: FAIL.” | Encoded one dispatch of 3125 groups, then submitted an empty command list. Logged one job and no recorder error with usage 72. No relation between the encoded pass and submitted buffers. A completely blank output fails 9.2 separately. | Job evidence can be false | checked | Associate dispatches with finished command buffers and count only submitted work. | has to be fixed | second |
| 13 | C481–519,548–56,588–617 | 9.1 “A number in the code of `engine/` that isn't in `constants.csv` or `layout.json` is a FAIL.” | Division treated as regex, first slash in string ends it and // hides 98765. Both probes returned [] with only 0, 1, 2 free. | Can hide a constant | checked | Distinguish expression braces and named function calls from statement contexts. | may stay, search `const y = {} / "x/ //"; const x = 98765;` and `const y = for_await(a) / "x/ //"; const x = 98765;` | first |
| 16 | C316–320,2705–12,2732–40,2868–79,2971–88 | 9.1 “a check that can't run is a FAIL” | A T17 clearBuffer case containing only recorderError counted as caught with nine metadata errors, including no jobs and no shader. T2 values "oops" and [] counted as two NaNs. Neither payload demonstrates the intended failure. | False mutant coverage | checked | Require independent execution evidence, allow only expected collateral errors and distinguish invalid types from nonfinite GPU output. | has to be fixed | first |
| 38 | R1165–75,1605–39 C1477 | 9.1 “A missing test, a skipped test, an empty file, a NaN, or a check that can't run is a FAIL” | With ok true a valid small T2 response missing top-level uncapturedError, scopeError or deviceLost still returned 0 each time. T3 with string "false" instead of boolean true, all eight metrics at limits and correct hashes passed R880–897. | Lost error evidence or wrong card qualification | checked | Validate the envelope's emitted nullable status fields and require literal boolean success. | has to be fixed | first |
| Gap 1 | C924–933,992–1006 R2660–63 | 9.1 “an empty file” and “is a FAIL” | One at a time, zero bytes in make_table.py, page.ts or index.html. Constants reported 0 errors and page returned 0 with matching synthetic counters. Existence alone admits an empty required file. | Incomplete build can pass | checked | Reject empty required files, including the two page files when required. | has to be fixed | first |
| Gap 2 | C948–964 | 9.1 “`layout.json` has to be equal to 7.6.” | JSON null parses to None, skips both type branches, constants returned 0 errors for 0 of 21 required entries. Shader assembly separately needs an object. | Static false pass | checked | Reject null as a non-object. | has to be fixed | first |
| Gap 6 | R1966–68,2092–2104,2445–46,2494–2505,2767–77 | 9.2 “All nine error words are 0” and 7.5 “No dose if any check of section 9.2 fails.” | Synthetic run with word 2260 = 1, matching first hits, chi-square 0, max bin difference 0. Replay exited 1 and 14_9 failed. test9_counters still said PASS and matching page returned 0. | Invalid dose can qualify as the page reference | checked | Gate counter-file PASS on both test 9 and its own test 14 in both paths. | has to be fixed | first |
| Gap 14 | W1921–23 C2064–73 | 9.4 “every single limit in 9.3 needs at least one wrong version that fails on exactly that limit.” | Changing finished from 177 to 301, 49 or 199 without changing energy adds energy differences −265767307264, +274340446208 and −47152264192 counts. All three mutants would still fail with the range and sum checks deleted. | Missing independent evidence | checked | Balance energy when varying the range, vary 2266 alone within range for the sum. | has to be fixed | first |
| Gap 23 | B941–969 | 11.1 “the exact counts as text” and §10 “a planted mistake isn't the one it's named after” | Formats run 0 then writes run 3. Recalculation on the supplied synthetic fixtures gave an integer change of +4410934608898. Even a permissive parser would see disagreement with the unchanged keV. The explicit error-name assertion is useful but does not preserve the value. | Test fixture only | checked | Format run 3's own string, verify parsed equality before invoking the checker. | has to be fixed | first |
| Gap 25 | H2192–2212,2246–52 R1906–13 | 9.1 “It also calls `shaderText()`, which has to give exactly the final shader.” | Timing is the first engine call in big. With an extra LF, compiled timing branch called shaderText zero times and run once. It can start before the ordinary engine branch refuses. | Unverified timing run | checked | Apply the same preflight before timing and its replay. | has to be fixed | second |
| 39 | C290–301,1329–75 R3031–38,3060–89 | 9.1 “a NaN” and “is a FAIL” | Record decode checks length only. Injected 0x7fc00000 into photon 0 word 4 on synthetic run 3. All ten saved, outcome ok. Test 16a plus 16d and 9.2 also passed with NaN in word 10. Only selected tests inspect floating fields. | Invalid record evidence | checked | Validate the floating columns of the record on every decode, before saving. Never interpret integer words as floats. | has to be fixed | first |
| 40 | H861–873 C1836–45 | 9.3 test 10 “New energy fits the angle within 0.0005% for every photon.” | Ran compiled histogram loop on 4 × 4M generated records, 80000 per bin. Changed one last-bin 511 keV record to cosine 3, energy 511 and ok true. Expected energy −510.997820, relative error divided by a negative value and ignored. Still chi-square 0, worst relative error below 5.24e−8, PASS. Python also uses the signed denominator. | Wrong scatter can pass | checked | Reject out-of-domain cosines and nonpositive expected energies before binning or division on both paths. | has to be fixed | second and first |
| 41 | H972–989,1008–17 C1902–17 W516–37 | 9.3 test 11a “Turn angle around the old direction is even: 36 bins, chi-square below 89.9.” | Only fixed directions get the histogram. On the planned 100000 near −z inputs, nudged azimuth toward the fuller neighbor by 0.000989 divided by max(abs(cos φ),abs(sin φ)) and max(0.01,sin θ), leaving 33 over-cap rows unchanged. Per-row Duff projection gave 95.05448. Dot error rounded to 0, max component 0.000998. Python reported chi-square 0 and PASS, H1017 passes false. | Direction bias can pass | checked | Project onto each row's own basis and apply the same 36-bin test to this batch in both implementations. | has to be fixed | first and second |
| 42 | R2017,2507 C1920–31 W1839–40 | 9.4 “In both, all settings are first rounded to 32-bit, like in the uniform buffer” | 11b live paths use unrounded √3/2, selftest uses rounded. At photon 0 set new x=0, z=f32(0.5008), y=f32(√(1−z²)), cosine=f32(0.4342055320739746). Over 949 scatterers, live error 0.00049999813 passes, uniform error 0.00050000592 fails. | Boundary decision | checked | Round the old direction once in the shared check. | has to be fixed | first |
| 43 | C2104–2121 | 9.3 test 16a “starts and first hits have x from -3 to 7 and y from -6 to 4, at least one x above 5 and one y below -5.” | The tails use only starts. With 954 hits in the control, zeroing every first-hit x,y or setting all record slices to 30 passed 16a, 16d and 9.2. Empty arrays satisfy both range predicates. | First-hit evidence missing | checked | Require first hits and check both tails on them as well as starts. | has to be fixed | first |
| 44 | C2513–2604 H2114–2168 | 9.4 “every single limit in 9.3 needs at least one wrong version that fails on exactly that limit.” | Enumerating singleton failures in the 39 specifications leaves 7 of 37 without one. Energy 9, −x and +y square overflow, start-energy NaN, and all three setup scopes occur only in combinations. For example the missing energy refusal removes 9 and 513 together. | Incomplete isolation | checked | Add the seven single-failure versions while preserving the combined ones. | has to be fixed | first and second |

### The two requested decisions

- Point 13 is one scanner defect. Both literal division examples above require unusual text. I propose keeping it only with the §10 step 8 search, including divisions after a closing brace or a call named for_await followed by a quoted slash.
- H414–416 works. In the compiled wrapper 64 + 8 = 72 gave no error. Adding QUERY_RESOLVE (512) gave uniform_buffer_usage_invalid(usage=584). This used a mock device. Point 10 concerns a separate part of that same recorder.

### Outside sections 7, 9 and 11

| # | File and line | Methodology, exact words | Evidence and effect | Smallest fix | Kind | Lock |
|---|---|---|---|---|---|---|
| E8 | R519–530 | 3 “checks all files against `LOCK.csv` and `commit.txt`.” | Checked. Empty commit.txt returned normally from the clean-copy verifier. Zero lines means zero manifest hashes checked. Page separately rejects missing time. Modified engine files could escape verification. | Require a valid header, time and complete copied-file inventory. | has to be fixed | first |
| E9 | R2251–70,2371–79,2445–46,2483–84,2559–69 | 10 “the same test with the seed and inputs from that file” | Checked by run and calculation. For meta_15b_e5, meta_15b_t5 or meta_15b_d12 with valid response, 0 failures appended, 0 invariant entries by design and 0 per-run checks appended. len(checks)>0 is false, so replay returns 1 without an output. Observed all three return 1 with empty output. | Emit a successful metadata result on these paths. | has to be fixed | first |
| E10 | R1888,2150–68,2263–71 | 10 “the same test with the seed and inputs from that file” | Checked. Removing page.ts made the full constants check fail. Its replay returned 0 with 0 errors, no index.html list, even when explicitly supplied the full suite name. | Save and reapply the originating suite and both lists. | has to be fixed | first |

### Not caught, for Sabian

- §8 and §9 samples cannot prove correct physics outside the tested inputs. The first 1000 records cannot show every later photon. Test 17 cannot distinguish a repeatable common bias. The approved 4, 5 and 26 exceptions remain. The recorder measures dispatch counts, not the pipeline override. An ignored override can still fail 9.2 when too few invocations run.
- 16b and 16c allow a point-beam engine reporting every photon as escaped without a hit. Ran both with 1000000 no hits, all energy escaped, 0 in every profile and picture cell. 9.2 and the point checks passed. The stated equalities all hold and “about 65” is not a numerical pass limit. No new limit assumed.
- A standalone test 9 distribution does not police all counters. Independent 9.2 failures do stop the suite. Gap 6 is the later reuse of the bad run.
- The GPU driver may retain its own cache across fresh Chrome profiles. No claim of a driver-cache reset.

### Not checked

No real engine, real B1 or hidden run data, physical power interruption, step 8 manual page checks, continuous window observation or driver cache inspection. No real tags created or changed. Fault injections used synthetic inputs, not another engine run. No exhaustive enumeration of all possible secret seeds. The group-8 search fails visibly if no suitable boundary candidate exists. The three project commands test the tests only.

- Files changed: LOG.md, AI_MISTAKES.md and the 53 new result files above. No repairs, real locks or tags.
- Failed on the way: no project command failed. The intended negative probes and false passes are above. Scratch failures were a quoted multi-range sed call, an initial WSL option in the wrong position before any suite launched, and an incomplete stub fixture missing the T1 seed. Corrected only the invocations and fixture. The initial 11b boundary search used the opposite edge and found no crossing. The initial near −z perturbation gave 83.82752, then a stronger one exceeded the component limit at 0.001020. Leaving the 33 over-cap rows unchanged isolated the missed chi-square on the same inputs. P834 warned on division by zero in the deliberately wrong distance model because np.where evaluates both branches. No reseeding of a failure.
- Questions: Sabian decides the classifications, including the two literal searches for point 13.
- Time: 31 min · Usage: before used unknown, remaining unknown, after used 97%, remaining 3%, cost unknown
- Next: Sabian pushes. Orchestrator prepares a tester correction before step 3. Use the tester's normal model and effort.

Differences left: 16
May stay: 1

## 2027-01-02 12:20 · Step 2, after the third check · decisions by Sabian, written down by Claude in the planning chat

| Question | Sabian's answer |
|---|---|
| The third check found 16 differences that have to be fixed, 1 that may stay, and 3 outside sections 7, 9 and 11 (E8, E9, E10). Agreed? | yes. All 16 and the 3 get fixed in one round (step-02_v14) |
| Point 13: a division by a text in quotes can hide a number | may stay. Step 8 searches the code of `engine/` for a division after a closing brace or after a call of something named `for_await`, followed by a text in quotes with a slash. The two examples are in the report of the third check |
| In `b1` and `hidden`, every rule of 9.2 is right, but there's a NaN or infinity in the record | the attempt has failed. The engine is wrong, and the same seed would give it again. Now in 11.1 |
| 16 b) and c): an engine where every photon leaves without a hit passes ("Not caught, for Sabian") | new limit: more than 130 of the 1 million photons without a hit is a FAIL. Now in 9.3 and 9.4 |

**Checked by Claude before the decision:** the reference gives 74 (b) and 60 (c) photons without a hit, the same in 32-bit and 64-bit. With an average of 65, chance alone gives more than 130 in about 4 of 10 trillion runs. No NaN or infinity in the record in 9 runs of the reference. Seven of the 19 points looked up in the code (39, 40, 42, 43, gap 1, gap 6, E8): all real. The orchestrator says it looked up all of them.

**Next:** the tester fixes them, then a fourth check that reads only what changed. A difference that still has to be fixed in a file of the first lock after that: stop, Sabian decides, and that part is written again in its simplest form (plan of 27 Dec). Three of the 16 (2, 10 and gap 25) are only in files of the second lock, so they don't hold up the first one.

No limit is looser.

## 2027-01-02 13:15 · Step 2, try 7 · tester, Gemini Helium, high
- Prompt: step-02_v15
- Result: PASS
- Numbers:

| What | Measured | Limit | Result file |
|---|---|---|---|
| `tsc -p .` | 0 diagnostics, exit 0 | 0 errors | terminal (commit `0f7b1e9`) |
| `python tests/run.py selftest` | 463 checks, `slipped=0`, `b1_stats_wrong=0`, exit 0 | 0 escapes, 0 stats wrong (retains all 402 prior checks) | `results/tests/selftest_summary_20270102_131459.json` (+ 32 group files) |
| `python tests/run.py stub` | 10/10 small PASS, 93/93 wrong versions caught (0 escapes, 0 judge errors), 37/37 T22 refusals, shaderText 3/3, exit 0 | all right PASS, all wrong versions caught (retains all 85 prior mutants) | 20 `results/tests/stub_*_20270102_125247.json` files |
| GPU card (`stub`) | `nvidia` `ampere`, driver `610.91`, Chrome `159.0.8154.113`, `log_unit_ulp_out=3.33`, `log_energy_ulp=1.87`, `div_ulp=1.96`, `invsqrt_ulp=1.33` | 4, 4, 2.5, 2 | `stub_t3_20270102_125247.json` |
| GPU `11a` near `-z` chi2 | `34.45` (GPU), `34.44` (Python RIGHT), `95.05` (Python biased, dot `0.000000`, comp `0.000998`) | `< 89.9` | `stub_t11a_20270102_125247.json`, `selftest_t11a_20270102_131459.json` |
| Throwaway copy (`build/`) | 23/23 PASS | 0 failures | removed after run (see table below) |
| Real Chrome probes (`build/`) | 6/6 PASS | 0 failures | removed after run (see table below) |

### All 20 points from step-02_v15

| Point | What changed (file:line) | Refusal / proof run (file or shortened output) |
|---|---|---|
| Gap 1 | `tests/checks.py:950–980` (`check_engine_constants`): reject missing or empty/whitespace-only core (5) and page (2) files | `selftest_tconstants_20270102_131459.json`: all 7 empty files + whitespace-only `engine.ts` FAIL (`empty_required`) |
| Gap 2 | `tests/checks.py:982–1000`: track `parse_ok`; non-object JSON incl. `null` appends `layout.json:not_object` | `selftest_tconstants_20270102_131459.json`: `layout.json null fails (gap 2)` FAIL (`layout.json:not_object`) |
| 38 | `tests/checks.py:1499` (`t3.get("pass") is True`), `323–342` (`check_harness_response_ok` requiring `ok is True` and 5 nullable fields `is None`), `1310` (`judge_job_time_result`); `tests/run.py:1222,1671,1977,2040,2200,2366,2479,2538,3202` | `selftest_t3`/`tmeta`: `"false"` rejected; each of 6 fields missing, `ok="true"`, `deviceLost=False` rejected; `b1`/`hidden` stay `NOT FINISHED` at `run.py:3202` |
| 16 | `tests/checks.py:3117–3190` (`_t17_error_matches`, `judge_stub_t17_case` exact error/token matching); `judge_stub_t2/t3/t11a_mutant` require present JSON `null` for non-finite | `stub_t17_20270102_125247.json`: 2/2 right PASS, 14/14 mutants FAIL with exact error lists; `selftest_tmeta`: recorderError alone (no jobs/shader) rejected; `"oops"`, `[]`, `True`, `False`, missing field rejected for T2/T3/T11a |
| E8 | `tests/run.py:507–570` (`COPY_ITEMS`, `_verify_lock_and_copy`): strict `commit:` + `commit_time:` header, exact SHA-256 lines, no duplicates/extras/missing files in `COPY_ITEMS` (excl. `__pycache__`/`*.pyc`) | Throwaway copy table below: copy OK (44 files), fresh PASS; empty, missing `commit_time`, missing file line, extra file in `engine/` all FAIL |
| 39 | `tests/checks.py:309–321` (`check_record_finite` on float words 1–7, 10–13 only); called in `judge_job_time_result`, `tests/run.py:2011,2051,2509,2549`, and `3159` (`b1`/`hidden` complete result -> `failed`, `run {i}: record_non_finite`, no dose/energy/width number) | `selftest_tmeta`: NaN w4, NaN w10, +Inf w7 FAIL; NaN bits w14 PASS; `selftest_tjob_time`: NaN w4 FAIL; throwaway `b1`/`hidden` table below |
| 40 | `tests/harness.ts:880–890` and `tests/checks.py:1877–1905` (`c < -1 \|\| c > 1 \|\| !isfinite(e_exp) \|\| e_exp <= 0` -> `badOk` before bins/division) | `selftest_t10_20270102_131459.json`: `cos=3, E=511` -> `bad_ok=1` FAIL; `cos=1.5` matching E -> `bad_ok=1` FAIL; `stub_t10_mutants_20270102_125247.json`: `cos=3, E=511, ok=true` -> `bad_ok=1` FAIL |
| 41 | `tests/harness.ts:924–1058` and `tests/checks.py:1908–2015` (per-row float64 Duff basis, 36 bins, limit 89.9 on near `-z` batch, saved as `near_nz_chi2`); `tests/run.py` emits `near_nz_chi2` | `selftest_t11a_20270102_131459.json`: RIGHT `near_nz_chi2=34.44`, biased `dot=0.000000, comp=0.000998, near_nz_chi2=95.05` FAIL; `stub_t11a_20270102_125247.json`: `near_nz_chi2=34.45` PASS |
| 42 | `tests/checks.py:2017–2019` (`check_test11b_engine` rounds `direction` to float32 once) | `selftest_t11b_20270102_131459.json`: row-42 boundary photon -> `max_err=0.000500` FAIL |
| 43 | `tests/checks.py:2199–2230` (`check_test16a_axes` requires first hits + checks tails `max_x>5`, `min_y<-5`) | `selftest_t16a_20270102_131459.json`: all `(0,0)`, missing `x>5`, missing `y<-5`, no first hits (all w8=30) all FAIL |
| New limit (16b/c) | `tests/checks.py:91,2245–2306` (`TEST16_NO_HIT_LIMIT = 130`, limit/measured saved); `tests/TESTS.csv` (16b & 16c text only) | `selftest_t16b`/`t16c_20270102_131459.json`: RIGHT `no_hit=74`/`60` PASS; all-escape `no_hit=1000000>130; 9.2=OK` FAIL; `130` PASS; `131` FAIL (`9.2=OK`) |
| Gap 6 | `tests/checks.py:1769` (`test9_counters_status`); `tests/run.py:2163,2586` (both writers gate status on `r9.passed and inv9.passed`) | `selftest_t9_20270102_131459.json`: w2260=1 -> `r9=True, inv9=False, status=FAIL`; throwaway `page` table below |
| 2 | `tests/harness.ts:152–195` (`ScopedError` preserves `scopeErrors` when `withErrorScopes` rethrows), `1995–2040` (`runEngineJob` returns readable `result_b64`, `counters_text`, `scopeError`, `fillerFound`=`true`/`null`, no `record_b64`) | Real Chrome probes 2b & 2c below (`has_res=True, has_rec=False, scopeError='readback[validation]: ...'`, `fillerFound=None`/`True`); throwaway `b1`/`hidden` table below |
| 10 | `tests/harness.ts:278,365–395,470–545` (dispatches tracked per encoder, transferred to command buffer on `finish()`, counted only for submitted command buffers) | Real Chrome probe below: encoded dispatch + `submit([])` -> `dispatches: []`, `workgroups: -1`, rejected by `verify_engine_run_meta` |
| Gap 25 | `tests/harness.ts:1686` (`assertFinalShaderText` shared by `job_time` and `engine` before `run()`) | Real Chrome probes below: right/extra LF/throwing `shaderText()` -> `run_calls=1, 0, 0`; `stub_shader_text_20270102_125247.json` 3/3 |
| T22 text | `tests/harness.ts:2235` uses `${mSpecs.length + 1}` instead of hardcoded `28` | `stub_t22_20270102_125247.json`: all 46 mutants ran |
| Gap 14 | `tests/wrong_versions.py`: `_clone_15b_balanced` balances energy for `699/301`, `951/49`, `700/300`, `950/50`; `822+177=999` leaves only `fin+w2266=999` | `selftest_t15b_20270102_131459.json`: `699` FAIL only `w2266=699`; `951` FAIL only `w2266=951`; `822+177` FAIL only `fin+w2266=999`; `700/300` and `950/50` PASS |
| Gap 23 | `tests/b1_statistics.py:943–975`: uses run 3's own `slice_counts[0]` (`s3`) and asserts `int(bad_txt) == int(s3)` (also keeps run 1's own value in `eng_lz[1]`) | `selftest_summary_20270102_131459.json`: all 5 cases `same_val=True` and rejected on `missing_or_invalid_slice_counts` |
| 44 | `tests/checks.py` (`STUB_T22_MUTANT_SPECS`), `tests/harness.ts` (`mSpecs`), `tests/stub/engine.ts` (7 single-failure cases; combined ones kept) | `stub_t22_20270102_125247.json`: `energy_9`, `beam10_face_n14_0_0`, `beam10_face_0_14_0`, `start_energy_nan`, `scope_validation_setup`, `scope_oom_setup`, `scope_internal_setup` each miss only their own case; 46/46 OK |
| E9 | `tests/run.py:2520,2555` (`_run_single_engine_again` emits PASS `CheckResult` for every `meta_<id>` when meta, decode, finite record, and counters_text pass) | Throwaway copy table below: `meta_15b_e5`, `meta_15b_t5`, `meta_15b_d12` all exit 0, `status=PASS`, result file written |
| E10 | `tests/run.py:1940,2340–2355,2640` (saves `inputs.suite`, replays with same `require_page_files`, writes both `page_ts_unsourced_numbers` and `index_html_unsourced_numbers`) | Throwaway copy table below: `full` without `page.ts` FAIL (`missing_required:page.ts`); `quick` without `page.ts` PASS; both lists present |

### Throwaway copy (`build/v15_throwaway`, own `git init` & tags, nothing from `results/`, deleted afterwards)

| Point | Case | Result | Output (shortened) |
|---|---|---|---|
| E8 | `run.py copy` | OK | `rc=0`, 44 files copied |
| E8 | fresh clean copy | OK | passed `_verify_lock_and_copy()` |
| E8 | empty `commit.txt` | OK | FAIL (`missing header lines`) |
| E8 | missing `commit_time` line | OK | FAIL (`invalid commit_time header line`) |
| E8 | one file line missing | OK | FAIL (`missing file entry: tsconfig.json`) |
| E8 | extra file in `engine/` | OK | FAIL (`missing file entry: engine/extra_rogue.ts`) |
| 2 | `b1` / `hidden`: broken 9.2, no record | OK | `failed`, `saved=0`, `failed.json=True`, `rule_92:finished_mismatch` (no dose/energy/width) |
| 2 | `b1` / `hidden`: right result, no record | OK | `not_finished`, `saved=0`, `failed.json=False`, `decode_error` |
| 39 | `b1` / `hidden`: right result, NaN in record w4 | OK | `failed`, `saved=0`, `failed.json=True`, `record_non_finite` (no dose/energy/width) |
| 2 | `b1` / `hidden`: filler, no record, WebGPU error | OK | `not_finished`, `saved=0`, `failed.json=False`, `scope_error` |
| 2 | `b1` / `hidden`: filler, no record, no WebGPU error | OK | `failed`, `saved=0`, `failed.json=True`, `rule_92:filler_left` |
| Gap 6 | `page` with `test9_counters` FAIL / PASS | OK | `rc=1` / `rc=0` |
| E9 | `again meta_15b_e5` / `t5` / `d12` | OK | all `rc=0`, `status=PASS`, result file written |
| E10 | `again constants` (`full`, no `page.ts`) | OK | `rc=1`, `status=FAIL`, `missing_required:page.ts`, both lists present |
| E10 | `again constants` (`quick`, no `page.ts`) | OK | `rc=0`, `status=PASS`, `0 error(s)`, both lists present |

### Real Chrome probes (`build/v15_chrome_probe.py`, NVIDIA, deleted afterwards)

| Point | Case | Result | Output (shortened) |
|---|---|---|---|
| 10 | encoded dispatch + `submit([])` | OK | `jobs=[{..., dispatches: [], workgroups: -1}]`, `meta_errs=['probe: job[0] missing or invalid dispatches=[]']` |
| 2 | readable result (no filler) + destroyed record submitted + thrown read | OK | `has_res=True, has_rec=False, fillerFound=None, scopeError='readback[validation]: ...'` |
| 2 | readable result (with `0xDEADBEEF`) + destroyed record submitted + thrown read | OK | `has_res=True, has_rec=False, fillerFound=True, scopeError='readback[validation]: ...'` |
| Gap 25 | `job_time` right / extra LF / throwing `shaderText()` | OK | `run_calls=1 (ok=True)`, `0 (ok=False)`, `0 (ok=False)` |

- Runtime note: the two new point-40 checks in `tests/wrong_versions.py` each run their own 4x4M scatter simulation instead of reusing `_eval_t10`'s arrays, so `selftest` took 24m33s (still passed cleanly, exit 0). Not changed after commit `0f7b1e9`.
- Files changed: `tests/checks.py`, `tests/wrong_versions.py`, `tests/run.py`, `tests/b1_statistics.py`, `tests/harness.ts`, `tests/stub/engine.ts`, `tests/TESTS.csv` (16b/c only), 53 new result files in `results/tests/` (33 `selftest_*_20270102_131459.json` + 20 `stub_*_20270102_125247.json`), `LOG.md`, `AI_MISTAKES.md`.
- Failed on the way:
  1. First `selftest` run hit `UnboundLocalError: cannot access local variable 'good_t3_mut'` in `_eval_meta_checks` (inserted the new point-16 NaN-type block above `good_t3_mut` and `ctrl_sh`). Moved it below both and re-ran; also note the bash wrapper used there printed `SELFTEST_EXIT=0` despite the traceback, so subsequent commands ran `wsl -- ...` directly with no wrapper.
  2. First point-41 selftest draft added an extra `abs(cand) <= 0.000989 / max(0.01, sin_th)` guard (`delta41 nonzero: 0`) and then tried `sgn` using neighbor-vs-neighbor (`chi2=55.30`); fixed to the checker's bin-half toward-fuller-neighbor rule with `0.000998` component cap (`chi2=95.05`, `dot=0.000000`, `comp=0.000998`).
  3. Scratch script `build/v15_verify.py` first had a minimal stand-in `engine.ts` signature (`tsc` failed) and stand-in `constants.csv` missing 16 `engine.wgsl` literals (`gap6` PASS and `E10` quick failed). Fixed only the scratch fixture; re-ran 23/23 PASS.
  4. Scratch script `build/v15_chrome_probe.py` first threw before `queue.submit([this.finish()])`, so WebGPU hadn't emitted the validation error yet (`scopeError=None`). Added `submit` before the throw; re-ran 6/6 PASS.
  5. Stale-ref `grep` via `bash -lc` had PowerShell quote splitting; switched to direct `wsl -- grep` (0 matches).
- Not checked: real engine code (does not exist yet), real B1/hidden data, physical power loss, step 8 manual page checks, driver-side shader cache across fresh Chrome profiles. Point 13 and gaps 4, 5, 26 intentionally unchanged.
- Questions: none.
- Time: 51 min · Usage: before used unknown%, remaining unknown%, after used unknown%, remaining unknown%, cost unknown
- Next: Sabian pushes, then checker fourth check (reads only what changed since `be40f60`).

## 2027-01-02 13:58 · Step 2, try 8 · tester, Gemini Helium, high
- Prompt: step-02_v16
- Result: PASS
- Numbers:

| What | Measured | Limit | Result file |
|---|---|---|---|
| `tsc -p .` | 0 diagnostics, exit 0 | 0 errors | terminal (commit `e2717dd`) |
| `python tests/run.py selftest` | 482 checks (463 prior + 19 new), `slipped=0`, `b1_stats_wrong=0`, exit 0 (12m57s) | 0 escapes, 0 stats wrong | `results/tests/selftest_summary_20270102_135730.json` (+ 32 group files) |
| `python tests/run.py stub` | 10/10 small PASS, 94/94 wrong versions caught (93 prior + 1 new `submit_empty`), 37/37 T22 refusals, `shader_text` 3/3, `job_time_shader_text` 3/3, `record_read_errors` 2/2, exit 0 (45s) | all right PASS, all wrong versions + new groups caught | 22 `results/tests/stub_*_20270102_1344*.json` files |
| GPU card (`stub`) | `nvidia` `ampere`, driver `610.91`, Chrome `159.0.8154.113`, `log_unit_ulp_out=3.33`, `log_energy_ulp=1.87`, `div_ulp=1.96`, `invsqrt_ulp=1.33` | 4, 4, 2.5, 2 | `results/tests/stub_t3_20270102_134429.json` |
| `11a` near `-z` chi2 | `34.45` (GPU), `34.44` (Python RIGHT), `95.05` (Python biased, dot `0.000000`, comp `0.000998`) | `< 89.9` | `results/tests/stub_t11a_20270102_134430.json`, `results/tests/selftest_t11a_20270102_135730.json` |
| Throwaway copy (`build/v16_throwaway`, deleted) | 39/39 PASS | 0 failures | table below |

### The five parts from step-02_v16 (commit `e2717dd`)

| Part | What changed (file:line) | Refusal / proof run (file or shortened output) |
|---|---|---|
| 1 (point 39) | `tests/run.py:3154–3161`: moved `check_record_finite(ro.record)` directly after `req_rn_valid` and before GPU/external/Chrome/`counters_text`/meta errors | Throwaway copy table below: `b1` and `hidden` NaN alone + all 7 combos -> `failed`, `failed.json=True`, `saved=0`, `rules=run 0: record_non_finite`, `leaked=[]`; same 7 without NaN -> `not_finished`, `failed.json=False`; filler+scopeError+NaN and missing `requested_run_number`+NaN -> `not_finished`, `failed.json=False` |
| 2 (E8) | `tests/run.py:556,564`: removed `.pyc` exclusion outside `__pycache__/` in `_verify_lock_and_copy()` (`copy` unchanged) | Throwaway copy table below: `engine/extra.pyc` FAIL (`missing file entry: engine/extra.pyc`); `tests/numpy.pyc` FAIL (`missing file entry: tests/numpy.pyc`; earlier also crashed Python import with `ImportError: bad magic number in 'numpy'`); `tests/__pycache__/foo.cpython-313.pyc` and fresh copy OK |
| 3 (point 41) | `tests/checks.py:1908–1965,2033–2039,3146–3151`: `_MISSING` sentinel + `check_test11a_summary` requires `near_nz_chi2` unless caller explicitly passes `allow_no_near_nz=True`; added `check_test11a_harness`; `tests/run.py:89,1024–1026` calls `check_test11a_harness`; `tests/wrong_versions.py:2073,2076` pass `allow_no_near_nz=True` for single fixed direction | `results/tests/selftest_t11a_20270102_135730.json`: `34.44` PASS; missing (`missing nearNzChi2`), `null` (`null/missing nearNzChi2`), `"34.44"`, `true`, `false` (`NaN/Inf/invalid (nearNzChi2)`), `95.05`, and omitted arg in summary all FAIL |
| 4 (points 10, 2, gap 25) | `tests/stub/engine.ts:34,424–429`: added empty-submit variant (no code quoted here); `tests/harness.ts:1686–1692,1914,1923–1998,2057–2249,2368–2371,2477–2479`: parameterized `assertFinalShaderText` and `runEngineJob`, extracted `runJobTimeMode`, added `runStubRecordReadErrorCases` and `runStubJobTimeShaderTextChecks`; `tests/checks.py:2694–2697,2842–2933`: added exact `STUB_T17_CASE_SPECS` entry plus `judge_stub_record_read_error_checks` and `judge_stub_job_time_shader_text_checks`; `tests/run.py:110–111,1326–1327,1394–1395,1498–1519`: wired judges into `all_ok` and saved result files | `stub_t17_20270102_134430.json`: `dispatches encoded but submit([]) called` FAIL only on `17_stub: job[0] missing or invalid dispatches=[]` (`ok=true`); `stub_record_read_errors_20270102_134430.json`: both cases have `result_b64`, 1112 `counters_text`, `readback[validation]:`, no `record_b64`, no `recordReadError`, `fillerFound=null`/`true` (`PASS`); `stub_job_time_shader_text_20270102_134430.json`: `run_calls=1 (ok=true), 0 (ok=false), 0 (ok=false)` (`PASS`); `selftest_tmeta_20270102_135730.json`: 11/11 new meta checks OK (empty, missing case, missing field, wrong error all rejected) |
| 5 (leftovers) | `tests/harness.ts:2024,2034`: removed `recordReadError` and `recErrOrig`; `tests/run.py:1024–1026`: removed duplicate `11a` limit text; `tests/checks.py:1923,1936,1945`: removed redundant `nz_ok`; `tests/wrong_versions.py:2016–2039`: computed 16M point-40 scatter photons once and flipped/restored element 0 | `stub_record_read_errors_20270102_134430.json` confirms no `recordReadError`; `selftest_t10_20270102_135730.json`: `cos=3 E=511` and `cos=1.5 matching E` both `chi2=58.52, e_rel=0.000016%, bad_ok=1` (`FAIL`, identical); total `selftest` time dropped from 24m33s to 12m57s |

### Throwaway copy (`build/v16_throwaway`, own `git init` & tags, nothing from `results/`, deleted afterwards)

| Part | Case | Result | Output (shortened) |
|---|---|---|---|
| E8 | `run.py copy` | PASS | copied 37 files |
| E8 | fresh clean copy | PASS | `OK` |
| E8 | file in `tests/__pycache__/` | PASS | `OK` |
| E8 | extra `engine/extra.pyc` | PASS | `RuntimeError: commit.txt missing file entry: engine/extra.pyc` |
| E8 | extra `tests/numpy.pyc` | PASS | `RuntimeError: commit.txt missing file entry: tests/numpy.pyc` (created after `import run`; creating before import hit `ImportError: bad magic number in 'numpy'`) |
| 39 | `b1` / `hidden`: NaN in record w4 alone | PASS | `failed`, `saved=0`, `failed.json=True`, `leaked=[]`, `run 0: record_non_finite` |
| 39 | `b1` / `hidden`: NaN + each of 7 errors (`scopeError`, `uncapturedError`, `deviceLost`, `externalViolation`, Chrome `159.0.0.0`, wrong `counters_text`, wrong settings) | PASS (14/14) | `failed`, `saved=0`, `failed.json=True`, `leaked=[]`, `run 0: record_non_finite` |
| 39 | `b1` / `hidden`: no NaN + each of same 7 errors | PASS (14/14) | `not_finished`, `saved=0`, `failed.json=False`, `leaked=[]` (`scope_error`, `uncaptured_error`, `device_lost`, `external_request`, `missing_chrome_version`, `decode_error`, `settings_mismatch`) |
| 39 | `b1` / `hidden`: filler + `scopeError` + NaN | PASS (2/2) | `not_finished`, `saved=0`, `failed.json=False`, `leaked=[]`, `scope_error` |
| 39 | `b1` / `hidden`: no `requested_run_number` + NaN | PASS (2/2) | `not_finished`, `saved=0`, `failed.json=False`, `leaked=[]`, `missing_requested_run_number` |

- Deviations from prompt:
  - Part 3 uses `check_test11a_harness` (thin wrapper around `check_test11a_summary` with `_MISSING` sentinel) so missing dict keys, `None`, text, and booleans are all checked in one place in `tests/checks.py` and directly tested in `selftest`.
  - Part 4 `job_time` stub runs reuse an extracted `runJobTimeMode` helper in `tests/harness.ts` so `stub` and `job_time` share the exact same code path with no duplication.
  - Note: in `tests/checks.py:2872`, `judge_stub_record_read_error_checks` explicitly asserts `"recordReadError" not in e` to verify the removed leftover does not reappear.
- Files changed: `tests/checks.py`, `tests/wrong_versions.py`, `tests/run.py`, `tests/harness.ts`, `tests/stub/engine.ts` (commit `e2717dd`), 55 new result files in `results/tests/` (22 `stub_*_20270102_1344*.json` + 33 `selftest_*_20270102_135730.json`), `LOG.md`, `AI_MISTAKES.md`.
- Commands:
  - `tsc -p .` -> `TSC_EXIT=0` (0 diagnostics)
  - `python tests/run.py stub` -> `STUB_EXIT=0` (45s, Chrome `159.0.8154.113`, `nvidia` `ampere`)
  - `python tests/run.py selftest` -> `selftest: 482 version checks, slipped=0, b1_stats_wrong=0 -> PASS`, `SELFTEST_EXIT=0` (12m57s)
- Failed on the way:
  1. First `tsc -p .` failed with TS2322 (`runNumber` missing in `spec.settings` of `runStubRecordReadErrorCases`); added `runNumber: 0`.
  2. First `build/v16_verify.py` used wrong helper name (`_load_photons_per_job` -> `_read_photons_per_job`), omitted `.gitignore` in the throwaway repo (`uncommitted_changes` from `__pycache__`), and computed `b1` `counts` in float64 instead of float32 (caused `energy_conservation_mismatch` on `b1` fixture); fixed scratch fixture only, then 39/39 PASS.
  3. First quick `_eval_meta_checks` run hit `KeyError: 'result_b64'` (`good_data` lacks `result_b64`/`counters_text`; switched to `jt_res_b64`/`jt_ctext`) and built a 1-job list instead of 5 jobs for `t17_sub_empty_ok` (`job count 1 != 5`; switched to `good_jobs`); fixed before commit `e2717dd`, then 163/163 OK.
- Not checked: real engine code (does not exist yet), real B1/hidden data, physical power loss, step 8 manual page checks, driver-side shader cache across fresh Chrome profiles, physical window visibility beyond Windows AC power check (`BatteryStatus=2, 100%`). Point 13 and gaps 4, 5, 26 intentionally unchanged.
- Questions: none.
- Time: 20 min · Usage: before used unknown%, remaining unknown%, after used 23%, remaining 77%, cost unknown
- Next: Sabian pushes, then fourth check (and lock 1 after check passes).

## 2027-01-02 14:34 · Step 2, try 9 · tester, Gemini Helium, high
- Prompt: step-02_v17
- Result: PASS
- Numbers:

| What | Measured | Limit | Result file |
|---|---|---|---|
| `tsc -p .` | 0 diagnostics, exit 0 | 0 errors | terminal (commit `efb0496`) |
| `python tests/run.py selftest` | 546 checks (482 prior + 65 added - 1 renamed), `slipped=0`, `b1_stats_wrong=0`, exit 0 (16m48s) | 0 escapes, 0 stats wrong | `results/tests/selftest_summary_20270102_143344.json` (+ 32 group files) |
| `python tests/run.py stub` | 10/10 small PASS, 94/94 wrong versions caught, 37/37 T22 refusals, `shader_text` 3/3, `job_time_shader_text` 3/3, `record_read_errors` 2/2, exit 0 (1m52s) | all right PASS, all wrong versions + new groups caught | 22 `results/tests/stub_*_20270102_141651.json` files |
| GPU card (`stub`) | `nvidia` `ampere`, driver `610.91`, Chrome `159.0.8154.113`, `log_unit_abs_mid=1.74e-07`, `log_unit_ulp_out=3.33`, `log_energy_ulp=1.87`, `exp_ulp_ratio=0.609`, `sin_abs=3.45e-07`, `cos_abs=3.98e-07`, `div_ulp=1.96`, `invsqrt_ulp=1.33` | `2^-21`, 4, 4, 1, `2^-11`, `2^-11`, 2.5, 2 | `results/tests/stub_t3_20270102_141651.json` |
| `11a` Chrome mutants | 6/6 `ok=True`, `judge_errors=[]` (`dot only` `near_nz_chi2=34.45`, `comp only` `35.13`, `chi2 only` `58.33`, `NaN` `null/missing nearNzChi2`) | all 6 caught on exact metrics | `results/tests/stub_t11a_mutants_20270102_141651.json` |

### The three parts from step-02_v17 (commit `efb0496`)

| Part | What changed (file:line) | Refusal / proof run (file or shortened output) |
|---|---|---|
| 1 (point 2) | `tests/checks.py:2842–2903`: replaced `STUB_RECORD_READ_ERROR_CASES` with `STUB_RECORD_READ_ERROR_SPECS`; `judge_stub_record_read_error_checks(entries, stub_engine_shader_sha)` verifies exact `id` (`stub_rec_err_clean`/`stub_rec_err_filler`), calls `verify_engine_run_meta` requiring exactly 2 errors (`missing_or_invalid_fillerFound` or `filler_deadbeef_left`, plus `scope_error` containing `readback[validation]:`), checks `fillerFound` key present and `None` for clean case, checks `0xDEADBEEF` absent/present in `result_b64`, calls `check_counters_text_match`, keeps no `record_b64`, removed duplicate checks; `tests/run.py:1327`: passed `stub_eng_sha`; `tests/wrong_versions.py:1639–1715`: updated `good_rre` to real fields with `0xDEADBEEF` at word 2271 for filler case, independent `list(jt_ctext)` per case, added loop deleting and setting every field to `"wrong"`, plus swapped results, all-zero filler result, and altered `counters_text[0]` | `results/tests/selftest_tmeta_20270102_143344.json` (58/58 record-read-error checks OK: 1 RIGHT + 2 empty/missing-case + 52 field delete/`"wrong"` + swapped + all-zero filler + `counters_text` mismatch); `results/tests/stub_record_read_errors_20270102_141651.json` (`PASS`, `errors=[]`, clean `deadbeef_words=0`/`fillerFound=None`, filler `deadbeef_words=1`/`fillerFound=True`, both 1112 `counters_text`) |
| 2 (points 16 & 41) | `tests/checks.py:2598`: added `"nearNzChi2"` to `STUB_T11A_MUTANT_SPECS["turn returns non-finite (NaN)"]["nan_fields"]`; `tests/checks.py:3173–3200`: required `nearNzChi2` in `judge_stub_t11a_mutant` (`None` for NaN mutant, finite otherwise, and `< TEST11_PHI_CHI2_LIMIT` when `chi2_fail` is `False`); `tests/wrong_versions.py:1475–1532`: added `"nearNzChi2": None` to `m11_b` and `m11_miss`, and added 10 selftest cases (dot-only RIGHT, NaN RIGHT, dot-only missing/`null`/`"34.45"`/`True`/`95.05`, NaN missing/`"null"`/`30.0`) | `results/tests/selftest_tmeta_20270102_143344.json` (10/10 `nearNzChi2` mutant-judge checks OK); `results/tests/stub_t11a_mutants_20270102_141651.json` (`PASS`, 6/6 `ok=True`, `judge_errors=[]`) |
| 3 (leftovers) | `tests/harness.ts:2160–2162`: removed unused `origMap`, its comment, and `void origMap;` (kept thrown error); `tests/wrong_versions.py:2111–2119`: removed saved `orig_c0, orig_e0, orig_ok0`, `try:`, and `finally:` (checks, names, and numbers unchanged); `tests/checks.py`: removed `if "recordReadError" in e:` from `judge_stub_record_read_error_checks` | `tsc -p .` exit 0; `stub_record_read_errors_20270102_141651.json` `PASS`; `selftest_t10_20270102_143344.json` shows both point-40 checks unchanged (`chi2=58.52, e_rel=0.000016%, bad_ok=1`, `FAIL`, `ok=True`) |

- Deviations from prompt:
  - In `tests/wrong_versions.py:1655`, the old check name `"stub record read error missing fillerFound rejected (point 2)"` is now generated by the per-field loop as `"stub record read error clean missing fillerFound rejected (point 2)"` (plus the filler case equivalent), so `tmeta` count changed by `+65 - 1 = +64` (`145 -> 209`, total `482 -> 546`).
  - In `tests/checks.py:2883`, `judge_stub_record_read_error_checks` keeps an explicit `"fillerFound" not in e or e["fillerFound"] is not None` check for the clean case because `verify_engine_run_meta` emits `missing_or_invalid_fillerFound` for both `None` and missing/`"wrong"`.
- Files changed: `tests/checks.py`, `tests/run.py`, `tests/harness.ts`, `tests/wrong_versions.py` (commit `efb0496`), 55 new result files in `results/tests/` (22 `stub_*_20270102_141651.json` + 33 `selftest_*_20270102_143344.json`), `LOG.md`, `AI_MISTAKES.md`.
- Commands:
  - `tsc -p .` -> `TSC_EXIT=0` (0 diagnostics)
  - `python tests/run.py stub` -> `STUB_EXIT=0` (1m52s, Chrome `159.0.8154.113`, `nvidia` `ampere`, 94/94 wrong versions caught)
  - `python tests/run.py selftest` -> `selftest: 546 version checks, slipped=0, b1_stats_wrong=0 -> PASS`, `SELFTEST_EXIT=0` (16m48s)
- Failed on the way:
  1. First local `_eval_meta_checks` run before commit hit `NameError: name 'lbl_11y' is not defined` (typo for `lbl_11n`) and `NameError: name 'RESULT_WORDS' is not defined` (missing import from `reference`); fixed immediately.
  2. First local `_eval_meta_checks` output showed `rre_bad_ctext` triggering both clean and filler cases because `good_rre` reused the same `jt_ctext` list object; switched to `list(jt_ctext)` per case before commit `efb0496`.
  3. First commit had a truncated message (`Step`) due to PowerShell quoting; amended to `Step 2, try 9: close point 2, nearNzChi2 mutant judge, and 3 leftovers` (`efb0496`) before running `stub` and `selftest`.
- Not checked: real engine code (does not exist yet), real B1/hidden data, driver-side shader cache across fresh Chrome profiles, physical window visibility beyond Windows AC power check (`BatteryStatus=2, PowerOnline=True, Discharging=False, 100%, Balanced`). Point 13 and gaps 4, 5, 26 intentionally unchanged.
- Questions: none.
- Time: 23 min · Usage: before used unknown%, remaining unknown%, after used 28%, remaining 72%, cost unknown
- Next: Sabian pushes, then final check and lock 1 (step 3).

## 2027-01-02 15:02 · Step 2, try 4 · checker, fourth check · GPT-6, effort unknown

- Prompt: step-02_v18
- Result: FAIL
- Checked 864c532 on main, clean on entry. No tests or engine diff from efb0496. Confirmed the approved changes at METHODOLOGY.md lines 411, 444 and 504. Hold the first lock for Sabian's decision.
- Commands under `~/.local/bin/micromamba run -n webdose`, output shortened. Files in `results/tests/`.

| What | Measured | Limit | Evidence |
|---|---|---|---|
| Required differences in §§7,9,11 | 3 first lock, 0 second lock | 0 | Table below |
| tsc -p . | exit 0, no diagnostics | 0 | terminal |
| python tests/run.py selftest | 546 checks, 0 wrong versions passed, 0 wrong statistics answers, PASS, exit 0 | 0 escapes, 0 wrong answers | selftest_summary_20270102_150007.json and 32 groups, 24 statistics cases |
| python tests/run.py stub | 10 small PASS, 37/37 refusals, 94/94 wrong versions caught, exit 0 | all, 0 escapes | 22 stub_*_20270102_150112.json files |
| Log unit outside, log energy, division, inverse sqrt | 3.33, 1.87, 1.96, 1.33 ULP | 4, 4, 2.5, 2 | stub_t3_20270102_150112.json |
| Square, scatter, turn, near −z chi-square | 114.86, 58.52, 53.62, 34.45 | <180.8, <111.1, <89.9, <89.9 | stub_t7, t10, t11a at 150112 |

Chrome 159.0.8154.113, nvidia ampere, driver 610.91. Sabian confirmed power and window arrangements. Every stub file identifies itself as excluded from engine passes. Compared multisets of test, name and expected outcome against 20261231_160835 and 20261231_161040. Retained 402/402 and 85/85. All new rows with an expected verdict matched. The later split of the record-read filler check does not remove a third-check case.

### Recheck of the 20 points

References below are under `tests/`. C = checks.py, R = run.py, W = wrong_versions.py, B = b1_statistics.py, H = harness.ts, S = stub/engine.ts. A and G refer to the selftest and stub files above. Run includes controlled probes. I created temporary Git repos in build/ with their own commits, lock tags, stand-in files, synthetic Geant4-format inputs and browser answers. No results copied in. I exercised the common attempt handler directly, without running any real comparison. For isolated suite branches I supplied controlled table, driver, build hash and reference data and omitted unrelated runs. Their overall exits are not evidence of engine performance. The three project commands ran from unchanged files.

| Point | Verdict | Evidence |
|---|---|---|
| Gap 1 | fixed | C966–979 W737–750. A constants rejected each of five empty core and two empty page files plus LF-only engine.ts. strip also removes tabs and spaces. Page requirements stay conditional. |
| Gap 2 | fixed for refusal | C994–1012 W752–758. Ran null, [], text and a JSON array of all layout pairs. All rejected. A nonempty list of scalars stops with an exception, see E11. |
| 38 | fixed | C323–336,1319–24,1525 R924–42. A3 rejects string false. Ran six omitted fields, text ok and false in each nullable field. All 12 rejected. Both attempt handlers returned not_finished for every bad envelope. Test 3 is read by stub and small including quick/full and its own replay. Big, test 22 and B1 do not independently ask for test 3. |
| 16 | half fixed | C3005–17,3036–44,3173–3202,3257–3331. A meta rejected the recorder-only case, string/list/boolean substitutes for null in 2,3,11a and missing/null/text/true/95.05 in the dot-only case. Ran two other incomplete job lists, both credited. See 16. |
| E8 | fixed | R509–571,1622–66. Run, fresh 38-file copy and added cache file exit 0. Empty manifest, missing time, dropped line, duplicate line, extra engine .ts and .pyc outside cache each exit 1. |
| 39 | fixed | C309–321,1352 R2031–35,2072,2529–33,2570,3154–61. Ran photon 999 with NaN at 4 or 10 or +Inf at 7. All flagged in quick, big, full, again, fresh 17, all direct 15b starts and timing. Integer word 14 never triggered this check. Both attempt handlers failed with a marker for a complete NaN alone or with loss, either GPU error, external request, wrong settings or counter text. No saved run or physical values in marker. Missing request or filler flag and filler plus GPU error remained unfinished. |
| 40 | fixed | C1886–1905 H888–910. A10 cosines 3 and 1.5 both bad_ok=1 only. Ran compiled loop with 80,000 per bin and one cosine 3, 1.5 or −1.5. Exactly one rejected, chi-square 1/80000, max relative error ≤5.24e−8. See separate summary finding 45. |
| 41 | fixed | C1911–2040 H924–1058 W2154–2206. A11a control 34.44, bias only near −z 95.05 vs <89.9, dot rounds to 0 and component 0.000998. Missing/null/text/booleans and 95.05 rejected. Only W2154,2157 opt out for single fixed-direction probes. |
| 42 | fixed | C2042–55 R2098,2610 W2211–25. Ran quick, full, again and A11b. Absolute error with f32(√3/2) × f32(0.5008) against 0.4342055320739746 is 0.00050000592 > 0.0005. Unrounded gives 0.00049999813. All four reject. |
| 43 | fixed | C2235–49 W2378–90. A16a rejects all zeros, each missing tail separately and empty hit selection. Equality at 5 or −5 cannot satisfy strict tail. |
| New limit | half fixed | C2272,2308 W2393–2424,2441–47. Recomputed b/c controls 74/60. 130 passes, 131 and 1,000,000 fail only no_hit, 9.2 passes throughout. Repeated with zero Compton and no recorded hits at 1,000,000 with identical verdict. The supplied fixtures contradict their names. |
| Gap 6 | fixed | C1769 R2044–46,2184,2539–41,2607,2873. Run big and again with synthetic matching histograms. T9 chi-square 0.00 and max difference 0. Word 2260 = 0 gave counters PASS and page 0, 1 gave counters FAIL and page 1 in each path. |
| 2 | fixed | H152–192,1998–2054,2485–2540 R3060–3161. G record-read probes retain result, text counters, readback validation error and null/true filler, omit record. Ran b1 and hidden without record. Error word or filler alone wrote failed.json, valid sums or filler plus GPU error stayed unfinished. No run saved in any case. |
| 10 | fixed | H278,368–398,470–80,550–63 C1201–22. Compiled wrapper on mock device recorded [3125,49] from two submitted encoders, [] on empty submit, [10] on single. Unsubmitted 130 absent throughout. Only one dispatch with correct dimensions allowed. G17 empty submit caught. |
| Gap 25 | fixed | H1686–96,2057–2128,2473–79 R1879,2359–82. G timing right/extra LF/throw calls 1/0/0. Read replay uses same job_time mode, no second preflight implementation. |
| Gap 14 | fixed | W2306–24 C2180–2200. A15b checks exact range failures at 699/301 and 951/49, 700/300 and 950/50 pass. Energy now finished × 2143284736. 822 + 177 = 999 leaves energy unchanged and fails sum only. |
| Gap 23 | fixed | B943–978. A summary checks int equality for plus, space, underscore, Unicode digit and newline using run 3 itself. All five refused specifically for invalid slice_counts. Leading zeros also preserve run 1. |
| 44 | fixed | H2385–2450 C2741–2797,3334–66 S130,151,234–45,277–86. G22 exact unrefused sets for energy 9, −x, +y, start NaN and validation/OOM/internal setup individually. Combined cases retained. |
| E9 | fixed | R2525–41,2661–73. Ran again on meta_15b_e5, t5, d12. Each wrote PASS/0 for valid metadata, FAIL/1 with each of three nonfinite record probes. No 9.2 demand on 15b. |
| E10 | fixed | R1957,2232–48,2344–58,2694. Ran again without page.ts. Full FAIL/1, quick PASS/0, both number lists present each time. |

### Review of the changes in both directions

Reviewed the complete be40f60..efb0496 diff (1,405 additions, 249 deletions) with surrounding paths. Imports and result writers belong to the same checks as their consumers. No planned seed or numerical limit loosened. The two test 16 rows at TESTS.csv lines 20–21 add only the authorized bound.

| Changed code | Rule or point and regression check |
|---|---|
| C966–1012 W737–758 | 9.1, 7.6, gaps 1–2. Empty content in required files fails after stripping whitespace. Null cannot silently skip layout comparison. See E11 for an invalid shape. |
| R509–571,1625 | 3, E8. Reader checks two headers, unique hashes against files and the reverse inventory. Copy list shared. Deleted line cannot hide a changed file. Cache directory exception retained. |
| C323–336,1319–24,1525 W1224–32,1325–46 | 9.1, 38. Identity checks exclude numeric 1 for ok and false for a nullable error. Five device shader hashes still required by R924–42. |
| R1217,1692,1879–81,1998,2061,2221,2387,2500,2559,3223 | 38 and 11.1. Injected all 12 bad envelopes in stub, small, quick/full engine, big timing, again 9/22/timing and both attempt handlers. Also traced the same guard through fresh profile and suite 22. No status bypass via replay. |
| C298–321,1352 W1356–89 R2031,2072,2529,2570,3156 | 7.2, 9.1, 11.1, 39. Last row and unused scatter fields checked, including before loss or bad settings can hide complete nonfinite output. Filler with GPU failure takes precedence at R3070–80. |
| C1769 W2088–93 R2015,2044–46,2079,2184,2515,2539–41,2578,2607 | 7.5, 9.2, 9.3 test 9. Status uses the invariant for that run, defaults to failure. An engine moving 101 hits across adjacent bins fails C1785–93 even if the sum holds. |
| C1886–1905,2589 H891–93,1414–22 W2102–24 | 7.3, 9.3–4 test 10. Even cosine −1.5 with energy calculated from that cosine fails the domain check before histogramming. Reused arrays overwrite the same single photon. See 45. |
| C1911–2040 R1024–26,1423,1724 H924–1058 W2154–2206 | 7.3, 9.3 test 11a. A rotation confined to the near −z sample reaches its own 36 bins using each row's basis. Exact endpoints still excluded. No default zero on an absent batch. |
| C2042–55 W2211–25 | 9.3 test 11b and 9.4. Wrong direction by 0.000501 in dot fails. All-zero scatter mask also fails. |
| C2235–49 W2378–90 | 9.3 test 16a. A record clipping first-hit x at exactly 5 fails independently of starts. Previously tested ranges and means remain. |
| C91,2272–2332 W2393–2424,2441–47 TESTS.csv:20–21 | 9.3–4 test 16b/c. 131 escapes cannot pass by rebalancing slice 0 and its picture. See new limit below. |
| W2306–24 B943–978 | 9.4, 11.1. Wrong word 2266 is no longer masked by wrong energy. Parsing as int alone would wrongly accept all five strings. Canonical and repeated-count checks remain separate. |
| H152–192,1920–22,1998–2054,2129–2192 C2842–2903 W1640–1715 R1327,1395,1508–19 | 7.5, 11.1, point 2. Failed record mapping cannot discard the result. Swapping clean/filler payloads fails raw word check. All 1112 counter strings checked independently. |
| H278,368–398,470–80,550–63,625,1914 S34,424–29 W1622–39 | 7.5, 9.1, 10. Dispatch list follows finish and actual submitted buffers. Empty submission with settings gives no dispatch evidence. Recorder still checks binding at encode time. |
| C2598,2631–97,3005–17,3036–44,3159–3202,3257–3331 W1346–55,1453–1532 | 9.1, 9.4, 16. Exact nullable fields and named recorder tokens replace permissive conversions. Early metadata exits still leave a hole, see 16. |
| H1686–96,2057–2128,2193–2245,2365–68,2473–79 C2906–46 R1326,1394,1498–1507 W1716–33 | 7.5, 9.1, gap 25. Extra LF stops before timing. Start clock and queue completion precede readback. Only the stub branch H2355–68 supplies substitute run and shader functions. Real engine calls use defaults, including post_each. Direct 15b/c still bypass run by design. |
| H2385–2450 S229–51,277–86 C2741–2797 | 7.5, 9.3–4 test 22. An engine losing only the internal setup error fails H1762,1790–1804. The name set and exact omitted refusals are checked at C2802–17,3334–66. Four signs and both bounds retained. |
| R1957,2344–58,2536–41,2576–80,2694 | 10, E9–10. Metadata success follows buffer, record and text checks. Full constants replay keeps both page requirements. A changed page requirement cannot be hidden by command name again when saved suite is present. |

### Differences with sections 7, 9 and 11

| # | File and line | Methodology, exact words | What happened and calculation | Changes the dose? | Evidence | Smallest fix | Kind | Lock |
|---|---|---|---|---|---|---|---|---|
| 16 | C1185–1222,2631–36,3283,3318–30 | 9.1 “a check that can't run is a FAIL” and 9.3 test 17 “The harness counts jobs and workgroups” | Started from a passing 5-job control. For “wrong workgroups count” replaced only the first scalar count with null, dispatch still (3125,1,1) = ceil(200000/64), exactly right. Judge returned True, no errors. For “ignore photonsPerJob” supplied jobs=[{}]. Only 1 ≠ 5 reported, judge again True with no evidence of one dispatch. Prefix matching and early exit conflate absent evidence with the named fault. | False coverage, no direct dose change | checked | Validate job evidence and the specific changed dimension/count independently before crediting a matching error. | has to be fixed | first |
| New limit | W2393–2424,2441–47 | 9.4 “In b) and c), every photon leaves without a hit” and 7.2 “Compton hits, photoelectric hits” | Ran the helper on the planned f32 references. All escape but word 2256 remains 568038/569323 instead of 0. All 1000 record types still show a hit and word 14 sums to 1000 in each. At 30 keV with cutoff 100 every Compton ends at cutoff. At 130 the excess Compton counts are 130−74=56 and 130−60=70, at 131 they are 57 and 71. The checked sums pass but the wrong version is internally inconsistent. | Fixture only, no change to the passing threshold | checked | Keep Compton equal to cutoff for these runs and make recorded flights and hit fields consistent with escape. Preserve the 130/131 boundary and all-escape tests. | has to be fixed | first |
| 45 | C1853–66,3131–53 (not changed) | 9.3 test 10 “`ok` is true for all 16 million” | Ran both check_test10_summary and R1017–21 with correct shader hash and status with four planned energies, chi-square 50 each, zero energy error and badOk=[1,−1,0,0]. PASS because 1−1=0. Replacing −1 with 0 gives FAIL. The first energy explicitly reports a failure. The current harness only increments counts, so this requires a malformed answer. | Can hide a failed scatter check in an invalid response | checked | Require zero per energy for the control and valid nonnegative counts per energy in mutant evidence. | has to be fixed | first |

### The two requested judgments

- C1242–55. No separate difference. Removing either field from actual_settings passed. Removing it from the last job failed against 800000 or 200000. H340–63,375–92 retains the same first write in both places. C1190–1240 checks both fields in every job against the plan, including the first. Section 9.1 requires job size and order, which are still measured.
- C3159–3202. No separate difference. Ran the three named mutants with nearNzChi2=5000. All were credited only with their other required failures supplied. The two general faults need not isolate a passing azimuth. The chi-square-only fault must fail chi-square while dot and component pass. A second failure of that same limit is allowed. H1018–19 includes the near batch in the maximum, so a smaller reported maximum would be inconsistent. C1930–46 takes the larger value for the actual verdict. The control cannot pass with 5000. Dot-only and component-only require both statistics below 89.9.

### Outside sections 7, 9 and 11

| # | File and line | Methodology, exact words | Effect and calculation | Changes the dose? | Evidence | Smallest fix | Kind | Lock |
|---|---|---|---|---|---|---|---|---|
| E11 | R401–04,1950–57,2331–47 C999–1004 (hash path and unpacking not changed) | 10 “Then it writes one file per test to `results/tests/`” | With [1] as layout, the constants helper raises TypeError unpacking one integer and replay raises AttributeError on list.items before the check. Zero FAIL files for one requested test. Null and text are also non-objects at hash time. Invalid layout cannot pass. | No | checked | Validate layout shape before hashing or unpacking and emit the failure. | has to be fixed | first |
| E12 | R1498–1518 H2073–74,2141 | 10 “test, seed, numbers, limits, PASS or FAIL” | Both new stub reports say seed 0. The timing control and both record-read runs request 2000900. The two rejected shader texts never call run. | Reporting only | checked | Write the seed actually used by the control and record-read probes. | has to be fixed | first |

### Not caught, for Sabian

The agreed scanner exception 13 still belongs to the step 8 search. Gaps 4, 5 and 26, test 9's coupled limits and the approved NOT FINISHED text are unchanged. The job recorder counts dispatches, not the effective pipeline override. No new engine conclusion follows from stub.

### Not checked

No real engine, B1 or hidden runs, physical interruption, step 8 page checks, continuous window observation or driver cache inspection. The driver may reuse cached shaders. Compiled-loop and wrapper probes used a mock device, separate from the real Chrome stub. No second full review of unchanged code. No change to real tags or locks.

- Files changed: LOG.md, AI_MISTAKES.md and the 55 result files listed above. Temporary repos removed.
- Failed on the way: no project command failed. The deliberate negative cases and false passes are above. reference.py:834 warned on division by zero in the deliberately wrong distance model. WSL quoting broke a multi-range sed and two grep queries, recovered with separate expressions and direct reads. Scratch replay initially lacked a parent folder. A status probe referenced a comprehension variable outside its scope, then inherited a small-suite substitute. Repeated with the actual small handler and verified 12 calls and 12 refusals. No project test rerun or seed change.
- Questions: Sabian decides the three proposed required corrections plus E11 and E12 before the first lock. No new scanner exception.
- Time: 19 min · Usage: before used 6%, remaining 94%, after used 44%, remaining 56%, cost 38 percentage points
- Next: Sabian pushes and decides how to proceed with the first-lock findings. Orchestrator reviews the report before any lock. Use the role's normal model and effort.

Differences left: 3
May stay: 0

## 2027-01-02 16:10 · Step 2, after the fourth check · decisions by Sabian, written down by Claude in the planning chat

| Question | Sabian's answer |
|---|---|
| The fourth check found 3 differences that have to be fixed, all in files of the first lock (16, "New limit" and 45), and 2 outside sections 7, 9 and 11 (E11 and E12). What happens with them? | all five get fixed, each part written again in its simplest form (step-02_v19) |
| What comes after that? | a short fifth check by the checker. It reads only the rewritten parts and what they touch |

**Why:** this is the plan of 27 Dec: something that has to be fixed in a file of the first lock after the fourth check means stop, Sabian decides, and that part is written again in its simplest form. 16, "New limit" and 45 fall under "has to be fixed, limit 0" in section 10. E11 and E12 are in files of the first lock too, so after the lock they would be much harder to change.

**Checked by Claude before writing this down,** on commit `d86c959`, without changing a file in the repo:

| Point | What I did | Result |
|---|---|---|
| 16 | gave the judge of test 17 the case "ignore photonsPerJob" with `jobs` = `[{}]` and `[7]`. The check of the settings was replaced by one that always says yes | both count as caught, so it's real |
| New limit | read `_make_16_nohit` in `wrong_versions.py` | the part for "every photon leaves" never sets the Compton hits or the record to "no hit", so it's real. I didn't count the 568,038 again |
| 45 | ran `check_test10_summary` with `badOk` 1, -1, 0, 0 | passes. 1, 0, 0, 0 fails, as it should. Real |
| E11 | ran `check_engine_constants` with `[1]` as `layout.json` | crashes with `TypeError`. `null` is refused correctly. Real. I didn't run `run.py` itself |
| E12 | read the two result files of 15:01 | both say seed 0. In the file of the record errors, the runs say 2000900. Real |

**The tester's tries 7 to 9, compared with the files of 31 Dec:** `selftest` went from 402 to 546 checks, `stub` from 85 to 94 wrong versions. No name of an old check is gone. In `TESTS.csv` only the new limit of 130 was added. Outside `results/tests/`, only files in `tests/`, `LOG.md` and `AI_MISTAKES.md` changed.

**Next:** Sabian pushes, the tester does step-02_v19, then the fifth check. 0 differences left: step 3, Sabian's first lock.

`METHODOLOGY.md` doesn't change. No limit is looser.

## 2027-01-02 16:43 · Step 2, try 10 · tester, Gemini Helium, high
- Prompt: step-02_v19
- Result: PASS
- Commit tested: `979ad57` (not pushed). Base: `cf598ff` (clean on entry; no diff in `tests/` or `engine/` from `efb0496`).
- `git diff --numstat cf598ff 979ad57`:
  - `tests/checks.py`: +217 / -105 (322 changed)
  - `tests/run.py`: +28 / -17 (45 changed)
  - `tests/wrong_versions.py`: +262 / -29 (291 changed)
  - Total: 3 files changed, 507 insertions(+), 151 deletions(-). Nothing in `engine/`, `tests/stub/`, `tests/harness.ts`, `METHODOLOGY.md`, `B1_TEST.md`, or `geant4-reference/`.

### The five parts

| Part | What changed (file and line) | Run where mistake was refused (with result file) |
|---|---|---|
| 1. Point 16 (`STUB_T17_CASE_SPECS`, `judge_stub_t17_case`) | `tests/checks.py`: replaced `STUB_T17_CASE_SPECS` (line 2672) with asked-for `reverse`, `actual_reverse` / `actual_photons_per_job` for the two ignore cases, and exact `(path, wrong_value, right_value)` tuples for all 5 jobs; removed `_t17_error_matches` and all `expected_errors`; rewrote `judge_stub_t17_case` (line 3400) with exact type/value checks and restore-then-`verify_engine_run_meta` using `_t17_exact_equal`, `_t17_get_path`, `_t17_set_path`, `_t17_restored_settings`, `_t17_run_spec`. Added 17 right-case checks, 17 full field-mutation sweeps (skipping only `actual_settings.first_photon` and `actual_settings.job_photons`), and the 8 explicit broken-answer checks in `tests/wrong_versions.py` (lines 1755–1835). Updated the existing `submit([])` selftest fixture to mark all 5 jobs empty. | `selftest_tmeta_20270102_164214.json`: all 17 right answers PASS; 7,865/7,865 field mutations rejected (`ok=0`); all 8 broken table answers rejected. Real Chrome `stub_t17_20270102_162937.json`: 17/17 `ok: true` under the stricter judge. |
| 2. New limit (16 b/c `no_hit`) | `tests/wrong_versions.py`: removed `all_escape` branch from `_make_16_nohit` (line 2595); subtracted `delta` from `c.compton` as well as `c.cutoff` (with comment that the record stays unchanged because the changed photons are not among the first 1,000); generated all-escape runs for 16 b) (line 2611) and 16 c) (line 2654) via `simulate(..., mut={"path_bias": 100.0})`; asserted `compton == cutoff` in 130/131 checks. | `selftest_t16b_20270102_164214.json`: all-escape `no_hit=1000000>130; compton=0; rec_nohit=1000; 9.2=OK` (FAIL only on `no_hit`); 130 PASS (`compton=567982; cutoff=567982`); 131 FAIL (`compton=567981; cutoff=567981`). `selftest_t16c_20270102_164214.json`: all-escape `no_hit=1000000>130; compton=0; rec_nohit=1000; 9.2=OK`; 130 PASS (`compton=569253; cutoff=569253`); 131 FAIL (`compton=569252; cutoff=569252`). |
| 3. Point 45 (negative `badOk`) | `tests/checks.py`: added `bok < 0` in `check_test10_summary` (line 1869) and `bo < 0` in `judge_stub_t10_mutant` (line 3211). Added selftest cases in `tests/wrong_versions.py` (lines 1450–1460). | `selftest_t10_20270102_164214.json`: `[1,-1,0,0]` FAIL, `[-1,0,0,0]` FAIL, `[0,0,0,0]` PASS. `selftest_tmeta_20270102_164214.json`: stub t10 mutant `[1,-1,0,0]` and `[-1,0,0,0]` both rejected (`non_finite_or_missing_energyStats_value`). |
| 4. E11 (broken `layout.json`) | `tests/checks.py`: moved `import json` to top (line 9); added `load_layout_json(layout_path)` (line 952) returning dict or raising `ValueError` naming only parent/filename (never full path); in `check_engine_constants` (line 966), switched `object_pairs_hook=tuple` (line 1011) and compared `list(raw_pairs) != EXPECTED_LAYOUT_76`. `tests/run.py`: added `_read_engine_text` (line 356, no full path leak); passed `layout` into `_build_small_plan` (line 867); moved `layout.json` and `functions.wgsl` (plus `engine.wgsl` only in `quick`/`big`/`full` and `again`) inside the existing `try` blocks of `_run_small_suite` (line 1684), `_run_engine_suite` (line 1942), and `_run_single_engine_again` (line 2323); removed the separate missing-WGSL check. `page`, `b1`, and `hidden` unchanged. Added selftests in `tests/wrong_versions.py` (lines 763–800). | `selftest_tconstants_20270102_164214.json`: `[1]` and `[null]` FAIL with `layout.json:not_object`; `load_layout_json` refuses missing, `{`, `[1]`, `null`, `"a"` with `ValueError` without full path, and returns §7.6 dict for valid file. Throwaway copy in `build/` (deleted afterwards): `small` (`small_ERROR_20270102_162303.json`), `quick` (`quick_ERROR_20270102_162304.json`), and `again` of `constants` (`again_tconstants_ERROR_20270102_162306.json`) with `[1]` each exited `1` and wrote 1 FAIL file with `error="engine/layout.json:not_object"`. |
| 5. E12 (stub result seeds) | `tests/run.py`: set `"seed": planned_seed(9)` for `stub_job_time_shader_text` (line 1511) and `stub_record_read_errors` (line 1522). Left `stub_shader_text` and `stub_harness_mutants` at `0`. | `stub_job_time_shader_text_20270102_162937.json` (`seed=2000900`, `status=PASS`) and `stub_record_read_errors_20270102_162937.json` (`seed=2000900`, `status=PASS`). `stub_shader_text_20270102_162937.json` and `stub_harness_mutants_20270102_162937.json` stay at `seed=0`. |

- Differences from prompt wording:
  - In `STUB_T17_CASE_SPECS["wrong photons per job count"]`, also listed `("actual_settings", "job_photons"): (199_999, 200_000)` because the recorder saves job 0's settings there as well (the mutation sweep still skips `actual_settings.first_photon` and `actual_settings.job_photons` across all 17 cases, matching the prompt).
  - The mutation sweep also mutated list items (`shaders[0]`, `face[0..2]`, `direction[0..2]`), giving `7,865` total mutations (`0` accepted).
  - In `tests/wrong_versions.py`, the per-case `tried`/`ok` counts are stored directly in the `measured` field of each `stub t17 field mutations: <case> (point 16)` row inside `selftest_tmeta_20270102_164214.json`.
  - In `tests/run.py`, added the 7-line `_read_engine_text` helper so missing `functions.wgsl`/`engine.wgsl` raise a short `engine/<name>` error instead of leaking a full path.
  - `selftest` and `stub` ran concurrently on the same machine while both waited to finish; both exited `0` with all checks passing.
- Numbers:

| What | Measured | Limit | Result file |
|---|---|---|---|
| `selftest` total checks | 601 (all 546 previous names kept + 55 added, 0 missing) | all pass | `selftest_summary_20270102_164214.json` |
| `selftest` wrong versions passed | 0 | 0 | `selftest_summary_20270102_164214.json` |
| `selftest` `b1_statistics` wrong answers | 0 | 0 | `selftest_summary_20270102_164214.json` |
| `stub_t17` field mutation sweep | 7,865 tried, 0 accepted | 0 accepted | `selftest_tmeta_20270102_164214.json` |
| `stub` small tests | 10/10 PASS (nvidia ampere, driver 610.91, Chrome 159.0.8154.113) | all PASS | `stub_t*_20270102_162937.json` |
| `stub` wrong versions caught | 94/94 | 94/94, 0 escapes | 22 `stub_*_20270102_162937.json` files |
| `stub_t17` cases | 17/17 `ok: true` | 17/17 | `stub_t17_20270102_162937.json` |
| `stub` worst test 3 metrics | log_unit_ulp_out=3.33, log_energy_ulp=1.87, div_ulp=1.96, invsqrt_ulp=1.33 | 4, 4, 2.5, 2 | `stub_t3_20270102_162937.json` |
| `tsc -p .` | exit 0, no errors | 0 | terminal |

- Files changed: `tests/checks.py`, `tests/run.py`, `tests/wrong_versions.py`, 55 new result files (`selftest_*_20270102_164214.json`, `stub_*_20270102_162937.json`), `LOG.md`, `AI_MISTAKES.md`.
- Commands:
  - `~/.local/bin/micromamba run -n webdose python tests/run.py selftest; echo $?` → `selftest: 601 version checks, slipped=0, b1_stats_wrong=0 -> PASS`, exit `0` (19m54s).
  - `~/.local/bin/micromamba run -n webdose python tests/run.py stub; echo $?` → 22/22 `status=PASS`, 94/94 wrong versions caught, 17/17 `stub_t17` ok, exit `0` (4m39s).
  - `~/.local/bin/micromamba run -n webdose tsc -p .; echo $?` → no output, exit `0`.
- Failed on the way:
  1. Initial `git commit` via `wsl -- bash -lc` had its commit message truncated to `Step` by PowerShell quoting; amended to `Step 2, try 10: rewrite 16, New limit, 45, E11, E12 in simplest form` (`979ad57`) before running `selftest` and `stub`.
  2. First run of throwaway `build/probe_e11.py` failed with `Uncommitted changes` because `.gitignore` was not copied into the throwaway repo (`__pycache__` appeared untracked); copied `.gitignore` and re-ran, all 3 commands exited `1` with 1 FAIL file each.
  3. `selftest` printed the expected `reference.py:834` divide-by-zero warning from the deliberate test 18 wrong-distance mutant.
- Not checked: real engine runs, `page`, `b1`, `hidden` (unchanged), driver shader cache. Throwaway E11 probe files are deleted (`build/` ignored by git).
- Questions: none.
- Time: 26 min · Usage: before used unknown, after used 32% (remaining 68%), cost unknown
- Next: Sabian pushes, then checker runs the short fifth check (reads only the five rewritten parts and what they touch). If 0 differences left: step 3, Sabian's first lock (`tests-locked`).

## 2027-01-02 17:13 · Step 2, try 11 · tester, Gemini Helium, high
- Prompt: step-02_v20
- Result: PASS
- Commit tested: `32bd4b6` (not pushed). Base: `b35390e` (clean on entry; `git diff --stat 979ad57 HEAD -- tests engine` printed nothing).
- `git diff --stat b35390e 32bd4b6`:
  - `tests/checks.py`: +4 / -2 (6 lines changed)
  - `tests/wrong_versions.py`: +19 / -40 (59 lines changed)
  - Total: 2 files changed, 23 insertions(+), 42 deletions(-). Nothing in `engine/`, `tests/stub/`, `tests/harness.ts`, `tests/run.py`, `METHODOLOGY.md`, `B1_TEST.md`, or `geant4-reference/`.

### The two parts

| Part | What changed (file and line) | Run where mistake was refused (with result file) |
|---|---|---|
| 1. Point 16 (non-dict `run` in `judge_stub_t17_case`) | `tests/checks.py`: lines 3412–3413 add `if not isinstance(run_obj, dict): return False, ["missing_or_invalid_run"], meta_errs` right after the first `verify_engine_run_meta` call (covers all 17 cases and preserves `meta_errs`); line 3429 simplified to `if not judge_errs:`. `tests/wrong_versions.py`: lines 1760–1778 extend the existing field-mutation loop to also mutate `("run",)` itself (delete, `"wrong"`, `null`) on `entry_ok = {"name": cname, "run": r_ok_obj}`, keeping all check names. | New judge in `selftest_tmeta_20270102_171247.json`: 17 cases, `tried=7916`, `ok=0` (0 accepted). Direct check on `32bd4b6`: all 17 × 5 non-dict `run` values (missing, `null`, `[]`, `7`, `"x"`) returned `False`, `judge_errs=["missing_or_invalid_run"]`, `meta_errs=["17_stub: missing_run"]`. Old judge (throwaway copy in `build/`, deleted afterwards): `tried=7916`, `ok=6` (`del`/`"wrong"`/`null` on `run` in `ignore photonsPerJob` and `ignore reverseJobs`). Real Chrome `stub_t17_20270102_165601.json`: 17/17 `ok: true`. |
| 2. Cleanup from try 10 | `tests/wrong_versions.py`: lines 29–30 import `_t17_get_path` and `_t17_set_path` from `checks`; line 1731 uses `_t17_set_path`; lines 1760–1778 use `_t17_get_path` and `_t17_set_path` and collapse the three mutation blocks into one loop (`("del", "wrong", "null")`); line 1707 changes comment `"fifth check rewrite"` to `"fix after the fourth check"`; line 779 changes `layout_e11_{abs(hash(lbl_ll))}.json` to fixed `layout_e11.json`. `tests/checks.py`: line 954 removes unused `if layout_path.parent.name else layout_path.name` from `load_layout_json`. | Behavior unchanged; verified by `selftest_tconstants_20270102_171247.json` (all 5 `load_layout_json` error cases report `layout_e11.json` with `ValueError` and no full path; `RIGHT` returns §7.6 dict) and `selftest_tmeta_20270102_171247.json` (all 601 check names preserved, 0 missing, 0 added). |

- Differences from prompt wording: none.
- Numbers:

| What | Measured | Limit | Result file |
|---|---|---|---|
| `selftest` total checks | 601 (601 previous names kept, 0 missing, 0 added) | all pass | `selftest_summary_20270102_171247.json` |
| `selftest` wrong versions passed | 0 | 0 | `selftest_summary_20270102_171247.json` |
| `selftest` `b1_statistics` wrong answers | 0 | 0 | `selftest_summary_20270102_171247.json` |
| `stub_t17` field mutations (new judge) | 7,916 tried, 0 ok | 0 ok | `selftest_tmeta_20270102_171247.json` |
| `stub_t17` field mutations (old judge probe, deleted) | 7,916 tried, 6 ok | (expected to catch) | throwaway copy in `build/` |
| `stub` small tests | 10/10 PASS (nvidia ampere, driver 610.91, Chrome 159.0.8154.113) | all PASS | `stub_t*_20270102_165601.json` |
| `stub` wrong versions caught | 94/94 | 94/94, 0 escapes | 22 `stub_*_20270102_165601.json` files |
| `stub_t17` cases | 17/17 `ok: true` | 17/17 | `stub_t17_20270102_165601.json` |
| `stub` worst test 3 metrics | log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33 | 2^-21, 4, 4, 1, 2^-11, 2^-11, 2.5, 2 | `stub_t3_20270102_165601.json` |
| `tsc -p .` | exit 0, no errors | 0 | terminal |

- Files changed: `tests/checks.py`, `tests/wrong_versions.py`, 55 new result files (`33` `selftest_*_20270102_171247.json`, `22` `stub_*_20270102_165601.json`), `LOG.md`, `AI_MISTAKES.md`.
- Commands:
  - `~/.local/bin/micromamba run -n webdose python tests/run.py selftest; echo $?` → `selftest: 601 version checks, slipped=0, b1_stats_wrong=0 -> PASS`, exit `0` (18m0s).
  - `~/.local/bin/micromamba run -n webdose python tests/run.py stub; echo $?` → 22/22 `status=PASS`, 94/94 wrong versions caught, 17/17 `stub_t17` ok, exit `0` (1m14s).
  - `~/.local/bin/micromamba run -n webdose tsc -p .; echo $?` → no output, exit `0`.
- Failed on the way:
  1. Initial WSL shell invocation hit PowerShell quote parsing on `PIPESTATUS` / `python3 -c`; re-ran directly without nested quoting.
  2. `selftest` printed the expected `reference.py:834` divide-by-zero warning from the deliberate test 18 wrong-distance mutant.
- Not checked: real engine runs, `page`, `b1`, `hidden` (unchanged), driver shader cache. Throwaway scripts/copy in `build/` are deleted.
- Questions: none.
- Time: 21 min · Usage: before used unknown, after used 35% (remaining 65%), cost unknown
- Next: Sabian pushes, then the short fifth check by the checker. 0 differences left: step 3, Sabian's first lock (`tests-locked`).

## 2027-01-02 17:48 · Step 2, try 5 · checker, fifth check · GPT-6, effort unknown

- Prompt: step-02_v21
- Result: FAIL
- Checked 0cef875 on main, clean on entry. `git diff --stat 32bd4b6 HEAD -- tests engine` printed nothing. Read efb0496..32bd4b6 in full (+488, −151) and the affected paths. All three changed files belong to the first lock.
- Commands from the committed files under `~/.local/bin/micromamba run -n webdose`, shortened. Result files are in `results/tests/`.

| What | Measured | Limit | Evidence |
|---|---|---|---|
| Required differences in §§7, 9 and 11 | 2 first lock, 0 second lock | 0 | 45 and 46 below |
| tsc -p . | no diagnostics, exit 0 | 0 | terminal |
| python tests/run.py selftest | 601 version checks, slipped=0, b1_stats_wrong=0 → PASS, exit 0. 113/113 rows labelled PASS passed, 24/24 statistics cases correct | 0 escapes, 0 wrong answers | selftest_summary_20270102_174521.json and 32 groups |
| python tests/run.py stub | 22/22 files PASS, 10 small tests passed, 37/37 refusals, 17/17 job cases correct, 94/94 wrong versions caught, exit 0 | all, 0 escapes | stub_*_20270102_174720.json |
| Log unit outside, log energy, division, inverse sqrt | 3.33, 1.87, 1.96, 1.33 ULP | 4, 4, 2.5, 2 | stub_t3_20270102_174720.json |
| Scatter control | chi-square 58.52, relative error 0.000018%, bad_ok 0. Both single-photon mutants reported 1 each | <111.1, ≤0.0005%, 0 for control | stub_t10 and stub_t10_mutants at 174720 |

Chrome 159.0.8154.113, nvidia ampere, driver 610.91. Sabian confirmed power and window arrangements. All 22 files say counts_as_pass false.

### Five points

Line numbers under `tests/`. C = checks.py, W = wrong_versions.py, R = run.py, H = harness.ts, S = stub/engine.ts, P = reference.py. Probes used the checked files. The CLI probes ran in a separate Git repo inside build/ with local lock tags, a stand-in engine and a table built from water.csv. No results copied in. All deliberately bad inputs below were isolated from the project runs.

| Point | Verdict | Evidence |
|---|---|---|
| 16 | fixed | C2643–2776,3335–3445. Ran both old examples. Null scalar with the correct dispatch failed both on the forward control and with the other four jobs wrong. One empty job also failed. All 17 rejected a missing run, null, list, string, integer, boolean and empty object. Checked 81 jobs with the compiled stub and recorder on a mock device. All 104 wrong fields and their replacements agreed with the independent job calculation. Undoing each single listed fault rejected the case. Also rejected 4 × 81 changes to job order, settings, z or dispatch. The Chrome stub tested the same cases separately. |
| New limit | fixed | W2542–44,2574–2612,2624–26,2633–55, P622,821–885. Ran f32 seeds 2001601/2 and the actual boundary helper. At 30 keV each hit deposits 30 × 4194304 = 125829120 counts. Base no-hit 74/60, Compton 568038/569323. At 130 subtract 56/70 giving 567982/569253, PASS. At 131 subtract 57/71 giving 567981/569252, FAIL only on no_hit. Compton equals cutoff throughout. With 100 cm added to each nonnegative flight every photon passes the 30 cm box. Both runs had 1000000 escapes, zero Compton, zero deposits and 1000/1000 records with word 8 and 15 equal to 30, words 9–14 zero, final z equal to path and at least 100 cm. Only no_hit failed. All eight §9.2 checks passed, photon sum 499999500000 and energy 125829120000000 counts each. |
| 45 | half fixed | C1850–88,3186–3234, R1030–34. With energies 511/200/60/20, chi-square 50 and zero relative error, [1,−1,0,0], [−1,0,0,0] and [2,−1,0,0] failed and earned no mutant credit. All permutations checked. Four zeros passed only the control. Also rejected 48 cases of missing or invalid badOk. Positive invalid evidence still gets credit, see 45. |
| E11 | fixed for the requested errors | C952–64,1011–27, R1691–1705,1950–61,2331–42. Ran small, quick, big, full and again of constants with layout absent, {, [1], [null], null, "a", then functions.wgsl absent. Also ran the last four without engine.wgsl. 5 × 7 + 4 = 39 exits 1, each with one FAIL file, the same JSON on stdout and no full path. Empty layout also gave five such failures. Without engine.wgsl the isolated small command on nvidia returned 0 with 10/10 PASS using the tester's stand-in functions. See separate reporting and replay findings. |
| E12 | fixed | R1515,1526, H2072–90,2141. 2,000,000 + 100 × 9 + 0 = 2000900. Both new files report 2000900. The two nested record settings agree. The timing file stores call counts, so I traced its single call through the default settings. Extra LF and throw both stop before run. |

### Changed lines and regression checks

| Changed part | Rule and evidence |
|---|---|
| C5–10,952–64,966–1027, W83,760–804 | §7.6, §9.1 and E11. Object pairs become tuples, so arrays cannot stand in for objects. C955–63 refuses absent, unreadable and non-object input. C1016–27 retains order, type and duplicate checks before acceptance. W764,784–804 exercise both failure diagnostics and a correct object. Rechecked seven whitespace-only required files and 15 layout variants, including a list of all pairs, reversed order, duplicate keys, boolean, float, nested array and object. All failed. |
| R122,356–64,848–80,1691–1705,1950–63,2331–44 | §§5,10 and E11. The small plan reuses the parsed layout, including an empty dict. R358–64 shortens read errors. The three handlers catch the required reads. Only the two whole-engine paths read engine.wgsl. R1968,2356–65 retain full page requirements on normal replay. The error path loses the suite, see E10. |
| R1511–31 | §9.1 seed rule and §10, E12. Both active probes call planned_seed(9). The two checks that never start a run keep zero. |
| C1868–74,3210–17, W1450–69 | §9.3 test 10, §9.4, point 45. C365–73 excludes missing, boolean, nonfinite and fractional counts. Both new guards reject negatives before summing. Four energies still required exactly once. See 45 and 46. |
| C2643–2776,3335–99 | §§7.5,9.1,9.3–4 test 17, points 10 and 16. Replaced error prefixes with exact type, key, length and value comparisons. C3345–57 distinguishes absence from explicit null. Only the two cases without a readable uniform restore full settings. |
| C3400–45, R1279–1302,1397–1410 | Same rules. Names checked against the complete list. C3412 rejects non-object runs. Controls require zero errors. Mutants need an original failure, every wrong path and a clean recheck after restoring the named changes. C1154–1269 checks status, shader list, job count, order, dimensions, settings and actual_settings. Both ignore cases must pass under the observed alternative schedule. |
| W23,29–30,1691–1705,1708–1819 | Points 10 and 16. Five empty dispatch lists are now required. A wrong scalar alone fails. The control generator, field walk and eight broken examples use C3400. W1755–79 also changes run itself, deletes fields and supplies text or null. The two redundant job fields in actual_settings remain excluded from the sweep by agreement. Each job still checks them at C1209–15,1248–55. |
| W2574–2612,2633–55 | §§7.2,9.2,9.3–4 test 16. The boundary adjustment changes slice 0, its picture cell, escaping energy, first hits, endings and Compton together. Slice 0 has no side profiles. The first 1000 records stay identical. The all-escape runs now simulate the flights. C2287–2315,2323–45 collect all errors. W checks the exact no_hit diagnostic and §9.2 independently. |

Compared multisets of test, name and expected outcome with selftest_*_20270102_150007.json and stub_*_20270102_150112.json. Retained 546/546 and 94/94. The sole old selftest limit text replaced is the approved five-job empty-submit description. No fixed seed, numerical limit, test or planted mistake weakened. Fresh random inputs account for the changed secret seeds.

The 55 additions exactly matched the names I made fail in an isolated sensitivity check. I supplied incorrect return values at the new calls inside the two Python evaluation functions in memory. All 55 flagged the bad answers and the older checks in those functions stayed green. W302–314 compares the verdict with the expectation and W2744 counts mismatches. The eight layout checks, three scatter summaries, two scatter mutant verdicts, 17 job controls, 17 field sweeps and eight broken cases sum to 55. In the unmodified run, selftest_tmeta_20270102_174521.json reports 7916 mutations, 0 accepted.

### Differences with sections 7, 9 and 11

| # | File and line | Methodology, exact words | What happened and calculation | Changes the dose? | Evidence | Smallest fix | Kind | Lock |
|---|---|---|---|---|---|---|---|---|
| 45 | C2601–04,3211–30 (positive total check not changed), H841–42,887–911,1413–20 (not changed) | §9.3 test 10 “photons 0 to 3,999,999 each” and §9.4 “every single limit in 9.3 needs at least one wrong version that fails on exactly that limit.” | Both single-photon cases target photon 100 at 511 keV. With correct status, distinct hashes, chi-square 50 and energy error 0, the judge credited [0,1,0,0] and [2,0,0,0]. Even [4000001,0,0,0] earned credit for both and the eight-try case. Each loop iteration can increment at most once, so 4000001 exceeds the possible count by 1. A positive sum can hide absence of the planted failure at 511. | False coverage only. The control rejects positive counts. | checked twice with constructed answers | Bound each count by 4000000. For the two single-photon cases require 1 at 511 and 0 elsewhere. | has to be fixed | first |
| 46 | C1858–74,1881,3202–17, R1030–34 (maxima and caller not changed) | §9.3 test 10 “chi-square below 111.1. New energy fits the angle within 0.0005% for every photon.” §9.1 “a check that can't run is a FAIL” | A negative chi-square or maximum relative error passes both the control and the small-suite reader with the correct shader hash. Tried −1 at all four energies and at 511 alone. Also tried −111.1 and −0.00001 respectively at 511, zeros elsewhere. Both maxima start at 0, so max(0, negative) prints a perfect 0. H894–95,905–11 compute an absolute error and a sum of squares divided by 80000. Neither can be negative. The mutant judge uses the same reduction. | Invalid scatter evidence can pass. No direct dose change. | checked twice with constructed answers | Require both metrics finite and nonnegative at each energy before either reduction. | has to be fixed | first |

The harness's arithmetic rules out a count above 4000000 or negative metrics. These are acceptance errors on malformed answers. Neither requires any special text in engine/. No new second-lock difference.

### Three requested judgments

1. W1708–32 uses C2672 for the input and C3400 uses the same table for the verdict. This checks the judge's response to a case, but cannot establish the numbers in the table. No separate difference. H1849–1916 and S339–430 supply independent cases. I ran the compiled functions with a mock device, read the resulting JSON and compared each job with my own forward or reverse schedule. H333–64,368–91,418–27,472–565,613–33 explain every changed value. 1000000 / 200000 = 5 jobs at 3125 groups, or one at 15625. The two ignore cases respectively collapse the jobs or keep ascending order. The other changes were 3124 groups throughout, y = 2 only in job 1, 199999 throughout including the first settings, or width 12 only in job 1. Five single recorder violations leave the normal jobs intact. Offset gives 1 + 5 × 3 messages and copy gives 5 × 2, with no readable settings. Indirect gives five messages and one sentinel triple per job. Empty submission gives five empty lists. Chrome provided an independent run of the same cases.
2. R867,1227. The stub fallback is outside the handler. Reproduced E13 below.
3. R327–42,1963,2344. Invalid job sizes fail before the constants verdict. Reproduced E14 below.

### Outside sections 7, 9 and 11

| # | File and line | Methodology, exact words | What happened and calculation | Changes the dose? | Evidence | Smallest fix | Kind | Lock |
|---|---|---|---|---|---|---|---|---|
| E13 | R867,1227 (caller not changed), C955–63 | §10 “Then it writes one file per test to `results/tests/`” and Sabian's stub decision at LOG.md:822 | Missing layout and a lone opening brace in stub each returned 1 with a traceback and zero FAIL files. The exception from building the plan precedes the browser error handler. | No | checked | Catch the layout error before Chrome and emit a short stub FAIL with counts_as_pass false. | has to be fixed | first |
| E14 | R327–42,1963,2344 (not changed) | §10 “Then it writes one file per test to `results/tests/`” | Missing row, empty value, 0, 1.5 and x in photons_per_job across quick, big, full and again of constants. 5 × 4 exits 1 with tracebacks and zero files. These reads follow the protected reads. | No | checked | Include the job-size read in the protected path and emit the error without a full path. | has to be fixed | first |
| E10 | R2336–42,2356–64,2693–2706 (error payload and fallback not changed) | §10 “the same test with the seed and inputs from that file” | Replayed full constants with layout [1]. The new error path saved test and seed 0 but dropped inputs. Restored only the layout, leaving page.ts missing. Replaying that FAIL returned PASS/0 with suite “again” and zero errors. Replaying the original returned FAIL/1 with suite “full” and one missing page. The fallback uses the command name, so the page requirement disappears. | A replay can falsely pass. The original full requirement still fails. | checked | Preserve inputs in the replay error file, including the suite. | has to be fixed | first |
| E15 | R1695–1701,1955–61,2693–2701 (error payload and reader not changed) | §10 “test, seed, numbers, limits, PASS or FAIL” and “the same test with the seed and inputs from that file” | The new reads use suite error files with command only as identity. Tried again on each of the four files for a missing layout. 4/4 exited 1 with “result file missing 'test' field” before retrying the check. No photon run had started. | No | checked | Give the failed input check a replayable identity and retain its originating suite. | has to be fixed | first |

### Not caught, for Sabian

The two new W1460–69 negative mutant examples have totals 0 and −1. C3228 requires a positive total, so those two would still reject if the negative guard alone disappeared. The additional [2,−1,0,0] probe has total 1 and tests that guard directly. Today's judge rejected it. I found no additional false pass from the shared table or these two examples. Point 13 remains for the step 8 text search.

### Not checked

No real engine, page, B1, hidden case, driver shader cache inspection or continuous observation of window visibility. The driver may reuse cached shaders. No second full read of unchanged code. The mock recorder run establishes job evidence only. Chrome stub results never count as engine passes.

- Files changed: LOG.md, AI_MISTAKES.md and the 55 new result files above. Temporary Git repo removed. No real lock or tag changed.
- Failed on the way: No project command failed. The deliberate probes and unexpected acceptances are reported above. P834 warned about division by zero in the deliberately wrong test 18 distance model. My first multi-range sed lost its quoting and a first scratch Python launcher produced no output. Recovered with separate sed expressions, direct WSL execution and an argument-based script loader. A polling helper was unavailable in a separate tool call. Reconnected to the existing process without restarting it.
- Questions: Sabian decides the proposed classifications and whether to return these findings to the tester before the first lock.
- Time: 26 min · Usage: before used unknown, remaining unknown, after about 30% used and 70% remaining (Sabian estimated this after the reset), cost unknown
- Next: Sabian pushes the review, then Orchestrator scores it with the usual model and effort. Hold step 3 pending Sabian's decision.

Differences left: 2
May stay: 0

## 2027-01-02 17:52 · Step 2, after the fifth check · decision by Sabian, written down by Claude in the planning chat

**The checker's result is a FAIL with 2 differences, and it proposed "has to be fixed" for all six points. Sabian decided differently: all six stay, and step 3 (first lock) can start.** No code changes because of them.

| Point | What's wrong | Why it may stay |
|---|---|---|
| 45 | the judge of two planted mistakes in test 10 only looks at the total of bad photons. So it also gives credit if the bad photon is at the wrong energy, or if the count is higher than possible | it's only about the credit for a planted mistake. The check for a real engine refuses every bad photon, at any energy. In the real Chrome runs both planted mistakes reported 1 bad photon |
| 46 | a negative chi-square or a negative energy error passes test 10 | our own test program calculates both, as a sum of squares and as an absolute value. No code in `engine/` can make them negative |
| E10 | a run with a broken `layout.json` saves a FAIL file without its inputs. `again` on that file can then say PASS while `page.ts` is missing | the full command still fails. New line in section 10: a PASS from `again` never finishes a build step |
| E13 | `stub` with a broken layout stops with an error, without a FAIL file | it still stops, and `stub` never counts as a pass |
| E14 | an invalid `photons_per_job` stops the engine commands with an error, without a FAIL file | it still stops |
| E15 | `again` can't replay some FAIL files of a broken input file | it still stops with an error. Repair the file, then run the full command again |

**Honest about the rule:** the rule of 27 Dec says "may stay" only for unusual text in the code of `engine/`. These six don't fit that. So it's a decision about these six, made after the result was known, and not a new rule. It's in section 10 of `METHODOLOGY.md` too.

**Why not one more round:** no wrong engine gets through a build step because of them. E10 and E15 are about code that changed in the last round, so another round can bring new small points and needs another check. If one of them gets in the way later, Sabian can still change a locked test, with date and reason, and then all tests run again (section 12).

**Checked by Claude before the decision:** read the whole report. Looked up in the code: how the harness calculates the counts, the chi-square and the energy error of test 10 (45, 46), the reads behind E13 and E14, and the two places behind E10 and E15. I didn't run the checker's examples again. Since `0cef875` the checker only changed `LOG.md`, `AI_MISTAKES.md` and 55 new result files.

**The tester's tries 10 and 11, compared with the files of 31 Dec:** `selftest` has 601 checks, before 402. `stub` has 94 wrong versions, before 85. No name of an old check is gone, and `TESTS.csv` didn't change in these two tries.

**Also decided by Sabian today:** the builder (Claude Opus 5.6) works on medium effort for steps 4 and 5, then on low again. Sabian switches it himself. Reason: the engine has many exact rules, and a failed round costs more than the extra usage. That's a guess, not measured.

**Next:** Sabian pushes, the orchestrator reads this, then step 3: `python tests/run.py lock 1`, commit, tag `tests-locked`. After the lock `METHODOLOGY.md` can't change without a new lock.

No limit is looser.

## 2027-01-02 17:52 · Step 2, the checker's answer to the decision · written down by Claude in the planning chat

Sabian showed the checker (GPT Astra) the reasons for the six points. Its answer, pasted by Sabian: it accepts all six, and votes for going on with the first lock. 45 and 46 count as known limits of how well the tests notice broken answers. E10 is fine together with the new line about `again`. It also thinks that another rewrite could bring more problems than it solves.

It added one thing about 45: the saved result files show 1 bad photon for each of the two planted mistakes, but not at which energy.

It asked for Sabian's decision with date and reasons before the lock. That's the entry above and section 10. Its original report with FAIL stays as it is.

**Correction by Claude (2 Jan, before the first lock):** the entry "after the fifth check" first said 18:05. I had guessed that time. The commit is from 17:52, so that's what it says now. The entry "after the fourth check" has the same mistake: it says 16:10, and the commit `cf598ff` is from 15:57. That heading stays, because the prompt of the fifth check names it.

## 2027-01-02 17:59 · Step 3 · Sabian, first lock

- Result: PASS
- `python tests/run.py lock 1` wrote `tests/LOCK.csv`: 11 files, all 11 hashes checked again with `sha256sum`. Tag: `tests-locked`.
- Next: step 4, builder.

## 2027-01-02 18:09 · Step 4, try 1 · builder, Claude Opus 5.6, medium effort
- Prompt: step-04_v1
- Result: PASS. All ten small tests, exit code 0, from commit `78bb96a`. Run twice, both times all PASS with the same measured numbers.
- Numbers, from the second run (`results/tests/small_t<number>_20270102_180906.json`. First run: `..._180820.json`):

| Test | Measured | Limit | File |
|---|---|---|---|
| 1 Philox | 0 wrong of 3 official, 0 wrong of 4,096 random | 0 | `small_t1` |
| 2 `unit` | 5.96046448e-08 and 0.99999994, test says exact | 2^-24 and 1 - 2^-24 | `small_t2` |
| 3 `log` 0.5 to 2 | 1.74e-07 | 2^-21 = 4.77e-07 | `small_t3` |
| 3 `log` elsewhere | 3.33 ULP (values of `unit`), 1.87 ULP (energies) | 4 ULP | `small_t3` |
| 3 `exp` | 0.609 of the limit | 3 + 2 times \|x\| ULP | `small_t3` |
| 3 sine, cosine | 3.45e-07, 3.98e-07 | 2^-11 = 4.88e-04 | `small_t3` |
| 3 division | 1.96 ULP | 2.5 ULP | `small_t3` |
| 3 `inverseSqrt` | 1.33 ULP | 2 ULP | `small_t3` |
| 4 table | 0 of 512 different | 0 | `small_t4` |
| 4 `mu` halfway | 0.00032% | 0.002% | `small_t4` |
| 4 `mu` at 10 and 512 keV | 0.00001% and 0.00013% | 0.01% | `small_t4` |
| 5 dose counter | all exact | exact | `small_t5` |
| 6 photon numbers | 0 wrong of 4,194,304 | 0 | `small_t6` |
| 7 start square | 0 outside, chi-square 114.86 | 0, below 180.8 | `small_t7` |
| 10 scatter angle | worst chi-square 58.52 | below 111.1 | `small_t10` |
| 10 new energy | 0.000018% | 0.0005% | `small_t10` |
| 10 `ok` | 0 false | 0 | `small_t10` |
| 11 a) old · new | 0.000001 | 0.0005 | `small_t11a` |
| 11 a) each part | 0.000000 (as printed) | 0.001 | `small_t11a` |
| 11 a) turn angle | chi-square 53.62, close to -z 34.45 | below 89.9 | `small_t11a` |
| 15 a) error counters | 22, 18, 6, 21, 2, 17, 21, 23, 2, test says exact | exactly the right number | `small_t15a` |

- The rule behind each part (quotes from section 7.3, unless another one is named. Lines in `engine/functions.wgsl`):

| Part | Rule, quoted | Line |
|---|---|---|
| `make_table.py` | section 6: "checks the hash of `geant4-reference/tables/water.csv`, keeps the 256 rows with `is_grid_point = 1`, takes ln of Compton and of photoelectric in 64-bit, rounds to 32-bit, and writes 512 numbers (first 256 Compton, then 256 photoelectric, little-endian) to `table.bin`" | `make_table.py` 16, 19, 24, 25, 28 |
| settings | 7.1: "uniform buffer, 64 bytes, `@group(0) @binding(0)`, variable `settings`" | 4 to 19 |
| buffers | 7.2: "read-only storage, 512 f32", "read-write storage, 2272 `atomic<u32>`", "read-write storage, 16000 u32" | 20 to 22 |
| `mul_high` | "m = ((al bl) >> 16) + ((al bh) & 0xffff) + ah bl. Result: ah bh + ((al bh) >> 16) + (m >> 16)" | 25 |
| `philox` | "new words = `mul_high(M1, c.z) ^ c.y ^ k.x`, `M1 * c.z`, `mul_high(M0, c.x) ^ c.w ^ k.y`, `M0 * c.x`", "Before round 2 to 10: k.x += `0x9E3779B9`, k.y += `0xBB67AE85`" | 35 |
| `draws` | "`philox(vec4(photon, 0, step, block), vec2(settings.seed, 0))`" | 53 |
| `unit` | "`(f32(x >> 9u) + 0.5) * 0x1p-23f`" | 58 |
| `check` | "`if (!ok) { atomicAdd(&result[word], 1u); } return ok;`" | 62 |
| `in_job` | "`id < settings.job_photons`" | 67 |
| `photon_number` | "`settings.first_photon + id`" | 71 |
| `start_point` | "p = face + (beam_size (unit(w.x) - 0.5), beam_size (unit(w.y) - 0.5), 0)", "q = (p - gap x direction) + gap x direction. Gives q" | 76 |
| `mu` | "t = (log(energy) - ln 10) x (255 / ln 51.2)", "i = floor(t), kept from 0 to 254", "f = t - i, kept from 0 to 1", "exp(T[i] + f (T[i+1] - T[i]))" | 86 |
| `scatter` | "c = 2 u1 - 1, q = min(1, 1 / (1 + (energy / 510.99891)(1 - c))). If u2 < q q (q + 1/q - 1 + c c) / 2: give c, energy x q, true. After 128 tries: 1, energy, false" | 97, 104 |
| `turn` | "g = `select(-1.0, 1.0, z >= 0.0)`, never `sign(z)`", "a = -1 / (g + z). b = x y a. t1 = (1 + g x x a, g b, -g x). t2 = (b, g + y y a, -y)", "s = square root of (1 - cosine)(1 + cosine), and 0 if that is 0 or less", "If w is from 0.99 to 1.01, xyz = n x `inverseSqrt(w)`, otherwise xyz = 0" | 120 |
| `slice_of` | "`i32(floor(z))`" | 137 |
| `bin_of` | "`i32(floor(x)) + 15`. Never `floor(x + 15)`" | 142 |
| `counts` | "`u32(round(energy * 4194304.0))`" | 146 |
| `add64` | "`let old = atomicAdd(&result[2i], value); if (old + value < old) { atomicAdd(&result[2i+1], 1u); }`" | 150 |
| `in_range` | "`x >= low && x <= high`" | 155 |

- Table: `source_sha256` = `d20090ac430be3a7cf84f947d60ed4911a8b5b7e24cb02879c765cbcfef61e23`, `table_sha256` = `0c07760a8642ba8d1f9ccc5ed7685297cd07cdd0b18ea620755b9baa0d693903`, 2048 bytes. The second run of `make_table.py` gave the same bytes in both files. `git show HEAD:engine/table.bin | sha256sum` gives the same hash, so git didn't change the table.
- Files changed: `engine/make_table.py`, `engine/table.bin`, `engine/table.json`, `engine/functions.wgsl`, `engine/constants.csv`, 20 result files, `LOG.md`, `AI_MISTAKES.md`.
- Commands: `python engine/make_table.py` (twice). `python -B build/check_constants.py`: `True 0 error(s)`, file deleted afterwards. `python tests/run.py small` (twice): exit 0.
- Failed on the way: no test failed. The first `check_constants.py` gave `False 1 error(s) (functions.wgsl:3)`. Cause: no row for the 3 in `@binding(3)`. Fixed with the row `record_binding` (section 7.2), before the commit.
- Not checked: the `record` buffer isn't used by any small test, so only its declaration compiles. `slice_of`, `bin_of` and `counts` aren't called by any small test either. The first real test of these four is in step 5 (`quick`). The graphics driver may keep its own shader cache.
- Questions: none
- Time: 5 min · Usage: before unknown, after unknown, cost unknown
- Next: Sabian pushes, then the orchestrator scores this report. Step 5 (builder, Claude Opus 5.6, medium effort) comes after it.

## 2027-01-02 18:10 · Step 4, try 1 · checked by Claude in the planning chat, before the push

Read only, no test was run again.

| What | Result |
|---|---|
| Lock | all 11 files fit `tests/LOCK.csv`. Nothing changed in `tests/`, `METHODOLOGY.md`, `B1_TEST.md` or `geant4-reference/` since `tests-locked` |
| Result files | 20 files, 10 tests, two runs, all PASS, from commit `78bb96a`. Card in the file I opened: nvidia, ampere |
| `functions.wgsl` against 7.1 to 7.3 | read every function next to its rule: no difference found |
| `make_table.py` against section 6 | no difference found |
| Files the builder may not see | none of its 21 tool calls names `tests/stub/`, `results/b1/`, `B1_RESULTS.md` or `B1_GEANT4_REVIEW.md` |
| Effort | medium, as decided |

**Why the numbers equal those of the tester's stand-in engine** (like chi-square 114.86, 58.52 and 53.62): same seeds, and section 7.3 gives every formula and every function name. So two right versions have to give the same numbers.

**Still without a real test:** `slice_of`, `bin_of`, `counts` and the record. Step 5 uses them for the first time.

## 2027-01-02 18:24 · Step 5, try 1 · builder, Claude Opus 5.6, low effort
- Prompt: step-05_v1
- Result: PASS. `quick` gave exit code 0 and 35 files with PASS, from commit `37f151b`. Run twice, both times everything passed.
- Numbers, from the second run (`results/tests/<name>_20270102_182403.json`, small tests `..._182356.json`. First run: `..._182303.json` and `..._182257.json`). Test 8 draws a new secret seed each time, so both runs are given where they differ:

| Test | Measured | Limit | File |
|---|---|---|---|
| 1 Philox | 0 wrong of 3 official and 4,096 random | 0 | `small_t1` |
| 2 `unit` | 5.96046448e-08 and 0.99999994, test says exact | 2^-24 and 1 - 2^-24 | `small_t2` |
| 3 `log` 0.5 to 2 | 1.74e-07 | 2^-21 = 4.77e-07 | `small_t3` |
| 3 `log` elsewhere | 3.33 ULP (`unit`), 1.87 ULP (energies) | 4 ULP | `small_t3` |
| 3 `exp` | 0.609 of the limit | 3 + 2 times \|x\| ULP | `small_t3` |
| 3 sine, cosine | 3.45e-07, 3.98e-07 | 2^-11 = 4.88e-04 | `small_t3` |
| 3 division, `inverseSqrt` | 1.96 ULP, 1.33 ULP | 2.5 ULP, 2 ULP | `small_t3` |
| 4 table | 0 of 512 different, halfway 0.00032%, 10 keV 0.00001%, 512 keV 0.00013% | 0, 0.002%, 0.01%, 0.01% | `small_t4` |
| 5 dose counter | all exact | exact | `small_t5` |
| 6 photon numbers | 0 wrong of 4,194,304 | 0 | `small_t6` |
| 7 start square | 0 outside, chi-square 114.86 | 0, below 180.8 | `small_t7` |
| 10 scatter angle | chi-square 58.52, energy 0.000018%, 0 false | below 111.1, 0.0005%, 0 | `small_t10` |
| 11 a) | old · new 0.000001, parts 0.000000 (as printed), chi-square 53.62, close to -z 34.45 | 0.0005, 0.001, below 89.9 | `small_t11a` |
| 15 a) | 22, 18, 6, 21, 2, 17, 21, 23, 2, test says exact | exactly the right number | `small_t15a` |
| The nine `check` calls | 9/9 exact | each exactly once | `quick_t15_static` |
| Numbers without a source | 0 | 0 | `quick_tconstants` |
| 14, rules of 9.2 | OK in all 11 runs | exactly true | `quick_t14_8a`, `_8b`, `_8c`, `_11b`, `_15c`, `_16a`, `_16b`, `_16c`, `_17_J`, `_17_J2`, `_17_65536` |
| 8 a) 510.99891 keV | words 14 and 15: 0 photons different. Start 1.19e-07 cm. Path and place 0.052 of the limit (first run), 0.050 (second). Cosine 0. Direction 3.37e-07, 3.17e-07. Slice and type: 0 wrong | 20. 0.00001. 1. 0.00001. 0.001. 0 | `quick_t8a` |
| 8 b) 30 keV | 0 different. Start 0. Path and place 0.016, 0.015. Cosine 0. Direction 3.30e-07, 3.17e-07. 0 wrong | same | `quick_t8b` |
| 8 c) 511 keV, tilted | 0 different. Start 2.38e-07. Path 0.052, 0.050. Place 0.058, 0.043. Cosine 0. Direction 3.06e-07, 2.93e-07. 0 wrong | same | `quick_t8c` |
| 8, word 0 and the two counter sums | part of the PASS, no number of their own in the file | exact | `quick_t8a`, `b`, `c` |
| 11 b) | 0.000000 (as printed), 949 photons | 0.0005 | `quick_t11b` |
| 15 b) direction 1.2 | word 2266 = 823, finished = 177, 0 photons different | 700 to 950, sum 1,000, 20 | `quick_t15b` |
| 15 b) 5 keV and table of 5 | part of the PASS, no number of their own in the file | word = 1,000, rest 0 | `quick_t15b` |
| 15 c) | 0.0000% | 0.5% | `quick_t15c` |
| 16 a) | OK | the row of test 16 | `quick_t16a` |
| 16 b), 16 c) | 74 and 60 photons without a hit, sums and bins right | 130 | `quick_t16b`, `quick_t16c` |
| 16 d) | slices 0.0004%, side profiles 0.0138%, picture 0.0016%, 0 wrong zeros | 0.1%, 0.5%, 0.5%, 0 | `quick_t16d` |
| 17 short | all identical | identical | `quick_t17s` |
| 22 | OK, every refusal and the six error scopes | all | `quick_t22` |

- SHA-256 of the final shader: `324d26cbf3694915b2a29b38bdc2ffdf92f920be97e55b72edc7d988dad729cf`
- The rule behind each part, section 7.4 (lines in `engine/engine.wgsl`):

| Part | Rule, quoted | Line |
|---|---|---|
| 1 | "if id = 0: store seed, run number and photons in words 2269 to 2271. if !in_job(id): end" | 44 to 50 |
| 2 | "photon = photon_number(id); p = start_point(photon); d = direction; E = start_energy" | 52 to 55 |
| 3 | "for step = 1, 2, ... 200" | 60 |
| 4 | "w = draws(photon, step, 0)" | 62 |
| 5 | "E not from 10 to 512? error 2260, stop this photon" | 64 |
| 6 | "m = mu(E); m.x + m.y not from 0.09 to 6? error 2261, stop" | 66, 67 |
| 7 | "path = max(-log(unit(w.x)), 0) / (m.x + m.y); not from 0 to 1000? error 2262, stop" | 69, 70 |
| 8 | "p = p + path * d" | 72 |
| 9 | "inside = 0 <= p.z < 30 and -15 < p.x < 15 and -15 < p.y < 15" | 78 to 80 |
| 10 | "not inside: if step = 1: no hit + 1. left + 1; add64(1110, counts(E)); finish" | 82 to 91 |
| 11 | "k = slice_of(p.z), bx = bin_of(p.x), by = bin_of(p.y). one of them not from 0 to 29? error 2263, stop. if step = 1: first hits[k] + 1" | 93 to 99 |
| 12 | "if unit(w.y) * (m.x + m.y) < m.y: photoelectric + 1; deposit(counts(E)); finish" | 103 to 109 |
| 13 | "Compton + 1; s = scatter(photon, step, E); not s.ok? error 2264, stop" | 111 to 114 |
| 14 | "s.energy not from 1 to E? error 2265, stop" | 116 |
| 15 | "t = turn(d, s.cosine, pi * (2 * unit(w.z) - 1)). t.w not from 0.99 to 1.01? error 2266, stop. t.xyz · t.xyz not from 0.9999 to 1.0001? error 2267, stop" | 118 to 120 |
| 16 | "ends = s.energy <= cutoff; e_new = 0 if ends, else s.energy" | 126, 127 |
| 17 | "deposit(counts(E) - counts(e_new))" | 129 |
| 18 | "if ends: cutoff + 1; finish" | 131 to 135 |
| 19 | "E = e_new; d = t.xyz" | 137, 138 |
| 20 | "still alive after step 200: error 2268, stop" | 141 |
| deposit | "`add64(k, n)`, then `add64(210 + 30k + bx, n)`. If k is 5, 15 or 25: with \|p.y\| < 2 also the x profile at bx, and with \|p.x\| < 2 also the y profile at by" | 21 to 31 |
| finish | "finished + 1, `add64(1111, photon)`, end" | 34 to 36, and the `return` after each call |
| error | "`check` adds 1 to that one word, then end. No dose, not finished" | `return` in 64, 67, 70, 96, 114, 116, 119, 120. After 141 the function ends |
| record | "start in line 2, path and place after line 8, slice and type in line 10 to 13, cosine and direction after line 15, only for step 1. Words 14 and 15 when the photon ends. Not after an error: then both stay 0" | 6 to 14, 56, 57, 73 to 76, 85, 100, 105, 112, 121 to 124, 37, 38 |

- Section 7.5 (lines in `engine/engine.ts`):

| Row | Rule, quoted | Line |
|---|---|---|
| Device | "the caller makes it. Default limits are enough" | 114, only the device of the caller is used |
| Refuse | "a setting that is NaN or infinite" and all others of that row | 29 to 56, table hash 60 to 63, lost device 121 |
| Run number | "the caller picks it" | 72 to 77, only passed on |
| Start | "new buffers for every run, all 0" | 131 to 135 |
| Each job | "write the settings, encode the job, then one submit with ceil(job photons / workgroup size) workgroups" | 156 to 163 |
| Jobs | "queue them without waiting. The last one may be smaller" | 150 to 155 |
| Job time | "The number stands as `photons_per_job` in `constants.csv`" | the row `photons_per_job`. Measuring is step 6 |
| Errors | "three error scopes (validation, out-of-memory, internal) around buffers, pipelines and every submit", "no partial result" | 89 to 112, setup 130 and 147, jobs 154 and 165, destroy and throw 170 to 172 |
| Reading back | "once, after the last job, by the caller" | 169, `run()` only gives the two buffers |
| 64-bit | "`BigInt(high) * 4294967296n + BigInt(low)`" | caller, not in `run()` |
| `gap` (7.1) | "0.1 / (size of the direction part at right angles to that side), from the numbers in `Settings`, before anything is rounded to 32-bit" | 57 |
| `shaderText()` (5) | "one line `const NAME = 123;` for each entry of `layout.json`, in its order, each ending with LF, then `functions.wgsl`, then `engine.wgsl`, both unchanged and with nothing in between" | 177 to 180 |

- Files changed: `engine/engine.wgsl`, `engine/engine.ts`, `engine/constants.csv`, 70 result files, `LOG.md`, `AI_MISTAKES.md`. `functions.wgsl` not changed.
- Commands: `tsc -p .`: no error. `build/check_engine.py`: `True 0 error(s)` and `True 9/9 exact`, file deleted afterwards. `python tests/run.py quick` (twice): exit 0, about 45 s each.
- Failed on the way: nothing. No test failed.
- Two small choices, more strict than the row "Refuse": `run()` also refuses a seed or run number that is negative or doesn't fit in 32 bits, because it would silently become another seed. And a `workgroupSize` that isn't a whole number of 1 or more.
- Not checked: `reverseJobs` and `workgroupSize` 32 and 128 are built, but `quick` doesn't use them (17 full does, step 8). Errors 2262 to 2265, 2267 and 2268 never happened in a real run, they can't be caused from outside. No run with 14 million photons yet (step 6). The graphics driver may keep its own shader cache. Before the first run I saw that the charger was in, the screen wasn't locked and the computer was quiet. I didn't see the Chrome window itself.
- Questions: none
- Time: 5 min · Usage: before unknown, after used 33% (remaining 67%), cost unknown
- Next: Sabian pushes, then the orchestrator scores this report. After a PASS: step 5b, the second lock (Sabian).

## 2027-01-02 18:27 · Step 5, try 1 · checked by Claude in the planning chat, before the push

Read only, no test was run again.

| What | Result |
|---|---|
| Lock | all 11 files fit `tests/LOCK.csv`. Nothing changed in `tests/` at all since `tests-locked`, so also not in the files of the second lock |
| Result files | 70 files, two runs of `quick`, all PASS, all from commit `37f151b`, all on nvidia |
| `engine.wgsl` against 7.4 | read all 20 lines, `deposit`, `finish`, the record and the nine error calls next to their rule: no difference found |
| `engine.ts` against 7.1, 7.5 and 7.6 | read the whole file: every refusal, the order of each job, the error scopes, the table hash and `shaderText()`: no difference found |
| The two stricter refusals (seed or run number below 0 or too big, workgroup size that isn't a whole number of 1 or more) | fine. They only refuse more, and no number in a dose changes |
| Files the builder may not see | none of its 40 tool calls names `tests/stub/`, `results/b1/`, `B1_RESULTS.md` or `B1_GEANT4_REVIEW.md` |

**Correction:** the heading of the builder's report says "low effort". The saved session says medium, for the whole step, as Sabian decided on 2 Jan.

**What this shows, and what it doesn't:** the engine agrees with our own reference in Python, photon by photon for the first 1,000 photons of three beams, and in the dose of 200,000 photons (test 16 d). That doesn't show that it agrees with Geant4. That's B1. Not tested yet: runs of 14 million photons (step 6), jobs in reverse order and workgroups of 32 and 128 (step 8).

## 2027-01-02 18:38 · Between step 5 and 5b · outside code review of the engine, decision by Sabian, written down by Claude in the planning chat

Sabian ran a cloud review (`/code-review ultra`, several Claude agents) on a separate copy, in which the only change was `engine/` from commit `eda4cd0`. It had 2 findings. Claude looked up both in the code: both are real, and neither changes a dose.

| # | Where | What | Effect | Sabian |
|---|---|---|---|---|
| 1 | `engine/engine.ts`, `checkTable` | the hash of the table is turned into text with `toHex()`, a newer function of JavaScript. The review says it needs Chrome 140, Firefox 133 or Safari 18.2 (we didn't check the versions) | in an older browser every `run()` stops with an error, so no dose. Our Chrome 159 has it, so no test could show it | fix |
| 2 | `engine/engine.ts`, `run` and `shaderText` | `layout.json` is loaded twice in every run, and the two WGSL files one after the other | a bit more loading time | fix. Claude would have left it |

**How:** the builder fixes both in the real repo, before the second lock. Only `engine/engine.ts` changes. `shaderText()` keeps its name, has no input and gives exactly the same text (sections 5 and 7.6), so the SHA-256 of the final shader has to stay `324d26cbf3694915b2a29b38bdc2ffdf92f920be97e55b72edc7d988dad729cf`. Then `quick` again.

**Missed by Claude:** the check of step 5 only compared the engine with the methodology, and not with what older browsers can do.

No limit changes, and no test changes.

## 2027-01-02 18:48 · Step 5, try 2 · builder, Claude Opus 5.6, low effort
- Prompt: step-05_v2
- Result: PASS. `quick` gave exit code 0 and 35 files with PASS, from commit `eaa1af5`. Run twice, both times everything passed.
- Fix 1, `checkTable` (rule, 7.5: "wrong table hash" is refused). Before, line 63: `if (digest.toHex() !== expected) throw ...`. After, lines 63 and 64: `const hex = Array.from(digest, (byte) => byte.toString(16).padStart(2, "0")).join("");` and `if (hex !== expected) throw ...`, with the same error.
- Fix 2, loading (rules, 5: the `const` lines, "then `functions.wgsl`, then `engine.wgsl`, both unchanged and with nothing in between". 9.1: "keeps nothing between two calls"):
  - Before: line 119 loaded `layout.json`, line 120 called `shaderText()`, and lines 177 to 181 loaded `layout.json` again and then the two WGSL files one after the other.
  - After: line 120 is `const { layout, code } = await loadShader();`. `loadShader()`, lines 176 to 183, loads the three files at the same time with one `Promise.all` and puts the text together. `shaderText()`, lines 185 to 187, only gives its `code`. Nothing is kept outside the functions. The order in `run()` is the same.
- SHA-256 of the final shader, in all 25 `quick_` files of both runs: `324d26cbf3694915b2a29b38bdc2ffdf92f920be97e55b72edc7d988dad729cf`, as it has to be
- Numbers, from the second run (`results/tests/<name>_20270102_184756.json`, small tests `..._184751.json`. First run: `..._184708.json` and `..._184702.json`). Test 8 draws a new secret seed each time, so both runs are given where they differ:

| Test | Measured | Limit | File |
|---|---|---|---|
| 1 Philox | 0 wrong of 3 official and 4,096 random | 0 | `small_t1` |
| 2 `unit` | 5.96046448e-08 and 0.99999994, test says exact | 2^-24 and 1 - 2^-24 | `small_t2` |
| 3 `log` 0.5 to 2, elsewhere | 1.74e-07. 3.33 ULP (`unit`), 1.87 ULP (energies) | 2^-21 = 4.77e-07. 4 ULP | `small_t3` |
| 3 `exp` | 0.609 of the limit | 3 + 2 times \|x\| ULP | `small_t3` |
| 3 sine, cosine | 3.45e-07, 3.98e-07 | 2^-11 = 4.88e-04 | `small_t3` |
| 3 division, `inverseSqrt` | 1.96 ULP, 1.33 ULP | 2.5 ULP, 2 ULP | `small_t3` |
| 4 table | 0 different, halfway 0.00032%, 10 keV 0.00001%, 512 keV 0.00013% | 0, 0.002%, 0.01%, 0.01% | `small_t4` |
| 5 dose counter | all exact | exact | `small_t5` |
| 6 photon numbers | 0 wrong of 4,194,304 | 0 | `small_t6` |
| 7 start square | 0 outside, chi-square 114.86 | 0, below 180.8 | `small_t7` |
| 10 scatter angle | chi-square 58.52, energy 0.000018%, 0 false | below 111.1, 0.0005%, 0 | `small_t10` |
| 11 a) | old · new 0.000001, parts 0.000000 (as printed), chi-square 53.62 | 0.0005, 0.001, below 89.9 | `small_t11a` |
| 15 a) | 22, 18, 6, 21, 2, 17, 21, 23, 2, test says exact | exactly the right number | `small_t15a` |
| The nine `check` calls | 9/9 exact | each exactly once | `quick_t15_static` |
| Numbers without a source | 0 | 0 | `quick_tconstants` |
| 14, rules of 9.2 | OK in all 11 runs | exactly true | the 11 `quick_t14_...` files |
| 8 a) 510.99891 keV | words 14 and 15: 0 photons different. Start 1.19e-07 cm. Path and place 0.037 of the limit (first run), 0.049 (second). Cosine 0. Direction 3.18e-07, 3.27e-07. Slice and type: 0 wrong | 20. 0.00001. 1. 0.00001. 0.001. 0 | `quick_t8a` |
| 8 b) 30 keV | 0 different. Start 0. Path and place 0.013, 0.015. Cosine 0. Direction 3.09e-07, 3.12e-07. 0 wrong | same | `quick_t8b` |
| 8 c) 511 keV, tilted | 0 different. Start 2.38e-07. Path 0.037, 0.049. Place 0.032, 0.058. Cosine 0. Direction 3.02e-07, 3.09e-07. 0 wrong | same | `quick_t8c` |
| 8, word 0 | part of the PASS, no number of its own in the file | exact | `quick_t8a`, `b`, `c` |
| 11 b) | 0.000000 (as printed), 949 photons | 0.0005 | `quick_t11b` |
| 15 b) direction 1.2 | word 2266 = 823, finished = 177, 0 photons different | 700 to 950, sum 1,000, 20 | `quick_t15b` |
| 15 b) 5 keV and table of 5 | part of the PASS, no number of their own in the file | word = 1,000, rest 0 | `quick_t15b` |
| 15 c) | 0.0000% | 0.5% | `quick_t15c` |
| 16 a) | OK | the row of test 16 | `quick_t16a` |
| 16 b), 16 c) | 74 and 60 photons without a hit | 130 | `quick_t16b`, `quick_t16c` |
| 16 d) | slices 0.0004%, side profiles 0.0138%, picture 0.0016%, 0 wrong zeros | 0.1%, 0.5%, 0.5%, 0 | `quick_t16d` |
| 17 short | all identical | identical | `quick_t17s` |
| 22 | OK, all 37 refusals and the six error scopes | all | `quick_t22` |

- Files changed: `engine/engine.ts`, 70 result files, `LOG.md`
- Commands: `tsc -p .`: no error. `grep -c toHex engine/engine.ts`: `0`. `git diff --stat`: only `engine/engine.ts`, 13 lines added, 7 removed. `build/check_engine.py`: `True 0 error(s)`, file deleted afterwards. `python tests/run.py quick` (twice): exit 0, about 40 s for the first one.
- Failed on the way: nothing. No test failed.
- Not checked: no older browser was tried, only Chrome 159. That each file is loaded exactly once follows from the code, the requests weren't counted. The graphics driver may keep its own shader cache. Before the first run the charger was in, the screen wasn't locked and the computer was quiet. I didn't see the Chrome window itself.
- Questions: none
- Time: 3 min · Usage: before unknown, after used 41% (remaining 59%), cost about 3 to 4% (estimate by Sabian)
- Next: Sabian pushes, then the orchestrator scores this report. After a PASS: step 5b, the second lock (Sabian).

## 2027-01-02 18:49 · Step 5, try 2 · checked by Claude in the planning chat, before the push

Read only, no test was run again.

- All 11 locked files fit `tests/LOCK.csv`, and nothing in `tests/` changed. In `engine/` only `engine.ts` changed: 13 lines added, 7 removed. I read all of them: both findings of the outside review are fixed, and nothing else changed.
- I put the shader text together myself from `layout.json`, `functions.wgsl` and `engine.wgsl`: SHA-256 `324d26cbf3694915b2a29b38bdc2ffdf92f920be97e55b72edc7d988dad729cf`, the same as before the fixes and in all 50 `quick_` files.
- 70 result files, two runs of `quick`, all PASS, all from commit `eaa1af5`, all on nvidia.

**Decided by Sabian:** the 16 in `toString(16)` gets no row of its own in `constants.csv`. It only turns the hash into text and has nothing to do with the dose. The check of the numbers passes, because the file already has a 16 for something else.

**Still open:** nobody has tried an older browser. That comes with the page (step 7).

## 2027-01-02 18:53 · Step 5b · Sabian, second lock

- Result: PASS
- `python tests/run.py lock 2` added 12 files to `tests/LOCK.csv`, 23 now. All 23 hashes checked again with `sha256sum`. `engine/` and `tests/` were the same as in commit `eaa1af5`, which passed `quick`. Tag: `harness-locked`.
- Next: step 6, builder.

## 2027-01-02 19:03 · Step 6, try 1 · builder, Claude Opus 5.6, low effort
- Prompt: step-06_v1
- Result: PASS. `big` was run twice, both times exit code 0 and 20 files with PASS, from commit `1a57d0e`. No code was changed.
- Time of one job: 9.2 ms in run 1, 5.3 ms in run 2. Limit 500 ms. `photons_per_job` stays 200,000.
- SHA-256 of the final shader, in all 40 files: `324d26cbf3694915b2a29b38bdc2ffdf92f920be97e55b72edc7d988dad729cf`, as it has to be
- Numbers. Files: `results/tests/<name>_<time>.json`. Run 1: `20270102_190132`, job time `20270102_190023`. Run 2: `20270102_190324`, job time `20270102_190218`. Percentages are the distance from the expected value, as in the file.

| Test | Run 1 | Run 2 | Limit | File |
|---|---|---|---|---|
| Job time | 0.0092 s | 0.0053 s | 0.5 s | `big_job_time` |
| 9 chi-square | 31.92 | 31.92 | below 82.0 | `big_t9` |
| 9 share without a hit | 0.055844 (0.041%) | the same | 0.055821 within 0.55% | `big_t9` |
| 9 biggest difference from 64-bit Python | 2 photons | 2 photons | 100 | `big_t9` |
| 12 Compton per photon | 4.29952 (0.020%) | the same | 4.3004 within 0.12% | `big_t12` |
| 12 photoelectric per photon | 0.11341 (0.014%) | the same | 0.11343 within 0.4% | `big_t12` |
| 12 energy that leaves | 188.418 keV (0.019%) | the same | 188.382 within 0.11% | `big_t12` |
| 13 share at the cutoff | 0.307172 (0.058%) | the same | 0.306993 within 0.8% | `big_t13` |
| 18 chi-square | 6.01 (df 4) | 31.30 (df 30) | below 33.38, below 82.04 | `big_t18` |
| 18 hits in slices out of reach | 0 | 0 | 0 | `big_t18` |
| 20 worst Compton | 0.032% | 0.032% | 0.17% | `big_t20` |
| 20 worst photoelectric | 0.057% | 0.057% | 0.6% | `big_t20` |
| 20 worst energy that leaves | 0.028% | 0.028% | 0.17% | `big_t20` |
| 14, rules of 9.2 | OK in the job and all ten runs | the same | exactly true | the 11 `big_t14_...` |
| The nine `check` calls | 9/9 exact | 9/9 exact | each exactly once | `big_t15_static` |
| Numbers without a source | 0 | 0 | 0 | `big_tconstants` |

- Random beam of test 18, run 1: 232.154572 keV, face (0, 15, 15.5), direction (-0.599164, -0.793086, -0.109622). Run 2: 94.023272 keV, face (0, 0, 0), direction (0.271826, 0.102652, 0.956856).
- Every run of test 12 (section 11.4), 2 in total: 19:01:32, `big_t12_20270102_190132.json`, PASS. 19:03:24, `big_t12_20270102_190324.json`, PASS. The time is the one in the file name.
- Counters of test 9 for step 7: `test9_counters_20270102_190132.json` and `test9_counters_20270102_190324.json`, 1,112 numbers each. Compared between the two runs: all 1,112 equal.
- Files changed: 40 result files, `LOG.md`
- Commands: `python tests/run.py big` (twice): `exit 0`, 75 s and 69 s. `git status --porcelain -- engine tests` before each run: nothing.
- Failed on the way: nothing. No test failed.
- Not checked: tests 9, 12, 13 and 20 have fixed seeds, so the second run is no new statistical evidence for them, only test 18 had a new beam. The graphics driver may keep its own shader cache. Before the first run the charger was in, the screen wasn't locked and the processor was at 20%. I didn't see the Chrome window itself.
- Questions: none
- Time: 4 min · Usage: before used 49% (remaining 51%), after used 51% (remaining 49%), cost 2%
- Next: Sabian pushes, then the orchestrator scores this report. After a PASS: step 7, the page (builder).

## 2027-01-02 19:05 · Step 6, try 1 · checked by Claude in the planning chat, before the push

Read only, no test was run again.

- All 23 locked files fit `tests/LOCK.csv`. Since `harness-locked` only `LOG.md` and 40 new result files changed, nothing in `engine/` or `tests/`.
- All 40 files say PASS, from commit `1a57d0e`, on nvidia, with the shader `324d26cb...`. The numbers in the builder's table are the ones in the files.
- **Test 12 is the first comparison of our engine with the 10 Geant4 runs** (hits and energy that leaves, not the dose per slice): Compton 0.020% away (limit 0.12%), photoelectric 0.014% (0.4%), energy that leaves 0.019% (0.11%). One seed, so it's one sample and not two: the second run gave the same numbers on purpose.
- This isn't B1. B1 is about the dose in every slice, with 10 runs of our own.
- Time of one job: 9.2 and 5.3 ms for 200,000 photons. These are two single measurements and not a speed result. Speed is B2.

## 2027-01-02 19:13 · Before step 7 · decisions by Sabian about the page, written down by Claude in the planning chat

| Question | Sabian's answer |
|---|---|
| Is an extra file `engine/page.css` for the styling OK? It isn't in the file list of section 5 | yes. The rule `default-src 'self'` of our own server blocks a `<style>` block in `index.html` (tried in Chrome by the orchestrator). Only sizes, places and colours go in there, never a number or a text that belongs to the result |
| Does the page also refuse the seeds of the hidden case, 3,000,000 to 3,999,999? Section 7.5 only names the seeds of B1 | yes. Section 9.1 keeps them for the hidden case only |
| How does the page look? | plain first. After step 7 has passed, Sabian designs the look himself in a separate round. Then `page` runs again, then his second outside code review, then step 8 |

`METHODOLOGY.md` is locked and doesn't change: the first answer adds a file, and the second one makes the page stricter. No limit, test or dose changes.

**Claude's mistake:** the `<style>` block was Claude's idea, without looking at the server's rule in section 3 first.

## 2027-01-02 19:24 · Step 7, try 1 · builder, Claude Opus 5.6, low effort
- Prompt: step-07_v3
- Result: PASS. `page` gives exit code 0, and Sabian's five points worked.
- Result file: `results/tests/page_20270102_192411.json`, `"status": "PASS"`, `errors` empty. Commit of the page: `c4a4ba2`. `dose.json` was saved at 19:22:29, after that commit (19:20:08), SHA-256 `62ae1246e4c79a147ed127e89580c1c11439afed5e9e9232a8b54ee6bfa90925`.

| What | Measured | Limit |
|---|---|---|
| 1,112 counters against test 9, seed 2000900, 14 million photons | all equal | all equal |
| `curve` and `picture` against Python's from the same counters | all 930 within the limit. The file doesn't give the largest difference | 0.001% |
| Numbers in `engine/` without a source | 0 | 0 |
| Numbers in the page files without a row | 19 in `page.ts`, 0 in `index.html`, list below | only sizes, places and colours |
| SHA-256 of the final shader | `324d26cbf3694915b2a29b38bdc2ffdf92f920be97e55b72edc7d988dad729cf` | the same |

**The rules and where they are in `engine/page.ts`**

| Rule | Lines |
|---|---|
| 7.5: "first runs test 3 on the visitor's card, with `tests/device_test.ts`. If it fails: no dose" | 68 to 90 |
| 7.5: "a run button, the depth curve, the dose picture, vendor and architecture of the card, photons and time" | 85, 235 to 237, 74, `index.html` |
| 7.5: "starts with the B1 settings, 14 million photons and seed 2000900. Both can be changed" | 103 to 115, `index.html` |
| 7.5: "seeds of B1 are refused" | 106 |
| 7.5: "Next to the result it says how sure it is", "File missing, or the hash isn't that of its own shader: not passed" | 193 to 204, 238 |
| 7.5: "No dose if any check of section 9.2 fails" | 226, 227 |
| 7.5: "A button saves `dose.json`" | 239, 252 to 257 |
| 7.5: "`curve` and `picture` are the numbers it really draws, in keV per gram per photon" | 230 to 239 |
| 7.5: "The page also runs on other cards" | 71 to 75, no check of the vendor |
| 7.5, Errors: "listens to `uncapturederror` and `device.lost`, and checks after `mapAsync` that the device wasn't lost" | 54 to 66, 141, 224 |
| 7.5, Reading back: "fill the reading buffer with `0xDEADBEEF`, copy over it, then `mapAsync`" | 118 to 146 |
| 7.5, 64-bit: "`BigInt(high) * 4294967296n + BigInt(low)`" | 149 to 152 |
| 9.2: "All nine error words are 0" | 171 |
| 9.2: "Finished = photons. Sum of photon numbers = n (n - 1) / 2" | 172, 173 |
| 9.2: "Photoelectric + cutoff + left = photons. First hits + no hit = photons" | 174 to 177 |
| 9.2: "Slices + energy that left = photons x counts(start energy)" | 178 to 180 |
| 9.2: "In the dose picture, every column adds up to its slice" | 181 to 184 |
| 9.2: "Seed, run number and photons are the ones we asked for, and no filler is left" | 167 to 170 |
| Sabian: extra file `engine/page.css`, only sizes, places and colours | `page.css`. `page.ts` sets no styles, only the colour of a cell, in `cellColour` |
| Sabian: the page also refuses 3,000,000 to 3,999,999 | 107 |
| Sabian: plain first | 14 lines in `page.css`, no logo, effects or dark mode |

**New rows in `constants.csv` (16):** `reading_filler`, `high_word_factor`, `start_energy_counts`, `slice_mass_g`, `picture_cell_mass_g`, `page_start_energy_kev`, `page_cutoff_kev`, `page_beam_size_cm`, `page_photons`, `page_seed`, `b1_seeds_first`, `b1_seeds_last`, `hidden_seeds_first`, `hidden_seeds_last`, `card_name_rtx`, `ms_per_second`. No old row changed.

**Numbers in `page.ts` without a row (19), in the order of the result file:** 80, 20 left and top edge of the drawings. 640 width of the drawings. 520, 300 size of the curve. 60, 18 number of strips and width of the colour scale. 20, 42 distance of the depth numbers and the axis name below the axis. 90 turns the text at the side. 50 room below the curve. 240, 246, 40, 252, 100 colours of a cell (the sixth is 8, which already stands in the list for something else). 50 room below the picture. 24 gap before the colour scale. 20 place of its name. Other sizes of the drawing, like 14 for a cell, aren't in that list because the same number has a row for something else.

**Sabian's five points** (he clicked, in the Chrome window that `serve` opened)

| Point | Answer |
|---|---|
| 1. Test of the card, then run | worked, his screenshot shows "The math of this card is within the limits." and "Finished." |
| 2. Curve, picture, readable, card, "not checked", save | his screenshots show both drawings with axes, `nvidia`, `ampere` and "not checked on this graphics card". "Cleaner than expected". He saved `dose.json` |
| 3. Seeds 1000000 and 3000000 | "No dose. refused: seeds 1000000 to 1999999 are only for B1." and "No dose. refused: seeds 3000000 to 3999999 are only for the hidden case." |
| 4. Empty seed field | "No dose. refused: a setting is NaN or infinite." |
| 5. Seed 2000900 again | "curve is back" |

- Who did what: the builder wrote the four files, started and stopped `serve`, copied `dose.json` with `cp -p` and ran `page`. Sabian did everything in the browser.
- Files changed: `engine/page.ts`, `engine/index.html`, `engine/page.css` (new), `engine/constants.csv`, the result file, `LOG.md`, `AI_MISTAKES.md`
- Commands: `tsc -p .`: exit 0. `build/check_engine.py`: `True 0 error(s)`, deleted afterwards. The three `grep` checks: nothing. `curl` of the five addresses: 200 each. `python tests/run.py page build/dose.json`: exit 0.
- Failed on the way: no run failed. The first draft had one number without a source, fixed before the commit (`AI_MISTAKES.md`). The builder tried to open the page with its own browser tool, which couldn't connect.
- Not checked: another browser, an older browser, another card, a card that fails test 3, no WebGPU, a lost device, an error of the card during a run, a broken rule of 9.2, a `b1_status.json` that exists (right or with a wrong hash), other photon numbers, an empty photon field, a small screen. Sabian didn't say separately that the drawings were gone after each refusal, only that the curve was back afterwards. The code removes them before it reads the fields (line 208). The time on the page is one single measurement and not a speed result.
- Questions: none
- Time: 7 min, with Sabian's clicking · Usage: before used 60% (remaining 40%), after used 64% (remaining 36%), cost 4%
- Next: Sabian pushes, then the orchestrator scores this report. After a PASS: Sabian's design round, `page` again, his second outside code review, then step 8 (checker).

## 2027-01-02 19:25 · Step 7, try 1 · checked by Claude in the planning chat, at the time of the push

Read only, no test was run again.

- All 23 locked files fit `tests/LOCK.csv`. `engine.ts`, `engine.wgsl` and `functions.wgsl` didn't change, so the engine is still the one that passed `quick` and `big`.
- Compared again by myself: all 1,112 counters in `build/dose.json` are equal to those of test 9 in step 6. The 30 numbers of the curve and the 900 of the picture follow from these counters, the largest difference is 7e-18 keV per gram per photon.
- Read `page.ts`, `index.html` and `page.css` next to section 7.5 and 9.2. Every rule of 9.2 is checked before something is drawn, the old result goes away before a new run starts, and both groups of seeds are refused. No difference found.
- Nobody has seen the page refuse a dose because of a broken rule of 9.2 or a failed test of the card. That's in step 8, by hand.

**For Sabian's design round, not errors:** a visitor can't see what the page is about, big numbers have no separators, and an empty field gives the text "a setting is NaN or infinite".

## 2027-01-02 19:37 · After step 7 · decision by Sabian: the design of the page comes later, written down by Claude in the planning chat

**This changes the order in the entry "Before step 7".** Sabian designs the look when the app is done: after B1 and the hidden case. The plain page stays as it is until then.

**Why after the hidden case too:** `b1` and the hidden case stop if a file in `engine/` changes after the tag, and the page is in `engine/` (section 11.1).

**What it costs later:** a change of the page means step 8 again, before the new version gets a tag (section 10). The result of B1 stays valid, as long as the SHA-256 of the shader stays the same.

**Next:** try the page in another browser, Sabian's second outside code review (with the page), then step 8.

## 2027-01-02 19:47 · After step 7 · outside code review of the page, decision by Sabian, written down by Claude in the planning chat

Sabian ran his second cloud review (`/code-review ultra`, several Claude agents) on a separate copy, in which the only change was the page from step 7 (`page.ts`, `index.html`, `page.css` and the new rows in `constants.csv`). No serious bug, 3 small points. A Claude session read the code for each one, and all three are real. None changes a dose.

| # | Where | What | Sabian |
|---|---|---|---|
| 1 | `engine/page.ts`, `readSettings` | `photonsPerJob: 200000` is typed in and not read from `constants.csv`. The two are equal today, and the job size can't change the dose (test 17) | stays. **If `photons_per_job` in `constants.csv` ever changes, this line has to change too.** No test notices a difference: the check of the numbers only lists it for `page.ts` |
| 2 | `engine/page.ts`, `readBack` | the handling of the three error scopes also stands in `engine.ts` | stays. It works, and sharing it would mean changing the engine |
| 3 | `engine/page.ts`, `save` | the link for `dose.json` is never freed, so each click keeps a small file in memory until the page is closed. The saved file is right | fixed in his design round, after B1 and the hidden case |

Nothing in `engine/` or `tests/` changes now. Nobody has tried the page in another browser yet.

**Next:** step 8, the checker.

## 2027-01-02 20:27 · Step 8, try 1 · checker, GPT-6, effort unknown
- Prompt: step-08_v2
- Result: PASS for step 8. No section 7 differences. One reporting issue outside section 7 for Sabian before the tag.
- Checked commit: `35c90452df5bc855890aa776a129e004625a266a`, clean. `git diff --stat c4a4ba2 HEAD -- engine tests` printed nothing.
- Commands in the webdose environment, output shortened to omit personal paths. Both `python tests/run.py copy` calls printed `copied 45 files` and `(commit 35c9045)`, then 0. In clean, `python tests/run.py full` twice printed results including `"test": "22"`, `"measured": "OK"`, `"status": "PASS"`, then 0. Each run yielded 55 PASS and 1 INFO. `python tests/run.py page build/dose.json` after each full printed `"status": "PASS"`, `"errors": []`, then 0.
- Files changed: 114 new results under `results/tests/`, LOG.md and AI_MISTAKES.md. No personal path matches in 114 files. Copied with cp -n, no collisions, 114 SHA-256 matches. All 45 inputs in clean still match commit.txt. Throwaway removed.
- Failed on the way: no failed test. Shell quoting split two read commands, corrected with separate sed ranges and WSL --exec. A directory check before the first results were written found no results/tests yet. Chrome printed extension registry warnings and a missing favicon, with no effect on the checks. The first manual run lacked saved HTML, recovered below.
- Time: 27 min · Usage before used 13%, remaining 87%, after used 57%, remaining 43%, cost 44 percentage points.
- Questions: should the page comparison carry the section 10 metadata listed below?
- Next: Sabian pushes and decides the reporting point before approving step 9. No tag or push made here.

### Numbers

All 112 full-command files reported 35c9045, nvidia ampere, fallback false, driver 610.91 and Chrome 159.0.8154.113. Each set had 10 small tests with their own shaders. All other results including page have shader `324d26cbf3694915b2a29b38bdc2ffdf92f920be97e55b72edc7d988dad729cf`. All 114 engine.js hashes match `90a29120b4f8bcaca93651dbb2647593f2b2df195d5d956d0caa171141c0fd7f`.

One value means both runs reported that value. Every row passed in both runs except the informational workgroup comparison, which has no pass criterion. Numbers and limits below come from the files with test 3 limits expanded from 9.3. Test 12 ran twice, at 20:04:14 and 20:24:10 by file time, both PASS on the fixed seed.

| Test | Measured in order of runs | Limit | Files in results/tests/ |
|---|---|---|---|
| full_t11b | max_err=0.000000 (949 photons) | dot<=0.0005 | `full_t11b_20270102_200414.json`, `full_t11b_20270102_202410.json` |
| full_t12 | compton=4.29952 (0.020%), pe=0.11341 (0.014%), left=188.418 (0.019%) | compton<=0.12%; pe<=0.4%; left<=0.11% | `full_t12_20270102_200414.json`, `full_t12_20270102_202410.json` |
| full_t13 | share=0.307172 (0.058%) | within 0.8% of 0.306993 | `full_t13_20270102_200414.json`, `full_t13_20270102_202410.json` |
| full_t14_11b | OK | all 6 rules exact | `full_t14_11b_20270102_200414.json`, `full_t14_11b_20270102_202410.json` |
| full_t14_12 | OK | all 6 rules exact | `full_t14_12_20270102_200414.json`, `full_t14_12_20270102_202410.json` |
| full_t14_13 | OK | all 6 rules exact | `full_t14_13_20270102_200414.json`, `full_t14_13_20270102_202410.json` |
| full_t14_15c | OK | all 6 rules exact | `full_t14_15c_20270102_200414.json`, `full_t14_15c_20270102_202410.json` |
| full_t14_16a | OK | all 6 rules exact | `full_t14_16a_20270102_200414.json`, `full_t14_16a_20270102_202410.json` |
| full_t14_16b | OK | all 6 rules exact | `full_t14_16b_20270102_200414.json`, `full_t14_16b_20270102_202410.json` |
| full_t14_16c | OK | all 6 rules exact | `full_t14_16c_20270102_200414.json`, `full_t14_16c_20270102_202410.json` |
| full_t14_17_65536 | OK | all 6 rules exact | `full_t14_17_65536_20270102_200414.json`, `full_t14_17_65536_20270102_202410.json` |
| full_t14_17_J2 | OK | all 6 rules exact | `full_t14_17_J2_20270102_200414.json`, `full_t14_17_J2_20270102_202410.json` |
| full_t14_17_J | OK | all 6 rules exact | `full_t14_17_J_20270102_200414.json`, `full_t14_17_J_20270102_202410.json` |
| full_t14_17_fresh | OK | all 6 rules exact | `full_t14_17_fresh_20270102_200414.json`, `full_t14_17_fresh_20270102_202410.json` |
| full_t14_17_rev | OK | all 6 rules exact | `full_t14_17_rev_20270102_200414.json`, `full_t14_17_rev_20270102_202410.json` |
| full_t14_17_wg128 | OK | all 6 rules exact | `full_t14_17_wg128_20270102_200414.json`, `full_t14_17_wg128_20270102_202410.json` |
| full_t14_17_wg32 | OK | all 6 rules exact | `full_t14_17_wg32_20270102_200414.json`, `full_t14_17_wg32_20270102_202410.json` |
| full_t14_18 | OK | all 6 rules exact | `full_t14_18_20270102_200414.json`, `full_t14_18_20270102_202410.json` |
| full_t14_20_nx | OK | all 6 rules exact | `full_t14_20_nx_20270102_200414.json`, `full_t14_20_nx_20270102_202410.json` |
| full_t14_20_ny | OK | all 6 rules exact | `full_t14_20_ny_20270102_200414.json`, `full_t14_20_ny_20270102_202410.json` |
| full_t14_20_nz | OK | all 6 rules exact | `full_t14_20_nz_20270102_200414.json`, `full_t14_20_nz_20270102_202410.json` |
| full_t14_20_px | OK | all 6 rules exact | `full_t14_20_px_20270102_200414.json`, `full_t14_20_px_20270102_202410.json` |
| full_t14_20_py | OK | all 6 rules exact | `full_t14_20_py_20270102_200414.json`, `full_t14_20_py_20270102_202410.json` |
| full_t14_20_pz | OK | all 6 rules exact | `full_t14_20_pz_20270102_200414.json`, `full_t14_20_pz_20270102_202410.json` |
| full_t14_8a | OK | all 6 rules exact | `full_t14_8a_20270102_200414.json`, `full_t14_8a_20270102_202410.json` |
| full_t14_8b | OK | all 6 rules exact | `full_t14_8b_20270102_200414.json`, `full_t14_8b_20270102_202410.json` |
| full_t14_8c | OK | all 6 rules exact | `full_t14_8c_20270102_200414.json`, `full_t14_8c_20270102_202410.json` |
| full_t14_9 | OK | all 6 rules exact | `full_t14_9_20270102_200414.json`, `full_t14_9_20270102_202410.json` |
| full_t15_static | 9/9 exact | each of 9 calls exactly once | `full_t15_static_20270102_200414.json`, `full_t15_static_20270102_202410.json` |
| full_t15b | w2266=823, fin=177, life_diff=0 | E=5/T=5: w=1000, other errs/counters/2224..2259=0; dir=1.2: w2266 in 700..950, other errs=0, fin+w=1000, energy exact, life_diff<=20 | `full_t15b_20270102_200414.json`, `full_t15b_20270102_202410.json` |
| full_t15c | 0.0000% | L1/sum <= 0.5% | `full_t15c_20270102_200414.json`, `full_t15c_20270102_202410.json` |
| full_t16a | OK | starts/hits in [-3,7]x[-6,4]; mean x in [1,2.6] y in [-1.6,-0.3] | `full_t16a_20270102_200414.json`, `full_t16a_20270102_202410.json` |
| full_t16b | no_hit=74 | exact sums, x bin 16, y bin 13, no_hit<=130 | `full_t16b_20270102_200414.json`, `full_t16b_20270102_202410.json` |
| full_t16c | no_hit=60 | exact sums; profiles=0; picture in x bin 17; no_hit<=130 | `full_t16c_20270102_200414.json`, `full_t16c_20270102_202410.json` |
| full_t16d | slices=0.0004%, profiles=0.0138%, picture=0.0016%, zero_prof_bad=0 | slices<=0.1%; profiles<=0.5%; picture<=0.5%; zero_prof_bad==0 | `full_t16d_20270102_200414.json`, `full_t16d_20270102_202410.json` |
| full_t17_wg_info | 32 and 128 both identical | INFO only | `full_t17_wg_info_20270102_200323.json`, `full_t17_wg_info_20270102_202325.json` |
| full_t17f | all identical | all counters and record identical (except run_number) | `full_t17f_20270102_200414.json`, `full_t17f_20270102_202410.json` |
| full_t18 | unreachable=0, chi2=14.22 (df=16) / unreachable=0, chi2=1.68 (df=3) | unreachable=0; chi2<58.32 (df=16) / unreachable=0; chi2<30.66 (df=3) | `full_t18_20270102_200414.json`, `full_t18_20270102_202410.json` |
| full_t20 | worst c=0.032%, p=0.057%, l=0.028% | compton<=0.17%; pe<=0.6%; left<=0.17% | `full_t20_20270102_200414.json`, `full_t20_20270102_202410.json` |
| full_t22 | OK | all 37 refusals and 6 error scopes enforced | `full_t22_20270102_200414.json`, `full_t22_20270102_202410.json` |
| full_t8a | life_diff=0, start=1.19e-07, path_r=0.051, place_r=0.051, cos=0.00e+00, dir=3.38e-07, slice_bad=0, type_bad=0 / life_diff=0, start=1.19e-07, path_r=0.041, place_r=0.041, cos=0.00e+00, dir=3.35e-07, slice_bad=0, type_bad=0 | start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters | `full_t8a_20270102_200414.json`, `full_t8a_20270102_202410.json` |
| full_t8b | life_diff=0, start=0.00e+00, path_r=0.015, place_r=0.015, cos=0.00e+00, dir=3.14e-07, slice_bad=0, type_bad=0 / life_diff=0, start=0.00e+00, path_r=0.014, place_r=0.014, cos=0.00e+00, dir=3.03e-07, slice_bad=0, type_bad=0 | start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters | `full_t8b_20270102_200414.json`, `full_t8b_20270102_202410.json` |
| full_t8c | life_diff=0, start=2.38e-07, path_r=0.051, place_r=0.044, cos=0.00e+00, dir=3.16e-07, slice_bad=0, type_bad=0 / life_diff=0, start=2.38e-07, path_r=0.041, place_r=0.042, cos=0.00e+00, dir=3.49e-07, slice_bad=0, type_bad=0 | start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters | `full_t8c_20270102_200414.json`, `full_t8c_20270102_202410.json` |
| full_t9 | chi2=31.92, share=0.055844 (0.041%), max_bin_diff=2 | chi2<82.0; share_rel<=0.55%; bin_diff<=100 | `full_t9_20270102_200414.json`, `full_t9_20270102_202410.json` |
| full_tconstants | 0 error(s) | only 0, 1, 2, layout.json(§7.6), constants.csv (exact match, all rows sourced) | `full_tconstants_20270102_200414.json`, `full_tconstants_20270102_202410.json` |
| small_t10 | chi2=58.52, e_rel=0.000018%, bad_ok=0 | energies 511/200/60/20 once each; chi2<111.1; e_rel<=0.0005%; bad_ok=0 | `small_t10_20270102_200315.json`, `small_t10_20270102_202318.json` |
| small_t11a | dot=0.000001, comp=0.000000, chi2=53.62, near_nz_chi2=34.45 | dot<=0.0005; comp<=0.001; chi2<89.9 | `small_t11a_20270102_200315.json`, `small_t11a_20270102_202318.json` |
| small_t15a | got=[22, 18, 6, 21, 2, 17, 21, 23, 2] | all 9 words exact | `small_t15a_20270102_200315.json`, `small_t15a_20270102_202318.json` |
| small_t1 | official_bad=0, random_bad=0 | 0 mismatches (3 official + 4096 random) | `small_t1_20270102_200315.json`, `small_t1_20270102_202318.json` |
| small_t2 | u(0)=5.96046448e-08, u(max)=0.99999994 | exact 2^-24 and 1 - 2^-24 | `small_t2_20270102_200315.json`, `small_t2_20270102_202318.json` |
| small_t3 | log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33 | log mid ≤2^-21, outside ≤4 ULP, exp ratio ≤1, sin/cos ≤2^-11, div ≤2.5 ULP, invsqrt ≤2 ULP | `small_t3_20270102_200315.json`, `small_t3_20270102_202318.json` |
| small_t4 | tab_bad=0, half=0.00032%, e10=0.00001%, e512=0.00013% | tab_bad=0; half<=0.002%; edges<=0.01% | `small_t4_20270102_200315.json`, `small_t4_20270102_202318.json` |
| small_t5 | all exact | all 6 sub-checks exact | `small_t5_20270102_200315.json`, `small_t5_20270102_202318.json` |
| small_t6 | size=4194304, bad=0 | every counter 0..4194303 == 1 | `small_t6_20270102_200315.json`, `small_t6_20270102_202318.json` |
| small_t7 | outside=0, chi2=114.86 | outside=0; chi2<180.8 | `small_t7_20270102_200315.json`, `small_t7_20270102_202318.json` |
| test9_counters | 1112 text counters, seed 2000900, 14000000 photons | 1112, tests 9 and 14 pass | `test9_counters_20270102_200412.json`, `test9_counters_20270102_202408.json` |

Both `page_20270102_201623.json` and `page_20270102_202415.json` passed with no errors. Saved JSON hash `62ae1246e4c79a147ed127e89580c1c11439afed5e9e9232a8b54ee6bfa90925`. Independently compared all 1112 text counters to both test 9 files, 1112 equal in each. Recomputed 930 values by integer numerator divided by the combined denominator in Python. Maximum relative difference 0% for both arrays, limit 0.001%. The 19 page.ts numbers listed by page are drawing dimensions, positions and colours at P261–269,293–304,314,326,336,350–361. None in index.html.

### Manual checks

Sabian did the clicks. The clean copy had no `b1_status.json` and the server returned 404 for it. He reported “Finished.”, “Photons: 14000000. Seed: 2000900. Time: 0.42 s.” and “not checked on this graphics card”. He saved the JSON with the page button. For 1000000 he reported “No dose. refused: seeds 1000000 to 1999999 are only for B1.” and “it disappeared dw” when asked about both drawings. There was no engine request for the refused seed.

The HTML had been missed on the first pass. He ran the defaults again to save it. The screenshot came after closing the live window and shows the repeat at 0.29 s. I used the original saved JSON and the repeat's HTML, with the same seed and photons. The server started at 20:04:26 local time. The JSON and HTML had modification times 20:11:55 and 20:13:21. On 2 Jan 2027 Sabian allowed read and copy of the named Downloads files only for step 8. I used wslpath, stat and cp -p for only the dose JSON and complete HTML in clean build/, verified unchanged bytes and timestamps, and viewed the screenshot in chat. No auxiliary folder was needed.

I parsed the two saved SVGs independently. Both endpoints at each slice k had x = 80 + 520 × edge / 30 for edges k and k+1 and y = 320 − 300 × value / curve maximum. All 60 matched. For index 30k+b the 14 by 14 cell starts at (80+14k,426−14b). I rounded (240,246,252) minus the fraction of the picture maximum times (232,206,152). All 900 positions, sizes and RGB triples matched, as did the 60 scale strips sampled at their midpoints. The depth labels progress right from 0 to 30 cm and x upwards from −15 to 15 cm. I checked the tick values and locations on both drawings including the dose axis and scale. The screenshot shows those axes, the same dark central band fading to the right and the same descending steps. At slices 0,5,10,15,20,25,29 the predicted screenshot heights put the edges near pixel rows 283,308,349,387,419,443,460, consistent by eye. No dose data copied into the report.

### Planted changes

In the throwaway copy only, `tests/device_test.ts:4–5` had LOG_ABS_LIMIT and LOG_ULP_LIMIT set to 0. Sabian reported “This card gives no dose: the math of this card is not within the limits.” and “Yes, no dose, Run disabled, both drawings absent, window closed”. I stopped serve, restored that file from clean, then used a throwaway status with passed true, tag engine-v0.1-a0 and 64 zeroes for the hash. `diff -rq -x __pycache__` showed only page.ts under engine and nothing under tests. Only serve was used there.

```diff
--- clean/engine/page.ts
+++ throwaway/engine/page.ts
@@ -205,0 +206 @@
+let pressCount = 0;
@@ -206,0 +208 @@
+  const press = ++pressCount;
@@ -220,0 +223,13 @@
+    switch (press) {
+      case 2: words[layout.W_ERRORS + 8]++; break;
+      case 3: words[layout.W_FINISHED]++; break;
+      case 4: words[2 * layout.C_PHOTON_SUM]++; break;
+      case 5: words[layout.W_CUTOFF]++; break;
+      case 6: words[layout.W_NO_HIT]++; break;
+      case 7: words[2 * layout.C_LEFT]++; break;
+      case 8: words[2 * layout.C_PICTURE]++; break;
+      case 9: words[layout.W_SEED]++; break;
+      case 10: words[layout.W_RUN_NUMBER]++; break;
+      case 11: words[layout.W_PHOTONS]++; break;
+      case 12: words[layout.W_COMPTON] = 0xDEADBEEF; break;
+    }
@@ -248,0 +264,7 @@
+    const line = document.createElement("div");
+    line.textContent = press + " " + element("status").textContent
+      + " hidden=" + element("result").hidden
+      + " curve=" + element("curve").childElementCount
+      + " picture=" + element("picture").childElementCount
+      + " saveOff=" + element<HTMLButtonElement>("save").disabled;
+    document.body.append(line);
```

At 1000 photons and seed 2000900, Sabian described the first run as “ohh yeah it did run nromally”. His copied lines show both drawings cleared at press 2 and restored on 13. He also pressed through 22, with the same successful state on 14–22. The copied visible result said “not checked on this graphics card” with the wrong hash. That exact wording was captured on the last successful press, not separately in the press 1 trace. No reload or change of status file. The page blocked all 11 altered results, each naming only its own rule. The start counts check is independent of readback, verified below.

| Press | Page status | Result hidden | Curve parts | Picture parts | Save off |
|---|---|---|---|---|---|
| 1 | Finished. | false | 29 | 999 | false |
| 2 | No dose. this check failed: all nine error words are 0. | true | 0 | 0 | true |
| 3 | No dose. this check failed: finished = photons. | true | 0 | 0 | true |
| 4 | No dose. this check failed: sum of the photon numbers = n (n - 1) / 2. | true | 0 | 0 | true |
| 5 | No dose. this check failed: photoelectric + cutoff + left = photons. | true | 0 | 0 | true |
| 6 | No dose. this check failed: first hits + no hit = photons. | true | 0 | 0 | true |
| 7 | No dose. this check failed: slices + energy that left = photons x counts of the start energy. | true | 0 | 0 | true |
| 8 | No dose. this check failed: every column of the dose picture adds up to its slice. | true | 0 | 0 | true |
| 9 | No dose. this check failed: the seed is the one that was asked for. | true | 0 | 0 | true |
| 10 | No dose. this check failed: the run number is the one that was asked for. | true | 0 | 0 | true |
| 11 | No dose. this check failed: the number of photons is the one that was asked for. | true | 0 | 0 | true |
| 12 | No dose. this check failed: no filler is left. | true | 0 | 0 | true |
| 13 | Finished. | false | 29 | 999 | false |

### Section 7 checked in the clean copy

Line numbers below are in `engine/`. F = `functions.wgsl`, G = `engine.wgsl`, T = `engine.ts`, P = `page.ts`, H = `index.html`, L = `layout.json`, C = `constants.csv`. I compared all ten text files in the copy byte for byte with what I read at 35c9045. I checked the table separately.

| Rule | File and line | Evidence |
|---|---|---|
| 7.1 uniform | F4–19, T68–86,131,141–144 | Read and decoded 64 bytes from the compiled settingsBytes. Group 0 binding 0, little endian, 4 bytes per scalar. |
| 0 seed | F5 T74 | u32 at 0, checked 2000900 |
| 4 run_number | F6 T75 P110 | u32 at 4, new random word per click |
| 8 first_photon | F7 T76,151–156 | u32 job offset, checked 200000 |
| 12 job_photons | F8 T77,155 | u32 length, checked 200000 |
| 16 start_energy | F9 T33,78 | f32, 10–512 inclusive |
| 20 cutoff | F10 T34,79 | f32, at least 10 |
| 24 beam_size | F11,78–81 T52–55,80 | f32, zero means point, otherwise x/y square on z side |
| 28 gap | F12 T39–57,81 | f32 after division. Six inward components dz, −dz, dx, −dx, dy, −dy. Calculated 0.1 for straight in, 10 for 0.01. |
| 32 face | F13 T82 P113 | f32 at 32,36,40. Default (0,0,0). |
| 44 photons | F14 T83 | u32 total, checked 14000000 |
| 48 direction | F15 T50,84 P113 | f32 at 48,52,56. Default (0,0,1). |
| 60 unused | F16 T85 | u32 zero verified |
| 7.2 settings | F19 T131,143 | binding 0 UNIFORM + COPY_DST |
| table | F20 T118–119,132,136,143 | binding 1 read-only STORAGE + COPY_DST, 512 × 4 = 2048 bytes |
| result | F21 T133,143 L5 | binding 2 read-write STORAGE + COPY_SRC, 2272 atomic u32 = 9088 bytes |
| record | F22 T134–135,143 L5 | binding 3 read-write STORAGE + COPY_SRC, 1000 × 16 × 4 = 64000 bytes |
| Reading and auto layout | P126 T137–144 G7,17,45–54,66 F93–94 | MAP_READ + COPY_DST. All four group 0 bindings used. Group 1 belongs to small tests only. |
| Low and high | F150–153 P149–152 | Low at 2i, high 2i+1. Last pair 2222,2223. Test 5. |
| 0–29 slices | G22,93,96 L2 | k from floor(z), tests 16b–d |
| 30–209 profiles | G24–29 L2 | 30+30p+bin. Slice 5,15,25 selects p=0,2,4 for x and next p for y. Tests 16a–d. |
| 210–1109 picture | G23 L1–2 | 210+30k+bx over all y. Last 210+870+29=1109. Tests 14,16. |
| 1110 left energy | G88 L2 | counts(E) on exit, tests 12,14 |
| 1111 photon sum | G36 L2 | only on finish, tests 14,15c |
| 2224–2253 first hits | G98–100 L3 | 2224+k on step 1, test 9 |
| 2254 no hit | G83–86 L3 | first exit, test 9 |
| 2255 finished | G35 L3 | one per finish, tests 14,15b |
| 2256,2257 Compton, photoelectric | G104,111 L3 | count_one adds 1 atomically at G16–18, test 12 |
| 2258,2259 cutoff, left | G87,132 L4 | tests 13,14 |
| 2260–2268 errors | F62–65 G64–141 L4 | base 2260 plus offsets below. Test 15a,15b and static check. |
| 2269–2271 identity | G45–49 L4 | three atomicStore calls, test 14 |
| Record ownership | G6–14,56–57 | No switch. Photon <1000 only. Last word 999×16+15=15999. Floats bitcast. Test 8. |
| Record 0 | G56 | photon at start |
| 1–3 | G57 | start xyz |
| 4 | G73–74 | first path |
| 5–7 | G75 | first place |
| 8 | G85,100 | 30 on first exit or first k |
| 9 | G105,112 | zero on no hit, 1 Compton, 2 photoelectric |
| 10 | G121–122 | first cosine, otherwise zero |
| 11–13 | G123 | first new direction, otherwise zero |
| 14 | G37,58,97 | whole hit count |
| 15 | G38,89,107,133 | 30 on any exit, last k otherwise. Both final words written only by finish. |
| 7.3 mul_high | F25–32 | Read split and products. Middle sum at most 65534+65535+65535²=4294967294. Test 1. |
| philox | F35–51 C8–12 | Both multipliers, crossed high halves, XOR and low halves in specified order. Keys advance before rounds 2–10. Test 1. |
| draws | F53–55 | (photon,0,step,block), key (seed,0) |
| unit | F58–60 | Shift 9, add 0.5, scale by 2^-23. Test 2, exact endpoints. |
| check | F62–65 | adds 1 iff false and returns ok. Test 15a. |
| in_job | F67–69 | strict id < job_photons, test 6 |
| photon_number | F71–73 | integer first + id, tests 6,15c |
| start_point | F76–83 | Independent x,y offsets, subtract and restore gap times direction. Tests 7,8,16. |
| mu | F86–95 C17–19 | Recalculated ln 10 and 255/ln 51.2 as 2.302585092994046 and 64.79087295379853. Floor clamped 0–254, fraction clamped 0–1. Separate exponential interpolation, offsets 0 and 256, maximum index 511. Test 4 alone cannot prove both clamps. |
| scatter | F97–116 | Scatter types and order match. Blocks 1 through 128, c=2u1−1, q capped at 1, strict u2 comparison to q²(q+1/q−1+c²)/2. Returns c,Eq,true or 1,E,false. Test 10. |
| turn | F120–135 | select gives +1 also at z=0. Checked a,b and both basis vectors component by component. Square root only if product positive. Cosine and sine in order. Squared length returned, inverse square root only in [0.99,1.01], else zero xyz. Tests 11,15b. |
| slice_of | F137–139 | floor then i32, tests 8,16 |
| bin_of | F142–144 | floor then i32 then add 15, test 16 and search below |
| counts | F146–148 | round E × 4194304 to u32, test 14 |
| add64 | F150–153 | atomic low, one high increment on unsigned wrap, no lock. Test 5. |
| in_range | F155–157 G64–120 | inclusive on both ends, before dependent operations. Test 15a. |
| 7.4 entry | G3,41–44 T139,161 | main, global x, WG override 64. Pipeline and dispatch use the same size. For 200000 photons, 6250,3125,1563 groups at sizes 32,64,128. Other dimensions 1,1. Same shader throughout test 17. |
| 1 | G44–50 | id 0 stores identity, padding returns |
| 2 | G52–58 | photon, start, direction, energy, record and zero hits |
| 3 | G60 | steps 1 through 200 inclusive |
| 4 | G62 | block 0 of this photon and step |
| 5 | G64 | 2260 if E outside [10,512], return before mu |
| 6 | G66–67 | 2261 if sum outside [0.09,6], return before division |
| 7 | G69–70 | max(−log(unit(x)),0)/sum. 2262 outside [0,1000], return before movement |
| 8 | G72–76 | p+path d before first flight record |
| 9 | G78–80 | z in [0,30), x and y in (−15,15). The z=0 asymmetry is as specified. |
| 10 | G82–91 | no hit only on step 1, count left, add remaining energy and finish, return |
| 11 | G93–101 | slice, x and y bins all 0–29 inclusive. 2263 otherwise, return before indexing. Count first hit only at step 1. |
| 12 | G103–109 | strict y draw × sum < photoelectric coefficient. Count, deposit all, finish and return |
| 13 | G111–114 | count Compton then scatter. 2264 on !s.ok, return before deposit |
| 14 | G116 | 2265 outside [1,E], return before turn. Minimum physical energy 10/(1+20/510.99891) ≈9.62335 keV. |
| 15 angle | G118 | pi × (2 unit(z)−1) |
| 15 before | G119 | 2266 outside [0.99,1.01], return. Test 15b. |
| 15 after | G120–124 | 2267 if squared norm outside [0.9999,1.0001], return before record of scatter and deposit |
| 16 | G126–127 | at or below cutoff selects zero, else scattered energy |
| 17 | G129 | subtract rounded counts, then deposit |
| 18 | G131–135 | cutoff count, finish, return |
| 19 | G137–138 | update E,d for survivors only |
| 20 | G141–142 | 2268 once after 200 surviving steps. Function ends there. No finish or further deposit. |
| deposit | G21–31 | slice then picture then profiles. Strict abs(y)<2 for x, abs(x)<2 for y. Tests 16b,c. |
| finish | G34–39,89–90,107–108,133–134 | increments finished, adds photon, records end, caller returns |
| error stop | F62–65 G64,67,70,96,114,116,119,120,141 | Independently counted each exact call once ignoring spaces. No path from a failed check to deposit or finish. Earlier successful steps already contributed under line 17, including before 2268. No rollback in the specified loop. Any error invalidates the entire dose at P171,227. Six internal errors verified by control flow. |
| Record order | G56–57,73–76,85,100,105,112,121–124,37–38 | First flight details only on step 1. Final pair stays zero on error. Tests 8,15b. |
| Random words | F53–55,77–80,105–108 G62,69,103,118 | (0,0) x,y start only. Steps 1–200 block 0 x path, y type, z azimuth. Blocks 1–128 x proposal, y acceptance. Disjoint step, block and component tuples for every photon. |
| 7.5 interface | T1–4,115 | Settings fields, tuples, optional test controls and Promise of result,record match. |
| Device | T115–169 P71–77 | caller makes it with default limits. No other device in run. Three storage bindings, largest 64000 bytes. |
| Refuse nonfinite | T24–31,116 | Node evaluated the compiled checkSettings in memory. NaN and both infinities rejected for each of 14 numeric inputs including all vector components, 42/42. |
| Refuse fractional | T17–19,30–32 | u32 round trip rejects fractional seed, photons, job size, run number and group size. Also enforces u32 bounds per 7.1. |
| Energy and cutoff | T33–34 | 10,512 accepted, 9,513 rejected. Cutoff 10 accepted and 9.99 rejected. |
| Photon limits | T35 | 1000 and 400000000 accepted, just outside rejected |
| Job limits | T36–37 | 1 accepted, 0 rejected. 65535 × WG accepted, one extra refused for all three sizes. |
| Table hash | T60–65,118–119,132,136 | private copy hashed before use every call. Test 22 changed byte refused. |
| Face | T39–48 | six centres accepted, interior, edges and points outside rejected. Checked both transverse axes and signs per face. |
| Inward direction and length | T42–50 | all six faces tested outward, zero and inward. Normal 0.009999 refused, 0.01 and 0.010001 accepted. Length tolerance inclusive 0.00001 by reading, exercised ±0.000009 and ±0.000011. |
| Square | T52–56 | negative refused, positive refused on four side faces. Across both z faces and both x,y signs, width 10 with offset 10 accepted and 10.01 refused. At centre width 30 accepted, 31 refused. |
| Lost device | T121 | specified race before allocation, test 22 |
| Run number | P110 T75 G47 | crypto.getRandomValues at each call, identity checked at P169 |
| Start | T115–148,167–173,177–187 | fresh settings, table, result and record via createBuffer. No retained job state, buffers or cached shader. New zeroed storage, test 17 repeatability. |
| Each job | T139–144,154–164 | direct writeBuffer, createCommandEncoder, pipeline and bind group, ceil(job/WG), end and one submit. Resource shorthand { buffer } has the required property. |
| Jobs | T150–165 | reversed only on request. No await between jobs. At 14 million, 70 jobs of 200000 or 140 of 100000 or 213 of 65536 plus 40832. Test 17 full. |
| Job time | C61 P111 | exactly one whole photons_per_job, 200000, equals page. Timing gate is in big, not repeated by full. |
| Errors setup and jobs | T6,89–113,130–147,154–172 | validation, out-of-memory and internal scopes around setup and each job. Rejected or non-null pops fail, throws propagate, buffers destroyed. Test 22. |
| Errors caller | P42–66,77,82,120–145,223–227,243–249 | listens for uncaptured errors and loss, clears result, disables after loss. Checks after map and before drawing. Map or scope failure throws, finally destroys. |
| Reading back | P118–146,167–170,218–220 | once after run. MAP_READ and COPY_DST, fill 0xDEADBEEF, copy, submit, map, clone. Reject remaining filler or wrong identity. |
| 64-bit | P149–155,230–239 | high × 4294967296n + low in BigInt, String for JSON, Number only for final scaling |
| Page card gate | H14–17,24–25 P68–90,364–365 | same runDeviceTest imported at P4. Run stays disabled unless test passes. Shows vendor and architecture, no vendor restriction for running. |
| Inputs and display | H19–37 P103–115,217–242 | editable photons 14000000, seed 2000900. 510.99891 keV, 10 cutoff, 10 cm square, front centre along +z. Time in s, photons, seed, both drawings and confidence. |
| Reserved seeds | P104–107 | inclusive 1000000–1999999 and 3000000–3999999, before run. Second group per Sabian. |
| Confidence | P34–37,188–204,223,238 | fresh root status, nvidia AND ampere AND passed strictly true AND matching SHA-256 of shaderText. Exact specified sentences. Missing, unreadable or wrong hash falls back. |
| No dose on failure | P96–101,206–210,224–229,243–249 | clears on entry and catch, checks before draw or save |
| Save | P230–241,252–257 | dose.json has only seed, photons, counters as 1112 strings in order, curve and picture. Same arrays used for drawing. |
| Dose units | P11–17,230–236,308–362 | divide by 2^22 then by photons times 900 g for 30 slices or 30 g for 900 cells, keV per gram per photon |
| 9.2 errors | P171 | all words 2260 through 2268 exactly zero |
| Finished and sum | P162–163,172–173 | exact n and n(n−1)/2 as BigInt. For 14 million, 97999993000000. |
| End kinds | P174–175 | photoelectric + cutoff + left = n as BigInt |
| First hits | P176–177 | 30 words converted to BigInt, plus no hit = n |
| Energy | P12,165,178–180 | f32(510.99891)=510.9989013671875, ×4194304=2143284736. Explicit equality then BigInt slice sum + left = n × start counts. |
| Picture | P181–184 | each contiguous set of 30 BigInt counters equals its slice |
| Identity and filler | P167–170 | all 2272 words scanned, exact integer seed, run number and photons |
| 7.6 layout | L1–5 | all 21 name/value pairs identical and in the order printed in 7.6, C indices for pairs, W for words |
| Table names | table.json:1, make_table.py:9–30 | source_sha256 and table_sha256 both verified. Independent scalar log followed by little endian f32 matched 512/512 from the 256 grid rows, Compton first. |
| Exports and loads | T1–4,10–14,60–65,115,177–187 | Settings, run, shaderText exported. Relative fetch via import.meta.url. Rebuilt shader independently from LF constant lines then both unchanged WGSL files. |

Reverse review covered the same files including support code. The fetch, buffer, error, DOM and SVG helpers implement the rows above. `page.css` lines 1–14 only control presentation. P190 and T63 use radix 16 for hashes. Separate scope handling and the retained download URL are the previously accepted choices. No extra shader path or test switch found. In particular the interpolation clamps, use of WG in both places, and random word allocation are established by reading even where a passing test alone would be insufficient.

### Searches in the clean copy

I ran `LC_ALL=C grep -rnP '<pattern>' --include='*.ts' --include='*.wgsl' --include='*.html' --include='*.py' engine` for each pattern. Each line hit is accounted for below.

1. `[^\x00-\x7F]` — No non-ASCII hits.
2. `RegExp|\b(re|match|matchAll|replace|replaceAll|search|split|test|exec|compile|findall|sub|fullmatch)\b|/(?![/*]).*?/` — F110,111 arithmetic divisions. make_table.py:13 path joins. P4,35 import and URL paths, P33 build path comment, P79,80,81,84,88 card-test IDs and the local test result, P173 division and matching message, P353 scale arithmetic. T4,9 test and build comments, T11 URL path, T54 beam divisions. H8 module path, H16 card-test ID, H21,22 closing labels and inputs. No regular expressions. I also read every TypeScript slash and the Python imports.
3. `floor\s*\(` — F88 floors t, F138 floors z, F141 warns against adding the offset inside floor in a comment, F143 adds 15 after flooring. P282,284 tick spacing, P338 row index. No offset inside floor.
4. `}\s*/|for_await` — T4 only. The closing brace precedes a line comment on the test controls. No quoted divisor or for_await call.

For 45,46,E10,E13,E14,E15 I checked the complete ordered layout against 7.6, both page files and the single integer in C61. No trigger found.

### Differences with section 7 and manual checks

None.

### Outside section 7

| File and line | Exact rule | Observation and calculation | Dose effect | Evidence | Smallest change for Sabian to consider |
|---|---|---|---|---|---|
| tests/run.py:2897–2911, both page JSON files | 10, METHODOLOGY.md:496 “test, seed, numbers, limits, PASS or FAIL, commit, shader hash, card, driver, Chrome version” | The offline page comparison stores the engine commit time and hashes but no commit ID, card, driver or Chrome version. These fields are present in 112/112 full files and 0/2 page files. The saved dose format has no device metadata. | None, affects provenance only | Checked by reading both outputs and counting keys | Clarify whether the offline page comparison is exempt or attach the commit and identify unavailable metadata explicitly. Do not attribute the harness card to a manual download without evidence. |

### Not checked

Sabian confirmed the power, workload and visibility conditions. I did not monitor Windows myself. Driver shader caching was not measured. No real device loss, GPU reset or physical card fault induced. The six internal error branches were verified by reading, not triggered by external inputs. No real passing B1 status was created. No B1 or hidden run, Geant4 slice comparison, or different browser or GPU.

Differences left: 0

## 2027-01-02 20:28 · Step 8, try 1 · checked by Claude in the planning chat

Read only, no test was run again.

- All 23 locked files fit `tests/LOCK.csv`. The checker only changed `LOG.md`, `AI_MISTAKES.md` and 114 new result files. Nothing in `engine/` or `tests/`.
- Counted in the result files: 112 files of two `full` runs from commit `35c9045` (110 PASS, 2 INFO for the workgroup sizes 32 and 128, which have no limit) and 2 files of `page`, both PASS. The shader is `324d26cb...` in every file of the whole engine.
- New compared with steps 5 and 6: test 17 in full length (jobs in reverse order, and after a new start of Chrome) gives exactly the same bits.
- Read the whole report: 0 differences with section 7. The page showed no dose in each of the 11 cases in which the checker changed one number on purpose.
- `README.md` still said that there's no engine code. Status, table and the prayer before step 8 (`PRAYER.md`, Sabian's wish) updated.

## 2027-01-02 20:29 · After step 8 · decision by Sabian about the one open point of the checker, written down by Claude in the planning chat

**The point:** section 10 says that every result file has the commit, the card, the driver and the version of Chrome. The two files of `page` from step 8 don't have them (`tests/run.py`, 2897 to 2911). All 112 files of `full` do.

**Sabian:** it stays. Reasons:
- `dose.json` from the page doesn't contain the card or the browser, so `page` can't know them. Filling in the card of the test program would be a guess.
- All 1,112 counters are exactly equal to those of test 9, and that file has the card, the driver, Chrome and the commit. The hashes of the shader and of `engine.js` are in the `page` files too.
- It changes no dose, and no wrong page passes because of it.

For the record: Sabian saved the page's `dose.json` on his own laptop, in the Chrome window that `serve` opened.

**Next:** step 9, Sabian approves the engine and sets the tag `engine-v0.1-a0`. Then step 10, B1.

## 2027-01-02 20:33 · Step 9 · Sabian, the engine is approved

- Result: approved for B1, attempt 0. Tag: `engine-v0.1-a0`.
- Step 8 passed on commit `35c9045`: `full` and `page` in a clean copy, 0 differences with section 7. `engine/`, `tests/` and the other files of section 11.1 are still the same, and all 23 hashes in `tests/LOCK.csv` are right.
- Next: step 10, Sabian starts B1.

## 2027-01-02 20:36 · Step 10 · Sabian, B1, attempt 0

- `python tests/run.py b1 0`, with the engine tag `engine-v0.1-a0`. Every result of this command, in order:

```
results/tests/b1_a0_20270102_203456.txt
B1: PASS
Noise rule: PASS
```

- The runs and the comparison are in `results/b1/`. The builder may not open them.

## 2027-01-02 20:37 · Step 10 · B1, attempt 0: extra numbers of 11.3 checked by Claude in the planning chat

**B1 passed on the first attempt.** The 95% interval of the difference with Geant4 lies within 1% for the total and for all 30 slices, and the noise rule passes. The numbers are in `B1_RESULTS.md`, parts 2 and 3. They don't go in this log, because the builder reads it.

- **Calculated again:** Claude calculated the test and most of the extra numbers with a separate script that uses nothing from `tests/`. Same answer as `tests/b1_statistics.py`.
- **Section 11.3:** the noise of both sides, the average difference, the spread of the 30 t values and all 180 bins of the side profiles are inside their limits. So there's no cause to look for.
- **Also looked at:** seeds 1000000 to 1000009 and 1000050 to 1000059, all nine error counters 0 in all runs, one shader, one commit, no two runs the same.
- **Who does this part:** the methodology doesn't say it. The orchestrator suggested the planning chat, never the builder. That's how it was done.
- **Open in `B1_RESULTS.md`:** what Sabian understood himself (section 14, point 6). He writes that in his own words.

**What we may say:** "within 1% of Geant4, with the same simplified physics". Not "the same as Geant4", and nothing about real patients or beams.

**Next:** Sabian makes `b1_status.json`, so the page knows that B1 has passed. Then the hidden case (section 13). `engine/` doesn't change until that's done.
