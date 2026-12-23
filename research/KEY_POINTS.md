# Key points so far

**Project 3, research** · [All documents](README.md) · Written 23 Dec 2026, 116 papers read

What we learned from the 64 papers read on the evening of 23 December, in one place. **The answers in R1 to R7, B3 and B6 don't have these points yet.** They get them when the reading per question is done. Every line links to its finding, and the finding has the quote.

## Physics data and Geant4

| Found | What we do with it |
|---|---|
| Geant4's Livermore photon data is within 0.49% of the XCOM tables on average, for selected elements, water and bone [F836](R3.md#f836) | We already compared our exported tables with XCOM (see the checklist), and that stays necessary: we use Geant4's table, so B1 can't show an error that is in both |
| Geant4 11 uses a different photon database (EPICS2017) and a different way to read between table points than before [F838](R3.md#f838) | Write down version and database with every result |
| Swapping the photoelectric data changed water dose by less than 0.5% above 100 keV, but 1 to 3% between 15 and 75 keV [F787](R3.md#f787) | Fine at 511 keV. Look again if we ever go to low energies |
| A mistake in reading between table points gave a 24% error in air, while the summary still looked good [F793](R6.md#f793), [F794](R3.md#f794) | Test our table reading against exact values, separately from the dose |

## Checking the dose (B1)

| Found | What we do with it |
|---|---|
| Measured depth dose drifted to 7% above the calculation and still passed a 2%/2 mm gamma test at 98% [F633](R3.md#f633) | Keep a limit on every 1 cm slice |
| Gamma above 95% while single points were off by up to 16% [F603](R3.md#f603) | Same |
| 10 runs against 10 runs has been done before, for 511 keV photons, but without a limit set beforehand [F465](R3.md#f465), [F466](R3.md#f466) | Good support for our design. Our limit is already locked |
| A drug model gave a dose twice and passed its 30% limit [F506](R6.md#f506) | Never borrow a loose clinical limit |
| A thin layer showed a scattering error that depth dose hides [F575](R6.md#f575) | Add a test of the scattering angle by itself |
| A wrong way of drawing an angle ran fine, and a histogram of the angle showed it [F843](R6.md#f843) | Same: compare our Compton angles with the formula |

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

## AI-written code and proofs

| Found | What we do with it |
|---|---|
| Two AIs passed the "it runs" check by quietly using an easier method [F513](R6.md#f513) | Plant that kind of bug in B5. Our own code has to stop with an error instead |
| `4/3` became 1 through whole-number division, and an energy check caught it [F558](R6.md#f558) | Plant it in B5, and keep the energy check |
| A proof that a counter is right doesn't show by itself that it can't overflow [F489](R4.md#f489) | Prove both for our dose counter |
