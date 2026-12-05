#!/usr/bin/env python3
"""Decompose one paper's LaTeX source into a dependency graph and per-result proof packets. No model calls.

    python3 -B decompose.py SOURCE_DIR OUT_DIR --paper 2611.00950 [--version v1]

SOURCE_DIR is an unpacked arXiv source tree (the directory holding the .tex files). The decomposer finds the
theorem-like environments, attaches proofs, resolves \\ref/\\eqref/named references and definitions, and writes:

    OUT_DIR/graph.json.gz          every node (statement, proof, source spans, dependencies, context links)
    OUT_DIR/sources.json.gz        the source text the spans point into
    OUT_DIR/packets/<node>.json.gz one packet per result: the result plus its full dependency closure
    OUT_DIR/packets/<node>.md      the same packet as the text handed to the problem-solving writer
    OUT_DIR/results.json           one summary row per result
    OUT_DIR/summary.json           counts for the paper

Run under a 1 GiB address-space cap, e.g. `ulimit -v 1048576`.
"""
import argparse
import gzip
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

ENGINE = Path(__file__).resolve().parent / 'engine'
sys.dont_write_bytecode = True

def load_engine():
    os.environ.setdefault('DECOMP_DATA', tempfile.mkdtemp(prefix='decomp-'))
    sys.path.insert(0, str(ENGINE / 'mechanical'))
    import common
    common.module('document', ENGINE / 'pipeline-v2/legacy_document.py')
    spec = importlib.util.spec_from_file_location('mechanical_structure', ENGINE / 'mechanical/structure.py')
    mech = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mech)
    return mech


def spans(parts):
    return ', '.join(sorted({f'{s["file"]}:{s["line_start"]}–{s["line_end"]}' for p in parts for s in p['spans']}))


def closure(nodes, root, graph_mod):
    pending, seen = [root], set()
    while pending:
        n = pending.pop()
        if n in seen:
            continue
        seen.add(n)
        pending.extend(e['target'] for e in nodes[n]['dependencies'] if graph_mod.is_dependency(e))
    return sorted(seen)


def packet_text(paper, version, nodes, root, graph_mod):
    """The packet as the problem-solving writer reads it: target statement and proof locations, then every
    statement in the dependency closure (dependency proofs elided)."""
    node = nodes[root]
    inside = closure(nodes, root, graph_mod)
    lines = [f'Decomposer graph, arXiv {paper} {version}, target {root}.', '',
             f'Target statement: task.md ({spans(node["statement"])}).',
             f'Target proof: human_proof.md ({spans(node["proof"])}).', '',
             'Below are all resolved dependency-closure statements, including definitions. Dependency proofs are elided.', '']
    for ident in inside:
        if ident == root:
            continue
        dep = nodes[ident]
        st = dep.get('statement') or []
        lines += [f'{ident}: {dep["kind"]} {dep.get("number") or ""}'.rstrip(), spans(st), '',
                  '\n\n'.join(p['text'] for p in st) or '[No statement in stored graph.]', '', '---', '']
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('source', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--paper', required=True, help='arXiv id (used only as a label)')
    ap.add_argument('--version', default='v1')
    args = ap.parse_args()
    mech = load_engine()
    import graph as graph_mod
    src, out = args.source.resolve(), args.out.resolve()
    work = Path(tempfile.mkdtemp(prefix='decomp-out-'))
    mech.SOURCES = src.parent
    rows, info = mech.build(args.paper, args.version, work, root=src)
    base = work / 'papers' / args.paper.replace('/', '_') / args.version
    out.mkdir(parents=True, exist_ok=True)
    (out / 'packets').mkdir(exist_ok=True)
    for name in ('graph.json.gz', 'sources.json.gz'):
        (out / name).write_bytes((base / name).read_bytes())
    nodes = json.loads(gzip.decompress((base / 'graph.json.gz').read_bytes()))['nodes']
    for row in rows:
        p = base / 'packets' / (row['node'] + '.json.gz')
        packet = json.loads(gzip.decompress(p.read_bytes()))
        packet['source_document'] = f'arXiv:{args.paper}{args.version}'
        packet['schema'] = 'proof-packet.v1'
        packet.pop('packet_path', None)
        with gzip.GzipFile(filename=str(out / 'packets' / p.name), mode='wb', compresslevel=3, mtime=0) as f:
            f.write((json.dumps(packet, ensure_ascii=True, separators=(',', ':')) + '\n').encode())
        (out / 'packets' / (row['node'] + '.md')).write_text(packet_text(args.paper, args.version, nodes, row['node'], graph_mod))
        row.pop('packet_path', None)
    info.pop('supplementation', None)
    (out / 'results.json').write_text(json.dumps(rows, indent=1) + '\n')
    (out / 'summary.json').write_text(json.dumps(info, indent=1) + '\n')
    print(json.dumps(info))


if __name__ == '__main__':
    main()
