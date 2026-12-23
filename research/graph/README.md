# Searching our research

**Decision (23 Dec 2026): `find.py` for daily searching, Graphify as a map.** Spanner's code graph isn't used.

## Which tool, and why

| | Graphify 0.9.132 | Spanner code graph |
|---|---|---|
| Reads papers and notes | yes | its README lists only programming languages |
| Needs | nothing extra, uses the normal Claude session for papers | paid Google Cloud Spanner, or a Docker version on the laptop that is meant for trying it out |
| API key | no, if the AI assistant does the reading | no key, but a Google account |
| Good moment to look again | | when the engine has a lot of code |

Sources: [Graphify](https://github.com/Graphify-Labs/graphify), [Spanner code graph](https://github.com/cloudspannerecosystem/spannercg), [Google's post](https://cloud.google.com/blog/products/databases/cut-ai-coding-agent-token-costs-with-code-graphs-on-spanner).

## What we built

- `build_graph.py` turns our saved findings, kept papers and questions into a Graphify graph. No AI calls, so it's free to rebuild. Topics are found with word patterns, so a topic link only means "mentions this".
- `find.py` ranks findings (or papers with `--papers`) by matching words.
- Letting Graphify read the papers itself would cost the same reading again, because it also has to go through every page. Our readers already save findings with quotes, so we use those.
- Graphify's automatic hooks are **not** installed.

## Test

Seven questions where the right findings were already known from the documents (37 in total). Script: `test_search.py`, run on 23 Dec 2026 with 357 findings.

| Method | Right findings | Text returned (tokens, estimated) |
|---|---:|---:|
| Graphify, asking a question | 14 of 37 | 19,083 |
| Graphify, starting from a topic | 24 of 37 | 15,017 |
| Searching words in the CSV (grep) | 30 of 37 | 21,566 |
| `find.py`, top 15 | 23 of 37 | 7,487 |
| `find.py`, top 30 | 27 of 37 | 14,929 |

**So Graphify didn't save tokens on our findings.** `find.py` gives about the same for half the text. Limits of this test: only seven questions, made by the same AI that built the graph, and the grep patterns and topics were chosen while knowing the answers. A graph made with AI reading might do better, but that wasn't tested.

## How to use

```bash
python find.py "dose error from 32-bit atomics"
python find.py "denoiser compared with a filter" 20 --papers
```

Rebuild the graph with Graphify's own Python:

```bash
"$(uv tool dir)/graphifyy/Scripts/python.exe" build_graph.py
```

Then open `graphify-out/graph.html` for the picture. Remove everything with `uv tool uninstall graphifyy`.
