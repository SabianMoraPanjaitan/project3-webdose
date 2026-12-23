# Key points so far

**Project 3, research** · [All documents](README.md) · Written 23 Dec 2026, 283 papers read

The master sheet: the most important points from **all** papers read so far, for writing `METHODOLOGY.md`. Every line links to its finding, and the finding has the quote. The right column is Claude's suggestion. Nothing there is decided until Sabian says OK.

The full answers per question are in R1 to R7, B3 and B6 (rewritten on 23 Dec 2026, evening).

## Physics data and Geant4

| Found | What we do with it |
|---|---|
| Geant4's Livermore photon data is within 0.49% of the XCOM tables on average, for selected elements, water and bone [F836](R3.md#f836) | We already compared our exported tables with XCOM (see the checklist), and that stays necessary: we use Geant4's table, so B1 can't show an error that is in both |
| Geant4 11 uses a different photon database (EPICS2017) and a different way to read between table points than before [F838](R3.md#f838) | Write down version and database with every result |
| Swapping the photoelectric data changed water dose by less than 0.5% above 100 keV, but 1 to 3% between 15 and 75 keV [F787](R3.md#f787) | Fine at 511 keV. Look again if we ever go to low energies |
| A mistake in reading between table points gave a 24% error in air, while the summary still looked good [F793](R6.md#f793), [F794](R3.md#f794) | Test our table reading against exact values, separately from the dose |
| Two well-known GPU engines keep Rayleigh scattering in, one leaves it out [F192](R2.md#f192), [F024](R3.md#f024), [F018](R3.md#f018) | Say clearly what we include, and use the same list in Geant4 |
| Without electron binding, the spectrum in a detector at 511 keV differed by 4.56% from the more detailed Penelope model [F025](R3.md#f025) | Our Compton model has to be the same as the one in the Geant4 run, or we measure the model and not our code |

## Checking the dose (B1)

| Found | What we do with it |
|---|---|
| Measured depth dose drifted to 7% above the calculation and still passed a 2%/2 mm gamma test at 98% [F633](R3.md#f633) | Keep a limit on every 1 cm slice |
| Gamma above 95% while single points were off by up to 16% [F603](R3.md#f603) | Same |
| 10 runs against 10 runs has been done before, for 511 keV photons, but without a limit set beforehand [F465](R3.md#f465), [F466](R3.md#f466) | Good support for our design. Our limit is already locked |
| A drug model gave a dose twice and passed its 30% limit [F506](R6.md#f506) | Never borrow a loose clinical limit |
| A thin layer showed a scattering error that depth dose hides [F575](R6.md#f575) | Add a test of the scattering angle by itself |
| A wrong way of drawing an angle ran fine, and a histogram of the angle showed it [F843](R6.md#f843) | Same: compare our Compton angles with the formula |
| Close to our test: 511 keV photons in water, a GPU engine against GATE/Geant4, average dose within 0.3% [F001](R3.md#f001) | Our ±1% is realistic |
| A photon-only engine agreed below 0.25% with PENELOPE, but was 3% off in one slanted case [F1395](R3.md#f1395) | Same: 1% is realistic. One slanted beam is a good extra test |
| The average difference was 0.00%, while local differences averaged -2.80% [F900](R3.md#f900) | Look at each slice, with plus and minus, not only the average |
| Gamma passed 99.9%, and adding low-dose points raised it [F915](R3.md#f915), [F916](R3.md#f916) | Gamma is only extra information for us |
| Difference divided by its noise, per point, compared with the normal 68/95/99.7% [F1304](R3.md#f1304) | Good extra check next to our 1% limit |
| "Equivalent" because it looked close, with no limit set beforehand [F209](R3.md#f209) | We already do this better: locked limit |
| A balance check alone (mass in, mass out, in a groundwater code) let 94.2% of wrong runs through [F125](R6.md#f125) | Needed, but never enough by itself |
| 32-bit rounding let photons leak through borders [F1344](R4.md#f1344) | Add a border test: an empty layer must get exactly zero dose |

## WebGPU and the GPU

| Found | What we do with it |
|---|---|
| Division in WGSL isn't exactly rounded, and that made a flow that wasn't real [F857](R4.md#f857) | Test division, `log` and square root on each device first |
| One WebGPU solver gave the same bits for every batch size, on one GPU [F856](B6.md#f856) | Copy its test for B6 |
| Changing the order of GPU work broke repeatability, even with whole-number adding [F481](B6.md#f481) | Rerun the same-bits test after every such change |
| Starting a GPU job costs 24 to 71 µs [F723](R4.md#f723) | Many photons per job |
| A job of more than a few seconds can make Windows reset the graphics card [F888](R4.md#f888) | Not too many photons per job |
| Splitting by step instead of by photon was about 3.5 times faster, for 10 MeV photons in a mesh [F524](R2.md#f524) | Start simple, then compare both for B2 |
| WebGPU atomics only work with whole numbers [F681](R4.md#f681) | Fits our dose counter |
| The first WebGPU run is slow and gets thrown away [F892](B6.md#f892) | Do the same when timing |
| The standard buffer limit is 128 MiB. A 256 MB buffer gave empty runs without an error [F254](R4.md#f254) | Ask for the real limit, and stop if a run did nothing |
| Adding 32-bit decimals to a dose point was up to 71.73% off, close to an electron source [F058](R4.md#f058) | Whole-number dose counter, never decimals |
| Another WebGPU engine counts dose in 32 bits, so one voxel holds at most 42.9 MeV [F255](R4.md#f255) | Reason for our 64-bit counter |
| WebGPU atomics only know 32-bit whole numbers, and only the loosest order [F262](R4.md#f262), [F267](R4.md#f267) | Two counters plus a carry, which has to work in any order |
| A workgroup that waits for another one may never finish [F1546](R4.md#f1546), [F1548](R4.md#f1548) | No locks around the dose counter |
| WGSL's sine and cosine are only guaranteed to about 5e-4 [F996](R4.md#f996) | Avoid them, or write our own and test it |
| The browser silently used a software GPU [F256](R4.md#f256) | Save the GPU name with every run, and refuse software GPUs |
| Right in Chrome, wrong in Safari [F953](R4.md#f953). Firefox lost the GPU and skipped work [F999](B6.md#f999) | Count the photons that really ran, and check that before showing a dose |
| One step at a time was about 6 times faster than one photon at a time on GPUs, for neutrons [F1410](R2.md#f1410) | Second source for this. B2 has to compare both ways |
| Tricks that build 64-bit decimals from two 32-bit ones can be optimised away by the compiler [F972](R4.md#f972) | Don't depend on them. Whole numbers are safer |

## AI-written code and proofs

| Found | What we do with it |
|---|---|
| Two AIs passed the "it runs" check by quietly using an easier method [F513](R6.md#f513) | Plant that kind of bug in B5. Our own code has to stop with an error instead |
| `4/3` became 1 through whole-number division, and an energy check caught it [F558](R6.md#f558) | Plant it in B5, and keep the energy check |
| A proof that a counter is right doesn't show by itself that it can't overflow [F489](R4.md#f489) | Prove both for our dose counter, and count that one photon deposits several times |
| 92.2% of an AI's programs ran, only 32.4% were right [F1708](R6.md#f1708) | "It runs" proves nothing |
| Two of 100 AI-written GPU programs did nothing and still passed [F1580](R6.md#f1580) | Plant an empty program in B5 |
| An AI checked its code against a second version with the same wrong rule [F1721](R6.md#f1721) | Expected values come from outside: Geant4, formulas, published test values |
| An AI judge passed a wrong program, because the expected values came from that same wrong program [F1810](R6.md#f1810) | Same |
| Tests written from the description, without seeing the code [F1802](R6.md#f1802) | Write our tests before the engine |
| A test only counts if the right code passes and known wrong code fails [F1746](R6.md#f1746) | This is the rule for B5 |
| Too strict a limit rejected 10.8% of correct runs, too loose a limit accepted 10.3% of wrong ones [F126](R6.md#f126) | In B5, count false alarms too |
| Five one-line bugs all passed the usual check, an independent check caught all five [F1534](R6.md#f1534) | At least one check that doesn't share code with the engine |
| Code returned zeros after an error and went on [F1790](R6.md#f1790) | Never go on after an error |
| Comparing each constant with a fixed list blocked 6 wrong ones [F1797](R6.md#f1797) | Make a list of all constants with their source |
| Authors loosened their limits three times after failures [F1827](R6.md#f1827) | Ours are locked, and that stays |
| A Lean proof of a counter with two threads exists, without carry or overflow [F1526](R4.md#f1526) | Closest one we found. We have to prove the carry ourselves |
| A checker can't catch a wrong statement [F1475](R5.md#f1475) | Sabian has to understand and approve what we prove |

## Random numbers and the same dose everywhere (B6)

| Found | What we do with it |
|---|---|
| Philox gives fixed test values, and two papers already use it in a similar way [F147](R6.md#f147), [F268](R4.md#f268), [F1369](R2.md#f1369) | Philox, one key per run and one count per photon and step. The test values come first |
| Numbers tied to each cell: the same result however the work was split. One shared stream: only 57.3% the same [F269](R4.md#f269) | Tie numbers to the photon, never to the GPU thread |
| Random numbers made on two GPU systems differed with the same seed [F1163](B6.md#f1163) | Use our own generator, never a built-in one |
| Whole-number sums don't depend on order [F062](R4.md#f062), [F1262](R4.md#f1262) | The dose counter is safe |
| But the numbers going into the sum can still differ between devices [F1108](B6.md#f1108) | Same bits on one device, 0.5% between devices, as planned |
| Shipped, checked tables instead of the device's own functions gave the same results on a GPU and a CPU [F1047](B6.md#f1047), [F1046](B6.md#f1046) | Idea: ship our tables with a checksum, also for `log` |
| Same bits on CPU and one GPU needed no combined multiply-add and no sine or cosine on the GPU [F1255](B6.md#f1255), [F1257](B6.md#f1257) | WebGPU can't fully switch the first one off, so don't promise the same bits on other GPUs |
| Only recompiling changed the top result in 7.3% of cases on one GPU [F926](B6.md#f926) | Repeat test: also after restarting the browser |
| An identical fault every time passes every repeat test [F1077](R6.md#f1077) | Same numbers doesn't mean right numbers. B6 never replaces B1 |
| Bit-equal sums of decimals cost 5.6 to 41.4 times the speed [F1037](B6.md#f1037) | Whole numbers are the cheap way |

## Photon-only dose (B3)

| Found | What we do with it |
|---|---|
| In water, electrons matter up to 2 mm from Yb-169 and Ir-192, 3 mm from Cs-137, and 6 to 7 mm from Co-60 [F1267](B3.md#f1267) | Our 1 cm slices hide this. B3 needs thin slices near the surface |
| At borders between materials, one GPU code was 13 to 15% off, while points in one material looked fine [F1298](B3.md#f1298) | B3 has to test borders, not only water |

## Machine learning (B7, last)

| Found | What we do with it |
|---|---|
| Two papers did compare with a normal filter. Error: network 1.25 Gy, median filter 1.38 Gy [F1945](R7.md#f1945). Pass rate at 2%/2 mm: network 42.7%, filter 35.9%, nothing 31.3% [F1814](R7.md#f1814) | The network wins, sometimes by little. The filter stays in our comparison |
| A normal filter kept the total energy better (0.15% off) than the network (0.56%) [F1946](R7.md#f1946) | Check the total energy in B7 |
| 76 times fewer photons was only about 6 times less waiting [F1850](R7.md#f1850) | Compare total time, not photons |
| The network way took 7 s, Monte Carlo on a GPU under 1 s [F1969](R7.md#f1969) | Shooting more photons may simply win |
| Training only on gamma made dose where there is none [F1933](R7.md#f1933) | Never train on gamma alone |
| Training works with two noisy runs, without a clean one [F1906](R7.md#f1906) | Cheap option for us |
