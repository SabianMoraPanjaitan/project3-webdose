---
name: webdose-verify
description: A second AI compares every sentence and number of a webdose text with its source, and corrects what says too much. Use for rewritten research answers, key points, METHODOLOGY.md, a review from another AI, and before Sabian approves or locks a text.
---

# webdose-verify

**The checker is never the one who wrote the text.** Start a fresh agent and give it this file and the name of the text. The scripts only check that a quote exists. This skill checks if our sentence about it is right.

## The checker's job

You didn't write this text. Assume there are mistakes in it, and find them.

Sources: `research/prisma/findings_full_text.csv` (F1 is the first data row). Print each line of the text next to the full finding **and** the quote of every source in it, and read all of them. In doubt, open the paper itself in `research/prisma/fulltext/text/`.

For every sentence and table row:

1. **Right?** Same number, unit, particle, energy, GPU, software and direction (faster or slower, higher or lower), and compared with the same thing?
2. **Too strong?** A condition left out, "measured" where the authors only claim it, one case turned into a rule, "none" where only some papers were read?
3. **Big words:** only, always, never, all, every, most, often. Is there enough behind them?
4. **Does it fit us?** Neutrons aren't photons, CUDA isn't WebGPU, language models aren't dose. Is the problem in that paper really a problem in our engine?
5. **No source?** Then it's marked as our own reasoning, or it goes out.
6. **The cause:** read the findings before and after it from the same paper. Do they explain the result in another way?
7. **Locked things** (list in `AGENTS.md`): not changed and not loosened.

For `METHODOLOGY.md` also:

8. Does every step have proof, exact values, and a check with a pass limit?
9. Is every constant from a source? If not, it says "open". Never fill it in.
10. Is the reasoning right? Go through each limit and formula yourself, with the worst case.
11. Is it more complicated than needed for the 1% limit?

Fix with the smallest change: weaken it, add the condition, use the right source, or remove it. Don't add new topics.

## Report

How many sources were checked, whether against the finding or the whole paper, and a table: old, new, why. If nothing was wrong, say so.

## A review from another AI (like neon)

Its points are claims too. Check each one against the source **before** changing anything. Then make a short list for Sabian: point, right or wrong, my pick. He decides.

## Afterwards

1. Run `python check_docs.py` in `research/`: 0 errors, and look at the lines it lists by hand.
2. Log what was corrected. Real mistakes also go in `AI_MISTAKES.md`.
3. Commit and send Sabian the push command. **Never push.**
