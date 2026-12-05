#!/usr/bin/env python3
"""Build attachment-safe offline viewers using only Python's standard library.

Copyright (c) 2026 First Proof Foundation, Inc.  AGPL-3.0; see ../LICENSE.
The embedded data retains the licenses in NOTICE and DATA-LICENSE.md.
"""
import base64
import gzip
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
KATEX = HERE / 'vendor/katex'


def math_assets():
    """Embed only WOFF2 sources; never leave a font URL pointing at a file."""
    css = (KATEX / 'katex.min.css').read_text()

    def font_source(match):
        font = re.search(r'url\(fonts/([^()]+\.woff2)\)', match[0])
        if not font:
            raise ValueError('KaTeX font declaration has no WOFF2 source')
        encoded = base64.b64encode((KATEX / 'fonts' / font[1]).read_bytes()).decode('ascii')
        return f'src:url(data:font/woff2;base64,{encoded}) format("woff2")'

    css = re.sub(r'src:[^;}]+', font_source, css)
    if re.search(r'url\((?!data:font/woff2;base64,)', css):
        raise ValueError('KaTeX CSS contains an unembedded resource')
    scripts = [(KATEX / name).read_text() for name in ('katex.min.js', 'auto-render.min.js')]
    if any('</script' in script.lower() for script in scripts):
        raise ValueError('KaTeX script contains an HTML closing tag')
    return css, scripts


def load(path):
    raw = gzip.decompress(path.read_bytes()) if path.suffix == '.gz' else path.read_bytes()
    return json.loads(raw)


def attribution():
    rows = {}
    for line in (ROOT / 'papers/README.md').read_text().splitlines():
        cells = [s.strip() for s in line.strip('|').split('|')]
        if len(cells) == 6 and cells[0][:1].isdigit():
            rows[cells[0] + cells[1]] = dict(title=cells[2], authors=cells[3],
                                          url=cells[4], license=cells[5])
    return rows


def papers():
    credits = attribution()
    output = []
    for folder in sorted((ROOT / 'samples/decompositions').iterdir()):
        if not folder.is_dir():
            continue
        graph = load(folder / 'graph.json.gz')
        results = load(folder / 'results.json')
        nodes = graph['nodes']
        packets = {}
        for path in sorted((folder / 'packets').glob('*.json.gz')):
            packet = load(path)
            packets[packet['root']] = dict(
                summary={k: v for k, v in packet.items() if k not in
                         ('nodes', 'root_statement', 'root_proof', 'dependency_order')},
                text=path.with_suffix('').with_suffix('.md').read_text())
        for node in nodes.values():
            missing = [dep['target'] for dep in node.get('dependencies', [])
                       if dep['target'] not in nodes]
            if missing:
                raise ValueError(f'{folder.name}: missing dependency targets: {missing}')
        output.append(dict(id=folder.name, **credits[folder.name],
                           summary=load(folder / 'summary.json'), results=results,
                           nodes=nodes, packets=packets))
    return output


def problems():
    output = []
    for folder in sorted((ROOT / 'samples/results').iterdir()):
        if not folder.is_dir():
            continue
        names = ('task.md', 'task_revised.md', 'human_proof.md', 'reference.md',
                 'additions.md', 'repair.json', 'verdicts.json', 'packet.md', 'SOURCE.md')
        files = {name: path.read_text() for name in names if (path := folder / name).exists()}
        for name in ('task.md', 'human_proof.md', 'reference.md', 'verdicts.json', 'SOURCE.md'):
            if name not in files:
                raise ValueError(f'{folder.name}: missing {name}')
        output.append(dict(id=folder.name, files=files))
    return output


STYLE = r"""
:root { color-scheme: light dark; --bg:#f6f4ee; --ink:#202c32; --line:#c5cec9; --accent:#136b65; --panel:#fffef9 }
* { box-sizing:border-box } body { margin:0; background:var(--bg); color:var(--ink); font:17px/1.6 system-ui,sans-serif }
header,main,footer { max-width:1440px; margin:auto; padding:1rem 1.4rem }
h1 { margin:.3rem 0; font-size:1.8rem } h2 { font-size:1.4rem } h3 { font-size:1.1rem }
.hint,.meta { font-size:.9rem } .hint { border-left:4px solid var(--accent); padding:.5rem 1rem }
.tabs { display:flex; flex-wrap:wrap; gap:.5rem; padding:.5rem 0 }
button { font:inherit; color:inherit; background:var(--panel); border:1px solid var(--line); border-radius:7px; padding:.45rem .75rem; cursor:pointer; text-align:left; overflow-wrap:anywhere }
button:hover,button:focus-visible { outline:2px solid var(--accent); outline-offset:2px }
button[aria-selected=true],button[aria-current=true] { background:var(--accent); color:white }
.layout { display:grid; grid-template-columns:minmax(180px,280px) minmax(0,1fr); gap:1.4rem }
aside { max-height:75vh; overflow:auto; padding:4px } aside button { width:100%; margin:.15rem 0; font-size:.85rem }
article { min-width:0; border:1px solid var(--line); border-radius:10px; padding:1.2rem; background:var(--panel) }
.node-link { display:inline-block; margin:.2rem; color:var(--accent) }
.prose { white-space:pre-wrap; overflow-wrap:anywhere; font-family:Georgia,serif }
.katex { white-space:normal; overflow-wrap:normal }
.katex-display { position:relative; max-width:100%; overflow-x:auto; overflow-y:hidden; padding:.25rem 0 }
.katex-display > .katex { display:block; width:max-content; min-width:100% }
:not(.katex-display) > .katex { position:relative; display:inline-block; max-width:100%; overflow-x:auto; overflow-y:hidden; vertical-align:middle }
.katex-error { white-space:pre-wrap; overflow-wrap:anywhere }
pre { white-space:pre-wrap; overflow-wrap:anywhere; font-size:.83rem; line-height:1.5 }
details { border-top:1px solid var(--line); margin-top:.8rem; padding-top:.8rem } summary { cursor:pointer; font-weight:600 }
[hidden] { display:none !important } .empty { font-style:italic }
@media(max-width:700px) { header,main,footer { padding:.8rem } .layout { grid-template-columns:1fr } aside { max-height:28vh } article { padding:.8rem } }
@media(prefers-color-scheme:dark) { :root { --bg:#152026; --ink:#e6e9e6; --line:#4c615d; --accent:#64c8b6; --panel:#1d2a30 } button[aria-selected=true],button[aria-current=true] { color:#102b25 } }
"""

SCRIPT = r"""
'use strict';
const bundle = JSON.parse(document.getElementById('data').textContent);
const tabs = document.getElementById('tabs');
const content = document.getElementById('content');
// Paper-specific notation; each rendering gets a fresh copy so definitions in
// one excerpt cannot change the interpretation of another tab or node.
const mathMacros = {
  '\\ex': '\\operatorname{exc}', '\\Ex': '\\operatorname{Exc}',
  '\\df': '\\operatorname{dfc}', '\\diag': '\\operatorname{diag}',
  '\\adiag': '\\operatorname{adiag}',
  '\\cA': '\\mathcal{A}', '\\cB': '\\mathcal{B}', '\\cC': '\\mathcal{C}',
  '\\cE': '\\mathcal{E}', '\\cH': '\\mathcal{H}', '\\cS': '\\mathcal{S}',
  '\\E': '\\mathbb{E}', '\\F': '\\mathbb{F}', '\\1': '\\mathbf{1}',
  '\\eps': '\\varepsilon', '\\dec': '\\mathsf{Dec}',
  '\\krain': 'k_{\\text{rainbow}}^{(#1)}', '\\davg': 'd_{\\text{avg}}',
  '\\mcom': '\\,,', '\\mper': '\\,.', '\\tx': '\\quad\\text{ #1 }\\quad',
  '\\label': {numArgs: 1, tokens: []}
};
const mathDelimiters = [
  {left: '$$', right: '$$', display: true},
  {left: '$', right: '$', display: false},
  {left: '\\(', right: '\\)', display: false},
  {left: '\\[', right: '\\]', display: true},
  ...['equation', 'align', 'alignat', 'gather', 'multline', 'eqnarray'].flatMap(name =>
    ['', '*'].map(star => ({left: '\\begin{' + name + star + '}',
      right: '\\end{' + name + star + '}', display: true})))
];
function typeset(parent) {
  renderMathInElement(parent, {
    delimiters: mathDelimiters, macros: {...mathMacros},
    throwOnError: false, errorColor: '#b00020', trust: false,
    // Extracted Unicode prose need not produce stylistic LaTeX warnings.
    strict: 'ignore',
    ignoredClasses: ['katex', 'katex-display', 'katex-error'],
    // KaTeX has no multline or eqnarray environment. Use its multiline
    // equivalents while retaining the original embedded source verbatim.
    preProcess: math => math.replace(/\\(begin|end)\{multline\*?\}/g, '\\$1{gather}')
      .replace(/\\(begin|end)\{eqnarray\*?\}/g, '\\$1{aligned}')
  });
}
function el(tag, text, parent, cls) {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  if (cls) e.className = cls;
  if (parent) parent.appendChild(e);
  return e;
}
// A small text-only Markdown reader. Source text is never interpreted as HTML.
// KaTeX subsequently typesets delimited math, leaving code and JSON as text.
function prose(text, parent) {
  const box = el('div', undefined, parent);
  let lines = [], fenced = false;
  function flush() {
    if (lines.length) el(fenced ? 'pre' : 'div', lines.join('\n'), box, 'prose');
    lines = [];
  }
  for (const line of text.split('\n')) {
    if (line.startsWith('```')) { flush(); fenced = !fenced; continue; }
    const heading = !fenced && /^(#{1,6})\s+(.+)$/.exec(line);
    if (heading) { flush(); el('h' + Math.min(heading[1].length + 1, 6), heading[2], box); }
    else lines.push(line);
  }
  flush();
}
function section(parent, title, text, json = false) {
  const box = el('section', undefined, parent);
  el('h3', title, box);
  if (json) {
    try { el('pre', JSON.stringify(JSON.parse(text), null, 2), box); }
    catch (e) { throw new Error('Invalid published JSON: ' + title); }
  } else prose(text, box);
}
function detail(parent, title, text, json = false) {
  const d = el('details', undefined, parent);
  el('summary', title, d);
  if (json) el('pre', JSON.stringify(text, null, 2), d);
  else prose(text, d);
}
function fragments(items) { return (items || []).map(x => x.text || '').join('\n\n'); }
function label(node) {
  return [node.id, node.kind, node.number, node.title,
          (node.labels || []).join(', ')].filter(Boolean).join(' · ');
}
function nodeButton(parent, paper, id, text) {
  const b = el('button', text, parent, 'node-link');
  b.type = 'button'; b.dataset.node = id; b.dataset.paper = paper.id;
  b.setAttribute('role', 'link');
  b.addEventListener('click', () => showNode(paper, id));
  return b;
}
function showNode(paper, id) {
  const node = paper.nodes[id];
  if (!node) throw new Error('Missing dependency node: ' + id);
  const article = document.getElementById('node-content');
  article.replaceChildren(); article.dataset.node = id;
  document.querySelectorAll('aside [data-node]').forEach(b =>
    b.setAttribute('aria-current', String(b.dataset.node === id)));
  el('h2', label(node), article);
  el('p', 'Proof status: ' + (node.proof_status || 'not recorded'), article, 'meta');
  section(article, 'Statement', fragments(node.statement) || 'No statement text recorded.');
  section(article, 'Paper proof', fragments(node.proof) || 'No attached proof in the shipped graph.');
  const deps = el('section', undefined, article);
  el('h3', 'Dependencies', deps);
  const targets = [...new Set((node.dependencies || []).map(d => d.target))];
  if (!targets.length) el('p', 'No dependencies recorded.', deps, 'empty');
  for (const target of targets) nodeButton(deps, paper, target, label(paper.nodes[target]));
  if (paper.packets[id]) {
    detail(article, 'Packet summary', paper.packets[id].summary, true);
    detail(article, 'Dependency packet (paper excerpts)', paper.packets[id].text);
  }
  detail(article, 'Node metadata and source spans', node, true);
  typeset(article);
}
function showPaper(paper) {
  el('h2', paper.title, content);
  el('p', paper.authors + ' · arXiv:' + paper.id + ' · ' + paper.license, content, 'meta');
  el('p', paper.url + ' · Excerpts extracted and laid out' + (paper.id.startsWith('2610.41985') ? '; acknowledgments section removed.' : '.'), content, 'meta');
  detail(content, 'Decomposition summary', paper.summary, true);
  const layout = el('div', undefined, content, 'layout');
  const aside = el('aside', undefined, layout); aside.setAttribute('aria-label', 'Results and dependency nodes');
  const results = new Set(paper.results.map(r => r.node));
  el('h3', 'Results (' + results.size + ')', aside);
  for (const id of results) nodeButton(aside, paper, id, label(paper.nodes[id]));
  el('h3', 'Other graph nodes', aside);
  for (const [id, node] of Object.entries(paper.nodes)) {
    if (!results.has(id)) nodeButton(aside, paper, id, label(node));
  }
  const article = el('article', undefined, layout); article.id = 'node-content';
  article.setAttribute('aria-live', 'polite');
  showNode(paper, paper.results[0].node);
}
function showProblem(problem) {
  const article = el('article', undefined, content);
  el('h2', problem.id.replaceAll('-', ' '), article);
  const names = [
    ['task.md', 'Original statement'], ['task_revised.md', 'Revised statement'],
    ['human_proof.md', 'Paper proof'], ['reference.md', 'Reference proof'],
    ['additions.md', 'Changes and additions'], ['repair.json', 'Repair record'],
    ['verdicts.json', 'Checker verdicts and judge verdict'],
    ['packet.md', 'Dependency packet'], ['SOURCE.md', 'Attribution, license and run provenance']
  ];
  for (const [name, title] of names) {
    if (problem.files[name]) section(article, title, problem.files[name], name.endsWith('.json'));
    else if (name === 'repair.json') section(article, title, 'No repair round: accepted on the first draft.');
  }
}
function select(index) {
  const item = bundle.items[index];
  content.replaceChildren(); content.dataset.selected = item.id;
  [...tabs.children].forEach((b, i) => {
    b.setAttribute('aria-selected', String(i === index)); b.tabIndex = i === index ? 0 : -1;
  });
  if (bundle.kind === 'papers') showPaper(item); else showProblem(item);
  typeset(content);
}
bundle.items.forEach((item, index) => {
  const b = el('button', item.title || item.id, tabs);
  b.type = 'button'; b.setAttribute('role', 'tab'); b.dataset.index = index;
  b.id = 'tab-' + index; b.setAttribute('aria-controls', 'content');
  b.addEventListener('click', () => select(index));
  b.addEventListener('keydown', e => {
    let next;
    if (e.key === 'ArrowRight') next = (index + 1) % bundle.items.length;
    if (e.key === 'ArrowLeft') next = (index + bundle.items.length - 1) % bundle.items.length;
    if (e.key === 'Home') next = 0;
    if (e.key === 'End') next = bundle.items.length - 1;
    if (next !== undefined) { e.preventDefault(); select(next); tabs.children[next].focus(); }
  });
});
select(0);
document.getElementById('status').textContent = bundle.items.length + ' ' + bundle.kind + ' loaded. All controls stay in this page.';
document.documentElement.dataset.ready = 'true';
"""


def build(kind, items):
    math_css, math_scripts = math_assets()
    data = dict(kind=kind, items=items)
    # Prevent data from closing its script element, even if a paper contains HTML.
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    title = 'First Proof · ' + kind.title()
    notice = (ROOT / 'NOTICE').read_text()
    from html import escape
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; font-src data:; connect-src 'none'; base-uri 'none'; form-action 'none'">
<title>{title}</title><style>{math_css}\n{STYLE}</style></head>
<body><header><h1>{title}</h1>
<p class="hint">Offline edition. Mathematics is typeset with bundled KaTeX. Unsupported formulas appear in red.</p>
<p id="status" role="status">Loading embedded data…</p>
<nav id="tabs" class="tabs" role="tablist" aria-label="Choose a {kind[:-1]}"></nav></header>
<main id="content" role="tabpanel"></main>
<footer><details><summary>Licenses and attribution</summary><pre>{escape(notice)}</pre>
<p>Viewer code: AGPL-3.0. Generated outputs and documentation: CC-BY-SA-4.0.
Paper excerpts: their authors' CC BY licenses, as attributed above. KaTeX 0.16.22: MIT.</p>
<details><summary>KaTeX license</summary><pre>{escape((KATEX / 'LICENSE').read_text())}</pre></details>
</details></footer>
<script id="data" type="application/json">{payload}</script>
<script>{math_scripts[0]}</script>
<script>{math_scripts[1]}</script>
<script>{SCRIPT}</script></body></html>
'''


def main():
    outputs = {'papers': build('papers', papers()), 'problems': build('problems', problems())}
    total = sum(len(text.encode()) for text in outputs.values())
    if total > 25_000_000:
        raise ValueError(f'HTML exceeds the 25 MB combined budget: {total} bytes')
    for kind, text in outputs.items():
        path = HERE / f'{kind}.html'
        path.write_text(text)
        print(f'{path.name}: {path.stat().st_size:,} bytes')
    print(f'Combined: {total:,} bytes; KaTeX 0.16.22 with embedded WOFF2 fonts.')


if __name__ == '__main__':
    main()
