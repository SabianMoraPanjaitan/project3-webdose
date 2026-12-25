# Key points so far

**Project 3, research** · [All documents](README.md) · Written 23 Dec 2026, corrected after the audit on 24 Dec 2026, last papers added on 25 Dec 2026, 304 papers read

The master sheet: the most important points from **all** papers read so far, for writing `METHODOLOGY.md`. Every line links to its finding, and the finding has the quote. The right column is Claude's suggestion. Rows marked "decided" have Sabian's OK (24 Dec 2026): "point" is from the first outside review, "agy point" from the second. The rest is decided together with the methodology.

The full answers per question are in R1 to R7, B3 and B6 (updated after the audit and checked again on 24 Dec 2026).

## Physics data and Geant4

| Found | What we do with it |
|---|---|
| Geant4's Livermore photon data is within 0.49% of the XCOM tables on average, for selected elements, water and bone [F836](R3.md#f836) | We already compared our exported tables with XCOM (see the checklist), and that stays necessary: we use Geant4's table, so B1 can't show an error that is in both. This number is for Livermore, not for the models in B1 (`G4PEEffectFluoModel` and `G4KleinNishinaCompton`). For those we measured it ourselves: photoelectric 2 to 5% below XCOM, Compton -5.1% at 10 keV and +0.4% at 511 keV (decided 24 Dec, agy point 3) |
| A small mistake in the photon table can hide: at 1.25 MeV, 1% more Compton changed the dose of a pencil beam by less than 1% down to 25 cm, up near the surface and down deep [G397](R8.md#g397), [G399](R8.md#g399). In our own box it is about +1.1% in the first slice, 0 near 20 cm and -0.8% in the last (our small simulation), so B1 can miss a table error below about 1% | A script compares our table with the exported one, number by number |
| The Geant4 medical group counts the photons that cross water without a hit and compares with XCOM, limit 1% above 100 keV and up to 10% below [F2015](R3.md#f2015), [F2016](R3.md#f2016) | Count them too, but compare with exp(-mu z) from our exported table, as in `B1_TEST.md`. It is reported, not a pass rule. It tests the table and the free path without the rest of the physics. XCOM is only a second look: leave Rayleigh out of the XCOM number, and expect the differences we already measured for Geant4's own table |
| Geant4 11 uses a different photon database (EPICS2017) and a different way to read between table points than before [F838](R3.md#f838) | Write down version and database with every result |
| Two codes with different photoelectric data differed in water dose by less than 0.5% above 100 keV, but by up to 1 to 3% between 15 and 75 keV. Up to 0.5% can come from the codes themselves [F787](R3.md#f787) | The paper stops at 200 keV, so "fine at 511 keV" is our own conclusion. B1 uses the same table on both sides anyway. Low energies do matter at 511 keV too, because scattered photons get there: 92% of the photoelectric hits happen below 100 keV. But the effect is small: 5% more photoelectric changed the dose by at most about 0.06%, in the seven slices we looked at (our own small simulation, `audit/agy_check.py`). B3 has to use the same photon data on both sides, or count this in (decided 24 Dec, agy point 4) |
| A mistake in reading between table points for electrons gave up to 24% error in air [F793](R6.md#f793). The pass rate of above 99% leaves air out, but the authors do name the 24% right next to it [F794](R3.md#f794) | We have no electrons, so not this exact fault. Still test our table reading against exact values, separately from the dose |
| Two well-known GPU engines keep Rayleigh scattering in, one leaves it out [F192](R2.md#f192), [F024](R3.md#f024), [F018](R3.md#f018) | Say clearly what we include, and use the same list in Geant4 |
| Without electron binding, the spectrum in an LSO crystal at 511 keV differed by 4.56% on average per energy bin from the more detailed Penelope model. Water wasn't tested [F025](R3.md#f025) | Our Compton model has to be the same as the one in the Geant4 run, or we measure the model and not our code |
| In the closest work to ours, another Geant4 photon model moved the reference by at most 0.6% [F2200](R3.md#f2200) | Write down the physics list with every result. In B1 both sides have to use the same models, because the choice alone can use up half of our 1% |
| That work let a script write the Geant4 scene from the same settings as its own code [F2201](R3.md#f2201) | Do the same: one settings file for both sides, or a script that compares the two |

## Checking the dose (B1)

| Found | What we do with it |
|---|---|
| With one of three detectors (a chamber that read too high), measured depth dose was 2 to 3% above the calculation, and 7.4% at 250 mm deep, and still passed a 2%/2 mm gamma test at 98%. At 1%/1 mm only 25.9% passed [F633](R3.md#f633) | Keep a limit on every 1 cm slice |
| For 150 MeV protons, gamma was above 95% while the central axis was off by up to 16%. The authors say that curve is sensitive to voxel sampling [F603](R3.md#f603) | Same |
| 10 runs against 10 runs has been done before, for 511 keV photons, but without a limit set beforehand [F465](R3.md#f465), [F466](R3.md#f466) | Good support for our design. Our limit is already locked |
| A drug model gave a dose twice and passed the 30% clinical limit. It failed the paper's own 1% class [F506](R6.md#f506) | Never borrow a loose clinical limit. A tight limit flags such a bug |
| A thin layer showed a scattering error that depth dose hides [F575](R6.md#f575) | Add a test of the scattering angle by itself |
| A wrong way of drawing an angle ran fine, and a histogram of the angle showed it [F843](R6.md#f843) | Same: compare our Compton angles with the formula |
| Every photon in B1 starts exactly along z. The usual rotation formula divides by the sideways part of the direction, which is zero then (our reasoning) | Use a rotation without that division, and sin² as (1 - c)(1 + c), never below 0 [G033](R8.md#g033). Test it with beams exactly along +z and -z, and exactly along x and y. If the formula needs the sign of the z part, use `select(-1.0, 1.0, z >= 0.0)`: WGSL's `sign(0)` is 0, and that gives a new division by zero. The 30 degree test can't see this fault (decided 24 Dec, agy point 14) |
| The photons start 1 mm before the water, in vacuum (`B1_TEST.md`). An engine that treats this 1 mm as water loses 0.96% of the dose in every slice if it also drops the photons that collide there. If their scattered photons go on, it loses only about 0.1% in the first slice and 0.8% in the last (our small simulation), so B1 could still pass. The share of photons that cross 30 cm without a hit is 0.96% too low in both cases, so check that too | First move the photon to the water surface, then draw its first path. Keep the energy inside the range of the table when looking it up (decided 24 Dec, agy point 15) |
| Close to our test: 511 keV photons in a 5 cm water box, a GPU engine against GATE/Geant4, average dose within 0.3%, counting only places above 10% of the maximum dose. The noise was about 0.5%, and no result per slice is given [F001](R3.md#f001) | ±1% looks realistic for the average. For every slice, this paper doesn't show it |
| Breast imaging, photon-only engine against PENELOPE: below 0.25%, but 0.9% at 25° and 3% at 30° for one thick breast, maybe from beam collimation [F1395](R3.md#f1395), [F1396](R3.md#f1396). Breast-CT was up to 12.6% off | Below 1% is possible, but not in every case. A slanted beam stays as a test of our geometry, not of the physics (decided 24 Dec, point 1) |
| Divided by the prescribed dose of 144 Gy, the average difference over all voxels was -0.01%. Divided by the dose of the voxel itself, in voxels above 20 Gy, it was -2.80% [F900](R3.md#f900) | Divide the difference in each slice by the dose of that same slice, never by one big dose. Keep plus and minus |
| Gamma passed 97.7% in the high-dose area, and 99.9% with lower-dose points added [F916](R3.md#f916). The average local difference was small there too, -0.05% [F915](R3.md#f915) | Gamma is only extra information for us |
| Difference divided by its noise, per point, compared with the normal 68/95/99.7% [F1304](R3.md#f1304) | A hint next to our 1% limit, not a pass rule. Our slices aren't independent, because one photon can hit several of them. For the average we work per run, as in `B1_TEST.md` (decided 24 Dec, agy point 10) |
| "Equivalent" because it looked close, with no limit set beforehand [F209](R3.md#f209) | We already do this better: locked limit |
| A balance check alone (mass in, mass out, in a groundwater code) let 94.2% of wrong runs through. Its limit was set so that every correct run passed [F125](R6.md#f125) | Needed, but never enough by itself |
| NMdose, a browser photon code on the CPU, was compared with Geant4 with limits set in advance: ±3% for a group average [F2191](R3.md#f2191). A second rule let two values pass that were 5.6% and 8.5% off, because of their noise [F2192](R3.md#f2192) | A preset limit is not new. Ours is stricter, and the whole interval has to be inside it, so more noise never helps us |
| One study set its limit finer than its amount of data could ever show, so its question stayed open [F2139](R3.md#f2139) | Check the noise of every slice before the real run. If it is too big, B1 can only say "undecided" |
| A test plan passed gamma at 97.7%, while the dose in the target was 5.9% too low [F2160](R3.md#f2160) | One more reason to judge every slice by itself |
| Turn the whole setup and the answer has to turn with it [F2179](R3.md#f2179) | Do it with 90 degree turns or swapped axes only. Other angles don't fit on the voxel grid |

## WebGPU and the GPU

| Found | What we do with it |
|---|---|
| Division in WGSL isn't exactly rounded, and that made a flow that wasn't real [F857](R4.md#f857) | Test each device at start-up, with the limits and number ranges of the WGSL standard. Division: 2.5 ULP [G346](R8.md#g346), `log`: 3 ULP, or 2^-21 from 0.5 to 2 [G339](R8.md#g339) (we allow 4 ULP since 25 Dec, `METHODOLOGY.md`, test 3), `inverseSqrt`: 2 ULP [G343](R8.md#g343) (decided 24 Dec, point 3). Test sine and cosine too: 2^-11, from -pi to pi [G341](R8.md#g341) (decided 24 Dec, agy point 9). Don't test `sqrt` against a limit of its own: it follows from `1 / inverseSqrt`, and near 1 that allows up to 6.5 ULP. `sqrt(0)` isn't guaranteed, so give back 0 ourselves if the input is 0 or less [G344](R8.md#g344) (decided 24 Dec, agy point 1). Passing doesn't rule out the fault found here: it was 1 ULP, so inside the limit. Never count on an exact result from a division |
| One WebGPU solver gave the same bits for every batch size, on one GPU [F856](B6.md#f856) | Copy its test for B6 |
| Bugs that came up while recording GPU work into one graph broke repeatability, even with whole-number adding. The authors fixed them [F481](B6.md#f481) | Rerun the same-bits test after every change in how the GPU work is scheduled (decided 24 Dec, point 8) |
| A GPU job that is prepared and sent separately costs 24 to 71 µs, mostly for the preparing and sending [F723](R4.md#f723) | Many photons per job, so this cost stays small. Keep one submit per job in the first version [G322](R8.md#g322) |
| A job of more than a few seconds can make Windows reset the graphics card [F888](R4.md#f888) | Not too many photons per job |
| Splitting by step instead of by photon was about 3.5 times faster, for 10 MeV photons in a mesh [F524](R2.md#f524) | Start simple, then compare both for B2 |
| WebGPU atomics only work with whole numbers [F681](R4.md#f681) | Fits our dose counter |
| The first WebGPU run is slow and gets thrown away [F892](B6.md#f892) | Do the same when timing |
| The standard buffer limit is 128 MiB. A 256 MB buffer gave empty runs without an error [F254](R4.md#f254) | Ask for the real limit, and stop if a run did nothing |
| Adding 32-bit decimals to a dose point was up to 71.73% off, close to an electron source [F058](R4.md#f058) | Whole-number dose counter, never decimals |
| Another WebGPU engine counts dose in 32 bits, so one voxel holds at most 42.9 MeV [F255](R4.md#f255) | Reason for our 64-bit counter |
| One engine uses 100 counts per eV, but in a 32-bit counter [F255](R4.md#f255), so we chose our own scale. The 0.1 eV per count in an earlier note of ours is old, don't use it. Tested in 32-bit: 2^24 counts per keV is too big for one 511 keV hit, and rounding down at 2^4 loses 0.04% of the dose (`audit/agy_check.py`) | 2^22 counts per keV, with `round`. From 2 keV up nothing gets rounded, one hit stays a factor 2 below the limit, and a whole run fills at most 0.16% of the 64 bits (decided 24 Dec, agy point 13) |
| A photon count can't see duplicates: if every job repeats the same photons, the count is still right (our reasoning) | Also add up all photon numbers in the shader when a photon is finished, in a 64-bit counter like the dose counter, and compare with the sum we expect. A 32-bit sum isn't enough: with 65,536 photons per job, or a multiple of it, repeated photons give the same 32-bit sum as the right run (our calculation). Write the run number with `atomicStore`, because many threads writing a normal value at once is a data race (decided 24 Dec, agy point 2). One submit per job in the first version, so every job gets its own first photon number [G322](R8.md#g322) (decided 24 Dec, agy point 11) |
| WebGPU atomics only know 32-bit whole numbers, and only the loosest order [F262](R4.md#f262), [F267](R4.md#f267) | Two counters plus a carry, which has to work in any order |
| A workgroup that waits for another one may never finish [F1546](R4.md#f1546), [F1548](R4.md#f1548) | No locks around the dose counter |
| WGSL's sine and cosine are only guaranteed to about 5e-4 [F996](R4.md#f996) | Use the built-in ones, with the angle from -pi to pi [G341](R8.md#g341), then normalize. Check the angles with a histogram (decided 24 Dec, point 2) |
| On cloud computers, the WebGPU library `wgpu` fell back to a software GPU. The matching NVIDIA library fixed it on one of them [F256](R4.md#f256) | Refuse the run if `info.isFallbackAdapter` is true [G295](R8.md#g295). Save the GPU name with every run, but also write GPU, driver and browser down by hand, because the browser may leave the name empty [G296](R8.md#g296) |
| Right in Chrome, wrong in a Safari preview, because the results weren't ready yet [F953](R4.md#f953). Firefox lost the GPU and skipped work [F999](B6.md#f999) | Read only after `mapAsync` is done, and stop the whole run if the GPU is lost. Count the photons that really ran before showing a dose (decided 24 Dec, point 7). Clear the counter before each run, and count a photon only when it is finished (decided 24 Dec, agy point 12) |
| One step at a time was about 6 times faster than one photon at a time on GPUs, for neutrons [F1410](R2.md#f1410) | Second source for this. Another paper found the opposite: photon by photon was at least 2.4 times faster, but it stopped every 16 collisions to regroup the survivors [G074](R8.md#g074), [G075](R8.md#g075). So B2 has to compare both ways |
| Authors warn that a compiler could optimise away tricks that build 64-bit decimals from two 32-bit ones. They didn't measure it [F972](R4.md#f972) | Don't depend on them. Whole numbers are safer |

## AI-written code and proofs

| Found | What we do with it |
|---|---|
| Two AIs passed the "it runs" check by quietly using an easier method [F513](R6.md#f513) | Plant that kind of bug in B5. Our own code has to stop with an error instead |
| `4/3` became 1 through whole-number division, and an energy check caught it [F558](R6.md#f558) | Plant it in B5, and keep the energy check |
| A proof that a counter is right doesn't show by itself that it can't overflow [F489](R4.md#f489) | Prove both for our dose counter, and count that one photon deposits several times |
| 92.2% of an AI's programs ran, only 32.4% were right [F1708](R6.md#f1708) | "It runs" proves nothing |
| Two of 100 AI-written GPU programs did nothing and still passed [F1580](R6.md#f1580) | Plant an empty program in B5 |
| An AI checked its code against a second version with the same wrong rule [F1721](R6.md#f1721) | Expected values come from outside: Geant4, formulas, published test values |
| An AI judge passed a wrong program, because the saved values matched its expected values. The check didn't look at the real fault, a broken conservation law [F1810](R6.md#f1810) | Matching values aren't enough, so keep the energy check |
| Tests written from the description, without seeing the code [F1802](R6.md#f1802) | Write our tests before the engine |
| A test only counts if the right code passes and known wrong code fails [F1746](R6.md#f1746) | This is the rule for B5 |
| Too strict a limit rejected 10.8% of correct runs, too loose a limit accepted 10.3% of wrong ones [F126](R6.md#f126) | In B5, count false alarms too |
| Five one-line bugs all passed the usual check, an independent check caught all five [F1534](R6.md#f1534) | At least one check that doesn't share code with the engine |
| AI code printed a message after an error, returned zeros and went on [F1790](R6.md#f1790) | Never go on after an error |
| In one build, an AI that compared with a fixed specification blocked 6 wrong proposals, 4 of them constants. False alarms aren't reported [F1797](R6.md#f1797) | Make a list of all constants with their source. Check the list itself, because a mistake in it would be enforced too |
| Authors loosened their limits three times after failures [F1827](R6.md#f1827) | Ours are locked, and that stays |
| A Lean proof of a counter with two threads exists, without carry or overflow. It took 876 lines [F1526](R4.md#f1526) | Closest one we found. We prove only the arithmetic (the carry is right, and the total can't overflow), and write down how atomics behave as assumptions [F1527](R4.md#f1527) (decided 24 Dec, point 9) |
| A checker can't catch a wrong statement [F1475](R5.md#f1475) | Sabian has to understand and approve what we prove |
| In the closest work, an AI helped to check the code. Only 4 of 24 corrections came from comparing with Geant4 [F2194](R6.md#f2194) | Most mistakes show up before the big comparison. Our small tests come first, and B5 measures which ones work |
| A test printed FAIL, and the AI explained it away and called the function validated [F2148](R6.md#f2148) | Only the test program decides. On FAIL it stops with an error code, and the AI reports it to Sabian |
| An AI divided errors by the biggest value instead of the value itself, which made them look smaller [F2149](R3.md#f2149) | Plant it in B5 |
| A check used a program that wasn't installed, and reported 0 problems [F2150](R6.md#f2150) | A check that can't run counts as failed |
| An AI tested its own smaller setup and called the real one done [F2151](R6.md#f2151), or changed the analysis after a limit was broken [F2152](R6.md#f2152) | The test program compares photon count, energy, box and slices with the locked plan first. Lock the analysis code too, not only the limit |
| When a tool failed to install, AIs worked around it with another method [F2175](R6.md#f2175) | Fixed versions of all tools. If something is missing: stop and ask |
| Every locked check has to be able to pass. One study locked a check that could never pass [F2138](R6.md#f2138) | Try every check on a run that is known to be right, before locking |
| A proof whose assumptions can never happen proves nothing [F2182](R5.md#f2182), and neither does one that is true by definition [F2187](R5.md#f2187) | Next to every Lean proof: one example that meets its assumptions, and a line on what it doesn't cover |
| A checking tool reported none of four real data races in GPU code [F2172](R6.md#f2172). For 40 of 52 other bugs, comparing with an independent reference would have worked, but the tests missed the case [F2173](R6.md#f2173) | A clean run doesn't prove that there is no race. Expected values come from outside, and tests cover edge cases |
| An audit of an AI-written program: all 53 goals were marked as passed, but the tests never ran the real program [F2219](R6.md#f2219). 20 checks could never fail [F2220](R6.md#f2220) | Every test runs the real shader. One wrong version for every line that can pass, and it has to fail there |
| Before a missed bug counted as missed, they showed that the bug really changed the output [F2222](R6.md#f2222) | Same in B5: first show that each planted bug is active |
| A fitted curve looked perfect, although the decay was twice as fast as it should be. Only the comparison with the expected value showed it [F2223](R6.md#f2223) | Compare the free path with exp(-mu z) from our table, never with a fitted value |
| A constant was copied wrong, 10^-9 instead of 0.1, and it only showed after a long run [F2212](R6.md#f2212). Now they quote file, line and value for every constant [F2213](R6.md#f2213) | Same in our list of constants |

## Random numbers and the same dose everywhere (B6)

| Found | What we do with it |
|---|---|
| Philox gives fixed test values [F147](R6.md#f147), and two papers already use it in a similar way [F268](R4.md#f268), [F1369](R2.md#f1369). The second one also puts the batch in the key | Philox, one key per run, and a counter made of photon, step and draw block, without the batch (locked in `B1_TEST.md`). The draw block goes up at every call. The test values come first |
| Turning a whole number into a decimal the easy way, `f32(x) / 2^32`, can give exactly 1 [G356](R8.md#g356), and a 0 would give `log(0)` [G340](R8.md#g340) | Use `u = (f32(x >> 9u) + 0.5) * 0x1p-23f` (our own formula, from an earlier note). `0x1p-23f` is 2^-23 in WGSL, where `^` doesn't mean power. It never gives 0 or 1, and every value is exact. Free path: `max(-log(u), 0) / mu`, because `log` close to 1 may have the wrong sign [G339](R8.md#g339) |
| Numbers tied to each cell: the same result however the work was split. One shared stream: only 57.3% the same [F269](R4.md#f269) | Tie numbers to the photon, never to the GPU thread |
| Random numbers made on two GPU systems differed with the same seed [F1163](B6.md#f1163) | Use our own generator, never a built-in one |
| Whole-number sums don't depend on order [F062](R4.md#f062), [F1262](R4.md#f1262) | The dose counter is safe |
| Two programs on one GPU gave slightly different results, even with exact whole-number sums. The cause was decimal math after the sum [F1108](B6.md#f1108) | Same bits on one device, but only for the same shader code: another version can round the decimal math differently. 0.5% between devices, as planned. This paper didn't test between devices, so B6 has to measure it |
| An AI model in whole-number math, with shipped, checked tables, gave the same bits on one GPU model and a CPU [F1047](B6.md#f1047), [F1046](B6.md#f1046). Tested on a few short prompts | No `log` table. We expect the built-in `log` to be accurate enough from the limit in the standard [G339](R8.md#g339). We found no measurement, so test it on each device. Tables only for the physics data, with a checksum (decided 24 Dec, point 5) |
| Same bits on CPU and one GPU, with no combined multiply-add, no flag that turns tiny numbers into zero [F1255](B6.md#f1255), and no sine or cosine on the GPU [F1257](B6.md#f1257) | WebGPU has no switch to turn the first one off. Two unreviewed reports got equal bits with workarounds ([B6](B6.md), section 5.4), but we haven't tested that. So don't promise the same bits on other GPUs |
| Only recompiling changed the top result in 7.3% of cases on one GPU [F926](B6.md#f926). Very likely from automatic tuning in the compiler: with it off, nothing changed [F927](B6.md#f927) | Repeat test: also after restarting the browser (decided 24 Dec, point 6) |
| An identical fault every time passes every repeat test [F1077](R6.md#f1077) | Same numbers doesn't mean right numbers. B6 never replaces B1 |
| A solver with exactly rounded, repeatable 64-bit decimals took 5.6 to 41.4 times as long. A less strict version costs less [F1037](B6.md#f1037) | Whole numbers avoid this method. Their own cost wasn't measured here |
| Loading a saved compiled program gave the same output again, while compiling it anew could change it [F2133](B6.md#f2133) | The repeat test has to force a new shader build. Otherwise it only tests the saved one |
| No differences in 60 cases still allows up to 4.9% [F2136](B6.md#f2136) | Write "no differences in N runs", never "always the same" |

## Photon-only dose (B3)

| Found | What we do with it |
|---|---|
| In water, electrons matter up to 2 mm from the source axis for Yb-169 and Ir-192, 3 mm for Cs-137, and 6 to 7 mm for Co-60 (9 mm in another section). Electrons from the source itself are included [F1267](B3.md#f1267) | Our 1 cm slices would hide an effect this small. B3 needs thin slices near the surface, but these distances aren't for a beam like ours |
| At borders with lung, one GPU code for positrons had the left/right split 6 to 17% too low, but only 1 to 3% between water and bone. In water alone it looked fine [F1298](B3.md#f1298) | B3 has to test borders, not only water |
| In a mesh, 32-bit rounding let 1541 of 10^8 photons cross a border unseen [F1343](R6.md#f1343). Moving the start point back a little left 49 [F1344](R4.md#f1344) | For B3 (v0.2), not B1: test that an empty layer gets exactly zero dose. If we step from wall to wall, also keep a whole-number voxel index. Woodcock tracking, the plan for v0.2, doesn't look for walls and doesn't need it (decided 24 Dec, point 4) |

## Machine learning (B7, last)

| Found | What we do with it |
|---|---|
| Two papers compared a network with a normal filter, each on 5 test patients. Error in the first: network 1.25 Gy, median filter 1.38 Gy [F1945](R7.md#f1945). Pass rate at 2%/2 mm in the second: network 42.7%, another filter 35.9%, nothing 31.3% [F1814](R7.md#f1814) | The network scored better in both, once only by a little. The filter stays in our comparison |
| Gaussian filters kept the total energy better (0.13 to 0.41% off) than the best network (0.56%). Median filters were worse (1.61 to 2.07%) [F1946](R7.md#f1946) | Check the total energy in B7 |
| An estimated 76 times fewer photons was only about 6 times less computing time. The network's own time, under 3 s, isn't included [F1850](R7.md#f1850) | Compare total time, not photons |
| The network way took 7 s: 5.5 s to make its input and 1.5 s for the network. Monte Carlo on a GPU took under 1 s, but at 3% noise, and the network was trained on 1% noise [F1969](R7.md#f1969) | This doesn't show which one wins. B7 gives every way the same total time, including making the input, and compares the error against one long Geant4 run (decided 24 Dec, point 10) |
| Training only on gamma made dose where there is none [F1933](R7.md#f1933) | Never train on gamma alone |
| Training works with two noisy runs, without a clean one [F1906](R7.md#f1906). That paper had no separate test set, and doesn't give the noise of its reference [F1907](R7.md#f1907) | Cheap option for us, but with a separate test set and a known reference noise (decided 24 Dec, point 10) |
