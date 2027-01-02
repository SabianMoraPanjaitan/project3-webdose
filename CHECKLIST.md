# Project 3 checklist

The questions are fixed since 23 Dec 2026 (full version in `project3.md`). If one has to change, write the date and the reason at the bottom.


## Where we are (2 Jan 2027): all steps of the build are done, and **B1 passed on the first attempt**. The engine runs on the graphics card and passes `quick` and `big`. All tests are locked (tags `tests-locked` and `harness-locked`). The page works and gives the same numbers. Next: the hidden case. The design of the page comes after B1

**Done**
- [x] Geant4 reference: test locked (`b1-locked`), 10 final runs, all checks passed
- [x] Geant4 results written down: `B1_RESULTS.md`
- [x] Both search rounds: 3,318 papers screened, 1,275 kept with key facts, 304 read

**Fixed order (Sabian, 23 Dec 2026, late evening): research final -> all conclusions one last time -> `METHODOLOGY.md` -> build. The paper version comes after the methodology.** No engine code before Sabian said OK to the research and the methodology.

**1. Research final** (status per question: `research/README.md`)
- [x] One document per question, with method, numbers, results, limits and what's missing
- [ ] Every close paper looked up in full: read, left out with a reason, or written down as "couldn't get it" (299 of 464 read, 3 no access, 1 duplicate). Of the 165 unread ones an agent looked at every abstract on 25 Dec: 8 could still matter, but none could be opened (`research/audit/unread_picks.csv`)
  - [ ] The 24 most important ones first (21 read, 1 gone from SSRN (2-S31), 2 no access with stand-ins)
  - [ ] The others, read by AI. In this order (23 Dec 2026, evening): the numbers per question are in `research/README.md`, they update themselves

- [ ] R8, the basics: 19 of 29 sources read on 24 Dec, plus the WGSL and WebGPU standards and Rattle. 10 sources need the uni login
- [x] Audit: all 904 findings we use or just added compared with the papers (`research/AUDIT.md`)
- [x] Answers updated after the audit (R1 to R7, B3, B6), checked by a second AI, 62 fixes done (24 Dec)
- [x] All 408 findings of R8 compared with their sources, R8 updated (24 Dec)
- [x] A second AI checked the updated text of R8, 3 fixes (24 Dec)
- [x] Ten papers from Sabian read and checked, eight points added to R2, R3 and B3 (24 Dec)
- [x] Review of the key points and R8 by another model (agy), all 15 points checked (24 Dec)
- [x] Sabian said yes to all 15 points, they are in the documents (24 Dec)
- [x] All conclusions one last time: 127 fixes (24 Dec)
- [x] Two agents list everything an AI would have to guess, 81 gaps, merged and checked (24 Dec)
- [x] Sabian said yes to all seven points of `research/BUILD_RULES.md` (24 Dec)
- [x] Build rules checked again: 21 problems, 20 fixed (24 Dec)
- [x] Sabian said yes to all seven decisions for the methodology (25 Dec, `research/BUILD_RULES.md`, points 8 to 14)
- [x] The 16 half-read papers read to the end, 57 new findings (24 Dec)
- [x] Those 57 findings and 6 corrections of old ones checked by other agents and merged (25 Dec)
- [x] Four agents searched for new papers and software, 57 hits, 19 of them close (24 Dec)
- [x] The 177Lu browser paper (NMdose) read, 12 findings, checked by another agent (25 Dec)
- [x] OpenAlex and Semantic Scholar searched again (25 Dec), nothing new that comes close. Four Semantic Scholar searches were still refused
- [x] The 57 hits and neon's 3 checked on the real pages (25 Dec)
- [x] R1, R3, R4, B6 and the README updated with them (25 Dec)
- [x] Key points and build rules updated with them (25 Dec)
- [x] Last check of the 20 newest fixes in the build rules: 8 problems, all fixed (25 Dec)
- [x] The newest rules (marked KP) checked together with the methodology, by four new agents (25 Dec)
- [x] Final text of `METHODOLOGY.md` reviewed by agy and by a new Claude Opus agent (25 Dec), 34 points checked
- [x] Four new agents check the fixes, the build order, the whole text and the real Geant4 scripts (25 Dec), 40 points handled
- [x] Results of the bug hunter worked in: 82 planted mistakes, 16 got past the tests, extra checks added (25 Dec)
- [x] Last round, only blockers: codex (3 + 2), agy (1 + 1 + 0 + 0) and Opus (0), all right, all fixed (25 Dec)
- [x] Second look by agy (25 Dec), 8 points fixed
- [x] Sabian says yes to the five rules Claude added (25 Dec)
- [x] Sabian says OK to `METHODOLOGY.md` (25 Dec, 16:25)
- [x] A short list for Sabian of what to learn for this project (`LEARN.md`, only on his laptop, 25 Dec): 10 topics, about 15 hours, with exercises and interview questions
- [x] Answers rewritten with everything read so far (23 Dec 2026, evening), each checked by a second AI. Again after the last papers
- [x] `research/KEY_POINTS.md` complete, also with the first 52 papers, as the master sheet for the methodology
- [x] Neon's ten points checked against the sources (24 Dec)
- [x] Sabian said yes to all ten points, and the corrected key points are in (24 Dec)
- [x] PRISMA diagram (redraw after the last reads)
- [ ] Sabian read all documents and says OK

**2. All conclusions one last time**
- [x] `research/KEY_POINTS.md` compared with the R documents (24 Dec). Again if new papers change something

**3. Methodology final** (`METHODOLOGY.md`, written, tested and reviewed on 25 Dec). A paper has 1 or 2 pages of method. This is the full version: exactly what to do, so an AI doesn't have to guess
- [x] Every engine step in order: what we build, which paper it comes from, how we check it. If no paper covers a step, say so
- [x] **Proof:** every step has a finding with a quote, a formula, or a test of our own behind it. Our own choices are marked as our own choices
- [x] **Verified:** a second AI that didn't write it compares every step with its source, and neon reviews it too (agy did it instead, twice, 25 Dec)
- [x] **Not made up:** every number and constant has a source. Anything without one is marked "open", never filled in
- [x] **Clear:** an agent that knows nothing about the project can say from the text alone what to build and when a step has passed. We test that with a fresh agent before building
- [x] Sabian says OK, then it's locked in git like the B1 test (25 Dec, tag `methodology-approved`)

**4. Build** our engine, following that methodology
- How we work, chosen by Sabian (23 Dec 2026): one AI writes a full prompt per step, a second AI checks it against `METHODOLOGY.md` and reads the research when unsure, a bad prompt goes back and is checked again, Sabian pastes a good one into the building agent, and the test result goes back to the first AI. Details: `LOG.md`, 23 Dec. Full draft with the graph: `ORCHESTRATOR_DRAFT.md`, only on Sabian's laptop
- [x] Two folders for the prompt loop, only on Sabian's laptop (25 Dec): the orchestrator (Claude Opus 5.6, high) pulls the results from GitHub and writes the prompt, the prompt maker (Claude Opus 5.6, medium) checks it against the methodology. Not tried yet
- [x] Three folders for the AIs that do the steps: builder = Claude Opus 5.6 low, tester = Gemini Helium high (Gemini Neon high from step 1 try 5 to step 2 try 3, then Helium again since step-02_v8, Sabian, 27 Dec), checker = GPT Astra (decided by Sabian, 25 Dec). With one template per step and a scoreboard: 51 limits copied from the methodology, 4 gates, a score out of 100. The scoreboard is tested with made-up results, the loop isn't tried yet
- [x] Skills for all five roles, from one source: a protocol before and after every prompt, a task brief, and one each for building, testing, checking and finding the cause of a failure. The orchestrator names them in the prompt and the AIs start them, not Sabian (25 Dec)
- [x] One command for every agent, `read-project3`. A script puts a prompt that passed its review into the agent's folder (25 Dec)
- [x] Step 0: tools, layout.json, empty engine.ts, attempts for run_b1.sh. Checked by Claude in the planning chat (25 Dec)
- [x] First run on the RTX 3050. `log` is slightly less exact than the standard asks, limit raised from 3 to 4 ULP by Sabian, before the lock (25 Dec)
- [x] Step 1: the tests are written. Passed in try 5 (26 Dec)
- [x] Step 2: Astra compared the tests with the methodology and found 34 differences (26 Dec). Second check: 12 (27 Dec). The tester fixed those. 8 Claude agents read all tests and found 27 more small gaps: 24 fixed (30 Dec). Third check: 16 that have to be fixed, 1 that may stay, 3 outside (31 Dec). The tester fixed those. Fourth check, only of the changes: 3 that have to be fixed and 2 outside (2 Jan). All five were written again in their simplest form. Fifth check, only of those parts: 2 differences and 4 smaller points, all six stay (Sabian, 2 Jan, reasons in `LOG.md`)
- [x] Step 3: first lock, 11 files, tag `tests-locked` (Sabian, 2 Jan)
- [x] Step 4: table and `functions.wgsl`, all ten small tests pass on the first try (builder, 2 Jan)
- [x] Step 5: `engine.wgsl` and `engine.ts`, `quick` passes on the first try, 35 of 35 files (builder, 2 Jan)
- [x] Step 5b: second lock, 23 files now, tag `harness-locked` (Sabian, 2 Jan)
- [x] Step 6: `big` passes on the first try, one job takes less than 10 ms (builder, 2 Jan)
- [x] Step 7: the page, plain. `page` passes on the first try, all 1,112 numbers equal (builder, 2 Jan)
- [x] Second outside code review, on the page: 3 small points, nothing changes now (Sabian, 2 Jan)
- [x] Step 8: Astra checked the whole engine and the page in a clean copy, `full` twice, 0 differences (2 Jan)
- [x] Steps 9 and 10: Sabian approved the engine (tag `engine-v0.1-a0`) and ran B1: **PASS** (2 Jan, `B1_RESULTS.md`)
- [ ] Sabian writes in `B1_RESULTS.md` what he understood himself
- [ ] The hidden case (section 13)
- [ ] After B1 and the hidden case: Sabian designs the look of the page, then `page` and step 8 again. Also free the link of the save button, and try other browsers and a phone
- [x] `LOG.md` and `AI_MISTAKES.md` have one home, the repo. Agents write there, `publish.py` only copies them back and stops if the Windows copy has lines of its own (25 Dec)

**5. Paper**, after the methodology. It doesn't hold up the build (new folder `paper/`, for people. `research/` stays as the evidence)
- [ ] One review paper in real paper format: background, questions and goal, method, results, discussion, conclusion, references
- [ ] Sabian can explain every section himself

**Later, ideas by Sabian (23 Dec 2026)**
- [ ] `OUTSIDE_THE_BOX.md`, after `METHODOLOGY.md` is final: 10 Claude, 10 Gemini and 10 GPT sessions answer what in nature works like our problems (animals, brain, plants), and which algorithm we could borrow. Compare the 30 answers
- [ ] Test the same small part of the engine in Rust, in Lean 4 with C++, and in [Rattle](https://github.com/anthropics/rattle). On the processor, not in the browser
- [ ] Desktop app in Rust (Sabian, 25 Dec), only after the web app is finished, B7 (machine learning) included. The same WGSL shader can probably be used again through `wgpu`, but it needs its own check against Geant4, because another program compiles it there

**GitHub:** Geant4 results, research documents and the log are pushed (23 Dec 2026). After every finished step Claude copies and commits, and Sabian pushes.

## Goal 1: B1, our dose matches Geant4 (must have)

*Within ±1% for 511 keV photons in water, for the total and every depth bin?*

**Geant4 reference**
- [x] Water box, 511 keV beam and depth slices written down in `B1_TEST.md`
- [x] Cross-section library version written down (G4EMLOW 8.8)
- [x] Simplified physics on: electrons stop on the spot
- [x] Check: 0 electron steps
- [x] Check: energy absorbed + energy that left = energy shot in
- [x] Check: the cutoff stops photons, with their energy counted (tested at 100 keV, no photon got down to 10)
- [x] Tables compared with NIST XCOM, Compton and photoelectric separately
- [x] Cross-section tables exported for our engine
- [x] Pilot run: 1.4 x 10^8 photons give 0.07% noise per slice, about 15 minutes for all 10 runs
- [x] B1 test and Geant4 code reviewed by another AI (neon) and fixed
- [x] B1 test locked in git (commit a39a464, tag `b1-locked`)
- [x] 10 final runs saved, with the noise per depth bin (0.018 to 0.066%, all checks passed), written down in `B1_RESULTS.md`

**Our engine**
- [x] AI mistake log started: `AI_MISTAKES.md` (needed later for B5)
- [ ] Self-test page: buffer limit and a known-answer shader
- [ ] Philox gives the published test answers
- [ ] 64-bit dose counter gives the known answers
- [ ] Photons with no collision follow exp(-mu z)
- [ ] Energy adds up
- [ ] Number of Compton and photoelectric hits matches Geant4
- [ ] No stuck photons, and no two photons take the same path
- [ ] 10 final runs saved

**Result**
- [ ] B1 test run once, result written down, pass or fail
- [ ] Second check: differences average 0 and spread as much as the noise predicts
- [ ] Simple web page: run button, depth curve, dose picture from the side
- [ ] I can explain every part without help
- [ ] README and results on GitHub

**After B1** (doesn't block it, decided 25 Dec)
- [ ] Hidden case: Sabian picks energy and beam width
- [ ] Lean proof: voxel index stays in bounds
- [ ] Lean proof: counter carries correctly and never overflows

## Spare time, in this order

**Goal 2: B4, the dose counter**
- [ ] Normal case: plain 32-bit vs our counter vs 64-bit on the CPU
- [ ] Concentrated case: lots of dose in a few voxels
- [ ] Table of the differences

**Goal 3: B2, speed**
- [ ] Same physics and same noise on both sides, Geant4 on 12 threads
- [ ] Start to finish time and compute-only time

**Goal 4: B6, other devices**
- [ ] Same laptop, work split differently: exactly the same dose (our whole-number counter makes the order of adding irrelevant)
- [ ] Test whether `log`, `sqrt` and division give the same bits on each device, because those are the usual cause of differences
- [ ] At least 2 other devices or browsers pass the self-test
- [ ] Dose within ±0.5% between devices

**Goal 5: B3, where photon-only works** (this is v0.2)
- [ ] Woodcock tracking, with its Lean proof
- [ ] Water, lung and bone slabs pass against simplified Geant4 first
- [ ] Full Geant4 runs up to 1 MeV, with different beam sizes and voxel sizes
- [ ] Map of where it stays within ±2%

**Goal 6: B5, planted bugs** (needs Goal 5)
- [ ] Tests written by an agent that never saw the engine code
- [ ] All checks locked in git
- [ ] About 60 bugs and 10 harmless changes made
- [ ] Each bug confirmed to change the dose, or reported separately
- [ ] Table: which check catches which bug, plus false alarms

**Goal 7: B7, machine learning** (last)
- [ ] More photons vs normal filter vs small network, same total time

## Reading questions (PRISMA), next to the building

- [x] 1,889 papers screened, key facts from 817, 40 read in full (3 of them found outside the search)
- [x] GAPMC, gPET, MCGPU-PET, MC-GPU, THUBrachy, RECORDS, kerma-calc, uncertainty-denoise and gpu-vs-cpu read
- Could not get the full text: GARDEN 2025, GARDEN 2023, GMMC-IR 2026. We only use their abstracts and say so
- [x] 106 random dropped papers checked by Claude instead of Sabian, none should have stayed
- [x] Follow the references of our top papers
- [x] Extra search for B6: same code on different GPUs (with the references: 1,429 new papers screened, 458 stay)
- [ ] PRISMA diagram

Answer written:
- [ ] R1: Monte Carlo in the browser
- [ ] R2: how GPU engines get fast, and the cost
- [ ] R3: tests and limits people use
- [ ] R4: WebGPU limits and number formats
- [ ] R5: what has been proven
- [ ] R6: AI mistakes and what catches them
- [ ] R7: machine learning with Monte Carlo dose
- [ ] R8: the basics (hardware, physics, AI labs)

## Changes

- 23 Dec 2026: questions fixed. Limits confirmed by Sabian: ±1% (B1), ±2% (B3), ±0.5% (B6), about 60 bugs (B5).
