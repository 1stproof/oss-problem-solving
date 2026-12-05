# Data license & provenance

This file records, for each kind of material in this repository, who produced it
and on what basis First Proof publishes it. `NOTICE` states the licenses; this
file states the provenance behind them.

The governing principle: **First Proof licenses only what First Proof produced or
holds the rights to.** Nothing here is a blanket grant over third-party work.

## Covered by CC-BY-SA-4.0 (see `LICENSE-DOCS`)

**Prompts.** `problem_solving/prompts/` and `judge/RUBRIC.md` were written by
First Proof.

**Generated sample outputs** (`samples/results/*/task_revised.md`, `additions.md`,
`reference.md`, `repair.json`, `verdicts.json`). Outputs of runs First Proof
configured and executed through a commercial model API. The models' outputs are
published by First Proof as the evidence the pipeline exists to produce.

**Documentation.** READMEs and this file.

## Covered by AGPL-3.0 (see `LICENSE`)

Source code First Proof wrote: `decomposition/`, `problem_solving/`, `judge/` and
`lib/` and `viewer/` (the `*.py` files, including the viewer's embedded JavaScript
and CSS). The generated HTML combines this viewer code with the separately
licensed sample data described here.

## NOT licensed here — text quoted from arXiv papers

The decompositions under `samples/decompositions/` and the files `task.md`,
`human_proof.md` and `packet.md` under `samples/results/` are extracted
mechanically from the LaTeX source of arXiv papers. Their text belongs to the
papers' authors. Each paper used was checked to carry a Creative Commons license
on arXiv that permits redistribution (CC BY 4.0 or CC BY 3.0; see `NOTICE` for
the list and links), and the excerpts are redistributed under that license with
attribution. First Proof's CC-BY-SA-4.0 grant does not reach them. The offline
viewers reproduce the same data and include its attribution and licenses.

| Paper | Authors | Redistributed material | License |
|---|---|---|---|
| arXiv:2610.41985v1, *Suspense and surprise in matroid bingo* | Matthew Baker | Decomposition | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| arXiv:2611.00217v1, *The Dilate Rollercoaster* | Luke Pebody | Decomposition and problem sample | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| arXiv:2611.00435v1, *Excedances and Deficiencies of Integer Partitions* | George E. Andrews, Brian Hopkins | Decomposition and problem sample | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| arXiv:2611.00950v1, *The size and structure of graphs with a unique k-factor* | Zixuan Yang | Decomposition | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| arXiv:2611.05034v1, *A Short Proof and Generalization of the Rainbow Cycle Theorem and Improved Bounds for Binary Even-Query LCCs* | Andrew D. Lin | Problem sample only; all 15 packet blocks from the two unverified style files removed | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| arXiv:1409.5888v1, *Taylor's formula and integral inequalities for conformable fractional derivatives* | Douglas R. Anderson | Problem sample | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |

Papers released under arXiv's default non-exclusive license were not used for any
redistributed material. That excluded the other analysis sample results from the
earlier run (see `README.md`).

## Future material

Any later contribution that originates with another author is **not** swept under
the grants above. It is published only with permission, licensed CC-BY-SA-4.0
where First Proof holds the rights, and otherwise marked "© respective authors,
published with permission." Where the rights status of any material is unclear,
it is flagged and withheld rather than published.
