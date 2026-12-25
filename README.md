# project3-webdose

A Monte Carlo dose engine that runs in the browser with WebGPU, to be checked against Geant4.

Research only, not for treatment planning.

**Status (25 Dec 2026):** the Geant4 reference is done and its test is locked. The literature research is done. The build plan is written, tested, reviewed and approved by Sabian. The build starts now. There's no engine code yet, and nothing of it has run on a graphics card.

Order: research final, then a fixed methodology, then building.

| Where | What |
|---|---|
| [LOG.md](LOG.md) | Every step, decision and mistake, by date |
| [METHODOLOGY.md](METHODOLOGY.md) | The build plan: what we build, how we test it, and what happens if a test fails |
| [CHECKLIST.md](CHECKLIST.md) | What's done and what's next |
| [research/](research/README.md) | One document per research question, plus how we searched |
| [B1_TEST.md](B1_TEST.md) | The locked test: our dose against Geant4 |
| [B1_RESULTS.md](B1_RESULTS.md) | Geant4 results |
| [geant4-reference/](geant4-reference) | The Geant4 program |
| [results/](results) | Raw output of the 10 Geant4 runs |
| [AI_MISTAKES.md](AI_MISTAKES.md) | Mistakes the AI made, and how they were found |
| [BRIEF.md](BRIEF.md) | The first plan. The questions have changed since |

Most code and text here is written with AI (Claude) and directed by Sabian Mora. An AI also screened the papers, see [research/METHOD.md](research/METHOD.md).

Full paper texts and PDFs aren't in this repo because of copyright, so `[text]` links in the research tables don't open here. Each finding also has a DOI link and the place in the paper.

## Rules for working on this repo

1. **Only Sabian pushes. This is a must.** An AI may prepare files and commit, but never runs `git push`. It sends Sabian the command, and he runs it.
2. Everything gets logged in `LOG.md` when it happens, also mistakes and failed tries.
3. No paper PDFs, full paper texts, private plans or patient data in this repo.
4. Order: research final, all conclusions one last time, METHODOLOGY.md, then build. The paper version comes after the methodology.
