#!/usr/bin/env python3
"""Raw arXiv source tree -> structured document -> per-result packets. NO model calls.

Nodes: round5/document.py prepare() (theorem-like environments from \\newtheorem declarations, proofs,
displays, context paragraphs). Definitions: none supplied from any model; round 7 graph.py adds its own
mechanical ones (Definition/Notation/Convention environments, defining paragraphs, lexical scoped uses).
Proof attachment, dependencies (labels, named references, macros), figures and citations: graph.py.
The only difference from the current packets is the input document: here it carries no model-built nodes,
definitions, definition links, repairs or exclusions.

  python3 -B structure.py [--paper ID ...]
"""
import argparse, collections, json, re, statistics, sys, time, traceback
from pathlib import Path
from common import *

sys.path.insert(0, str(R7X)); sys.path.insert(0, str(R5))
import document as r5doc            # round5/document.py (mechanical)
from graph import DECOMPOSER_VERSION, Graph, RESULTS, is_dependency, require_no_self_dependency    # round7/extraction/graph.py (mechanical)
import eqnum                        # round7/extraction/eqnum.py (mechanical equation numbering)
attachments = module('attachments', RUN3M / 'pipeline-v2/attachments.py')   # proof-title resolution, shared with graph.py
r7run = module('r7run', R7X / 'run.py')
import rules as rules_mod          # candidate version-2 rules; used only with --rules


def mechanical_document(paper, version, root=None, rules=()):
    root = Path(root or SOURCES / paper.replace('/', '_') / version / 'files')
    doc = r5doc.prepare(root, paper, version)
    # Nothing model-built: no definitions, definition uses, corrections, exclusions or reviewed flags.
    doc['definitions'] = []; doc['definition_uses'] = []
    # prepare() guesses proof_of = the preceding result. Hand check (10 of 10 sampled disagreements) showed this
    # attaches 'Proof of Theorem \\ref{X}' and '\\subsection{Proof of ...}' proofs to the wrong result. Drop the guess;
    # graph.py's deterministic attachment (pipeline-v2 attachments.extract: explicit references in proof titles,
    # section headings, adjacency) alone decides.
    drop_macro_bodies(doc)
    for n in doc['nodes']:
        if n['kind'] == 'proof': n['proof_of'] = None
    rules_mod.styled_proofs(doc)    # proofs written without a proof environment (rules.py); default since 25 Nov 2026
    if 'restate' in rules: rules_mod.restatables(doc)        # candidate rule 3, document part
    attach_proofs(doc)
    return doc


DECL = re.compile(r'\\(?:newcommand|renewcommand|providecommand|DeclareRobustCommand)\*?\s*(?:\{\s*\\[A-Za-z@]+\s*\}|\\[A-Za-z@]+)(?:\s*\[[^\]]*\])*\s*\{|\\(?:gdef|edef|xdef|def)\s*\\[A-Za-z@]+[^{]*\{')
DROPPED = {}


def drop_macro_bodies(doc):
    """prepare() scans \\begin/\\end inside macro bodies: \\newcommand{\\bt}{\\begin{theorem}} \\newcommand{\\et}{\\end{theorem}}
    yields a false 'theorem' whose text spans the two declarations. Drop every non-context node whose text opens
    with \\begin{X}} (the macro body closes at once) and contains a macro declaration; graph.py recognizes the wrapper invocations (\\bt ... \\et) itself."""
    keep = []
    templates = {}
    for n in doc['nodes']:
        file = n['spans'][0]['file']
        text = r5doc.mask(doc['files'][file]['text'])[n['spans'][0]['start']:n['spans'][0]['end']]
        if n['kind'] not in ('context', 'proof_step') and re.match(r'\\begin\s*\{[^}]*\}\s*\}', text) and DECL.search(text): continue
        # A display written inside a macro or environment definition is a template, not an equation.
        if n['kind'] == 'equation':
            if file not in templates:
                defs = eqnum.definition_ranges(r5doc.mask(doc['files'][file]['text']))
                templates[file] = eqnum.Inside([r for d in defs for r in d[3]] + [(d[0], d[1]) for d in defs])
            if templates[file](n['spans'][0]['start']): continue
        keep.append(n)
    kept = {n['id'] for n in keep}
    keep = [n for n in keep if not n.get('parent') or n['parent'] in kept]
    DROPPED[doc['paper_id']] = len(doc['nodes']) - len(keep)
    doc['nodes'] = keep


RESULT_KINDS = {'theorem', 'lemma', 'proposition', 'corollary', 'claim', 'fact', 'observation'}
HEADING = re.compile(r'\\(?:sub)*section\*?\s*\{((?:[^{}]|\{[^{}]*\})*)\}')


def attach_proofs(doc):
    """Mechanical proof ownership, two rules (graph.py's deterministic rules run on top and only add):
    1. A proof whose title, or the nearest heading before it with nothing but whitespace between, says 'proof'
       and names a known result label in braces (any macro: \\ref, \\rf, \\Cref...) belongs to that result.
    2. An untitled proof nested inside a result's environment (proof written before \\end{lemma}) belongs to it.
    3. Otherwise an untitled proof belongs to the nearest preceding result in the same file, provided no other
       proof or result lies between them (figures, examples, remarks, displays and prose may) and no heading.
    """
    by_label = {}
    for n in doc['nodes']:
        if n['kind'] in RESULT_KINDS:
            for lab in n.get('labels', []): by_label.setdefault(lab, n['id'])
    files = collections.defaultdict(list)
    for n in doc['nodes']:
        if n['kind'] in RESULT_KINDS | {'proof'}: files[n['spans'][0]['file']].append(n)
    owned = set()
    for file, units in files.items():
        text = r5doc.mask(doc['files'][file]['text'])
        units.sort(key=lambda n: n['spans'][0]['start'])
        for i, p in enumerate(units):
            if p['kind'] != 'proof': continue
            a = p['spans'][0]['start']
            m = re.match(r'\\begin\s*\{[^}]*\}\s*(\[((?:[^\[\]]|\[[^\]]*\])*)\])?', text[a:a + 600])
            title = (m.group(2) or '') if m else ''
            if 'styled_title' in p: title = p['styled_title']      # rule 2 proofs carry their printed title
            prev_end = units[i - 1]['spans'][0]['end'] if i else 0
            gap = text[prev_end:a]
            heads = list(HEADING.finditer(gap))
            heading = heads[-1].group(1) if heads and not gap[heads[-1].end():].strip() else ''
            # 'Proof that X implies Y' names Y (attachments.proved_part, shared with graph.py and rules.py)
            named = next((by_label[x.strip()] for src in (title, heading) if re.search(r'(?i)proof', src)
                          for x in re.findall(r'\{([^{}]+)\}', attachments.proved_part(src, by_label)) if x.strip() in by_label), None)
            if named:
                p['proof_of'] = named; owned.add(named); continue
            container = [u for u in units if u['kind'] in RESULT_KINDS and u['spans'][0]['start'] < a and p['spans'][0]['end'] <= u['spans'][0]['end']]
            if container and not title.strip():
                inner = max(container, key=lambda u: u['spans'][0]['start'])
                if inner['id'] not in owned:
                    p['proof_of'] = inner['id']; owned.add(inner['id'])
                continue
            if title.strip() or heads: continue
            prev = next((u for u in reversed(units[:i]) if u['spans'][0]['end'] <= a), None)
            if prev and prev['kind'] in RESULT_KINDS and prev['id'] not in owned:
                p['proof_of'] = prev['id']; owned.add(prev['id'])


def model_document(path):
    """Comparison arm only: the current model-built document, through the same code."""
    return json.loads(Path(path).read_bytes())


def supplement_from(doc, root):
    """Same as round 7 supplement() for a source tree outside the round 4 pool: overlays as text, binaries as assets."""
    import hashlib
    doc['assets'] = {}; added = []
    for p in sorted(Path(root).rglob('*')):
        if not p.is_file() or p.is_symlink(): continue
        rel = p.relative_to(root).as_posix()
        if rel in doc['files']: continue
        raw = p.read_bytes()
        if p.suffix.lower() in {'.pstex_t', '.pdf_tex'}:
            doc['files'][rel] = dict(text=raw.decode('utf-8', 'surrogateescape'), sha256=hashlib.sha256(raw).hexdigest()); added.append(rel)
        else:
            doc['assets'][rel] = dict(path=str(p), sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw), availability='available')
    return dict(source_root=str(root), added_source_files=added, assets=len(doc['assets']))


def build(paper, version, out, source='mechanical', path=None, root=None, rules=()):
    t0 = time.time()
    doc = mechanical_document(paper, version, root, rules) if source == 'mechanical' else model_document(path)
    supp = supplement_from(doc, root) if root else r7run.supplement(doc)
    g = rules_mod.RuleGraph(doc, rules)     # with no rules: Graph plus graph-stage ownership of styled proofs
    base = out / 'papers' / paper.replace('/', '_') / version
    serialized = {i: g.serial_node(i) for i in g.nodes}
    gzsave(base / 'sources.json.gz', {f: dict(text=t, sha256=r7run.digest(t)) for f, t in g.source.files.items()})
    if rules: save(base / 'rules.json', dict(rules=sorted(rules), document=rules_mod.STATS.get(paper, {}), graph=dict(g.receipts), model_calls=0))
    validation = require_no_self_dependency(serialized, '%s %s' % (paper, version))
    gzsave(base / 'graph.json.gz', dict(paper=paper, version=version, decomposer_version=DECOMPOSER_VERSION, nodes=serialized, includes=g.source.includes, source_issues=g.source.issues, attachment_pending=g.attachment_pending, **({'validation_errors': validation} if validation else {})))
    rows = []
    for ident, node in g.nodes.items():
        if node['kind'] not in RESULTS: continue
        comps = g.closure(ident); ids = [x for c in comps for x in c]     # dependency edges only (graph.is_dependency)
        # Targets of the closure's non-dependency edges (proof hints, forward mentions, ...): context, one hop, not traversed.
        context = g.packet_context(ids, serialized)
        U = r7run.unique
        unres = U([x for i in ids for x in g.unresolved[i]], lambda x: (x['kind'], x['reference']))
        cites = U([x for i in ids for x in g.external[i]], lambda x: x['key'])
        ext_named = U([x for i in ids for x in g.external_named[i]], lambda x: (x['reference'], x['source'], x.get('key')))
        gaps = U([x for i in ids for x in g.definition_gaps[i]], lambda x: x['name'])
        unproved = [i for i in ids if i != ident and g.nodes[i]['kind'] in RESULTS and not g.nodes[i]['proof_ranges']]
        missing = [x for x in g.source.issues if x['kind'] in {'missing_include', 'include_cycle'} and
                   (x['kind'] == 'include_cycle' or any(a <= x['expanded_start'] <= b for i in ids for a, b in g.nodes[i]['ranges'] + g.nodes[i]['proof_ranges']))]
        target = base / 'packets' / (ident + '.json.gz')
        row = dict(paper=paper, version=version, node=ident, kind=node['kind'], closure_size=len(ids) - 1, unresolved_internal_count=len(unres),
                   external_citation_count=len(cites), external_named_reference_count=len(ext_named), definition_gap_count=len(gaps),
                   unproved_dependency_count=len(unproved), root_has_proof=bool(node['proof_ranges']), cycles=sum(len(c) > 1 for c in comps),
                   missing_include_count=len(missing), packet_path=str(target))
        packet = dict(schema='math21.proof-packet.v1', **row, root=ident, dependency_order=comps, root_statement=serialized[ident]['statement'],
                      root_proof=serialized[ident]['proof'], nodes=[serialized[i] for i in ids], context_nodes=context, unresolved_internal=unres, external_citations=cites,
                      external_named_references=ext_named, definition_gaps=gaps, unproved_dependencies=unproved, source_issues=missing,
                      includes=g.source.includes, source_document=(source + ':' + (str(SOURCES / paper.replace('/', '_') / version / 'files') if source == 'mechanical' else str(path))), model_calls=0)
        gzsave(target, packet); rows.append(row)
    return rows, dict(paper=paper, version=version, rules=sorted(rules), macro_body_nodes_dropped=DROPPED.get(paper, 0), nodes=len(g.nodes), results=len(rows), includes=len(g.source.includes),
                      source_issues=len(g.source.issues), supplementation=supp, seconds=round(time.time() - t0, 1), model_calls=0)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--paper', action='append'); ap.add_argument('--out', type=Path)
    ap.add_argument('--source', choices=['mechanical', 'current'], default='mechanical', help='current = model-built documents through the same code (comparison arm)')
    ap.add_argument('--rules', default='', help='comma list from rules.ALL (defs,proofs,restate); default none = the published structuring')
    a = ap.parse_args(); rules = tuple(x for x in a.rules.split(',') if x); assert set(rules) <= set(rules_mod.ALL), rules
    a.out = a.out or (DATA / 'structure-rules' / '+'.join(rules) if rules else DATA / ('structure' if a.source == 'mechanical' else 'current-rebuilt'))
    rows, papers_out, failures = [], [], []
    for paper, version, path in papers():
        if a.paper and paper not in a.paper: continue
        try:
            r, info = build(paper, version, a.out, a.source, path, rules=rules); rows += r; papers_out.append(info)
            print(json.dumps(info), flush=True)
        except Exception as e:
            failures.append(dict(paper=paper, version=version, error=repr(e), trace=traceback.format_exc()[-2000:])); print('FAIL', paper, repr(e), flush=True)
    if not a.paper:
        save(a.out / 'results.json', rows)
        save(a.out / 'summary.json', dict(papers=len(papers_out), failures=failures, results=len(rows), model_calls=0,
                                          median_closure=statistics.median(r['closure_size'] for r in rows) if rows else None,
                                          root_proof_missing=sum(not r['root_has_proof'] for r in rows), papers_detail=papers_out))


if __name__ == '__main__':
    main()
