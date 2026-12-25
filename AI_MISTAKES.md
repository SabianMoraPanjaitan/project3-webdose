# AI mistake log

Every real mistake AI makes in this project goes here. The code ones become our best planted bugs for B5.

| Date | Who | Mistake | Found by | Could go into B5? |
|---|---|---|---|---|
| 23 Dec 2026 | Claude | Turning 24 random bits into a decimal could give exactly 1.0, because 16777215 + 0.5 rounds up in 32-bit | Testing the largest value before the review | yes |
| 23 Dec 2026 | Claude | Compared the runs in pairs, although our runs and Geant4's have nothing to do with each other | Outside AI review | no, statistics |
| 23 Dec 2026 | Neon and Claude | Wrote 510.99895 keV as Geant4's electron mass. This version uses 510.99891 | Printing it from Geant4 | no, far too small to matter |
| 23 Dec 2026 | Neon | Said Geant4's `G4UserSpecialCuts` ignores photons. It works on them and keeps their energy | Reading the Geant4 11.4.3 source | no |
| 23 Dec 2026 | Neon | Said Geant4's Compton table is the free electron formula. It's a fit to data, 31% lower at 10 keV | Computing the source formula, NIST XCOM | yes: use the formula instead of the table |
| 23 Dec 2026 | Neon | Its check for a wrong slice mass can't work: the wrong mass cancels out | Thinking it through | yes: wrong slice mass |
| 23 Dec 2026 | Neon | Told us to call `ComputeMacroscopicXSection`, which isn't in Geant4's `G4EmCalculator` | Reading the header file | no |
| 23 Dec 2026 | Neon | Warned that all 10 Geant4 runs could be the same, because the seed is set too late. They differ, and the same seed gives the same run | Running 4 different seeds, one of them twice | yes: same seed for every run |
| 23 Dec 2026 | Neon | Doubted that the exported tables are the ones used while tracking. They are, also above 200 keV | Reading the Geant4 11.4.3 source | no |
| 23 Dec 2026 | Neon | Suggested an average over slices that treats them as independent, but one photon can hit several slices | Thinking it through | no, statistics |
| 23 Dec 2026 | Claude | Batch script stopped before the first run, because of `set -u` | It crashed at the start | no, it fails loudly |
| 23 Dec 2026 | Claude | Counted papers without a DOI as already read, so 43 instead of 36 | Counting again by paper ID | no, but a good example: one missing value matched another |
| 23 Dec 2026 | Claude | Some sentences in the research documents said more than the cited paper does | Reading each sentence next to its source | no |
| 23 Dec 2026 | Claude | Counted an error page saved as a PDF as a downloaded paper | Opening the file | yes: a file exists, but what is in it is wrong |
| 23 Dec 2026 | Claude | The download script read every PDF as empty, because the PDF tool can't read from memory | The log said "only 0 words" for every PDF | yes: a tool fails without an error and gives back nothing |
| 23 Dec 2026 | Claude | Gave a link from memory (Attix 1979) that led to a different paper | Looking up every link before using it | no |
| 23 Dec 2026 | Claude | Left tonight's conclusions only in the chat, not in the documents | Sabian asked | no |
| 23 Dec 2026 | Claude | The overflow limit for the dose counter counted one deposit per photon, but a photon deposits several times | A second AI that checked the proof plan | yes: a safety limit that is too low |
| 23 Dec 2026 | Claude | The checking script skipped every finding number above 999, so those numbers were never compared with their source | Reading the script before using it again | yes: a check that passes because it looks at nothing |
| 23 Dec 2026 | Claude | A comma added to a data file moved the rest of that row into the wrong columns | The quote check stopped with an error | yes: data shifted by one column |
| 24 Dec 2026 | Reading agent | Copied "107 protons" where the paper has 10^7. The PDF text had lost the small raised digit, so our script said the number was fine. Same with a microvolt that became a volt | The audit against the papers | yes: a number that is wrong by many powers of ten, but does stand in the source file |
| 24 Dec 2026 | Reading agents | 220 of 783 findings we use left out a condition, said too much or were wrong, although every quote was real | The audit against the papers | no, but it shows that a real quote doesn't prove the sentence around it |
| 24 Dec 2026 | Claude | Gave 16 agents the same temp folder, and they overwrote each other's scripts | The agents noticed | yes: two jobs writing to the same place |
| 24 Dec 2026 | Neon | Wrote direction angles from 0 to 2 pi for WGSL. The standard only limits the error from -pi to pi | Reading the standard | yes |
| 24 Dec 2026 | Claude | Told an agent that finding F1526 is Rattle's counter. It's a different project, "Formalizing PTX in Lean". | The R5 writing agent, by looking it up | no |
| 24 Dec 2026 | Audit agent | Wrote that the largest spread at one voltage was 8.9%. The table in the paper gives about 13% (F664), so the check itself was wrong | A second check of the B3 text, confirmed by Claude in the table | no, but it shows that a check needs a check |
| 24 Dec 2026 | Reading agents | Advised `floor` before turning a position into a voxel number. A photon just outside the box then still lands in voxel 0 | The audit against the WGSL standard | yes |
| 24 Dec 2026 | Reading agents | Took the photon number from the GPU's own invocation id. It starts again in every job, so every job repeats the same photons | The audit against the WGSL standard | yes |
| 24 Dec 2026 | Writing agent | Left the draw block out of the random number counter in the key points draft. Two draws in one step would be the same number | The check of the key points draft | yes |
| 24 Dec 2026 | Claude | Wanted to hide from a builder agent why its work was rejected. The paper behind it told its agents to cheat, so it doesn't fit honest bugs | The audit of R8 | no |
| 24 Dec 2026 | Claude and a writing agent | Said that testing the decimal position against the box is enough before making a voxel number. Just inside the far side, rounding still gives a number one too high | The check of R8, recalculated by Claude | yes: the dose lands in the next row, without an error |
| 24 Dec 2026 | Claude and the reading agents | Never wrote down that the usual rotation formula divides by zero for a photon that flies exactly along z, although every photon starts that way | Review by another model (agy) | yes |
| 24 Dec 2026 | Reading agent and Claude | Let the shader write the run number without saying how. Many threads writing it at once is a data race. And the photon count can't see duplicate photons | Review by another model (agy) | yes: every job repeats the same photons, and the count is still right |
| 24 Dec 2026 | Claude | Start-up test for `sqrt` with a limit that a correct GPU could fail | Review by another model (agy), recalculated by Claude | no |
| 24 Dec 2026 | Claude | Wanted to find repeated photons with a sum of all photon numbers, without saying how big the counter must be. In 32 bits the sum is the same if a job has 65,536 photons | A checker agent, recalculated by Claude | yes: a check that can't see its own bug |
| 24 Dec 2026 | Claude | Said that 1 mm of vacuum treated as water lowers every slice by 0.96%, so B1 would very likely fail. If the scattered photons go on, it is 0.08 to 0.78% | A checker agent, recalculated by Claude | yes: B1 could miss it |
| 24 Dec 2026 | Claude | Wrote "40 to 60 times faster at 1 MeV". The table in the paper says 50 at 1 MeV, 40 to 60 is for 1 to 100 MeV | A checker agent | no |
| 24 Dec 2026 | Claude | Draft rule: every energy that is not above 0 is an error. After a photoelectric hit the energy is 0, so a right engine would report about 1.6 million errors per run | The agent that attacked the draft | no |
| 24 Dec 2026 | Claude | Draft rule for the cutoff didn't say that the leftover energy becomes 0. With a 100 keV cutoff, 5.35% of the energy would go missing | The agent that attacked the draft | yes |
| 24 Dec 2026 | Claude | Draft rule to skip photon numbers at the end of the run only. If a job isn't a multiple of 64, photons run twice | The agent that attacked the draft | yes |
| 24 Dec 2026 | Claude | Wrote results in the log, but left old numbers in the status pages, and never wrote down in the method page how things were checked | Sabian asked if the documentation was done | no |
| 24 Dec 2026 | Claude and the checking agent | Two fixes that were each right clashed: one sets the energy to 0 at the cutoff, the other counts energy 0 as an error. A right engine would have failed | A new agent that built a small engine from the page alone | yes |
| 25 Dec 2026 | Claude | Wrote in R1 that a search on 25 Dec came to the same result, while that search was still running | A new agent that checked the changed text | no, not code |
| 25 Dec 2026 | Claude | Seven of nine findings from one paper were not exact enough: conditions missing, or the conclusion for us didn't follow | A second agent that read the same paper | no, not code |
| 25 Dec 2026 | Checking agent | Compared the wrong two things in one finding (P4-7) | A second agent that read the same paper | no, not code |
| 25 Dec 2026 | Claude and the checking agents | The tests had holes: one random number used twice (type of hit and turn angle) passes all of them and B1 | A new agent that planted 30 bugs in its own engine | yes, the best one so far |
| 25 Dec 2026 | Claude and the checking agent | A fix for the random beam put its start exactly on the border of two slices, so a right engine could fail | The same agent | no, it's in the test |
| 25 Dec 2026 | Claude | Cited a finding from memory in the first draft of `METHODOLOGY.md`: F254 is about buffer size, not about buffers that start at 0 | Claude, by printing every cited finding next to its sentence | no, not code |
| 25 Dec 2026 | Claude and the checking agents | More holes in the tests: the energy of all later hits put in the slice of the first hit makes the first slice 56% too high, and every test before B1 still passed | An Opus agent that built its own engine from the text | yes, B1 catches it, but it costs an attempt |
| 25 Dec 2026 | Claude and the checking agents | No test saw a photon number that goes through a 32-bit decimal. B1 looks perfect, but above 16.7 million photons repeat | An agent that planted 82 mistakes, Claude checked the numbers | yes: harmless in B1, wrong in bigger runs |
| 25 Dec 2026 | Claude and the checking agents | Test 17 compares three job sizes, but never checked that the engine uses them. An engine that ignores the job size compares three equal runs and passes | The same agent, and agy on its own | yes: a check that compares something with itself |
| 25 Dec 2026 | Claude | Fixes put in by hand had slips: 10 of 33 were only partly in the text. One would have deleted the Geant4 program of the 10 locked runs, one would have stopped B1 after any log entry | A new agent that read only the changes | no, not code |
| 25 Dec 2026 | Claude | The plan let B1 read a mix of Geant4 files from two attempts without an error | A new agent that ran the real check script on copies | yes: right files, wrong set |
| 25 Dec 2026 | Claude | The Geant4 run behind the number in test 13 (0.306993) was never saved. Two separate Python simulations agree with it | A checking agent | no, but it's a gap in our records |
| 25 Dec 2026 | Claude | Wrote "30 real runs", but 20 of them were from a trial engine in Python | Review by another model (agy) | no, not code |
| 25 Dec 2026 | agy | Said a right engine fails our noise rule 6.2% of the time. It's below 0.03% | Claude, with 10 Geant4 and 20 trial runs. agy agreed later | no, statistics |
| 25 Dec 2026 | agy | Its code for finding a lost graphics device answers "not lost" for a lost one | Claude, by running it in Node | yes: a safety check that never fires |
| 25 Dec 2026 | Claude | Told Sabian the laptop would stay awake. On battery it slept twice, and an agent lost over an hour | The gaps in the agent's log | no |
| 25 Dec 2026 | Claude | Said the documents were complete, while the status pages were hours old. Same mistake as on 24 Dec | Sabian asked again | no |
| 25 Dec 2026 | Claude | Test 16 asked that every photon ends at its first hit. About 65 of a million never hit anything, so a right engine would have failed | Review by another model (codex), recalculated by Claude | no, a mistake in a test |
| 25 Dec 2026 | Claude | Every test before B1 used a beam of 10 cm or a point. An engine that always uses 10 cm would have passed them all, and B1 too | Review by another model (codex) | yes: a fixed number instead of the setting |
| 25 Dec 2026 | Claude | Allowed a beam square that sticks out of the water, where the path through vacuum would count as water | Review by another model (codex) | yes: a missing refusal |
| 25 Dec 2026 | Claude | The mass of one cell of the dose picture (30 g) was missing, only the slice (900 g) was there | Review by another model (agy) | yes: a picture 30 times too low |
| 25 Dec 2026 | codex | Its fix for the fixed 10 cm (test with 8 cm) misses an engine that never goes above 10 cm | Claude, by trying four widths | no, a mistake in a test |
| 25 Dec 2026 | Claude | Two rows of the methodology contradicted each other: which checks test 15 c) may skip. Came in with a late fix that changed only one of the two places | Review by another model (agy) | no, a mistake in the text |
| 25 Dec 2026 | Claude | The new refusal of a beam that sticks out was only tested along x, so an engine that forgets y would have passed | Review by another model (codex) | yes: a check on one axis only |
| 25 Dec 2026 | Claude | A beam almost parallel to the surface was allowed, and rounding moves its start by up to 14 cm | Review by another model (codex), recalculated by Claude | yes: rounding with a huge number |
| 25 Dec 2026 | codex | Its fix (start on the surface) goes against the locked B1 test, which says 1 mm before the water in both codes | Claude, by comparing with `B1_TEST.md` | no |
| 25 Dec 2026 | Claude | Mixed up the orchestrator and the prompt maker, made one folder with the wrong job, and logged a decision Sabian never made. It worked from its own summary instead of his words | Sabian | no |
| 25 Dec 2026 | Gemini Helium (tester) | Called `adapter.requestDevice()` twice on the same `GPUAdapter` in `tests/harness.ts` Test 22 `device_destroyed`; WebGPU consumes an adapter after one call | Running `tests/run.py stub` in Chrome 159 | no, test harness only |
| 25 Dec 2026 | Gemini Helium (tester) | Used reserved WGSL keyword `target` as a variable name in `tests/shaders/t05_add64.wgsl` | Running `tests/run.py stub` in Chrome 159 | no, fails WGSL parse loudly |
| 25 Dec 2026 | Gemini Helium (tester) | `if not np.any(is_c): break` in `tests/reference.py` left `ph` non-empty when all remaining photons absorbed photoelectrically, falsely triggering `errors[8]` (word 2268) in Tests 14 and 17s | Running `tests/run.py selftest` | yes: spurious too-many-hits error after early exit |
| 25 Dec 2026 | Gemini Helium (tester) | `tests/run.py` `stub_ERROR` omitted `uncapturedError` and `deviceLost` on the first version, hiding why `payload.ok` was false | Second run of `tests/run.py stub` | yes: error swallowed from summary output |
| 25 Dec 2026 | Gemini Helium (tester) | PowerShell expanded `$?` inside WSL command strings and dropped inner quotes once when checking exit codes, so `.sh` scripts in `build/` were needed for reliable exit codes | First `tsc`/status command outputs | no, shell invocation only |
| 25 Dec 2026 | Gemini Helium (tester) | Step 1 try 1 left several `tests/run.py` commands unfinished (`b1`, `hidden`, `big` job timing, `full` fresh profile & WG 32/128, `again`, `serve`, lock check without tag, `photons_per_job` default) and missed Test 15 b)/c) 24-bit and several isolated limits | Checker / prompt `step-01_v4` | no, test program only |
| 25 Dec 2026 | Gemini Helium (tester) | `cmd_b1` passed `expected_beam_cm=10.0` to `check_metadata_match`, which looked for `beam_cm` inside Geant4 B1 files (only hidden-case Geant4 files have it) | Throwaway verification `build/test_step1_v4.py` | no, test program only |
| 25 Dec 2026 | Gemini Helium (tester) | `check_test9_no_hit`, `check_test12_hits`, `check_test13_cutoff`, and `check_test20_six_axes` divided by `out.photons` or `+z` counts without guarding `0`, risking `ZeroDivisionError` on an empty shader | Throwaway verification `big` empty-shader run | no, test program only |
| 25 Dec 2026 | Gemini Helium (tester) | `tests/stub/engine.ts` clamped `safeJobSize = Math.max(1, s.photonsPerJob)` when skipping `photonsPerJob_0`, launching 5M sequential GPU submissions and hanging `stub` | Running `tests/run.py stub` on `c87463c` | no, stub only |
