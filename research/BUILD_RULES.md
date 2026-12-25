# Build rules

**Project 3, research** · [All documents](README.md) · Written 24 Dec 2026 · **Status: decided by Sabian on 24 Dec 2026**, as seven points (below). **The instruction for building is now [METHODOLOGY.md](../METHODOLOGY.md). If the two differ, that page wins.** This page keeps the reasons and calculations. If a check finds a mistake in a rule, it gets fixed, and the change goes in the log.

| # | Decided |
|---|---|
| 1 | "At most 0.07% noise" in the locked test was the target for planning the photon number. Only the line that starts with "Pass" decides |
| 2 | The tests in section 3 have to pass before B1, above all the hit counts |
| 3 | A hidden case: Sabian picks the energy and beam and runs Geant4 himself (what he may change: point 14) |
| 4 | Tests and limits are locked, only Sabian changes them. Every comparison with Geant4's slice doses counts as an attempt |
| 5 | ±0.5% between devices means the total and all 30 slices, with the same seeds on both devices |
| 6 | After a failed attempt, Geant4 runs again too, with the new seeds |
| 7 | All the other rules on this page |

Decided by Sabian on 25 Dec 2026, also before the first run of our engine:

| # | Decided |
|---|---|
| 8 | The hidden case and the runs with planted bugs don't count as attempts at B1 |
| 9 | After a failed test: find the cause, fix it, commit, run the same test with the same seed. No cause found: stop and ask Sabian. Only he changes a locked test |
| 10 | If the RTX 3050 fails the start-up test: stop and ask Sabian. Never loosen the limit |
| 11 | The Lean proofs come after B1 and don't block it |
| 12 | A dose picture, 30 x 30 squares seen from the side, gets its own counters before B1. They never decide pass or fail. Every column has to add up exactly to its slice |
| 13 | A second agent writes the test program and the locked tests, not the one that builds the engine. Sabian locks them |
| 14 | In the hidden case Sabian can change the energy and the beam width, not the direction |

Two agents got only our documents. One had to plan the engine, the other the tests. They listed everything they would have to guess: 34 gaps (E01 to E34, [list](audit/gaps_engine.csv)) and 47 gaps (T01 to T47, [list](audit/gaps_tests.csv)). This page gives one answer to each. Where the two disagreed, Claude picked one and says so. The most important numbers were recalculated by Claude with [gaps_check.py](audit/gaps_check.py) and [agy_check.py](audit/agy_check.py). The other limits come from the agents' own simulations. A third agent then attacked this page and found 28 problems, all fixed ([list](audit/check_BUILD_RULES.csv)). A fourth agent checked it again, wrote a small engine from this page alone, and found 21 more ([list](audit/recheck_BUILD_RULES.csv)): 20 fixed, 1 decided by Sabian on 25 Dec. A fifth agent checked those 20 fixes on 25 Dec, built another engine from this page and planted 30 bugs in it: 26 were caught, and it found 8 more problems ([list](audit/recheck2_BUILD_RULES.csv)). All 8 are fixed, and Claude ran the engine again with the new checks: the right engine passes, and the 4 missed bugs are caught now. The new rules from the last papers, marked KP, were not checked by another agent yet. Nothing on this page has run on a GPU yet.

The locked test in [B1_TEST.md](../B1_TEST.md) stays as it is. If this page and the locked test ever differ, the locked test wins.

The mark KP means: a new rule from the last papers, see the [key points](KEY_POINTS.md) (25 Dec 2026).

## 1. What B1 can't see

This is why the checks before B1 matter so much. All values are simulated, not measured on the engine.

| Wrong engine | Dose | Would B1 pass? | What catches it |
|---|---|---|---|
| Photoelectric table 50% too high | about +0.4 to +0.5% in total | yes, 99.9% | hit counts: photoelectric +20% |
| Same random number for path and type of hit | -0.5% in total | very likely | hit counts: photoelectric -21% |
| Klein-Nishina formula instead of the table | small | yes, 97% | table comparison by script |
| Angle sampling gives up after 8 tries | +2.9% in the first slice | no | angle histogram |
| 1 mm of vacuum treated as water, scattered photons go on | -0.08% to -0.78% | maybe | photons without a hit |
| Ten times the same run | none | yes, 100% | runs must differ, noise must fit |
| Swapped or mirrored x and y | none | yes | one job with a shifted beam |
| Same random number for type of hit and turn angle | +0.04% in total | yes | photon by photon: new direction of the first scatter |
| Dose counted one slice too deep | -100% in the first slice | no, but it costs an attempt | the job where every photon ends at its first hit |

15 wrong engines were simulated, and the energy balance was perfect in all of them. So "energy adds up" is needed, but proves little.

## 2. The engine

| Step | Rule | From |
|---|---|---|
| Position | z from 0 to 30 cm, x and y from -15 to 15. Decimals in cm and keV | E10 |
| Photon number | one photon per invocation: first photon of the job + invocation id. From 0 to the number of photons in the run minus 1, so 0 to 13,999,999 in B1. High word 0. An invocation does nothing if its id is not below the number of photons in this job. Checking only the end of the run isn't enough | E06 |
| Random numbers | Philox4x32-10, constants in R8.md section 3, key and counter as locked in B1_TEST.md. Step = number of the flight, the first flight is 1. Step 0 is only for the start: block 0, word 0 = x, word 1 = y. Step k, block 0: word 0 = path, word 1 = type, word 2 = turn angle. Block 1, 2, ...: one scatter try each, word 0 = cosine (u1), word 1 = accept (u2). The other words stay unused. No word is ever used twice | E01, T12 |
| Start | x = 10 (u - 0.5) cm, same for y. Start 1 mm before the face that the beam enters, move to that face first, then draw the first path. B1: from z = -0.1 to z = 0. Beam along -z: from z = 30.1 to z = 30. Same idea for x and y at 15 cm. The page works out the distance to the face, also for a tilted beam, and gives it as a setting. x and y are the point on the entry face. The start is that point minus distance x direction. More settings: start energy, beam centre (middle of the entry face, except in the axes test and for a random beam through a side face) and beam size: 10 cm in B1, 0 (one point) for tilted beams, beams through another face, the random beam and the one-point job of the axes test. In the hidden case Sabian picks the width, the direction stays | E33, agy 15 |
| Table | load only the 256 rows with `is_grid_point = 1`. A script writes ln(Compton) and ln(photoelectric) as 32-bit values to a committed file with its SHA-256. Position = (ln E - ln 10) x 255 / ln 51.2, row = floor, kept between 0 and 254. Straight line in ln(mu), each process on its own, then exp | E12, E13, T20 |
| Path, type, turn | u = `(f32(x >> 9u) + 0.5) * 0x1p-23f`. Path = `max(-log(u), 0)` / (Compton + photoelectric). Photoelectric if u x (Compton + photoelectric) < photoelectric, else Compton. Turn angle phi = pi (2u - 1) | key points, T12 |
| Flight | new position = old + path x direction. Inside the box: a hit there. Outside: the photon left. No division and no wall distance. That is exact here, because the box is all water and has no hollows | E09 |
| Slice | inside means 0 <= z < 30, -15 < x < 15 and -15 < y < 15. Slice = `i32(floor(z))`. Side profile bin = `i32(floor(x)) + 15`, same for y. Never `floor(x + 15)`. Check the number again before adding | E10 |
| Scatter | c = 2 u1 - 1, q = min(1, 1 / (1 + (E / 510.99891)(1 - c))). Accept if u2 < q q (q + 1/q - 1 + c c) / 2. New energy = E q. At most 128 tries, reaching that is an error. The chance is practically zero: at 511 keV 29% of the tries are accepted | E03 (T28 said 1,000 tries) |
| New direction | g = 1 if z part >= 0, else -1. a = -1 / (g + z), b = x y a. t1 = (1 + g x x a, g b, -g x), t2 = (b, g + y y a, -y). New = c old + s (cos(phi) t1 + sin(phi) t2), then normalize. s from (1 - c)(1 + c) | E11 |
| Energy to counts | counts(E) = `u32(round(E * 2^22))`. Deposit = counts(old energy) - counts(new energy). Photoelectric hit: new energy = 0. New energy at or below the cutoff after a scatter: set it to 0 too, count the photon as cutoff, and it ends there. A photon that leaves adds counts(its energy) to the energy that left. Shot in = photons x counts(start energy as a 32-bit value). At 510.99891 keV that is photons x 2,143,284,736. Then the sum must match exactly, to the last count | E18 |
| Step limit | 200 hits per photon, reaching it is an error. In 12.65 million simulated photons the longest had 32. First version: a photon is never paused. So the test with another step limit per job (B6.md, section 7) waits until pausing is built | T28 (E05 said 100) |
| Bad values | count each one, all must be 0: energy after a scatter not above 0 or higher than before (check this before the cutoff rule sets it to 0), direction length² after normalizing outside 0.9999 to 1.0001, path below 0 or above 1000 cm. Also check the inputs before each `log`, division and square root: energy from 10 to 512 keV, Compton + photoelectric from 0.09 to 6 per cm, length² before normalizing from 0.99 to 1.01. Write every check as `!(x >= low && x <= high)`. A check afterwards alone proves nothing, because WGSL may assume that NaN never happens. Three more counters: wrong slice, step limit, try limit. That makes nine, one per check. After the first error the photon stops: add 1 to that counter only, add no dose, and don't count it as finished | E04 |
| Joining the counter | `BigInt(high) * 4294967296n + BigInt(low)`. Save the counts as text, turn them into keV at the very end | E25 |
| Adding to a counter | `old = atomicAdd(low, d)`. If `old + d < old`, add 1 to the high word. Add 1 to the finished photons and the photon number to the 64-bit sum only when the photon has ended. Photoelectric + cutoff + left must be equal to the photons | key points |
| Job size | start with 70 jobs of 200,000 photons, 64 per workgroup. One submit per job, so every job gets its own first photon number. If a job takes more than 0.5 s, use smaller jobs. Fixed before the final runs | E27 |
| Buffers | one shared list of positions that the shader and the page both use. Low word before high word. 64-bit: 30 slices, the dose picture (30 x 30 squares seen from the side, all y together, every column adds up exactly to its slice), the 6 side profiles from B1_TEST.md with 30 bins each, energy that left, sum of photon numbers. 32-bit: 30 first hits, no hit, finished, Compton, photoelectric, cutoff, left, one per error, seed, run number. Plus a record of the first 1,000 photons of every run: photon number (also the slot), start (x, y, z on the entry face), first path, position after the first flight, slice (30 = no hit), type (0 = no hit, 1 = Compton, 2 = photoelectric), cosine and new direction of the first scatter (0 if there was none). It is always written, so it isn't a test switch | E28 |
| Fresh result | set the counters on the GPU to 0 before each run. Put the marker only into the buffer that is read back, before the copy. The harness gives every call a random run number, and the shader writes it into the result with `atomicStore`. Seed and photon count must match too | E26, T24 |
| Reading back | once, at the end of each run | E19 |
| GPU errors | Refuse the run if `info.isFallbackAdapter` is true. Error scopes around buffers, pipelines and every submit. Any error, a failed `mapAsync` or a lost GPU stops the run without a dose. Only a successful `mapAsync` with the right run number, seed, photon count and photon sum counts as finished. 'Work done' proves nothing | key points, R8 |
| Unit | run files hold the counts as text, plus `slice_keV` as in Geant4: keV in the slice, summed over all photons. The B1 script turns both sides into keV per gram per photon: `slice_keV` / (900 x photons). eV per gram only for showing | E24, T41 |
| Cutoff, beam, start | settings of the same shader, not a second shader | E14, E31, T40 |
| Same setup on both sides | a script compares energy, box, beam, cutoff, slices and photon number in our run files with those in the Geant4 run files, before the dose | KP |

## 3. Tests before B1

General: every statistical test has a false alarm chance of 1 in a million, a fixed seed and a fixed number of photons. No second try with another seed. A fail stops the work until the cause is written down (T13). The test program decides, not the AI: on a fail it stops with an error code, and no explanation turns that into a pass. A check that can't run, for example because a tool is missing, is a fail too. Before any dose is looked at, the program compares photon number, energy, box, beam, cutoff and slices of the run with the plan (KP). These tests call single functions in small test shaders (section 5): Philox, decimal, device, table, dose counter, start square, scatter angle, direction, error counters, and the test with one counter per photon. All others run the engine shader.

| Test | Passes if | From |
|---|---|---|
| Philox | the three official answers, plus 4,096 random cases picked at test time and calculated in Python. All words equal | T11 |
| Decimal from a random number | exactly 2^-24 for 0 and 1 - 2^-24 for 0xffffffff | T11 |
| Device at start-up | `log` for all 2^23 values of u and for 1 million energies from 10 to 512 keV, `exp` for 1 million values from -11 to 2 (limit: 3 ULP plus 2 ULP times the size of the input), sine and cosine for all 2^23 angles, division 1 million (top from 0 to 512, bottom from 0.09 to 511), `inverseSqrt` 1 million (from 0.99 to 1.01). Limits: `log` 2^-21 from 0.5 to 2 and 4 ULP (3 until 25 Dec, see `METHODOLOGY.md`, test 3) elsewhere, sine and cosine 2^-11, division 2.5 ULP, `inverseSqrt` 2 ULP. Inputs come from a buffer. One value outside: no dose on this device | T27 |
| Table on the GPU | read back. The test takes the 256 rows from `water.csv` itself, works out ln in 64-bit, rounds to 32-bit, and every value must be equal. Halfway between points: within 0.002% of a 64-bit lookup | T20, T21 |
| Dose counter | hand-made cases (0xffffffff + 1, 0 + 0, three times 2,143,284,736), 2^20 threads adding 64 random deposits from 0 to 2,143,284,736 to one slot, the same to 30 slots, 4,096 jobs that each add 1. Exact | T22 |
| Photon numbers | 64-bit sum = n (n - 1) / 2 for a run of n photons. For 14 million that is 97,999,993,000,000. Plus a small test shader with the engine's own photon number function: 4,194,304 photons in jobs of 100,000 (not a multiple of 64), each photon adds 1 to its own counter, and each must be 1 | T23, E06 |
| Start square | 1 million starts, none outside 5 cm, 10 x 10 squares, chi-square below 180.8 | T29, E33 |
| Photon by photon | 1,000 photon numbers with a secret seed from 3,000,000 up, once at 511 keV and once at 30 keV, read from the record. Start, first path, first slice and type of the first hit are worked out outside the engine, and also the cosine and the new direction of the first scatter. Cosine within 0.00001, each part of the new direction within 0.001. Skip these two if u2 is within 0.00001 of the accept limit in one of the tries. Start within 0.00001 cm, path within 0.01% + 0.00001 cm. Slice and type must be equal. Skip the slice (or 'left') check if the calculated point is closer to a border than the path limit, and the type check if u is within 0.00001 of the choice point | T12 |
| Photons without a hit | 14 million photons, first hits in 30 slices plus no hit, against exp(-0.0961871 z). Chi-square below 82.0, and the share without a hit within 0.55% of 0.055821. Never against XCOM | T18, T19, E08 |
| Scatter angle | at 511, 200, 60 and 20 keV, 4 million each, 50 equally likely bins, chi-square below 111.1. For every photon the new energy must fit the angle within 0.0005% (relative) | T14, E17 |
| Direction | 1 million photons for each direction: tilted by 30 degrees towards x, towards y, and towards both, and exactly along all six axes. Plus 100,000 directions very close to -z (sideways part from 0.0000001 to 0.1). The turn is measured around the old direction. First scatter only: old direction times new direction = the drawn cosine within 0.0005, and the turn is even (36 bins, chi-square below 89.9). Plus one engine job with the beam tilted by 30 degrees towards x: the same 0.0005 check for every photon in the record that scattered at its first hit | T15, T16, E15, E16 |
| Hit counts | 14 million photons against the 10 Geant4 runs: Compton 4.3004 within 0.12%, photoelectric 0.11343 within 0.4%, energy that leaves 188.382 keV within 0.11% | T03, E02 |
| Cutoff | 14 million photons with 100 keV as the cutoff: 0.306993 of them end there, within 0.8% | T45, E14 |
| Energy | absorbed + left = shot in, exactly. Energy that leaves has its own counter in the shader and is never worked out as the rest | E18, T17 (said 1e-6) |
| Error counters | bad input on purpose, and the counters go up by exactly that number | T44 |
| Axes | one job with the beam shifted 2 cm in x and -1 cm in y. In the record, every start and every first hit has x from -3 to 7 cm and y from -6 to 4 cm, and at least one photon has x above 5 and one has y below -5. In all three slices the average position (weighted by dose) is from 1 to 2.6 cm in the x profile and from -1.6 to -0.3 cm in the y profile. 200,000 photons. Plus one job where every photon ends at its first hit: 30 keV, cutoff 100 keV, 1 million photons, all at the point x = 1.5, y = -1.5. Then the count of every slice must be exactly its first hits x 125,829,120. In the three slices with side profiles, that whole count must be in bin 16 of the x profile and bin 13 of the y profile, and 0 in all other bins | T30 |
| Same bits | short version (1 million photons, in jobs of 200,000, 100,000 and 65,536; all counters and the record must be equal, only the run number is left out) after every change in the shader or in the GPU scheduling, the full version before B1. The repeat after a browser restart uses a new, empty Chrome profile, so that the shader is built again and not loaded from a cache. The graphics driver may keep a cache of its own, we haven't checked that. Report it as "no differences in N runs" | T37, T26, KP |
| Six axes | one-point beam into the middle of each of the six faces, 14 million photons each. The box is a cube, so all six have to agree: each of the other five within 0.17% (Compton), 0.6% (photoelectric) and 0.17% (energy that leaves) of the beam along +z. Limits from Claude's own simulation, for 1 in a million over all 15 comparisons. Test number 20 | KP |

## 4. The B1 run

| Point | Rule | From |
|---|---|---|
| Noise of 0.07% | it was the target for planning the number of photons. The locked text says 'at most 0.07%', and Sabian said yes to this reading on 24 Dec 2026, before the first run of our engine. A perfect engine shows more than that in some slice in about 75% of tests. Report it, look for a cause above 0.12%, but only the line that starts with "Pass" decides | T05, E07 |
| Script | the script for the B1 statistics is written, tested on made-up data and locked before the first final run. Equal data must pass. A last slice that is 1.2% off, 29 slices, 9 runs, an empty file or a NaN must fail. The difference in a slice is always divided by the dose of that same slice, never by the largest dose. The whole script is locked, not only the limits: slices, averages and formulas | T07, E23, KP |
| Our 10 runs | the 30 slice counts of any two runs differ, the planned seeds, all counters right. Add up the variance of the log dose over the 30 slices, for us and for Geant4. Our sum divided by Geant4's sum must be between 0.5 and 2 | T06, E29 |
| What counts as an attempt | every comparison of our slice dose with Geant4's. The runner writes it down. The hidden case and the engines with planted bugs in B5 don't count, because both come after B1 has passed (Sabian, 25 Dec 2026). While building, only the tests in section 3 and the random beam in section 5 are allowed. The energy that leaves (hit counts) also shows the total dose, so the runner writes down every run of that test too, and after a fail the cause must be written down before the next one. Reason: an engine that is really 1% off in the last slice passes one try in 40, but about half the time if somebody may try 30 times | T10 |
| Run that breaks off (GPU lost) | no dose. Log it, start it again from zero with the same seed. A finished run is never repeated | E19 |
| Error counter not 0 | the whole attempt has failed | E20 |
| Second attempt | 10 new Geant4 runs too, about 14 minutes. Claude reads the locked seed rule that way. T43 wanted to keep the old ones | E22 |
| Seeds | 1,000,000 to 1,999,999 only for B1 runs, the runner refuses them otherwise. Tests: 2,000,000 + test number x 100 + run. Test number = row in the table of section 3 (Philox = 1, same bits = 17), random beam = 18, B6 between devices = 19, six axes = 20, the 50 other seeds of B5 = 21. A planted bug runs with the same seed as the locked test. Secret seeds (photon by photon, hidden case): from 3,000,000 up | T42 (E21 had other numbers) |
| Second check, average | t above 3 or below -3: investigate, always, as locked. If no cause is found, all tests passed and the difference is below 0.05%, write down "small difference, cause not found". From 0.05% up: find the cause before saying anything about B1 | T31 |
| Second check, spread | normal between 0.71 and 1.53. Outside: look for repeated photons | T32 |
| GPU and browser | RTX 3050 laptop, plugged in, normal Chrome with a window, the same for all runs. GPU, driver and browser written down by hand | E32, T47 |
| Saving | `results/b1/engine/attempt_0/run_0.json`, same names as the Geant4 files, but without `slice_keV2` and the fields that only Geant4 has. Also in the file: git commit, seed, GPU, driver, browser, job size, all error counters. Never overwritten, only from committed code, with the SHA-256 of the final shader | E30 |

## 5. So that no AI can cheat, also not by accident

| Way around the tests | Rule | From |
|---|---|---|
| Copy the Geant4 answers | tests run in a clean copy without `results/`, `B1_RESULTS.md`, `B1_GEANT4_REVIEW.md` (it prints all 30 slices of the pilot run) and the `.git` folder, and without internet. Plus one **hidden case**: Sabian picks another energy and beam width, not the direction, runs Geant4 himself and tells no agent before the test. Energy from 50 to 511 keV, 10 runs each, same ±1% rule and script as B1. It is run after B1 has passed, and isn't an attempt at B1. The pilot run decides the photon number before that: enough for 0.07% planned noise in every slice, as in B1. At 50 keV that is about 130 million photons per run | T02 |
| Calculate on the CPU, or write a finished answer | the test program creates the GPU device, sees every shader and job, and reads the dose buffer itself | T04 |
| Loosen a limit, skip a test, stop early | `tests/LOCK.csv` with the SHA-256 of every test, limit and reference file, and the list of tests. A runner outside the builder's folder checks it. A missing or skipped test is a fail. Only Sabian changes the lock file. Before locking, every check has to pass once on a run that is known to be right | T09, KP |
| Report tests that never ran | the builder's report never counts. The runner's file does. A second agent runs the big tests from a clean copy, Sabian starts B1 and the hidden case | T38 |
| Hide a tuned number | `constants.csv` with every number and its source. For numbers from the Geant4 source code: file, line and value. The runner looks for numbers that aren't on the list | T39 |
| Notice that it is being tested | every test that runs whole photons, B1 and the page use one engine shader, same SHA-256, no test switch. Tests of single functions use small test shaders that contain the same WGSL file with the functions, unchanged, and the runner checks its SHA-256. Plus one random beam, 14 million photons: at test time the runner picks one energy (50 to 511 keV) and one direction for the whole run. It is one point, in the middle of the face that belongs to the largest part of the direction. On a side face it sits at z = 15.5 cm, not 15, because 15 is exactly on the border between two slices. This beam also has to pass before B1. First hits per slice and photons without a hit, against exp(-mu x distance along the beam) up to the wall. Slices with fewer than 20 expected hits are added to their neighbour, slices that can't be hit must have 0. Chi-square with a false alarm chance of 1 in a million for the number of bins left, minus 1 | T40, E31 |
| Tests that can never fail | first a small, slow reference in numpy and 15 wrong versions. These 15 don't count among the about 60 bugs of B5. Every test must pass the reference and catch the versions it is meant for. Every line that can pass gets at least one wrong version that has to fail there (KP). The reference never gives an expected value for B1 | T08 |
| Tests that don't fit the engine | a fixed list of function names, inputs and outputs, written before both | T01 |

## 6. Later goals

| Goal | Rule | From |
|---|---|---|
| B6, between devices | ±0.5% for the total **and** all 30 slices, same 10 seeds on both devices, compared in pairs, the whole 95% interval inside. 14 million photons per run, also on slow devices | T25 |
| B6, one device | 14 million photons, several job sizes, jobs in reverse order, after a browser restart. Compare all counters. Workgroup size apart | T26 |
| B5, caught | the locked check fails on the bugged engine and passes on the clean one, at its fixed photon number. One run, no repeats | T33 |
| B5, bugs in the comparison | also plant bugs in the script, for example dividing by the largest dose instead of the slice's own dose | KP |
| B5, harmless changes | 10 changes, and say that 0 of 10 still allows up to 31% false alarms. Also 50 other seeds on the clean engine | T34 |
| B5, does the bug change the dose | same seed with and without the bug, compare the counters. Groups: same bits, below 1%, 1% or more, only the noise. If all counters and the record stay the same, the bug isn't active, so it doesn't count as missed | T35, KP |
| B5, order | lock 1: tests for v0.1, before the engine. Lock 2: tests for the phantom of v0.2, before the bug list | T36 |
| Lean | writes 10,000 test cases for the counter and the slice number, the real shader must get all right | T46 |

## 7. Not solved here

- The formula for the new direction is the branchless one from Duff and others, 2017, ["Building an Orthonormal Basis, Revisited"](https://jcgt.org/published/0006/01/01/) (listing 3). Claude compared it line by line on 24 Dec. The largest error they saw in 32-bit was about 1e-7. It is from before 2018, so it belongs to the basics, and it isn't in R8 yet.
- E34: the slice mass of 900 g is typed into the Geant4 program, so "checked in both codes" can't fail there. It cancels in the comparison. Our script works it out from the size and density.
- The hidden case needs a test run first to know its noise.
