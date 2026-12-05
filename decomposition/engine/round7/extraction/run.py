#!/usr/bin/env python3
"""Build source-complete dependency packets offline. Standard library; no model calls."""
import argparse
import collections
import gzip
import html
import json
import statistics
from pathlib import Path
from graph import DECOMPOSER_VERSION, Graph, NAMED, REF, RESULTS, require_no_self_dependency
from source import digest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DEFAULT_INPUT = Path('documents')
DEFAULT_OUTPUT = Path('extraction-deps')


def read(path):
    return json.loads(Path(path).read_text())


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=True)+'\n')


def gzsave(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    # mtime=0 makes independently repeated runs byte-identical.
    with gzip.GzipFile(filename=str(path), mode='wb', compresslevel=3, mtime=0) as out:
        out.write((json.dumps(obj, ensure_ascii=True, separators=(',',':'))+'\n').encode())


def supplement(doc):
    """Recover overlays and asset paths only from an exact matching source tree."""
    paper = doc['paper_id'].replace('/','_')
    version = doc['version']
    roots = [ROOT/'sources'/paper/version/'files']
    main = doc.get('main_file')
    doc['assets'] = {}
    for root in roots:
        if not main or not (root/main).is_file():
            continue
        if (root/main).read_bytes().decode('utf-8','surrogateescape') != doc['files'][main]['text']:
            continue
        added = []
        for path in sorted(root.rglob('*')):
            if not path.is_file() or path.is_symlink():
                continue
            rel = path.relative_to(root).as_posix()
            if rel in doc['files']:
                continue
            raw = path.read_bytes()
            if path.suffix.lower() in {'.tex','.ltx','.inc','.sty','.cls','.bbl','.bib','.pstex_t','.pdf_tex'}:
                doc['files'][rel] = dict(text=raw.decode('utf-8','surrogateescape'),sha256=__import__('hashlib').sha256(raw).hexdigest())
                added.append(rel)
            else:
                doc['assets'][rel] = dict(path=str(path),sha256=__import__('hashlib').sha256(raw).hexdigest(),bytes=len(raw),availability='available')
        return dict(source_root=str(root),added_source_files=added,assets=len(doc['assets']))
    return dict(source_root=None,added_source_files=[],assets=0)


def unique(items, key):
    return list({key(x):x for x in items}.values())


def coverage(graph, paper, active, task_root, packets):
    """Count literal source-label mentions, independently of whether they resolve.

    Include ref commands, known label tokens, and named labels printed in prose.
    Unknown plain labels following a result kind also stay in the denominator.
    Definition requests without a literal label are reported, not guessed.
    """
    rows = []
    for file in sorted(task_root.glob(paper.replace('/','_')+'-*/work/exclusion.md')):
        task = file.parents[1].name
        node = task[len(paper.replace('/','_'))+1:]
        text = file.read_text()
        mentions = {x.strip() for m in REF.finditer(text) for x in m[1].split(',')}
        for label in graph.labels.keys() | graph.label_aliases.keys():
            import re
            marked = bool(re.search(r'[`“\"]'+re.escape(label)+r'[`”\"]',text))
            specific = not label.isalpha() or label[0].isupper()
            if (marked or specific) and re.search(r'(?<![\w:-])'+re.escape(label)+r'(?![\w:-])',text):
                mentions.add(label)
        for m in NAMED.finditer(text):
            token = m[2]
            if token in graph.labels or token in graph.label_aliases or (m[1].lower() != 'notation' and __import__('re').fullmatch(r'[A-Za-z][\w]*(?:[-_:][\w]+)+',token)):
                mentions.add(token)
        # Backticked known label aliases (e.g. Yoshi -> prop:Yoshi) are exact.
        # Unknown code identifiers are not assumed to be LaTeX labels.
        import re
        for m in re.finditer(r'`([^`\s]+)`',text):
            if m[1] in graph.labels or m[1] in graph.label_aliases or (re.search(r'\blabel\s*[:=]?\s*$',text[max(0,m.start()-30):m.start()],re.I) and re.fullmatch(r'[A-Za-z][\w]*(?:[-_:][\w]+)+',m[1])):
                mentions.add(m[1])
        packet_nodes = set(packets.get(node,[]))
        for label in sorted(mentions):
            hits = graph.labels.get(label,set()) or graph.label_aliases.get(label,set())
            if len(hits) > 1:
                kinds = {kind for kind in {'theorem','lemma','proposition','corollary','definition','notation','algorithm','equation','figure','section'} if re.search(r'\b'+kind+r'\s*[`“\"]?'+re.escape(label)+r'(?![\w:-])',text,re.I)}
                filtered = {target for target in hits if graph.nodes[target]['kind'] in kinds}
                if filtered:
                    hits = filtered
            target = next(iter(hits)) if len(hits) == 1 else None
            has_proof = bool(target and graph.nodes[target]['proof_ranges'])
            rows.append(dict(task=task,paper=paper,result=node,active_selected=node in active,reference=label,
                             resolved=bool(target),target=target,canonical_labels=graph.nodes[target]['labels'] if target else [],in_packet=bool(target in packet_nodes),
                             target_kind=graph.nodes[target]['kind'] if target else None,
                             proof_supplied=has_proof,exclusion_path=str(file),
                             status='included' if target in packet_nodes else 'resolved-outside-closure' if target else 'unresolved'))
    return rows


def file_coverage(graph,paper,active,task_root,packets):
    rows = []
    import re
    for path in sorted(task_root.glob(paper.replace('/','_')+'-*/work/exclusion.md')):
        task = path.parents[1].name
        node = task[len(paper.replace('/','_'))+1:]
        files = {s['file'] for ident in packets.get(node,[]) for a,b in graph.nodes[ident]['ranges']+graph.nodes[ident]['proof_ranges'] for s in graph.source.spans(a,b)}
        for name in sorted(set(re.findall(r'[A-Za-z0-9_./-]+\.(?:tex|pstex_t|pdf_tex)',path.read_text()))):
            rows.append(dict(task=task,paper=paper,result=node,active_selected=node in active,file=name,available=name in graph.source.files,in_packet=name in files))
    return rows


DEFAULT_STYLE = """
body{--line:#ddd;font-family:system-ui,-apple-system,sans-serif;max-width:72rem;margin:2rem auto;padding:0 1rem;line-height:1.5;color:#222;background:#fff}
h1,h2{line-height:1.2}.eyebrow{text-transform:uppercase;font-size:.8rem;color:#666}.lede{font-size:1.1rem}
.table-scroll{overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{border-bottom:1px solid #ddd;padding:.3rem .5rem;text-align:left}
@media (prefers-color-scheme:dark){body{color:#ddd;background:#111}th,td{border-color:#333}.eyebrow{color:#999}}
"""


def report(path, summary, rows, covers, input_root, output_root):
    # Reuse the established report palette, typography, width, and dark mode.
    # out/funnel.html is not checked in; without it the report uses a plain default stylesheet.
    house = ROOT/'out/funnel.html'
    style = house.read_text().split('<style>',1)[1].split('</style>',1)[0] if house.is_file() and '<style>' in house.read_text() else DEFAULT_STYLE
    esc = html.escape
    active = [r for r in rows if r['active_selected']]
    unresolved = sorted([r for r in active if r['unresolved_internal_count']],key=lambda r:-r['unresolved_internal_count'])
    def table(head, data):
        return '<div class="table-scroll"><table><thead><tr>'+''.join('<th>'+esc(x)+'</th>' for x in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in data)+'</tbody></table></div>'
    covactive = [x for x in covers if x['active_selected']]
    body = '<header><p class="eyebrow">Round 7 · Mechanical extraction · Work report</p><h1>Proof packets with dependency closure</h1><p class="lede">'+esc(f"{summary['papers']} papers; {summary['results']} result packets; {summary['active_results']} selected results. Zero model calls.")+'</p></header>'
    body += '<section><h2>Measured outcome</h2>'+table(['Measure','All results','active results'],[
        ['Packets',summary['results'],len(active)],
        ['Median closure size (excluding root)',summary['median_closure_size'] if rows else '—',statistics.median(r['closure_size'] for r in active) if active else '—'],
        ['Packets with zero unresolved internal references',summary['zero_unresolved'],sum(r['unresolved_internal_count']==0 for r in active)],
        ['Distinct unresolved references per packet, summed',sum(r['unresolved_internal_count'] for r in rows),sum(r['unresolved_internal_count'] for r in active)],
        ['External citation keys per packet, summed',sum(r['external_citation_count'] for r in rows),sum(r['external_citation_count'] for r in active)],
        ['Packets with no attached root proof',summary['root_proof_missing'],sum(not r['root_has_proof'] for r in active)],
        ['Missing included files per packet, summed',sum(r['missing_include_count'] for r in rows),sum(r['missing_include_count'] for r in active)],
        ['Dependencies lacking an attached proof per packet, summed',sum(r['unproved_dependency_count'] for r in rows),sum(r['unproved_dependency_count'] for r in active)],
    ])+'<p>Counts include transitive dependencies. Citation counts are unique bibliography keys per packet; internal diagnostics are unique kind/reference pairs per packet. The active cohort is exactly the 117 pipeline-v2 hardened, non-fact results; this run does not change admission or word floors.</p></section>'
    body += '<section><h2>V3 exclusion evidence</h2>'+table(['Literal label mentions (task, label)','All matching exclusions','Active cohort'],[
        ['Mentions tested',len(covers),len(covactive)],
        ['Resolved to one source node',sum(x['resolved'] for x in covers),sum(x['resolved'] for x in covactive)],
        ['Present in that result’s recursive packet',sum(x['in_packet'] for x in covers),sum(x['in_packet'] for x in covactive)],
        ['Resolved result nodes with a supplied proof',sum(x['proof_supplied'] for x in covers),sum(x['proof_supplied'] for x in covactive)],
    ])+'<p>The denominator is literal source-label mentions in exclusion.md, deduplicated by task and label. It is not a count of all missing concepts or a claim that adding context repairs mathematical errors. Named references and definition gaps are also recorded separately in each graph and packet.</p>'
    examples = [x for x in covers if x['reference'] in {'T_KritExpo','lmm-Knn-withpath','Yoshi','cor8-HM'}]
    body += table(['Task','Label','Target','In packet','Proof'],[(esc(x['task']),esc(x['reference']),esc(x['target'] or 'unresolved'),str(x['in_packet']),str(x['proof_supplied'])) for x in examples])+'</section>'
    body += '<section><h2>What the extractor now supplies</h2><p>Inputs, includes, subfiles, local packages and local document classes expand before environment and proof scanning. A reversible segment map keeps exact original character, byte and line spans plus SHA-256 hashes, including repeated inclusions and proofs spanning multiple files. Includes remain visible in the source and in the inclusion ledger. The source snapshot is immutable.</p><p>Each graph inventories statements, equations, definitions, notation, algorithms, figures and local macro declarations. It resolves explicit and custom literal label references, named numbered/title references, cached textual-definition links, scoped lexical definition uses, and macro uses. Every dependency is recursively scanned. Figures carry file references, captions and complete inline drawing source. External citations and missing/ambiguous internal references have separate ledgers.</p><p>Packets contain the root statement and proof and every reachable provider’s text and proof. Strongly connected components preserve cyclic navigation/definition dependencies; components occur in dependency order. A cycle is never silently cut. Root proof word counts exclude dependencies.</p></section>'
    body += '<section><h2>Remaining source and parser limits</h2><p>The zero-unresolved target is measured, not imposed by deleting diagnostics. Missing source labels, duplicate labels and unsupported named references remain visible. Results without positive proof attachments remain explicitly unproved. Cached textual-definition gaps remain diagnostics: a literal parser cannot certify every implicit mathematical definition or prove equivalence of notation. This code does not execute arbitrary TeX, infer omitted mathematics, or replace source-audit decisions.</p><p>Numbered-name matching uses literal theorem declarations, shared counters, section resets and available aux labels. Complex TeX counter redefinitions, conditionals and dynamically constructed filenames are outside this parser’s guaranteed grammar. Named-reference and definition matching therefore cannot establish semantic completeness. Each packet includes missing includes, unresolved references, unproved dependencies, definition gaps and cycles so downstream consumers can inspect these limits.</p>'+table(['Active result','Closure','Unresolved','Unproved dependencies'],[(esc(r['paper']+'/'+r['node']),r['closure_size'],r['unresolved_internal_count'],r['unproved_dependency_count']) for r in unresolved])+'</section>'
    body += '<section><h2>All active result counts</h2>'+table(['Result','Closure','Internal unresolved','External keys','Unproved dependencies'],[(esc(r['paper']+'/'+r['node']),r['closure_size'],r['unresolved_internal_count'],r['external_citation_count'],r['unproved_dependency_count']) for r in active])+'</section>'
    body += '<section><h2>Artifacts and reproduction</h2><p>Code: <code>decomposition/engine/round7/extraction/</code>. Report: <code>out/extraction-deps.html</code>. Bulk output: <code>'+esc(str(output_root))+'</code>.</p><p><code>summary.json</code>, <code>results.json</code>, <code>exclusion-coverage.json</code>, <code>verification.json</code>, per-paper <code>graph.json.gz</code>, source snapshots and per-result <code>packets/*.json.gz</code>. Every result row links to its packet. Graphs include all unresolved evidence and inclusion receipts.</p><pre>python3 -B -m unittest discover -s run-3m/round7/extraction\npython3 -B run-3m/round7/extraction/run.py\npython3 -B run-3m/round7/extraction/verify.py</pre><p>Run uses only cached local LaTeX source and cached upstream structure. Earlier run directories are read only. No paper download, model call, new task, or mathematical admission is part of this run.</p></section>'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Extraction dependency packets</title><style>'+style+'\n.table-scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:.86rem}th,td{text-align:left;vertical-align:top;border-bottom:1px solid var(--line);padding:9px 8px}pre{white-space:pre-wrap;overflow-wrap:anywhere}code{overflow-wrap:anywhere}</style></head><body><main class="wrap">'+body+'</main></body></html>\n')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input',type=Path,default=DEFAULT_INPUT)
    p.add_argument('--out',type=Path,default=DEFAULT_OUTPUT)
    p.add_argument('--exclusions',type=Path,default=Path('tasks'))
    p.add_argument('--report',type=Path,default=ROOT/'out/extraction-deps.html')
    p.add_argument('--paper',action='append',help='Development subset; no full-cohort claim')
    p.add_argument('--merge',action='store_true',help='Rebuild selected papers and merge their ledgers with a completed output corpus')
    args = p.parse_args()
    if args.merge and not args.paper:
        p.error('--merge requires --paper')
    entries = read(args.input/'documents-index.json')['documents']
    ledger = read(args.input/'ledger.json')
    active = {(r['paper'],r['node']) for r in ledger if r['hardened'] and r['kind'] != 'fact'}
    if not args.paper:
        assert len(active) == 117
    rows = []; covers = []; file_covers = []; receipts = []; papers = []
    if args.merge:
        selected = set(args.paper)
        rows = [r for r in read(args.out/'results.json') if r['paper'] not in selected]
        covers = [r for r in read(args.out/'exclusion-coverage.json') if r['paper'] not in selected]
        file_covers = [r for r in read(args.out/'exclusion-file-coverage.json') if r['paper'] not in selected]
        papers = [r for r in read(args.out/'documents-index.json')['papers'] if r['paper'] not in selected]
        paths = {str(e['document_path']) for e in entries if e['paper'] in selected}
        receipts = [r for r in read(args.out/'input-integrity.json') if r['path'] not in paths]
    for entry in entries:
        paper = entry['paper']
        if args.paper and paper not in args.paper:
            continue
        path = Path(entry['document_path'])
        if not path.is_absolute():
            path = args.input/path
        raw = path.read_bytes()
        doc = json.loads(raw)
        supplementation = supplement(doc)
        graph = Graph(doc)
        base = args.out/'papers'/paper.replace('/','_')/entry['version']
        sources = {f:dict(text=t,sha256=digest(t)) for f,t in graph.source.files.items()}
        gzsave(base/'sources.json.gz',sources)
        serialized = {ident:graph.serial_node(ident) for ident in graph.nodes}
        validation = require_no_self_dependency(serialized,'%s %s'%(paper,entry['version']))
        gzsave(base/'graph.json.gz',dict(paper=paper,version=entry['version'],decomposer_version=DECOMPOSER_VERSION,nodes=serialized,includes=graph.source.includes,source_issues=graph.source.issues,attachment_pending=graph.attachment_pending,**({'validation_errors':validation} if validation else {})))
        packet_ids = {}
        for ident, node in graph.nodes.items():
            if node['kind'] not in RESULTS:
                continue
            components = graph.closure(ident)
            ids = [x for comp in components for x in comp]
            packet_ids[ident] = ids
            unres = unique([x for i in ids for x in graph.unresolved[i]],lambda x:(x['kind'],x['reference']))
            cites = unique([x for i in ids for x in graph.external[i]],lambda x:x['key'])
            external_named = unique([x for i in ids for x in graph.external_named[i]],lambda x:(x['reference'],x['source'],x.get('key')))
            gaps = unique([x for i in ids for x in graph.definition_gaps[i]],lambda x:x['name'])
            unproved = [i for i in ids if i != ident and graph.nodes[i]['kind'] in RESULTS and not graph.nodes[i]['proof_ranges']]
            missing = [x for x in graph.source.issues if x['kind'] in {'missing_include','include_cycle'} and
                       (x['kind'] == 'include_cycle' or any(a <= x['expanded_start'] <= b for i in ids for a,b in graph.nodes[i]['ranges']+graph.nodes[i]['proof_ranges']))]
            target = base/'packets'/(ident+'.json.gz')
            row = dict(paper=paper,version=entry['version'],node=ident,kind=node['kind'],active_selected=(paper,ident) in active,closure_size=len(ids)-1,unresolved_internal_count=len(unres),external_citation_count=len(cites),external_named_reference_count=len(external_named),definition_gap_count=len(gaps),unproved_dependency_count=len(unproved),root_has_proof=bool(node['proof_ranges']),cycles=sum(len(c)>1 for c in components),missing_include_count=len(missing),packet_path=str(target))
            packet = dict(schema='math21.proof-packet.v1',**row,root=ident,dependency_order=components,root_statement=serialized[ident]['statement'],root_proof=serialized[ident]['proof'],nodes=[serialized[i] for i in ids],context_nodes=graph.packet_context(ids, serialized),unresolved_internal=unres,external_citations=cites,external_named_references=external_named,definition_gaps=gaps,unproved_dependencies=unproved,source_issues=missing,includes=graph.source.includes,source_document=str(path),source_document_sha256=__import__('hashlib').sha256(raw).hexdigest())
            gzsave(target,packet)
            rows.append(row)
        covers.extend(coverage(graph,paper,{n for pp,n in active if pp == paper},args.exclusions,packet_ids))
        file_covers.extend(file_coverage(graph,paper,{n for pp,n in active if pp == paper},args.exclusions,packet_ids))
        receipts.append(dict(path=str(path),sha256=__import__('hashlib').sha256(raw).hexdigest(),unchanged=path.read_bytes()==raw))
        papers.append(dict(paper=paper,version=entry['version'],graph=str(base/'graph.json.gz'),sources=str(base/'sources.json.gz'),nodes=len(graph.nodes),includes=len(graph.source.includes),source_issues=graph.source.issues,supplementation=supplementation))
        print(json.dumps(dict(paper=paper,results=len(packet_ids),nodes=len(graph.nodes),source_issues=len(graph.source.issues))),flush=True)
    rows.sort(key=lambda r:(r['paper'],r['node']))
    papers.sort(key=lambda r:r['paper'])
    covers.sort(key=lambda r:(r['task'],r['reference']))
    file_covers.sort(key=lambda r:(r['task'],r['file']))
    receipts.sort(key=lambda r:r['path'])
    summary = dict(papers=len(papers),results=len(rows),active_results=sum(r['active_selected'] for r in rows),median_closure_size=statistics.median(r['closure_size'] for r in rows) if rows else None,zero_unresolved=sum(r['unresolved_internal_count']==0 for r in rows),root_proof_missing=sum(not r['root_has_proof'] for r in rows),model_calls=0,exclusion_mentions=len(covers),exclusion_labels_resolved=sum(x['resolved'] for x in covers),exclusion_labels_in_packet=sum(x['in_packet'] for x in covers),active_exclusion_mentions=sum(x['active_selected'] for x in covers),active_exclusion_labels_resolved=sum(x['active_selected'] and x['resolved'] for x in covers),active_exclusion_labels_in_packet=sum(x['active_selected'] and x['in_packet'] for x in covers))
    for name,obj in [('summary.json',summary),('results.json',rows),('exclusion-coverage.json',covers),('exclusion-file-coverage.json',file_covers),('documents-index.json',dict(papers=papers)),('input-integrity.json',receipts)]:
        save(args.out/name,obj)
    report(args.report,summary,rows,covers,args.input,args.out)
    print(json.dumps(summary,indent=2))

if __name__ == '__main__':
    main()
