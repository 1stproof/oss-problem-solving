# First Proof — Problem Solving

**Status: research preview, not polished.** The code runs, and the prompts are the ones we used, but it has not been
packaged or tested beyond the runs described below.

This repository turns a mathematics paper into "prove this" tasks with open-weight models:

1. **Decomposition** (`decomposition/`): a deterministic, model-free parser that reads a paper's LaTeX source and
   builds a graph of its results (statements, proofs, source spans, dependencies, definitions). For each result it
   writes a *packet*: the statement, its proof, and every statement in its dependency closure.
   Decomposer v2.2: a node is never its own dependency (the build refuses one), and dependency cycles are listed in
   the graph's optional `validation_errors`.
2. **Problem solving** (`problem_solving/`): a writer model turns one result into a self-contained statement plus a
   complete reference proof; a strict checker model hunts for errors; a rejected draft gets one repair round.
3. **The judge** (`judge/`): an independent, blind final grade of each finished task under a four-point rubric.

## Layout

```
papers/README.md            links to the five math.CO papers used to try the decomposer (no sources committed)
decomposition/decompose.py  LaTeX source -> graph.json.gz, packets/<node>.json.gz and packets/<node>.md
decomposition/engine/       the parser itself
problem_solving/solve.py    the writer/checker loop
problem_solving/prompts/    writer_phase1.md (blind attempt), writer.md, repair.md, checker_strict.md
judge/judge.py, RUBRIC.md   the final grader
lib/harness.py              OpenRouter calls, read-only file tools, JSON parsing
samples/decompositions/     decomposer output for four of the five math.CO papers
samples/results/            four finished tasks with their checker and judge verdicts
viewer/                    offline papers and problems viewers, plus build and browser checks
```

## Running

Python 3.11 or later, standard library only. Run each step under a 1 GiB memory cap (`ulimit -v 1048576`).

```sh
# 1. get and unpack a paper's source
mkdir -p src/2611.00950 && curl -L https://arxiv.org/e-print/2611.00950v1 | tar xz -C src/2611.00950

# 2. decompose (no model calls; a few seconds)
python3 -B decomposition/decompose.py src/2611.00950 decomp/2611.00950 --paper 2611.00950 --version v1
#    decomp/2611.00950/results.json lists every result; pick a node with root_has_proof = true

# 3. problem solving (needs OPENROUTER_API_KEY)
export OPENROUTER_API_KEY=...
python3 -B problem_solving/solve.py --decomposition decomp/2611.00950 --node n00004 \
        --source src/2611.00950 --out runs/2611.00950-n00004

# 4. the judge, on the finished task
python3 -B judge/judge.py runs/2611.00950-n00004 --decomposition decomp/2611.00950 --source src/2611.00950
```

Models, by OpenRouter id. The writer and checker are pinned to one endpoint with fallbacks off; the judge uses
OpenRouter's default routing. No temperature is sent:

| role | model | settings |
|---|---|---|
| writer | `moonshotai/kimi-k3.1-pro` | DeepInfra bf16, reasoning effort xhigh, up to 131,072 output tokens |
| checker | `deepseek/deepseek-v4.1-flash-1017` | DeepInfra fp8, reasoning effort xhigh |
| judge | `openai/gpt-6.2-sol` | reasoning effort high |

All three read the paper's graph and LaTeX source only through three read-only tools (`list_files`, `read_file`,
`search`), at most 8 rounds of tool calls per turn.

## How problem solving works

1. **Blind attempt.** The writer sees only the statement and writes an independent attempt (`my_proof.md`).
2. **Draft.** The writer now sees the statement, the paper's proof, the packet and its own attempt. It returns the
   statement as handed out (revised only when it was not self-contained, or false at an edge case), a complete
   reference proof, and private audit files. A malformed reply goes back to the writer, at most twice. The writer may
   instead exclude the statement (unfixable error, false statement, missing information).
3. **Check.** Two independent calls of the strict checker (`checker_strict.md`). The task is rejected if either call
   reports a blocking defect: a false step, an unproved step, a missing hypothesis, a missing definition, or a
   handout that gives the proof away.
4. **Repair.** After an exclusion or a rejection, one repair round in the same writer conversation (`repair.md`), with
   the exclusion or the checker's report: the minimal change to the statement that makes it true and provable, and a
   new proof. Two fresh checker calls then decide.

**The judge is separate from the checker.** The checker sits inside the loop and decides whether a draft goes back
for repair. The judge runs once, afterwards, blind (no writer conversation, no checker report, no blind attempt), and
decides whether the task is good: the statement as handed out is true, the reference proof is complete and correct,
the statement is understandable on its own, and it has not been trivialized. Faithfulness to the paper is not a
criterion.

## What the sample results show

The figures come from 20 results drawn from analysis papers (math.CA and math.AP), run in December 2026.

- **Writer plus an earlier checker.** With an earlier, more lenient checker prompt in the loop, the writer produced
  19 accepted tasks from the 20 results. The judge called **12 of those 19 good** and 7 not good.
- **Choosing the strict checker.** We then tried six checker prompts on those 19 drafts against the judge's labels.
  The strict prompt shipped here, as one call, rejected on average 5.3 of the 7 bad drafts (4 of 7 in the worst of 3
  runs) and accepted all 12 good ones in every run. **As two calls, rejecting if either rejects, it rejected 6 of the
  7 bad drafts and accepted 12 of 12 good ones.** The prompt was chosen on these same 19 drafts, so this is an
  optimistic estimate; a held-out check is not finished.
- **Cost.** In that run the writer loop cost about $0.25 per result; one strict checker call about $0.04 (57 calls,
  $2.35); one judge grade about $0.04 (37 grades, $1.60).

`samples/results/` holds **one** of those 12 good analysis tasks: a lemma (a Montgomery identity for conformable fractional
derivatives) from arXiv:1409.5888, with the original statement, the repaired statement, the reference proof, the
repair record, and every verdict: the checker used in the loop at the time, two calls of the strict checker run
afterwards (no blocking defect in either), and the judge (good on all four criteria). The other 11 good tasks come
from papers under arXiv's default license, which does not permit redistribution, so they are not included.

Two departures from the code in this repository, in the run that produced that sample: the checker inside the loop
was the earlier prompt (the strict checker was run on the finished task afterwards), and the blind attempt was an
archived attempt by a different model rather than the writer's own. The judge was run as an agent reading the same
files from disk; `judge.py` gives it the same files through the same read tools over the chat API, and has not been
run live in this form.

`samples/decompositions/` holds the decomposer's output for four of the five math.CO papers in `papers/README.md`:
41 results, 31 of them with an attached proof. The fifth (arXiv:2611.05034) is left out because its decomposition
quotes two style files whose authorship we did not establish. Baker's acknowledgments section was removed from the samples; every other section, including each paper's own
statement of AI use, is kept.

A separate combinatorics run attempted **4 problems on 4 papers**, one per paper. **3 were accepted by the
two-call strict checker and all 3 were judged good**: Pebody's *The Dilate Rollercoaster* (first draft), Andrews and
Hopkins's *Excedances and Deficiencies of Integer Partitions* (first draft), and Lin's rainbow cycle theorem (after
repair). These three finished problems are now also in `samples/results/`, including original and revised statements,
paper and reference proofs, checker and judge verdicts, and Lin's repair record. Lin's problem packet omits every
dependency block quoted from the two unverified style files; the paper's decomposition remains excluded.

The fourth problem, from Yang (arXiv:2611.00950), stopped unfinished at the time limit. Baker's paper has no proofs
attached to its results, so it supplied no problem. The run's call records identify the writer as
`moonshotai/kimi-k3.1-pro` and the strict checker as `deepseek/deepseek-v4.1-flash-1017`, via OpenRouter.
The judge was `openai/gpt-6.2-sol`. The run driver reported total model charges of **$5.63 for 152 calls**,
including draws started and dropped; the three published samples' own records account for 47 of those calls and $1.27
(judge calls are not included in either figure, as they did not go through a metered API). The problems were produced by a separate driver running the same prompts, strict checker and
judge rubric as this repository, rather than by `solve.py` itself. The judge read local files through an agent runner.

## Offline viewers

Open `viewer/papers.html` to browse the four shipped decompositions, their results, statements, proofs, packets and
dependencies. Open `viewer/problems.html` for the four finished problem samples and their verdicts. Both files are
self-contained attachments: paper tabs and dependency links switch content in place without changing the address,
using a server, making network requests or saving browser data.

Rebuild with `python3 -B viewer/build.py` (Python standard library only). Bundled KaTeX 0.16.22 typesets math
after each content switch; its scripts, CSS and WOFF2 fonts are embedded for offline use. Wide display formulas
scroll horizontally on small screens, and unsupported formulas appear in red. Run `python3 -B viewer/check.py`
with Playwright and a local Chrome or Chromium installation to check every tab and node link, browser console errors,
network isolation and the unchanged page address. The viewers include attribution and license information from the
repository; see `viewer/THIRD-PARTY.md`.

## License

Code: AGPL-3.0 (`LICENSE`). Prompts, generated outputs and documentation: CC-BY-SA-4.0 (`LICENSE-DOCS`). Text quoted
from arXiv papers stays under each paper's own CC BY license. See `NOTICE` and `DATA-LICENSE.md`.
