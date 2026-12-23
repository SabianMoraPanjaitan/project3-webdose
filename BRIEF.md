# Project 3: Monte Carlo dose engine in the browser

A mini Geant4 that runs in a web page. It shoots photons into a box of water on the GPU, shows where the dose lands, and gets checked against the real Geant4.

(Project 1 is the bolus, in [project1-bolus](https://github.com/SabianMoraPanjaitan/project1-bolus). Project 2 is organs, in [project2-organs](https://github.com/SabianMoraPanjaitan/project2-organs).)

## Versions

| Version | What | Why |
|---|---|---|
| v0.1 | 511 keV photons in a water box | Electrons stop within about 1 mm, so tracking only photons is fine |
| v0.2 | Same, in a CT phantom | Adds Woodcock tracking |
| v1 | 6 MV with electrons | The hard part: photon-only gives the wrong skin dose at 6 MV |

First target: v0.1 that matches Geant4.

## How we prove it's right

- Compare the dose with Geant4, same setup and same physics (gamma index, for example 3% / 2 mm).
- 2 or 3 small Lean 4 proofs:
  - the voxel index stays in bounds
  - the dose counter never overflows (WebGPU only has 32-bit integer atomics)
  - the Woodcock maximum is never too low (from v0.2)
- Test the WGSL code against the Lean version, because Lean only proves what is written in Lean.
- Speed: compare with Geant4 using all 12 threads and the same physics.

## Research

PRISMA review, same style as my other projects.

- **Q1:** Has anyone done a Monte Carlo dose engine in a browser with WebGPU?
- GPU Monte Carlo itself is not new.

## To-do

- [ ] Research phase
  - [ ] Q1
