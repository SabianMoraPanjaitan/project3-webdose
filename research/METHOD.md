# How the research was done

**Project 3, research** · [All documents](README.md)
**Type:** scoping review. It shows what exists and where the holes are. It follows the ideas of PRISMA-ScR. We don't claim full PRISMA compliance, because an AI did the screening.

## 1. What counts

| Part | For us |
|---|---|
| Population (what) | Monte Carlo codes that transport radiation, plus GPU, WebGPU and AI-written science code close to it |
| Concept (what about it) | Speed, checking, number precision, proofs, mistakes, machine learning |
| Context (where) | Any country, 2018 or later, English abstract |

The full keep and drop rules per question: [prisma/screening_rules.md](prisma/screening_rules.md). Older papers can be named as background but don't count in the numbers.

## 2. Where we searched

All on 23 Dec 2026.

| Round | Source | Script and log |
|---|---|---|
| Scoping | web, GitHub, arXiv, PubMed, Consensus | [scoping/](scoping/), every file has its own search log |
| 1 | OpenAlex and PubMed, ten searches | [run_search.py](prisma/run_search.py), [search_log.csv](prisma/search_log.csv) |
| 2 | OpenAlex and PubMed for B6, plus OpenAlex for the references and citing papers of what we read in full | [search2.py](prisma/round2/search2.py), [search_log.csv](prisma/round2/search_log.csv) |

The exact search words are in section 3 of every question document. **Not searched:** Scopus, Web of Science, IEEE Xplore, ACM, Google Scholar.

## 3. Steps

1. Remove duplicates by DOI and title.
2. Two AI screeners (Claude Sonnet) judge every title and abstract separately. They agreed on 91.2% in round 1 (kappa 0.84) and 91.0% in round 2 (kappa 0.80).
3. A paper stays if at least one of them said keep or unsure.
4. For every paper that stays, key facts come from the abstract, plus a **closeness**: 3 = answers one of our questions, 2 = useful comparison or method, 1 = background.
5. Closeness 2 and 3 get read **in full**. Closeness 1 stays abstract only.
6. From a full read we save findings: the fact, the place in the paper, an exact quote, and what we do with it. A script checks that every quote is really in the paper.
7. The question documents are written from those findings.

## 4. The numbers

![PRISMA flow](figures/prisma_flow.png)

Made by [make_prisma.py](make_prisma.py), which counts everything from the files.

## 5. Full text status

When we try to get a paper and can't, or read it and leave it out, that gets a code in `fulltext_status.csv` (columns `id`, `status`, `reason`):

| Status | Meaning |
|---|---|
| `open in browser` | Free, but the site refuses scripts or was down, so Sabian clicks and saves it |
| `downloaded` | The PDF is saved, but not read yet |
| `no access` | We tried and couldn't get the full text |
| `out: duplicate` | Same work as a paper we already read |
| `out: topic` | Doesn't answer the question after all |
| `out: no method` | Doesn't explain how it was done, so we can't use it |
| `out: not credible` | Claims can't be checked, or no sign of real work |
| `out: double` | Same work as another paper we have |

## 6. What to be honest about

- **AI did the screening, no human checked the dropped papers.** Claude Opus looked at 106 of the dropped ones and found none that should have stayed.
- **AI did the full reading too.** Scripts check that every quote is really in the paper, and other AI agents compared the findings we use with the papers (section 8). No human read the papers in full to check the findings.
- Both screeners were the same AI model, so they can share blind spots.
- The wide "one yes is enough" rule was chosen **after** seeing the first results.
- Round 1 found 13 of 15 papers we already knew, and missed three GPU engines. That's why round 2 exists.
- Many kept papers are preprints or single-author uploads from 2026. They aren't peer reviewed.
- "We found none" means none in these sources on this date.

## 7. Updating the documents

1. Add new findings to `prisma/findings_full_text.csv`, and the paper text to `prisma/fulltext/text/`.
2. `python build_docs.py` refills all tables and stops if a citation doesn't exist.
3. `python make_prisma.py` redraws the figure.
4. `python check_docs.py` checks links, quotes and numbers.
5. Change the written answers by hand, and write what changed in [../LOG.md](../LOG.md).

Text between `AUTO` and `END` markers gets overwritten. Don't edit it by hand.

## 8. How everything was checked

Written 24 Dec 2026, last update 25 Dec 2026. Nobody checked their own work: every step was done by another agent or another model than the one that wrote it.

| Step | What was compared | Result | Where to see it |
|---|---|---|---|
| 1. Script | every quote with the text of its paper, every link, every citation | 2,226 quotes, 0 errors. Runs again after every change | [check_docs.py](check_docs.py) |
| 2. Audit of the findings | every finding that an answer uses, or that was just added, with the paper itself | 904 checked: 654 right, 250 corrected or marked | [AUDIT.md](AUDIT.md), [AUDIT.csv](audit/AUDIT.csv) |
| 3. Audit of the basics | all findings of R8 with their sources and both web standards | 408 checked: 331 right, 77 corrected or marked | [AUDIT_R8.csv](audit/AUDIT_R8.csv) |
| 4. Second check | the changed sentences in all documents with the papers | 290 lines, 62 fixes. In R8 34 rows, 3 fixes | `audit/changes_*.csv`, `audit/check_*.csv` |
| 5. Two outside reviews | the key points by neon and by agy, another AI tool. Claude checked every point against the sources before using it | neon: 10 points, all used. agy: 15 points, 12 right, 1 half right, 2 mostly or partly there already | [LOG.md](../LOG.md), [changes_agy.csv](audit/changes_agy.csv) |
| 6. Last pass | every conclusion with its findings, and all documents with each other | 130 problems, 127 fixes, 3 were double | `audit/last_*.csv` |
| 7. What would an AI have to guess? | one agent planned the engine and one the tests, only from our documents | 81 gaps, one answer to each | [build rules](BUILD_RULES.md), `audit/gaps_*.csv` |
| 8. Attack on the draft | the draft rules with the locked test, the decisions, both standards and own calculations | 28 problems, all fixed. A fourth agent then built a small engine from the page alone and found 21 more: 20 fixed, 1 waits for Sabian ([list](audit/recheck_BUILD_RULES.csv)) | [check_BUILD_RULES.csv](audit/check_BUILD_RULES.csv) |
| 9. Third check of the rules (25 Dec) | the 20 fixes from step 8, with a new engine built from the page alone and 30 planted bugs | 16 fixes right, 26 of 30 bugs caught. 8 problems, all fixed, and the 4 missed bugs are caught now. Claude ran the most important new checks again | [recheck2_BUILD_RULES.csv](audit/recheck2_BUILD_RULES.csv), [engine and tests](audit/rules_engine/eng.py) |
| 10. Last papers (24 and 25 Dec) | 94 new findings from 21 papers, each checked by an agent that didn't write it | 57 findings: 49 right, 8 corrected. NMdose: 2 right, 7 corrected, 3 added. 25 findings: 24 right, 1 corrected | `audit/C1.csv` to `C4.csv`, `C7.csv` |
| 11. Last searches (24 and 25 Dec) | pages and code of 59 hits, opened again by another agent. Then Consensus and five other databases | 38 right, 21 corrected, none made up. Nothing closer than NMdose | `audit/H1.csv` to `H4.csv`, [Consensus](audit/new_consensus_log.csv), [databases](audit/new_N5_log.csv) |
| 12. The changed texts (25 Dec) | R1, R3, R4, B6 and the overview with their sources | 24 problems, all fixed | [C5.csv](audit/C5.csv), [C6.csv](audit/C6.csv) |
| 13. Guess list (25 Dec) | an agent played the building AI, with only our documents | 34 places where it would have to guess, for `METHODOLOGY.md` | [guess_list.csv](audit/guess_list.csv) |
| 14. Own calculations | the claims that matter most, repeated by Claude in small simulations. They fit our Geant4 results | see the scripts | [agy_check.py](audit/agy_check.py), [gaps_check.py](audit/gaps_check.py) |
| 15. Test of the methodology (25 Dec) | `METHODOLOGY.md`, by four new AIs: one built a trial engine from it, one wrote the tests and planted bugs, one compared it with all other documents, one checked WGSL and WebGPU against the standards | the engine passed all six big tests. 94 points, all handled. 3 kinds of mistakes were caught by nothing before, now they are | [builder](audit/methodology_builder.csv), [tester](audit/methodology_tester.csv), [reader](audit/methodology_contradictions.csv), [WebGPU](audit/methodology_wgsl.csv) |
| 16. Two reviews of the finished methodology (25 Dec) | the whole text, by agy and by a new Claude Opus agent with its own trial engine | 34 points: 29 right, 4 partly, 1 wrong. No wrong physics or constant. One more mistake that no test before B1 caught, now test 16 d) | [agy](audit/methodology_agy.csv), [Opus](audit/methodology_opus.csv), [check of agy's wrong point](audit/agy_methodology_check.py) |
| 17. Four last checks (25 Dec) | the newest fixes, the build order step by step, the whole text with fresh eyes, and the plan against the real Geant4 scripts, by four new AIs | 40 points, handled. No wrong physics or constant. The plan fits the 10 locked Geant4 runs | [fixes](audit/methodology_changes.csv), [build order](audit/methodology_walk.csv), [fresh eyes](audit/methodology_fresh.csv), [scripts](audit/methodology_scripts.csv) |
| 18. agy again, and the bug hunt (25 Dec) | the whole text, and 82 planted coding mistakes against all tests | agy: 8 points, all right, one of its code suggestions wrong. Bug hunt: 16 mistakes that matter got past every test before B1, extra checks added | [agy](audit/methodology_agy2.csv), [82 mistakes](audit/methodology_bugs.csv) |
| 19. Last round, only blockers (25 Dec) | the whole text, by codex, agy, and another agy after the first four fixes | 5 points, all right, all fixed. None touches the locked B1 test. For one of them codex's fix wasn't enough, ours covers more | [codex and agy](audit/methodology_codex.csv), [Claude's recalculation](audit/codex_methodology_check.py) |
| 20. Opus once more (25 Dec) | the version before the fixes of row 19, with its own trial engine and a new Geant4 run | no blockers. Total dose 0.002% above Geant4 (B1), 0.024% below (hidden case at 50 keV and 28 cm). It missed the five points of row 19 | [log](../LOG.md) |
| 21. codex again (25 Dec) | the five fixes, and the whole text once more | the fixes are right. 2 refusals not complete, fixed. For one we didn't use codex's fix, because it would go against the locked B1 test | [codex and agy](audit/methodology_codex.csv), [recalculation](audit/codex_methodology_check.py) |
| 22. agy twice more (25 Dec) | the five fixes, and the whole text once more | no blockers, ready to build. Both missed the two points of row 21 | [log](../LOG.md) |

**The checks were wrong sometimes too**, and those mistakes are written down in [AI_MISTAKES.md](../AI_MISTAKES.md).

**What this doesn't prove:**
- Almost all checkers are the same kind of AI, so they can share blind spots. Agy found a missing rule that all of ours had overlooked.
- No human compared the findings with the papers.
- Findings that no answer uses weren't audited.
- The simulations are ours, not the engine. Nothing has run on a GPU yet.
