# Viewer provenance

The builder, original embedded JavaScript and CSS, and browser check were written
for First Proof and are licensed under AGPL-3.0 (see `../LICENSE`). The minimal
text reader uses browser APIs; the build uses only Python's standard library.

KaTeX **0.16.22**, including its auto-render extension and WOFF2 fonts, is bundled
under the **MIT license**. Copyright (c) 2013-2020 Khan Academy and other
contributors. The supplied official npm distribution is copied unchanged into
`vendor/katex/`: `katex.min.js`, `katex.min.css`, `auto-render.min.js`, the WOFF2
fonts, and `LICENSE`. No TTF or WOFF assets are included. The builder embeds the
scripts, stylesheet and complete MIT license in each HTML file, replacing font
sources with WOFF2 base64 data URIs. Both viewers work without network access.

A small original macro table supplies the samples' operator names, calligraphic
letters, expectation/field/indicator notation, decoding and rainbow notation,
average degree, punctuation and text spacing. Equation labels are consumed as
nonvisual metadata. For display rendering, `multline` uses KaTeX's `gather` and
`eqnarray` uses `aligned`, including starred forms. This provides multiline
layout without changing the embedded source. Invalid formulas remain visible in
red; JSON metadata and fenced code remain literal text.

The embedded paper excerpts retain their authors' CC BY licenses and attribution
from `../NOTICE`, `../papers/README.md` and each sample's `SOURCE.md`. Generated
problem statements, reference proofs, repairs and verdicts use CC-BY-SA-4.0
(`../LICENSE-DOCS`). Playwright is an optional development dependency for the
browser check; it is not bundled in either HTML attachment.
