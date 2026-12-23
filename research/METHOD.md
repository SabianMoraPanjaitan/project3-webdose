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
- **AI did the full reading too.** Scripts check that every quote is really in the paper. No human read the papers in full to check the findings.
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
