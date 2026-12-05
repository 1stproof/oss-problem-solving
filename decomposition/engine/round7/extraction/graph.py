"""Source-backed reference/definition graph and complete recursive packets.

Cached definition links are evidence, not fresh semantic judgments. Literal lexical
matches supplement them; missing or ambiguous providers stay explicit.
"""
import collections
from bisect import bisect_left, bisect_right
import re
import sys
from pathlib import Path
from source import Source, argument, digest, mask, normalized_label, title_kind
import defterms
import eqnum
from named_citations import CITE, attached_citations
from prose_hypotheses import Hypotheses, requests as hypothesis_requests
from statement_spans import ENVIRONMENT, adjacent_chains, boundary_issues

RESULTS = {'theorem', 'lemma', 'proposition', 'corollary', 'claim', 'fact', 'observation'}
DECOMPOSER_VERSION = 'v2.2'
ALIASES = dict(thm='theorem', lem='lemma', lmm='lemma', prop='proposition', cor='corollary', defn='definition', defi='definition', df='definition', rem='remark', obs='observation', eq='equation', algorithmic='algorithm')
KINDS = RESULTS | {'definition', 'notation', 'convention', 'equation', 'algorithm', 'figure', 'table', 'remark', 'example', 'conjecture'}
REF = re.compile(r'\\(?:[cC]ref|[cC]refrange|[cC]pageref|[aA]utoref|[vV]ref|[eE]qref|ref|pageref|nameref)\*?\s*\{([^{}]+)\}')
NAMED = re.compile(r'(?<!\\)\b(Theorem|Thm\.?|Lemma|Lem\.?|Proposition|Prop\.?|Corollary|Cor\.?|Definition|Def\.?|Notation|Algorithm|Equation|Figure|Fig\.?|Table|Claim|Observation|Section|Appendix)\s*[~\s]+(?:\$|\\\()?([A-Za-z][\w:-]*|\d+(?:\.\d+)*(?:[a-z])?)\b', re.I)
PROOF_QUALIFIER = re.compile(r'[\s~]+in[\s~]+the[\s~]+proof[\s~]+of\b[\s~]*', re.I)
PROOF_RESULT = re.compile(r'(Lemma|Theorem|Proposition|Corollary)[\s~]+', re.I)


# Edges kept in the graph (target, evidence, original method in 'citation_method') that do not
# use the target's content: dependency traversal (closure, packets, cycle counts) skips them.
NON_DEPENDENCY_METHODS = frozenset({'proof-hint', 'forward-mention', 'hypothesis-reference', 'shared-proof-reference',
                                    'see-also-reference', 'reduction-reference'})
CONTEXT_LINK_METHODS = frozenset({'enclosing-statement', 'prose-hypotheses', 'cyclic-reference'})
NEW_REFERENCE_METHODS = {'proof-local-claim-scope', 'theorem-item', 'literal-restatement', 'assumption-label'}
ASSUMPTION_KINDS = {'hypothesis', 'assumption'}


def is_dependency(edge):
    """The one predicate for dependency traversal. An edge is not a dependency when its method is a
    non-dependency citation kind, or when it is marked as explanatory context ('explanatory_context':
    a later definition that explains a term the result itself supplies)."""
    method = edge.get('method')
    return method not in NON_DEPENDENCY_METHODS and method not in CONTEXT_LINK_METHODS and not edge.get('explanatory_context')


def dependency_validation_errors(nodes):
    """The v2.2 graph invariant over serialized nodes ({id: node}). Returns validation errors, empty when clean:
    'self-dependency' for any edge (in 'dependencies' or 'context_links') from a node to itself, which is never
    legitimate since a result cannot cite itself in its own proof; 'dependency-cycle' for each strongly connected
    set of two or more nodes under is_dependency edges, which the closure keeps but a reader must see."""
    errors = []
    for ident in sorted(nodes):
        node = nodes[ident]
        for field in ('dependencies', 'context_links'):
            for edge in node.get(field) or ():
                if edge.get('target') == ident:
                    errors.append(dict(error='self-dependency', node=ident, field=field, method=edge.get('method')))
    successors = {ident: sorted({e['target'] for e in nodes[ident].get('dependencies') or ()
                                 if is_dependency(e) and e.get('target') in nodes and e['target'] != ident})
                  for ident in nodes}
    index, low, onstack, stack, counter = {}, {}, set(), [], 0
    for root in sorted(nodes):
        if root in index:
            continue
        index[root] = low[root] = counter; counter += 1; stack.append(root); onstack.add(root)
        work = [(root, iter(successors[root]))]
        while work:
            v, it = work[-1]
            for w in it:
                if w not in index:
                    index[w] = low[w] = counter; counter += 1; stack.append(w); onstack.add(w)
                    work.append((w, iter(successors[w])))
                    break
                if w in onstack:
                    low[v] = min(low[v], index[w])
            else:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[v])
                if low[v] == index[v]:
                    component = []
                    while True:
                        w = stack.pop(); onstack.discard(w); component.append(w)
                        if w == v:
                            break
                    if len(component) > 1:
                        errors.append(dict(error='dependency-cycle', nodes=sorted(component)))
    return errors


def require_no_self_dependency(nodes, paper=''):
    """Raise on a self-dependency; return the remaining validation errors (dependency cycles) for the graph record."""
    errors = dependency_validation_errors(nodes)
    selfs = [e for e in errors if e['error'] == 'self-dependency']
    if selfs:
        raise ValueError('%s: a node cites itself: %s' % (paper, selfs[:5]))
    return errors

def merge(ranges):
    out = []
    for a, b in sorted(set(ranges)):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(b, out[-1][1]))
        else:
            out.append((a, b))
    return out


def reference_keys(match, text):
    head = match.group().split('{', 1)[0].strip().rstrip('*').lower()
    if head in (r'\cref', r'\cpageref'):
        return [(key.strip(), match.end()) for key in match[1].split(',') if key.strip()]
    if head == r'\crefrange':
        second, end = argument(text, match.end())
        if second is not None:
            return [(match[1], end), (second, end)]
    return [(match[1], match.end())]


class Graph:
    def __init__(self, doc):
        self.doc = doc
        self.source = Source(doc['files'], doc.get('main_file') or next(iter(doc['files'])), doc.get('assets'))
        self.nodes = {}
        self.edges = collections.defaultdict(list)
        self.unresolved = collections.defaultdict(list)
        self.external = collections.defaultdict(list)
        self.definition_gaps = collections.defaultdict(list)
        self.templates = collections.defaultdict(list)
        self.external_named = collections.defaultdict(list)
        self.old = {n['id']: n for n in doc['nodes']}
        self.oldranges = {n['id']: merge(r for s in n.get('spans', []) for r in self.source.ranges(s)) for n in doc['nodes']}
        self.proof_owner = {n['id']: n['proof_of'] for n in doc['nodes'] if n['kind'] == 'proof' and n.get('proof_of')}
        self.discarded = None
        self.invocations = None
        self.macro_headings = []
        self.inventory()
        self.join_display_continuations()
        self.attach_proofs()
        self.check_statement_boundaries()
        self.add_proof_context()
        self.labels = collections.defaultdict(set)
        self.names = collections.defaultdict(set)
        self.index_labels()
        self.index_restatements()
        self.definitions()
        self.definition_context()
        # Materialize all source-backed providers before scanning, so closure is
        # a true fixed point even when a provider is an unlabelled context node.
        for old in doc['nodes']:
            for e in old.get('dependencies', []):
                if e.get('relation') == 'scope' or e.get('definition'):
                    continue
                target = self.proof_owner.get(e.get('target')) or e.get('target')
                if target not in self.nodes and target in self.old and self.oldranges[target]:
                    provider = self.old[target]
                    self.add(target, provider['kind'], self.oldranges[target], origin='cached-dependency-context')
        self.scan_all()
        # A provider the result reaches by a real citation or a use is not repeated in the in-scope layer.
        for owner, edges in self.edges.items():
            other = {e['target'] for e in edges if e.get('layer') != 'definition-in-scope'}
            edges[:] = [e for e in edges if e.get('layer') != 'definition-in-scope' or e['target'] not in other]
        self.mark_explanatory_definitions()
        self.guard_new_reference_cycles()
        self.add_prose_hypotheses()
        self.add_enclosing_statements()
        for ident in sorted(self.nodes):
            if 'untypeset' not in self.nodes[ident] and self.hidden(ident):
                self.nodes[ident]['untypeset'] = 'inside the argument of a macro whose body discards it'

    def mark_explanatory_definitions(self):
        """A later definition credited to a result by use, which itself reaches that result by dependency
        edges ('A widget is admissible if it is supplied by Theorem X'), explains a term the result supplies;
        it is not a prerequisite. The edge is kept and marked explanatory_context, so is_dependency skips it.
        Results and edges in id order; each check sees the marks already made."""
        def reaches(start, goal):
            seen, todo = {start}, [start]
            while todo:
                v = todo.pop()
                for e in self.edges[v]:
                    w = e['target']
                    # Only content evidence counts: section membership and positional (in-scope) definition
                    # or assumption edges say where text sits, not that the definition uses the result.
                    if not is_dependency(e) or w in seen or e.get('method') == 'section-contents' \
                            or e.get('layer') == 'definition-in-scope':
                        continue
                    if w == goal:
                        return True
                    seen.add(w); todo.append(w)
            return False
        for owner in sorted(self.edges):
            if owner not in self.nodes or self.nodes[owner]['kind'] not in RESULTS:
                continue
            for e in self.edges[owner]:
                if e.get('layer') == 'definition-use' and e.get('provider_position') == 'later' and is_dependency(e) \
                        and reaches(e['target'], owner):
                    e['explanatory_context'] = True
                    e['explanatory_reason'] = 'later definition depends on this result'

    def add(self, ident, kind, ranges, **extra):
        n = dict(id=ident, kind=kind, ranges=merge(ranges), proof_ranges=[], labels=[], **extra)
        self.nodes[ident] = n
        return n

    def inventory(self):
        src = self.source.clean
        envkind = {x: x for x in KINDS} | ALIASES
        self.assumption_envs = {kind: kind for kind in ASSUMPTION_KINDS}
        declarations = {}
        proof_envs = {'proof','pf'}
        main_options = re.search(r'\\documentclass\s*\[([^]]+)\]',src)
        class_options = set(main_options[1].split(',')) if main_options else set()
        for m in re.finditer(r'\\(?:newtheorem|spnewtheorem|spn@wtheorem)(?P<star>\*)?\s*\{(?P<env>[^}]+)\}(?:\s*\[(?P<shared>[^]]+)\])?\s*\{(?P<title>[^}]+)\}(?:\s*\[(?P<within>[^]]+)\])?', src):
            title = m['title'].lower()
            kind = title_kind(m['title'], KINDS)
            if not kind and title.strip() in ASSUMPTION_KINDS:
                self.assumption_envs[m['env']] = title.strip()
            else:
                self.assumption_envs.pop(m['env'], None)
            if title.strip().endswith('proof'):
                kind = 'proof'
                proof_envs.add(m['env'])
            if kind:
                envkind[m['env']] = kind
                shared = m['shared']; within_counter = m['within']
                # Springer defines this local declaration wrapper in llncs.cls;
                # its default counters are separate, with explicit class options.
                if m.group().startswith(r'\spn@wtheorem'):
                    shared = 'theorem' if 'envcountsame' in class_options else None
                    within_counter = 'section' if 'envcountsect' in class_options else None
                declarations[m['env']] = dict(counter=shared or m['env'], within=within_counter, star=bool(m['star']), title=m['title'])
        self.envkind = envkind
        # Import stable upstream identities; structural views are absorbed by owners.
        for ident, old in self.old.items():
            if old['kind'] in KINDS | {'item'} and self.oldranges[ident]:
                self.add(ident, old['kind'], self.oldranges[ident], origin='cached-source-node', excluded=bool(old.get('excluded')))
        units = []
        self.proof_units = []
        # Literal zero-argument begin/end wrappers are structural tokens at
        # invocation sites only. Their declarations are never environments.
        macro_ranges = []
        wrappers = {}
        for decl in re.finditer(r'\\(?:newcommand|renewcommand|providecommand|DeclareRobustCommand)\*?\s*(?:\{\s*(\\[A-Za-z@]+)\s*\}|(\\[A-Za-z@]+))|\\(?:gdef|edef|xdef|def)\s*(\\[A-Za-z@]+)', src):
            name = next(g for g in decl.groups() if g)
            at = decl.end()
            parameterized = False
            for _ in range(2):
                opt,end = argument(src,at,'[',']')
                if opt is not None:
                    parameterized = True
                    at = end
            if decl[3]:
                brace = src.find('{',at)
                if brace < 0:
                    continue
                parameterized = bool(src[at:brace].strip())
                at = brace
            body, end = argument(src, at)
            if body is not None:
                macro_ranges.append((decl.start(), end))
                token = re.fullmatch(r'\\(begin|end)\s*\{([^}]+)\}', body.strip())
                if token and not parameterized:
                    wrappers[name] = (token[1], token[2])
        self.wrapper_declarations = macro_ranges
        # Display templates in any macro or environment definition are not displays.
        self.eq_defs = eqnum.definition_ranges(src)
        self.eq_inside = eqnum.Inside([r for d in self.eq_defs for r in d[3]] + [(d[0], d[1]) for d in self.eq_defs])
        self.eq_displays = eqnum.displays(src, self.eq_inside, self.eq_defs)
        events = []
        for m in re.finditer(r'\\(begin|end)\s*\{([^}]+)\}', src):
            if m[2].strip() in eqnum.DISPLAY and self.eq_inside(m.start()):
                continue
            if not any(a <= m.start() < b for a,b in macro_ranges):
                events.append((m.start(),m.end(),m[1],m[2]))
        for m in re.finditer(r'\\[A-Za-z@]+', src):
            if m.group() in wrappers and not any(a <= m.start() < b for a,b in macro_ranges):
                typ,env = wrappers[m.group()]
                events.append((m.start(),m.end(),typ,env))
        stack = []
        for start, stop, typ, env in sorted(events):
            if typ == 'begin':
                stack.append((env, start, stop))
            else:
                ix = next((i for i in range(len(stack)-1, -1, -1) if stack[i][0] == env), None)
                if ix is None:
                    continue
                name, a, body = stack.pop(ix)
                kind = 'proof' if name in proof_envs else envkind.get(name.rstrip('*'))
                if kind == 'proof':
                    self.proof_units.append((a,stop,name,body))
                elif kind:
                    units.append((a, stop, kind, name, body))
        # Every display LaTeX typesets is an equation unit, including wrapper
        # invocations (\\bea ... \\eea) and user environments wrapping a display.
        for d in self.eq_displays:
            units.append((d['start'], d['end'], 'equation', d['written'], d['body'][0]))
        # The original literal scanner is disabled: wrapper declarations must
        # not create phantom results. Keep source coordinates unchanged.
        # Papers also draw figures directly in center environments, with a
        # printed 'Figure 2:' caption rather than a figure float.
        center_stack = []; centers = []
        for marker in re.finditer(r'\\(begin|end)\s*\{center\}',src):
            if marker[1] == 'begin':
                center_stack.append(marker.start())
            elif center_stack:
                centers.append((center_stack.pop(),marker.end()))
        drawing_stack = []
        for m in re.finditer(r'\\(begin|end)\s*\{(tikzpicture|picture|pspicture|asy)\}',src):
            if m[1] == 'begin':
                drawing_stack.append((m[2],m.start()))
            elif drawing_stack:
                env,a = drawing_stack.pop()
                b = m.end()
                if not any(kind == 'figure' and x <= a < b <= y for x,y,kind,_,_ in units):
                    parents = [(x,y) for x,y in centers if x <= a < b <= y]
                    if parents:
                        a,b = min(parents,key=lambda r:r[1]-r[0])
                    caption = re.search(r'Figure\s+(\d+)\s*[:.]\s*([^\n]*)',src[b:b+400])
                    if caption:
                        b += caption.end()
                    units.append((a,b,'figure',env,a))
        # Cached preamble placeholders can be recovered only when the source
        # supplies one unambiguous actual result of the same kind. Keep a receipt.
        for ident,n in list(self.nodes.items()):
            if n['kind'] in RESULTS and all(any(x <= a < y for x,y in macro_ranges) for a,b in n['ranges']):
                candidates = [(a,b,k,e,body) for a,b,k,e,body in units if k == n['kind']]
                if len(candidates) == 1:
                    a,b,k,e,body = candidates[0]
                    n['extraction_repair'] = dict(reason='cached result was inside macro declaration', original_ranges=n['ranges'])
                    n['ranges'] = [(a,b)]
                else:
                    n['extraction_issue'] = 'macro-declaration placeholder; no unique actual result'
        self.units = sorted({(a,b,k):(a,b,k,e,body) for a,b,k,e,body in units}.values())
        self.unit_nodes = {}
        self.cited_titles = []
        for a, b, kind, env, body in self.units:
            candidates = [n for n in self.nodes.values() if n['kind'] == kind and any(x <= a < y or a <= x < b for x, y in n['ranges'])]
            n = min(candidates, key=lambda n: min(abs(a-x) for x, y in n['ranges'])) if candidates else self.add('src-'+digest(str((a, b, kind)))[:16], kind, [(a, b)], origin='expanded-environment')
            # Full balanced environment supersedes an incomplete per-file extent.
            n['ranges'] = merge(n['ranges']+[(a, b)])
            n['environment'] = env
            self.unit_nodes[a] = n['id']
            opt, opt_end = argument(src, body, '[', ']')
            if opt and CITE.search(opt):
                self.cited_titles.append((body, opt_end))
            if opt and not (kind == 'equation' and env not in envkind and env.rstrip('*') not in envkind):
                n['title'] = opt
            if kind == 'figure':
                n['captions'] = []
                for m in re.finditer(r'\\(caption|subcaption|subfloat)\b\*?', src[a:b]):
                    at = a+m.end()
                    optional, opt_end = argument(src,at,'[',']')
                    if m[1] == 'subfloat':
                        if optional is None:
                            continue
                        caption_text, caption_end = optional,opt_end
                        second, second_end = argument(src,opt_end,'[',']')
                        if second is not None:
                            caption_text,caption_end = second,second_end
                    else:
                        if optional is not None:
                            at = opt_end
                        caption_text,caption_end = argument(src,at)
                    if caption_text:
                        begin = caption_end-1-len(caption_text)
                        n['captions'].append(self.source.part(begin,caption_end-1))
                n['assets'] = []
                prefixes = [x for match in re.finditer(r'\\graphicspath\s*\{((?:\s*\{[^}]*\})+)\s*\}',src) for x in re.findall(r'\{([^}]+)\}',match[1])]
                for m in re.finditer(r'\\(?:includegraphics|epsfig|psfig)\*?(?:\s*\[[^]]*\])?\s*\{([^}]+)\}', src[a:b]):
                    loc = self.source.spans(a+m.start(), a+m.end())
                    target = m[1]
                    file_match = re.search(r'file\s*=\s*([^,}]+)',target)
                    if file_match:
                        target = file_match[1]
                    asset = self.source.resolve_asset(loc[0]['file'],target,prefixes)
                    n['assets'].append(dict(**(asset or dict(reference=target,availability='unavailable')), spans=loc))
                printed = re.search(r'Figure\s+(\d+)\s*[:.]\s*([^\n]*)',src[a:b])
                if printed:
                    n['captions'].append(self.source.part(a+printed.start(),a+printed.end()))
                if any(r'\begin{'+name+'}' in src[a:b] for name in ('tikzpicture','picture','pspicture','asy')):
                    n['assets'].append(dict(reference='inline drawing source', spans=self.source.spans(a, b), availability='source-in-packet'))
        # Number ordinary theorem counters in inclusion order; explicit aux labels win.
        counters = collections.Counter()
        appendix_mode = False
        formats = {}
        for m in re.finditer(r'\\renewcommand\s*\{\\the([A-Za-z@]+)\}',src):
            body, end = argument(src,m.end())
            if body is not None:
                formats[m[1]] = body
        def render(counter, default):
            template = formats.get(counter)
            if template is None:
                return default
            def token(m):
                value = counters[m[2]]
                if m[1] == 'arabic':
                    return str(value)
                if m[1] in ('Alph','alph') and 1 <= value <= 26:
                    return chr((65 if m[1] == 'Alph' else 97)+value-1)
                return m.group()
            result = re.sub(r'\\(arabic|Alph|alph)\s*\{([^}]+)\}',token,template)
            result = result.replace(r'\thesection',chr(64+counters['section']) if appendix_mode and 1 <= counters['section'] <= 26 else str(counters['section']))
            return result if '\\' not in result and '#' not in result else default
        within = {d['counter']: d['within'] for d in declarations.values() if d['within']}
        for m in re.finditer(r'\\(?:numberwithin|counterwithin)\s*\{([^}]+)\}\s*\{([^}]+)\}', src):
            within[m[1]] = m[2]
        sections = list(re.finditer(r'\\(section|subsection|subsubsection|chapter)\*?\s*\{', src))
        sets = list(re.finditer(r'\\(setcounter|addtocounter|stepcounter|refstepcounter)\s*\{([^}]+)\}(?:\s*\{(-?\d+)\})?', src))
        events = [(m.start(), 'section', m) for m in sections] + [(m.start(), 'counter', m) for m in sets] + [(m.start(),'appendix',m) for m in re.finditer(r'\\appendix\b',src) if not re.search(r'\\(?:newcommand|renewcommand|providecommand|def|let)\s*\{?\s*$',src[max(0,m.start()-80):m.start()])] + [(a, 'env', (a,b,k,e,body)) for a,b,k,e,body in self.units]
        for at, typ, event in sorted(events, key=lambda x: x[0]):
            if typ == 'appendix':
                appendix_mode = True
                counters['section'] = counters['subsection'] = counters['subsubsection'] = 0
            elif typ == 'counter':
                counters[event[2]] = int(event[3] or 0) if event[1] == 'setcounter' else counters[event[2]]+int(event[3] or 1)
                for child,parent in within.items():
                    if parent == event[2]:
                        counters[child] = 0
            elif typ == 'section':
                name = event[1]
                title, end = argument(src, event.end()-1)
                if '*' not in event.group():
                    counters[name] += 1
                    reset = {key for key, parent in within.items() if parent == name}
                    if name == 'section':
                        reset |= {'subsection', 'subsubsection'}
                    if name == 'subsection':
                        reset.add('subsubsection')
                    for key in reset:
                        counters[key] = 0
                # Navigation to a section supplies its full source body.
                level = {'chapter':0, 'section':1, 'subsection':2, 'subsubsection':3}[name]
                stop = next((x.start() for x in sections if x.start() > at and {'chapter':0, 'section':1, 'subsection':2, 'subsubsection':3}[x[1]] <= level), len(src))
                number = chr(64+counters[name]) if appendix_mode and name == 'section' and 1 <= counters[name] <= 26 else str(counters[name])
                if name == 'subsection':
                    number = str(counters['section'])+'.'+number
                elif name == 'subsubsection':
                    number = str(counters['section'])+'.'+str(counters['subsection'])+'.'+number
                n = self.add('section-'+str(at), 'section', [(at, stop)], title=title or '', number=number)
                n['section_level'] = level
            else:
                a,b,kind,env,body = event
                n = self.nodes[self.unit_nodes[a]]
                decl = declarations.get(env)
                if decl and not decl['star']:
                    counter = decl['counter']
                    counters[counter] += 1
                    parent = within.get(counter)
                    prefix = ''
                    if parent == 'subsection':
                        prefix = str(counters['section'])+'.'+str(counters['subsection'])+'.'
                    elif parent:
                        prefix = (chr(64+counters[parent]) if appendix_mode and parent == 'section' and 1 <= counters[parent] <= 26 else str(counters[parent]))+'.'
                    n['number'] = render(counter,prefix+str(counters[counter]))
                    n['number_evidence'] = 'literal-newtheorem-counter'
                elif not decl and kind in {'algorithm','figure','table'} and not env.endswith('*'):
                    counters[kind] += 1
                    n['number'] = render(kind,str(counters[kind]))
                    n['number_evidence'] = 'literal-environment-counter'
                    caption = re.search(r'Figure\s+(\d+)\s*[:.]',src[a:b])
                    if kind == 'figure' and caption:
                        n['number'] = caption[1]
                elif decl:
                    m = re.search(r'\b([A-Z]|\d+(?:\.\d+)*)$', decl['title'])
                    if m:
                        n['number'] = m[1]
                if self.old.get(n['id'], {}).get('number'):
                    n['number'] = str(self.old[n['id']]['number'])
        self.number_equations(declarations)
        # Section numbers as the same replay prints them: user sectioning macros, \appendix,
        # \thesection formats. A starred heading prints no number. A heading written inside a
        # macro or class definition is a template, not a heading of this paper: the heading is
        # where the macro is used (\bhag{Title}), or the environment form \begin{section}{Title}.
        levels = {'chapter': 0, 'section': 1, 'subsection': 2, 'subsubsection': 3}
        printed = {at: v for at, v in self.printed_sections.items() if v[0] in levels}
        literal = {int(n['id'][len('section-'):]): n for n in self.nodes.values() if n['kind'] == 'section' and n['id'].startswith('section-')}
        for at, n in sorted(literal.items()):
            if self.eq_inside(at) and at not in printed:
                del self.nodes[n['id']]
        heads = sorted([(at, levels[name]) for at, (name, number) in printed.items()]
                       + [(at, n['section_level']) for at, n in literal.items() if n['id'] in self.nodes and at not in printed])
        for at, (name, number) in sorted(printed.items()):
            n = literal.get(at)
            if n is None:
                level = levels[name]
                token = re.match(r'\\begin\s*\{[^{}]*\}|\\[A-Za-z@]+\*?', src[at:])
                pos = at + token.end() if token else at
                short, after = argument(src, pos, '[', ']')
                title, title_end = argument(src, after if short is not None else pos)
                if title is None:
                    title, title_end = short, after
                stop = next((x for x, lv in heads if x > at and lv <= level), len(src))
                n = self.add('section-' + str(at), 'section', [(at, stop)], title=title or '', origin='sectioning-command-use')
                n['section_level'] = level
                # Headings written through a macro join the one inventory (proof bounds, definition scope).
                self.macro_headings.append(dict(start=at, end=title_end, level=level, command=name, title=title or ''))
            if number == '':
                n.pop('number', None)     # below secnumdepth: LaTeX prints no number
            elif number is None:
                n.pop('number', None)
                n['number_unknown'] = 'the section number format uses a construction this parser does not evaluate'
            else:
                n['number'] = number
        for at, n in literal.items():
            if at not in printed and n['id'] in self.nodes and re.match(r'\\[A-Za-z]+\*', src[at:at + 20]):
                n.pop('number', None)
        # Every section's extent from the one inventory: it runs to the next heading of the same or a
        # higher level, literal or written through a macro.
        for at, n in literal.items():
            if n['id'] in self.nodes and n.get('section_level') is not None:
                stop = next((x for x, lv in heads if x > at and lv <= n['section_level']), None)
                if stop is not None and n['ranges'] and n['ranges'][-1][1] > stop:
                    n['ranges'] = merge([(a, min(b, stop)) for a, b in n['ranges'] if a < stop])
        # Styled inline claims with explicit proof headers and QEDs are source
        # results too, even without a theorem environment.
        headers = list(re.finditer(r'\\(?:emph|textbf|textit)\s*\{Claim\s+(\d+)\s*:\}',src))
        for header in headers:
            a = header.start()
            proof_header = re.search(r'\\(?:emph|textbf|textit)\s*\{Proof of Claim\s+'+re.escape(header[1])+r'\s*:\}',src[header.end():])
            next_header = next((h.start() for h in headers if h.start() > a),len(src))
            if proof_header is None:
                continue
            proof_start = header.end()+proof_header.start()
            if proof_start >= next_header:
                continue
            qed = re.search(r'\\hfill\s*\$?\\(?:diamond|square|Box|qed)(?:\$)?',src[proof_start:next_header])
            if qed is None:
                continue
            end = proof_start+qed.end()
            n = self.add('prose-claim-'+str(a),'claim',[(a,proof_start)],number=header[1],origin='styled-claim-with-explicit-proof-and-qed')
            n['proof_ranges'] = [(proof_start,end)]
        self.declarations = declarations

    def number_equations(self, declarations):
        """Equation numbers as LaTeX prints them (eqnum.py); unknown stays unknown."""
        src = self.source.clean
        steps = []
        for a, b, kind, env, body in self.units:
            decl = declarations.get(env)
            if decl and not decl['star']:
                steps.append((a, decl['counter']))
        cls = re.search(r'\\documentclass\s*(?:\[[^\]]*\])?\s*\{([^{}]+)\}', src)
        # A missing paper file could number equations; a standard TeX macro file cannot.
        system = {'xy', 'xypic', 'epsf', 'epsfig', 'psfig', 'amssym', 'amssym.def', 'amssym.tex', 'mssymb', 'pictex', 'prepictex', 'postpictex',
                  'texdraw', 'diagrams', 'pstricks', 'picins', 'mathtime', 'harvmac', 'tcilatex', 'amstex', 'eplain', 'xy.tex', 'epsf.tex'}
        missing = [x['expanded_start'] for x in self.source.issues if x['kind'] == 'missing_include' and Path(x.get('target', '')).suffix.lower() in ('', '.tex', '.ltx')
                   and x.get('target', '').strip().lower() not in system]
        printed_results, printed_sections = {}, {}
        found, self.equation_labels = eqnum.simulate(src, steps, cls[1].strip() if cls else '', missing, (self.eq_defs, self.eq_inside, self.eq_displays),
                                                    {d['counter']: d['within'] for d in declarations.values() if d['within']},
                                                    printed_results, printed_sections)
        self.printed_sections = printed_sections
        # Theorem-like results print \the<counter> as the same counter replay leaves it
        # (shared and section-scoped counters, aliases, \numberwithin, \appendix, sectioning
        # macros, discarded source); unknown stays unknown, with the replay's estimate.
        for at, record in sorted(printed_results.items()):
            if at not in self.unit_nodes:
                continue
            n = self.nodes[self.unit_nodes[at]]
            if self.old.get(n['id'], {}).get('number'):
                continue
            if n.get('number_evidence') != 'literal-newtheorem-counter':
                # An environment the preamble never declares (llncs's class lemma, a \\newenvironment wrapper).
                if n['kind'] == 'equation' or 'number' in n or n.get('number_evidence') or n['environment'] in declarations:
                    continue
                n['number_evidence'] = 'theorem-counter-replay'
            number, reason = record[0], record[1]
            if number is None:
                n.pop('number', None)
                n['number_unknown'] = reason
                if len(record) > 2:
                    n['number_estimate'] = record[2]
            else:
                n['number'] = number
        # A theorem environment written inside a macro or environment definition is a template:
        # it prints its number where the definition is used, not here.
        for a, b, kind, env, body in self.units:
            n = self.nodes[self.unit_nodes[a]]
            if kind != 'equation' and a not in printed_results and self.eq_inside(a) and n.get('number_evidence') == 'literal-newtheorem-counter' \
                    and not self.old.get(n['id'], {}).get('number'):
                n.pop('number', None)
                n['number_unknown'] = 'theorem environment inside a definition; it is numbered where the definition is used'
        by_start = {d['start']: d for d in found}
        for n in self.nodes.values():
            if n['kind'] != 'equation':
                continue
            for key in ('number', 'number_evidence', 'numbers', 'label_numbers', 'number_unknown'):
                n.pop(key, None)
            d = by_start.get(min(a for a, b in n['ranges'])) if n['ranges'] else None
            if d is None:
                continue
            if 'macro_label' in d or d['prefix'].strip() == r'\label':
                n['display_method'] = 'literal-display-macro'
            printed = [r['number'] for r in d['rows'] if r['number'] is not None]
            unknown = [r['reason'] for r in d['rows'] if r.get('evidence') == 'unknown']
            evidence = sorted({r['evidence'] for r in d['rows'] if r['number'] is not None})
            if len(printed) == 1:
                n['number'] = printed[0]
            elif printed:
                n['numbers'] = printed
            if evidence:
                n['number_evidence'] = '+'.join(evidence)
            if unknown:
                n['number_unknown'] = unknown[0]
            # What \ref prints for each label in the display (LaTeX's value, even on a line
            # that prints no number); only when it is not simply the node's own number.
            labelled = {}
            for r in d['rows']:
                for l in r['labels']:
                    labelled.setdefault(l, r.get('label_value') or r['number'])
            if labelled and (set(labelled) != set(n['labels']) or any(v != n.get('number') for v in labelled.values())):
                n['label_numbers'] = labelled
        # Source a macro with an empty body discards (\\ignore{...}) is never typeset: its nodes keep their
        # spans as evidence but print no number, and its labels are never defined (index_labels).
        # Numbering uses the arguments alone; visibility uses the whole invocation, so a paragraph that
        # starts at the \\ignore{ opener and ends at its closing brace is hidden too (its span is kept).
        self.discarded = eqnum.Inside(eqnum.discarded_ranges(src, self.eq_defs, self.eq_inside))
        self.invocations = eqnum.Inside(eqnum.discarded_invocations(src, self.eq_defs, self.eq_inside))
        for n in self.nodes.values():
            if n['ranges'] and self.discarded(min(a for a, b in n['ranges'])):
                for key in ('number', 'numbers', 'label_numbers', 'number_estimate', 'number_evidence', 'number_unknown'):
                    n.pop(key, None)
                n['untypeset'] = 'inside the argument of a macro whose body discards it'

    def join_display_continuations(self):
        src = self.source.clean
        label = eqnum.label_pattern(eqnum.label_commands(src, self.eq_defs))
        for chain in adjacent_chains(src, self.eq_displays, self.eq_inside, label, self.source.text):
            if any(self.discarded(display['start']) for display in chain):
                continue
            anchors = [display for display in chain if any(row['number'] is not None for row in display.get('rows', []))]
            if len(anchors) != 1 or any(label.search(src[slice(*entry['body'])]) or any(row['labels'] for row in entry.get('rows', []))
                                        for entry in chain if entry not in anchors):
                continue
            node = self.nodes[self.unit_nodes[anchors[0]['start']]]
            start, end = chain[0]['start'], chain[-1]['end']
            if not (node.get('number') or node.get('numbers')) or not all(start <= a < b <= end for a, b in node['ranges']):
                continue
            if node['ranges'] != [(start, end)] and not boundary_issues(src[start:end], 'equation'):
                node['extraction_repair'] = dict(method='adjacent-display-continuation', reason='adjacent displays continue a single numbered formula',
                                                 original_spans=[span for a, b in node['ranges'] for span in self.source.spans(a, b)])
                node['ranges'] = [(start, end)]

    def check_statement_boundaries(self):
        for node in self.nodes.values():
            if node['kind'] not in RESULTS | {'equation'} or self.hidden(node['id']):
                continue
            for a, b in node['ranges']:
                for issue in boundary_issues(self.visible(a, b), node['kind']):
                    node.setdefault('statement_diagnostics', []).append(dict(kind=issue, evidence=self.source.spans(a, b)))

    def visible(self, a, b, whole=False):
        """src[a:b] with discarded (untypeset) source blanked, offsets preserved; with whole, the
        discarding invocation's opener and braces are blanked too."""
        text = self.source.clean[a:b]
        d = self.invocations if whole else self.discarded
        if not d or not d.ranges:
            return text
        import bisect
        i = max(0, bisect.bisect_right(d.starts, a) - 1)
        parts = []; at = a
        while i < len(d.ranges) and d.ranges[i][0] < b:
            x, y = max(d.ranges[i][0], a), min(d.ranges[i][1], b)
            if x < y:
                if x > at:
                    parts.append(text[at - a:x - a])
                parts.append(re.sub(r'[^\n]', ' ', text[max(x, at) - a:y - a]))
                at = max(at, y)
            i += 1
        parts.append(text[at - a:])
        return ''.join(parts)

    def hidden(self, ident):
        """A node TeX never typesets: marked untypeset, or every range inside discarded source."""
        n = self.nodes[ident]
        if n.get('untypeset'):
            return True
        key = (ident, tuple(map(tuple, n['ranges'])))
        cache = self.__dict__.setdefault('_hidden', {})
        if key not in cache:
            cache[key] = self._hidden_now(n)
        return cache[key]

    def _hidden_now(self, n):
        # Whole invocations: a paragraph starting at the \\ignore{ opener is as hidden as its argument.
        d = self.invocations
        return bool(d and n['ranges'] and d.ranges) and all(
            not self.visible(a, b, whole=True).strip() for a, b in n['ranges']) and any(d(a) for a, b in n['ranges'])

    def attach_proofs(self):
        for pid, owner in self.proof_owner.items():
            if owner in self.nodes:
                self.nodes[owner]['proof_ranges'] += self.oldranges[pid]
        # Reuse v2 identity rules on the expanded stream, before proof segmentation.
        pipeline = Path(__file__).resolve().parents[2]/'pipeline-v2'
        sys.path.insert(0, str(pipeline))
        from attachments import extract
        virtual = {'files': {'expanded.tex': {'text': self.source.text}}, 'active_files': ['expanded.tex'], 'nodes': []}
        for n in list(self.nodes.values()):
            if n['kind'] in RESULTS:
                labels = sorted(set(lab for a,b in n['ranges'] for lab in re.findall(r'\\label\s*\{([^}]+)\}', self.source.clean[a:b])))
                virtual['nodes'].append(dict(id=n['id'], kind=n['kind'], number=n.get('number'), labels=labels, spans=[dict(file='expanded.tex', start=a, end=b) for a,b in n['ranges']]))
                if n['proof_ranges']:
                    virtual['nodes'].append(dict(id='attached-'+n['id'], kind='proof', proof_of=n['id'], dependencies=[], spans=[dict(file='expanded.tex', start=a, end=b) for a,b in merge(n['proof_ranges'])]))
        found, pending, corrections = extract(virtual)
        self.attachment_pending = pending
        self.attachment_corrections = corrections
        for ident, evidence in found.items():
            n = self.nodes[ident]
            n['proof_ranges'] = merge(n['proof_ranges']+[(x['span']['start'], x['span']['end']) for x in evidence])

        # Explicitly declared Subproof-style environments also supply proofs;
        # their displayed title, not an arbitrary environment spelling, qualifies.
        from attachments import title_targets
        src = self.source.clean
        results = [n for n in self.nodes.values() if n['kind'] in RESULTS]
        for a,b,env,body in self.proof_units:
            header,_ = argument(src,body,'[',']')
            targets = set()
            if header:
                targets,complete = title_targets(header,virtual['nodes'])    # 'X implies Y' -> Y
                if not complete:
                    self.attachment_pending.append(dict(reason='unresolved-declared-proof-title',header=header,span=dict(file='expanded.tex',start=a,end=b)))
                    continue
            else:
                before = [(end,n['id']) for n in results for start,end in n['ranges'] if end <= a and not src[end:a].strip()]
                if before:
                    targets = {max(before)[1]}
            for target in targets:
                if target in self.nodes:
                    self.nodes[target]['proof_ranges'] = merge(self.nodes[target]['proof_ranges']+[(a,b)])
        self.attach_heading_proofs(virtual['nodes'])

    # ---- Proofs that sit under a heading later in the paper ------------------------------------------
    # extract() leaves every heading titled 'Proof of ...' pending ('section scope requires completeness
    # judgment'). The source settles most of them: a heading whose title names only results (by \ref of
    # the result's own label, or by its printed number) and the word proof scopes up to the next heading
    # of the same or higher level. Each attachment is recorded on the result (proof_attachments) with the
    # rule that made it; every heading not attached stays pending with a specific reason.
    HEADING_LEVEL = dict(part=-1, chapter=0, section=1, subsection=2, subsubsection=3, paragraph=4, subparagraph=5)
    RUNIN = 6
    KINDWORD = r'(?:theorems?|thms?\.?|lemmas?|lemmata|lems?\.?|propositions?|props?\.?|corollar(?:y|ies)|cors?\.?|claims?|facts?|observations?|results?)'
    NOT_OWN_ENVS = r'equation|align|alignat|gather|multline|eqnarray|flalign|split|cases|array|enumerate|itemize|description|subequations|dmath|aligned|gathered'

    def own_labels(self, n):
        """Labels of the result itself: inside its range but not inside a display or list in it
        (those name an equation or an item of the result, not the result)."""
        out = []
        for a, b in n['ranges']:
            text = self.source.clean[a:b]
            inner = []
            stack = []
            for m in re.finditer(r'\\(begin|end)\s*\{(' + self.NOT_OWN_ENVS + r')\*?\}|\\\[|\\\]|\$\$', text):
                tok = m.group()
                if tok == r'\[' or (tok == '$$' and not (stack and stack[-1][0] == '$$')):
                    stack.append((tok, m.start()))
                elif tok == r'\]' or tok == '$$':
                    if stack:
                        inner.append((stack.pop()[1], m.end()))
                elif m[1] == 'begin':
                    stack.append((m[2], m.start()))
                else:
                    ix = next((i for i in range(len(stack) - 1, -1, -1) if stack[i][0] == m[2]), None)
                    if ix is not None:
                        inner.append((stack.pop(ix)[1], m.end()))
                        del stack[ix:]
            for m in re.finditer(r'\\label\s*\{([^}]+)\}', text):
                if not any(x <= m.start() < y for x, y in inner):
                    out.append(m[1].strip())
        return out

    def classify_proof_title(self, title, results):
        """-> (status, targets, detail). status: clean | continuation | pending reason string."""
        own, anylab, by_number = self.heading_index
        t = re.sub(r'\\label\s*\{[^}]*\}', ' ', title)
        # 'Proof of the Duality Theorem \\ref{X}': one capitalized name word before the kind word.
        t = re.sub(r'\bthe\s+[A-Z][A-Za-z-]+\s+(?=(?:Theorem|Lemma|Proposition|Corollary)\b)', 'the ', t)
        targets, part_refs, foreign, ambiguous, unmatched = [], [], [], [], []
        def take_ref(m):
            for lab in (x.strip() for x in m.group(1).split(',')):
                if len(own.get(lab, ())) == 1:
                    targets.append(next(iter(own[lab])))
                elif len(own.get(lab, ())) > 1:
                    ambiguous.append(lab)
                elif anylab.get(lab):
                    part_refs.append(lab)
                else:
                    foreign.append(lab)
            return ' @R '
        # \ref-like commands, and any one-argument macro whose argument is a known label (\rf{X}).
        known = set(anylab)
        t = re.sub(r'\\(?:[cC]ref|[aA]utoref|ref|eqref|[vV]ref|nameref|[cC]refrange)\*?\s*\{([^{}]+)\}', take_ref, t)
        t = re.sub(r'\\[A-Za-z@]+\s*\{([^{}]+)\}', lambda m: take_ref(m) if m.group(1).strip() in known else m.group(), t)
        # Printed numbers without \ref: 'Proof of Theorem 1.2', 'Proofs of Lemmas 3.1 and 3.2'.
        kinds = dict(theorem=r'theorems?|thms?\.?', lemma=r'lemmas?|lemmata|lems?\.?', proposition=r'propositions?|props?\.?',
                     corollary=r'corollar(?:y|ies)|cors?\.?', claim=r'claims?', fact=r'facts?', observation=r'observations?')
        NUM = r'(?:[A-Z]?\d+(?:\.\d+)*[a-z]?|[A-Z])(?![\w.]*\d)'
        def take_numbers(m):
            kind = next(k for k, pat in kinds.items() if re.fullmatch(pat, m.group(1), re.I))
            for num in re.findall(NUM, m.group(2)):
                hits = by_number.get((kind, num), set())
                if len(hits) == 1:
                    targets.append(next(iter(hits)))
                elif hits:
                    ambiguous.append(kind + ' ' + num)
                else:
                    unmatched.append(kind + ' ' + num)
            return ' @R '
        t = re.sub(r'(?i)\b(' + '|'.join(kinds.values()) + r')(?-i:[~\s]*((?:' + NUM + r')(?:\s*(?:,|and|&|\\&)\s*' + NUM + r')*))\b', take_numbers, t) if '@R' not in t else t
        t = t.replace('~', ' ')
        t = re.sub(r'\\(?:textmd|textit|textbf|textup|textsc|emph|mbox|text|rm|bf|it|em|sl|sc|upshape|bfseries|itshape|mdseries|normalfont|noindent)\b', ' ', t)
        t = re.sub(r'[{}]', ' ', t)
        t = re.sub(r'(?i)\b' + self.KINDWORD + r'\s*(?=@R)', ' ', t)
        targets = list(dict.fromkeys(targets))
        if ambiguous:
            return 'heading names a result that is ambiguous (duplicate label or number)', targets, ambiguous
        if not targets:
            if unmatched:
                return 'heading names a printed number that matches no result (numbering not reproduced)', [], unmatched
            if part_refs:
                return 'heading proves an equation or item inside a result, not the whole result', sorted({x for lab in part_refs for x in anylab[lab]}), part_refs
            if foreign:
                return 'heading names a label that is not a result (equation, section or claim outside the results)', [], foreign
            return 'heading names no result (no reference and no matching printed number)', [], []
        words = [w for w in re.findall(r"[A-Za-z]+|\$|\(|\)|\\[A-Za-z]+", t.replace('@R', ' '))]
        FILLER = {'proof', 'proofs', 'of', 'the', 'and', 'main', 'result', 'results', 'a', 'our', 'rigorous', 'complete', 'full', 'formal'}
        rest = [w for w in words if w.lower() not in FILLER]
        low = ' '.join(rest).lower()
        if re.search(r'complet|conclu|continu|finish', low) and not re.search(r'outline|sketch|overview', low):
            return 'continuation', targets, rest
        # 'Convergence in BV-norm for (rho): proof of Theorem X' / 'The fractal result. Proof of ...': a
        # descriptive clause before a colon or full stop, then a clean 'proof of' clause.
        tail = re.split(r'[:.]\s+(?=[^:.]*\bproofs?\b)', re.sub(r'\s+', ' ', title), flags=re.I)
        if len(tail) > 1 and not re.search(r'outline|sketch|overview|heuristic|idea|strategy|motivat', ' '.join(tail[:-1]), re.I):
            status, t2, _ = self.classify_proof_title(tail[-1], results)
            if status == 'clean' and set(t2) == set(targets):
                return 'clean', targets, ['descriptive-prefix']
        clauses = re.split(r'\band\b', re.sub(r'\s+', ' ', title))
        if len(clauses) > 1 and not any('@R' in c for c in re.split(r'\band\b', t)[1:]) and self.classify_proof_title(clauses[0], results)[0] == 'clean':
            return 'heading combines the proof with other material', targets, rest
        if part_refs or re.search(r'\b(?:case|cases|item|items|part|parts|step|steps|necessity|sufficiency|upper|lower|existence|uniqueness|bound|bounds|estimate|estimates|direction|implication|if|only|for|when|statement|assertion|inequality|identity)\b|\$|\(|\\eqref', low):
            if re.search(r'outline|sketch|overview|heuristic|idea|strategy|summary|plan\b|scheme', low):
                return 'heading announces an outline or sketch of the proof, not the proof', targets, rest
            return 'heading proves only a part or case of the result', targets, rest
        if not rest:
            return 'clean', targets, []
        if re.search(r'outline|sketch|overview|heuristic|idea|strategy|summary|plan\b|scheme|motivat', low):
            return 'heading announces an outline or sketch of the proof, not the proof', targets, rest
        if re.search(r'alternative|another|second|new\b|different|direct|simple|short|elementary', low) and not re.search(r'improvement', low):
            return 'heading announces an alternative proof', targets, rest
        if re.search(r'complet|conclu|continu|finish|end\b|final|remaining|rest\b', low):
            return 'continuation', targets, rest
        if re.search(r'\band\b', ' '.join(words).lower()) or re.search(r'auxiliary|preliminar|lemmas|technical', low):
            return 'heading combines the proof with other material', targets, rest
        return 'heading has words besides the proved results', targets, rest

    def attach_heading_proofs(self, vnodes):
        src = self.source.clean
        results = [n for n in vnodes if n['kind'] in RESULTS]
        own = collections.defaultdict(set); anylab = collections.defaultdict(set); by_number = collections.defaultdict(set)
        for n in results:
            for lab in self.own_labels(self.nodes[n['id']]):
                own[lab].add(n['id'])
            for lab in n.get('labels', []):
                anylab[lab].add(n['id'])
            if n.get('number'):
                by_number[(n['kind'], str(n['number']))].add(n['id'])
        self.heading_index = (own, anylab, by_number)
        before_proofs = {n['id']: list(self.nodes[n['id']]['proof_ranges']) for n in results}
        self.shared_scopes = collections.defaultdict(list)
        self.attachment_pending = [p for p in self.attachment_pending if p.get('reason') != 'section scope requires completeness judgment']
        begin = re.search(r'\\begin\s*\{document\}', src)
        body = begin.end() if begin else 0
        heads = []
        # Sectioning commands, and the environment form '\\begin{subsection}{Title}' some papers use.
        for m in re.finditer(r'\\(?:begin\s*\{(?=(?:part|chapter|section|subsection|subsubsection|paragraph|subparagraph)\*?\}\s*\{))?(part|chapter|section|subsection|subsubsection|paragraph|subparagraph)\*?(?:\})?\s*(?:\[[^\]]*\])?\s*(?=\{)', src):
            if m.start() < body or any(a <= m.start() < b for a, b in self.wrapper_declarations):
                continue
            title, end = argument(src, m.end())
            if title is None:
                continue
            head = dict(start=m.start(), end=end, level=self.HEADING_LEVEL[m[1]], command=m[1], title=title)
            if m.group().startswith('\\begin'):
                # Environment form: the scope ends at the matching \end{<command>} at the latest.
                depth, env = 0, re.escape(m[1]) + r'\*?'
                for x in re.finditer(r'\\(begin|end)\s*\{' + env + r'\}', src[end:]):
                    if x[1] == 'begin':
                        depth += 1
                    elif depth:
                        depth -= 1
                    else:
                        head['env_end'] = end + x.start()
                        break
            heads.append(head)
        # Headings written through a sectioning macro (\\myheading{Second}) bound scopes like literal ones.
        literal_at = {h['start'] for h in heads}
        for h in self.macro_headings:
            if h['start'] >= body and h['start'] not in literal_at and not any(a <= h['start'] < b for a, b in self.wrapper_declarations):
                heads.append(dict(h))
        # Run-in headings: a bold/italic/emphasized group at the start of a line whose text begins 'Proof(s) of'.
        for m in re.finditer(r'(?m)^[ \t]*(?:\\noindent\s*)?(?:\\(?:textbf|textit|emph|textsc)\s*\{|\{\s*\\(?:bf|it|em|sl|sc|bfseries|itshape)\b\s*)(?=\s*(?:\\[A-Za-z]+\s*)*(?:The\s+)?Proofs?\s+of\b)', src):
            if m.start() < body:
                continue
            brace = src.rfind('{', m.start(), m.end())
            title, end = argument(src, brace)
            if title is None or len(title) > 300:
                continue
            title = re.sub(r'^\s*\\(?:bf|it|em|sl|sc|bfseries|itshape)\b', '', title)
            heads.append(dict(start=m.start(), end=end, level=self.RUNIN, command='run-in', title=title))
        heads.sort(key=lambda h: h['start'])
        stops = [m.start() for m in re.finditer(r'\\begin\s*\{thebibliography\}|\\bibliography\s*\{|\\bibliographystyle\s*\{|\\printbibliography\b|\\end\s*\{document\}|\\appendix\b', src)]
        result_ranges = {n['id']: self.nodes[n['id']]['ranges'] for n in results}
        result_starts = sorted(min(a for a, b in r) for r in result_ranges.values())
        proof_units = sorted((a, b) for a, b, _, _ in self.proof_units) + sorted(
            (m.start(), m.start()) for m in re.finditer(r'\\begin\s*\{(?:proof|pf)\}', src))
        planned = []
        for i, h in enumerate(heads):
            if not re.search(r'\bproofs?\b', h['title'], re.I):
                continue
            status, targets, detail = self.classify_proof_title(h['title'], results)
            a = h['end']
            lab = re.match(r'\s*\\label\s*\{[^}]*\}', src[a:])
            if lab:
                a += lab.end()
            if h['level'] == self.RUNIN:
                # Run-in heading: up to its QED mark, bounded before the next heading, result or proof.
                limit = min([x['start'] for x in heads[i + 1:]][:1] + [x for x in stops if x > a][:1] + [x for x in result_starts if x > a][:1]
                            + [x for x, _ in proof_units if x > a][:1] + [len(src)])
                qed = re.search(r'\\(?:qed|endproof)\b|\\hfill\s*(?:\$\s*\\(?:Box|square|blacksquare)\s*\$|\\(?:Box|square|blacksquare|qedsymbol)\b)|\$\\(?:Box|square|blacksquare)\$\s*$', src[a:limit], re.M)
                if not qed:
                    if status in ('clean', 'continuation'):
                        status = 'run-in heading has no QED mark before the next heading, result or proof'
                    stop = limit
                else:
                    stop = a + qed.end()
                rule = 'run-in-heading-to-qed'
            else:
                stop = min([x['start'] for x in heads[i + 1:] if x['level'] <= h['level']][:1] + [x for x in stops if x > a][:1] + [len(src)])
                if h['level'] >= 4:
                    # \paragraph scopes also end where the next result statement begins.
                    stop = min([stop] + [x for x in result_starts if a < x < stop][:1])
                rule = 'heading-scope-to-next-same-or-higher-heading'
                if h.get('env_end') is not None and h['env_end'] < stop:
                    stop = h['env_end']; rule = 'heading-environment-to-its-end'
            while a < len(src) and src[a].isspace():
                a += 1
            while stop > a and src[stop - 1].isspace():
                stop -= 1
            span = dict(file='expanded.tex', start=h['start'], end=h['end'])
            if status in ('clean', 'continuation'):
                inside = [t for t in targets if any(a <= x < stop or x <= a < y for x, y in result_ranges[t])]
                if inside:
                    status = 'heading scope contains the statement of the result it names'
                elif stop <= a or not src[a:stop].strip():
                    status = 'heading scope is empty'
            planned.append(dict(heading=h, status=status, targets=targets, detail=detail, scope=(a, stop), rule=rule, span=span))
        clean_targets = {t for p in planned if p['status'] == 'clean' for t in p['targets']}
        # A heading naming several results whose scope holds a separately titled sub-heading for one of them
        # is split: that result takes its own sub-heading only; the rest share the whole scope (stated).
        for p in planned:
            p['split_off'] = []
            if p['status'] != 'clean' or len(p['targets']) < 2:
                continue
            a, b = p['scope']
            own = {q['targets'][0] for q in planned if q is not p and q['status'] == 'clean' and len(q['targets']) == 1
                   and a <= q['heading']['start'] < b and q['heading']['level'] > p['heading']['level'] and q['targets'][0] in p['targets']}
            for q in planned:
                if q is not p and q['status'] == 'clean' and len(q['targets']) == 1 and q['targets'][0] in own and a <= q['heading']['start'] < b:
                    q['split_from'] = p['heading']['title']
            p['split_off'] = sorted(own)
            p['targets'] = [t for t in p['targets'] if t not in own]
            if not p['targets']:
                p['status'] = 'split'
        for p in planned:
            h, (a, b) = p['heading'], p['scope']
            if p['status'] == 'continuation':
                if all(t in clean_targets for t in p['targets']):
                    p['status'] = 'clean'; p['rule'] += '+continuation-of-titled-proof'
                else:
                    p['status'] = 'continuation heading without a heading that starts the proof'
            if p['status'] == 'split':
                continue
            if p['status'] != 'clean':
                if not p['targets'] and not (p['detail'] and ('ambiguous' in p['status'] or 'printed number' in p['status'])):
                    continue    # names no result: extract() never kept these either
                self.attachment_pending.append(dict(targets=sorted(p['targets']), span=p['span'], reason=p['status'], header=h['title']))
                continue
            nested = sorted(n['id'] for n in results if any(a <= x < b for x, y in result_ranges[n['id']]))
            others = sorted({t for q in planned if q is not p and q['status'] in ('clean', 'continuation') and a <= q['heading']['start'] < b for t in q['targets']} - set(p['targets']))
            # Sub-parts of the scope that prove another result: a proof of a result stated outside the scope
            # (a titled proof environment, a proof found before this rule), and the scope of a sub-heading
            # titled as the proof of results. A result's heading proof excludes the sub-parts of every other
            # result; the excluded spans are recorded. Proofs of results stated inside the scope stay.
            subparts = []
            for r, rr in before_proofs.items():
                if r in nested:
                    continue
                for x, y in rr:
                    x, y = max(x, a), min(y, b)
                    if x < y:
                        subparts.append((x, y, (r,)))
            for q in planned:
                if q is not p and q['status'] in ('clean', 'continuation') and a < q['heading']['start'] < b and q['heading']['level'] > h['level']:
                    subparts.append((q['heading']['start'], min(q['scope'][1], b), tuple(q['targets'])))
            subparts.sort()
            for t in p['targets']:
                node = self.nodes[t]
                cut = merge((x, y) for x, y, owners in subparts if t not in owners)
                pieces, at = [], a
                for x, y in cut:
                    if x > at:
                        pieces.append((at, x))
                    at = max(at, y)
                if at < b:
                    pieces.append((at, b))
                trim = lambda x, y: (x + len(src[x:y]) - len(src[x:y].lstrip()), y - len(src[x:y]) + len(src[x:y].rstrip()))
                pieces = [trim(x, y) for x, y in pieces if src[x:y].strip()] if cut else pieces
                if not pieces:
                    if src[a:b].strip() and all(any(x <= u and v <= y for x, y in node['proof_ranges']) for u, v in [trim(a, b)]):
                        continue    # t already holds this whole scope as its proof (a claim proved inside a larger proof)
                    # Everything in the scope proves other results: nothing is left for t. Keep the heading
                    # pending with the excluded spans rather than handing those proofs to t as well.
                    self.attachment_pending.append(dict(targets=[t], span=p['span'], header=h['title'],
                                                        reason='heading scope holds only proofs of other results',
                                                        excluded_subparts=[dict(owners=sorted(owners), span=self.source.part(x, y)['spans']) for x, y, owners in subparts if t not in owners]))
                    continue
                record = dict(rule=p['rule'], heading=h['command'], header=h['title'], heading_span=p['span'], scope=[sp for x, y in pieces for sp in self.source.part(x, y)['spans']],
                              had_proof_before=bool(node['proof_ranges']))
                if cut:
                    record['excluded_subparts'] = [dict(owners=sorted(owners), span=self.source.part(x, y)['spans']) for x, y, owners in subparts if t not in owners]
                if len(p['targets']) > 1:
                    record['shared_with'] = sorted(set(p['targets']) - {t})
                if p['split_off']:
                    record['split_off_to_own_subheadings'] = p['split_off']
                if p.get('split_from'):
                    record['split_from_heading'] = p['split_from']
                if nested:
                    record['scope_contains_results'] = nested
                if others:
                    record['scope_contains_titled_proofs_of'] = others
                if p['detail']:
                    record['title_detail'] = p['detail']
                node.setdefault('proof_attachments', []).append(record)
                node['proof_ranges'] = merge(node['proof_ranges'] + pieces)
                if len(p['targets']) > 1:
                    # For the shared-proof rule: where each co-named result's own sub-part ends in this scope.
                    done = {s: min(y for x, y, owners in subparts if s in owners) for s in p['targets'] if s != t and any(s in owners for x, y, owners in subparts)}
                    self.shared_scopes[t].append((pieces, sorted(set(p['targets']) - {t}), done))

    def add_proof_context(self):
        """Preserve source explanations of delegated/omitted proofs, without
        claiming that an external or analogous proof is present in this paper."""
        src = self.source.clean
        for n in list(self.nodes.values()):
            if n['kind'] not in RESULTS or n['proof_ranges']:
                continue
            a = min(x for x,y in n['ranges'])
            before = src[max(0,a-1800):a]
            # Blank lines may carry whitespace or CRLF in original source.
            paragraphs = list(re.finditer(r'[^\r\n](?:(?!\n[ \t\r]*\n).)*',before,re.S))
            if paragraphs:
                last = paragraphs[-1]
                text = last.group().strip()
                if re.search(r'following\s+(?:lemma|result|theorem|proposition|corollary)',text,re.I) and re.search(r'proof|follows|implicit|immediate|consequence|\\cite',text,re.I):
                    x,y = max(0,a-1800)+last.start(),max(0,a-1800)+last.end()
                    target = 'proof-context-'+str(x)
                    if target not in self.nodes:
                        self.add(target,'proof_context',[(x,y)],origin='preceding-source-proof-provenance')
                    self.edge(n['id'],target,'source-proof-context')
            end = max(y for x,y in n['ranges'])
            for other in list(self.nodes.values()):
                if other['kind'] != 'remark':
                    continue
                start = min(x for x,y in other['ranges'])
                if start >= end and not src[end:start].strip():
                    labels = re.findall(r'\\label\s*\{([^}]+)\}', '\n'.join(src[x:y] for x,y in n['ranges']))
                    text = '\n'.join(src[x:y] for x,y in other['ranges'])
                    if any(label in {key for ref in REF.finditer(text) for key, _ in reference_keys(ref, text)} for label in labels) and re.search(r'proof|proven|assertion|follows',text,re.I):
                        self.edge(n['id'],other['id'],'source-proof-context')

    def add_prose_hypotheses(self):
        results = [node for ident, node in self.nodes.items() if node['kind'] in RESULTS and not node.get('excluded') and not self.hidden(ident)]
        blocked = merge([(a, b) for node in self.nodes.values() if node['kind'] in RESULTS for a, b in node['ranges']] +
                        [span for node in self.nodes.values() for span in node['proof_ranges']] +
                        [(a, b) for a, b, _, _ in self.proof_units + self.eq_defs])
        hypotheses = None
        for node in results:
            for a, b in node['ranges']:
                for start, end, mode, count, keys in hypothesis_requests(self.visible(a, b)):
                    if hypotheses is None:
                        hypotheses = Hypotheses(self.source.clean, blocked)
                    found = hypotheses.antecedents(a, mode, count, keys)
                    if len(found) != 1:
                        reason = 'ambiguous-antecedent' if found else 'no-unique-preceding-antecedent'
                        node.setdefault('statement_diagnostics', []).append(dict(kind='prose_hypotheses_unresolved', reason=reason,
                                                                                evidence=self.source.spans(a + start, a + end)))
                        continue
                    left, right = found[0]
                    target = 'prose-hypotheses-' + digest(str((left, right)))[:16]
                    if target not in self.nodes:
                        self.add(target, 'context', [(left, right)], origin='preceding-prose-hypotheses',
                                 extraction_method='unique-section-local-antecedent')
                    self.edge(node['id'], target, 'prose-hypotheses', a + start, a + end, statement_only=True)

    def add_enclosing_statements(self):
        src = self.source.clean
        results = [(a, b, ident) for ident, node in self.nodes.items()
                   if node['kind'] in RESULTS and not node.get('excluded') and not self.hidden(ident)
                   for a, b in node['ranges']]
        proofs = eqnum.Inside(merge([(a, b) for a, b, _, _ in self.proof_units] +
                                    [span for node in self.nodes.values() for span in node['proof_ranges']]))
        points = {0, len(src), *(x for a, b, _ in results for x in (a, b)), *(x for a, b in proofs.ranges for x in (a, b))}
        for match in re.finditer(r'\r?\n[ \t\r]*\n|\\(?:par\b|item\b|(?:sub){0,2}section\*?\s*\{[^{}]*\})', src):
            points.update((match.start(), match.end()))
        for match in ENVIRONMENT.finditer(src):
            if match[2] not in eqnum.DISPLAY:
                points.update((match.start(), match.end()))
        points = sorted(points)
        for ident, node in list(self.nodes.items()):
            if node['kind'] not in {'equation', 'item'} or self.hidden(ident) or not node['ranges']:
                continue
            start, end = node['ranges'][0][0], node['ranges'][-1][1]
            enclosing = sorted((b - a, parent) for a, b, parent in results if a <= start < end <= b)
            if enclosing and not proofs(start):
                if len(enclosing) == 1 or enclosing[0][0] < enclosing[1][0]:
                    node['enclosing_result'] = target = enclosing[0][1]
                    self.edge(ident, target, 'enclosing-statement', start, end, statement_only=True)
                    continue
            a, b = points[bisect_right(points, start) - 1], points[bisect_left(points, end)]
            target = 'enclosing-context-' + digest(str((a, b)))[:16]
            if target not in self.nodes:
                self.add(target, 'context', [(a, b)], origin='enclosing-source-paragraph')
            node['enclosing_context'] = target

    def owner_at(self, at, prefer=None):
        options = [n for n in self.nodes.values() if any(a <= at < b for a,b in n['ranges']+n['proof_ranges'])]
        if prefer:
            preferred = [n for n in options if n['kind'] == prefer]
            if preferred:
                options = preferred
        return min(options, key=lambda n: min(b-a for a,b in n['ranges']+n['proof_ranges'] if a <= at < b))['id'] if options else None

    def context_at(self, at, only=None):
        src = self.source.clean
        a = src.rfind('\n\n', 0, at)+2
        if a == 1:
            a = 0
        b = src.find('\n\n', at)
        if b < 0:
            b = len(src)
        # Labels on standalone equations get the whole display if possible.
        ident = 'context-'+digest(str((a,b)))[:16]
        if only is not None and ident != only:
            return None
        if ident not in self.nodes:
            self.add(ident, 'context', [(a,b)], origin='label-containing-paragraph')
        return ident

    def keep_legacy_macro_context(self, at, label):
        """Keep the v2 paragraph ID for the DKMS display helper, without indexing its template label."""
        ident = self.context_at(at, only='context-39fa5404a5e82920')
        if ident and label not in self.nodes[ident]['labels']:
            self.nodes[ident]['labels'].append(label)

    def theorem_item(self, at):
        src = self.source.clean
        if not re.search(r'\\item\b\s*(?:\[[^\]\n]*\]\s*)?$', src[max(0, at-200):at]):
            return None
        parents = [(a, b) for a, b, kind, _, _ in self.units if a < at < b and kind in RESULTS]
        if not parents:
            return None
        start, _ = min(parents, key=lambda span: span[1] - span[0])
        stack = []
        for token in ENVIRONMENT.finditer(src, start, at):
            mode, env = token.groups()
            if mode == 'begin':
                stack.append(env)
            elif stack and stack[-1] == env:
                stack.pop()
            else:
                return None
        return self.unit_nodes[start] if stack and stack[-1] == 'enumerate' else None

    def index_restatements(self):
        self.restatements = collections.defaultdict(list)
        src = self.source.clean
        heading = re.compile(r'\{\\bf(?:series)?\s+((?:Theorem|Lemma|Proposition|Corollary)[\s~]+[A-Z])\}\s*\(\s*')
        for match in heading.finditer(src):
            if self.eq_inside(match.start()) or self.discarded(match.start()):
                continue
            cite = CITE.match(src, match.end())
            body = re.match(r'\s*\)\s*(?=\{\\it(?:shape)?\s)', src[cite.end():]) if cite else None
            if not body:
                continue
            statement, end = argument(src, cite.end()+body.end())
            if not statement or '\n\n' in statement or not statement.rstrip().endswith('.'):
                continue
            start = match.start()
            ident = 'restatement-'+digest(str((start, end)))[:16]
            self.add(ident, 'context', [(start, end)], origin='literal-theorem-restatement',
                     extraction_reason='bold result heading with attached citation and a complete italicized statement')
            self.restatements[' '.join(match[1].replace('~', ' ').split())].append(ident)

    def labeled_assumption_blocks(self):
        src = self.source.clean
        stack, blocks = [], {}
        for token in ENVIRONMENT.finditer(src):
            mode, env = token.groups()
            kind = self.assumption_envs.get(env.rstrip('*'))
            if not kind or self.eq_inside(token.start()) or self.discarded(token.start()):
                continue
            if mode == 'begin':
                stack.append(token)
            elif stack and stack[-1][2] == env:
                opening = stack.pop()
                _, body = argument(src, opening.end(), '[', ']')
                while body < token.start() and src[body].isspace():
                    body += 1
                label = self.label_re.match(src, body)
                if label and label.end() < token.start():
                    blocks[label.start()] = (opening.start(), token.end(), kind)
        return blocks

    def index_labels(self):
        trimmed = collections.defaultdict(set)
        self.label_declarations = collections.defaultdict(list)
        self.normalized_labels = collections.defaultdict(set)
        self.label_commands = set(eqnum.label_commands(self.source.clean, self.eq_defs))
        self.label_re = eqnum.label_pattern(sorted(self.label_commands))
        assumption_blocks = self.labeled_assumption_blocks()
        rif = [(a, b) for a, b, name, _ in self.eq_defs if name == r'\rif']
        self.reference_re = REF
        if len(rif) == 1 and re.sub(r'\s+', '', self.source.clean[slice(*rif[0])]) == r'\newcommand{\rif}[1]{(\ref{#1})}':
            self.reference_re = re.compile(REF.pattern.replace('(?:[cC]ref', '(?:rif|[cC]ref', 1))
        display_sites = {}
        self.display_label_declarations = set()
        for display in self.eq_displays:
            for row in display.get('rows', []):
                for at, key, plain in row.get('label_sites', []):
                    status = ('numbered' if row['number'] is not None else 'untagged-star' if
                              display['env'].endswith('*') and not re.search(r'\\tag\b', self.source.clean[slice(*display['body'])]) else '')
                    display_sites[at, key] = (self.unit_nodes[display['start']], status, not plain)
                    if at == display['start'] and not plain:
                        self.display_label_declarations.add(at)

        def register(key, at, end, ident, status='', alias=False):
            self.labels[key].add(ident)
            if key not in self.nodes[ident]['labels']:
                self.nodes[ident]['labels'].append(key)
            self.label_declarations[key].append((ident, status, alias, at, end))
            self.normalized_labels[normalized_label(key)].add(key)
            if key != key.strip():
                trimmed[key.strip()].add(ident)

        for m in self.label_re.finditer(self.source.clean):
            if m[1] == r'\DKMSlabel' and self.eq_inside(m.start()) and not self.discarded(m.start()):
                self.keep_legacy_macro_context(m.start(), m[1])
            if re.search(r'#\d',m[1]) or self.eq_inside(m.start()) or self.discarded(m.start()):
                continue
            # A label right after a sectioning command names that section, even where a heading proof cut
            # into pieces gives a result a smaller range around it.
            heading = re.search(r'\\(?:part|chapter|(?:sub)*section|(?:sub)?paragraph)\*?\s*(?:\[[^\]]*\])?\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}\s*$', self.source.clean[max(0, m.start()-400):m.start()])
            ident, status, _ = display_sites.pop((m.start(), m[1]), (None, '', False))
            if not ident and m.start() in assumption_blocks:
                start, end, kind = assumption_blocks[m.start()]
                ident = 'assumption-'+digest(str((start, end)))[:16]
                self.add(ident, kind, [(start, end)], origin='literal-assumption-statement')
                status = 'assumption-label'
            ident = ident or self.owner_at(m.start())
            item = self.theorem_item(m.start()) if not status else None
            if item and item != ident:
                ident, status = item, 'theorem-item'
            if heading and ident and self.nodes[ident]['kind'] in RESULTS and any(a <= m.start() < b for a, b in self.nodes[ident]['proof_ranges']):
                ident = self.owner_at(m.start(), prefer='section')
            ident = ident or self.context_at(m.start())
            register(m[1], m.start(), m.end(), ident, status, not re.match(r'\\label\s*\{', m.group()))
        for (at, key), (ident, status, alias) in sorted(display_sites.items()):
            if alias and not re.search(r'#\d', key) and not self.eq_inside(at) and not self.discarded(at):
                register(key, at, at + 1, ident, status, True)
        # A trimmed spelling answers only where no label is written exactly that way.
        for key, idents in sorted(trimmed.items()):
            if key not in self.labels:
                self.labels[key] = set(idents)
        for n in self.nodes.values():
            if n.get('number'):
                self.names[(n['kind'], n['number'])].add(n['id'])
            for number in n.get('numbers', []):
                self.names[(n['kind'], number)].add(n['id'])
            if n.get('title'):
                title = re.sub(r'[{}$]', '', n['title']).strip()
                self.names[(n['kind'], title.casefold())].add(n['id'])
        self.label_aliases = collections.defaultdict(set)
        for label, targets in self.labels.items():
            if ':' in label and label.split(':',1)[0].lower() in {'thm','theorem','lem','lemma','lmm','prop','proposition','cor','corollary','def','dfn','definition','eq','fig','sec','alg','algorithm','rmk','remark','notation'}:
                alias = label.split(':',1)[1]
                self.label_aliases[alias].update(targets)
                for target in targets:
                    self.names[(self.nodes[target]['kind'],alias)].add(target)
                    self.names[(self.nodes[target]['kind'],alias.casefold())].add(target)
        self.external_labels = {}
        for file, raw in self.source.files.items():
            for m in re.finditer(r'\\externaldocument(?:\[[^]]*\])?\s*\{([^}]+)\}', mask(raw)):
                self.external_labels[m[1]] = file
            for m in re.finditer(r'\\newlabel\s*\{([^}]+)\}\s*\{\{([^}]+)\}', mask(raw)):
                for ident in self.labels.get(m[1], []):
                    self.names[(self.nodes[ident]['kind'], m[2])].add(ident)

    def lookup_label(self, key):
        sites = self.label_declarations.get(key)
        method = None
        if not sites:
            sites = [site for spelling in sorted(self.normalized_labels.get(normalized_label(key), ()))
                     for site in self.label_declarations[spelling]]
            if sites:
                method = 'normalized-label'
        if len(sites) > 1:
            numbered = [site for site in sites if site[1] == 'numbered']
            if len(numbered) == 1 and sum(site[1] == 'untagged-star' for site in sites) == len(sites) - 1:
                sites, method = numbered, 'starred-display-collision'
        if len(sites) == 1:
            target, status, alias, _, _ = sites[0]
            method = ('display-macro' if self.nodes[target].get('display_method') else method or
                      ('label-alias' if alias else 'comma-key' if ',' in key else None))
            return target, sites, status if status in {'theorem-item', 'assumption-label'} else method
        return None, sites, method

    def scoped_claim(self, number, start, end):
        candidates = [ident for ident in sorted(self.names.get(('claim', number), ()))
                      if not self.nodes[ident].get('excluded') and not self.hidden(ident)]
        if not candidates:
            return None, False, None
        def in_scopes(scopes):
            return [ident for ident in candidates if all(any(a <= left < right <= b for a, b in scopes)
                    for left, right in self.nodes[ident]['ranges'])]

        qualifier = PROOF_QUALIFIER.match(self.source.clean, end)
        def innermost(scopes):
            local = [(a, b) for a, b in scopes if a <= start < b]
            width = min((b - a for a, b in local), default=0)
            return [(a, b) for a, b in local if b - a == width]

        if qualifier:
            result = PROOF_RESULT.match(self.source.clean, qualifier.end())
            if not result:
                return None, True, None
            label = REF.match(self.source.clean, result.end())
            named = NAMED.match(self.source.clean, qualifier.end()) if not label else None
            if label:
                target, _, _ = self.lookup_label(label[1])
                old_spelling = label.group().startswith(r'\ref')
            elif named:
                targets = self.names.get((result[1].lower(), named[2]), ())
                target = next(iter(targets)) if len(targets) == 1 else None
                old_spelling = False
            else:
                return None, True, None
            if not target or self.nodes[target]['kind'] != result[1].lower() or self.hidden(target):
                return None, True, None
            scopes = self.nodes[target]['proof_ranges']
            previous = in_scopes(scopes) if old_spelling else []
        else:
            local = innermost(self.claim_proof_scopes)
            previous = in_scopes(local)
            scopes = innermost(self.claim_owner_scopes) or local
        hits = in_scopes(scopes)
        if len(hits) == 1:
            method = 'proof-local-claim' if hits == previous else 'proof-local-claim-scope'
            return hits[0], True, method
        return None, bool(qualifier or in_scopes(self.claim_proof_scopes)), None

    def definitions(self):
        self.defs = {}
        for d in self.doc.get('definitions', []):
            ranges = self.source.ranges(d['span'])
            if not ranges:
                continue
            ident = 'definition-'+d['id']
            self.add(ident, 'definition_text', ranges, name=d['name'], definition_kind=d['kind'], scope=d.get('scope', {}), origin='cached-textual-definition')
            self.defs[d['id']] = ident
            normalized = d['name'].lstrip('\\')
            if re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',normalized):
                for kind in ('definition','notation','algorithm'):
                    self.names[(kind,normalized)].add(ident)
                    self.names[(kind,normalized.casefold())].add(ident)
        # A clause supplied by a Definition/Notation environment carries that
        # complete environment too (domains and simultaneous symbol bindings).
        for ident in list(self.defs.values()):
            n = self.nodes[ident]
            parents = [p for p in self.nodes.values() if p['id'] != ident and p['kind'] in {'definition','notation','convention'} and any(a <= x < y <= b for a,b in p['ranges'] for x,y in n['ranges'])]
            if parents:
                parent = min(parents,key=lambda p:sum(b-a for a,b in p['ranges']))
                self.edge(ident,parent['id'],'definition-environment')
        # Local commands supply the exact macro declaration, recursively including macros used in its body.
        self.macros = collections.defaultdict(list)
        src = self.source.clean
        pattern = r'\\(?:newcommand|renewcommand|providecommand|DeclareRobustCommand|DeclareMathOperator)\*?\s*(?:\{\s*(\\[A-Za-z@]+)\s*\}|(\\[A-Za-z@]+))|\\(?:gdef|edef|xdef|def)\s*(\\[A-Za-z@]+)'
        for m in re.finditer(pattern, src):
            name = next(g for g in m.groups() if g)
            at = m.end()
            for _ in range(2):
                opt, end = argument(src, at, '[', ']')
                if opt is not None:
                    at = end
            if m[3]:
                brace = src.find('{', at)
                if brace < 0:
                    continue
                at = brace
            body, end = argument(src, at)
            if body is None:
                continue
            ident = 'macro-'+digest(str((name,m.start())))[:16]
            self.add(ident, 'macro', [(m.start(), end)], name=name, origin='literal-macro-definition')
            self.macros[name].append((m.start(), ident))
        # Freeze lexical providers; scopes and shadowing are checked at each use.
        self.lexical = collections.defaultdict(list)
        for d in self.doc.get('definitions', []):
            if d['id'] in self.defs and d['name']:
                self.lexical[d['name']].append(d)
        terms = sorted(self.lexical, key=len, reverse=True)
        self.lex_re = re.compile(r'(?<![A-Za-z0-9_])(?:'+'|'.join(re.escape(x) for x in terms)+r')(?![A-Za-z0-9_])') if terms else None
        self.uses_at = collections.defaultdict(list)
        for use in self.doc.get('definition_uses', []):
            if use.get('span'):
                for a,b in self.source.ranges(use['span']):
                    self.uses_at[a].append((b,use))
        self.use_starts = sorted(self.uses_at)

    def definition_context(self):
        """Conservative paper-wide source definitions, without guessed semantics.

        Cached lexical bindings miss multiword, displayed and inline definitions.
        Supply complete explicit environments and defining paragraphs to every
        result. This deliberately oversupplies context; it never resolves a term
        by pretending that a nearby use proves its meaning or scope.
        """
        src = self.source.clean
        providers = {n['id'] for n in self.nodes.values()
                     if n['kind'] in {'definition','notation','convention'}}
        # Paragraphs include displayed production rules and subsequent clauses;
        # CRLF and whitespace-only blank lines must be recognized alike.
        # A heading-attached proof scope (proof_attachments) is not masked: its defining paragraphs are found
        # whether or not the heading attachment ran. They are proof-local unless they carry a paper-wide cue.
        heading = {}
        for n in self.nodes.values():
            if n['kind'] in RESULTS and n.get('proof_attachments'):
                heading[n['id']] = merge(r for rec in n['proof_attachments'] for sp in rec['scope'] for r in self.source.ranges(sp))
        def unmasked_proof(n):
            out = []
            for a, b in merge(n['proof_ranges']):
                for x, y in heading.get(n['id'], ()):
                    if x >= b or y <= a:
                        continue
                    if x > a:
                        out.append((a, x))
                    a = max(a, y)
                    if a >= b:
                        break
                if a < b:
                    out.append((a, b))
            return out
        occupied = sorted((a,b) for n in self.nodes.values() if n['kind'] in RESULTS | {'proof'} for a,b in n['ranges']+unmasked_proof(n))
        # Mask structural results/proofs before paragraph scanning. Preserve offsets
        # and line endings, so adjacent defining prose is not discarded with them.
        masked = list(src)
        for a,b in occupied:
            masked[a:b] = ['\n'] * (b-a)
        for m in re.finditer(r'(?s)\S(?:(?!\r?\n[ \t]*\r?\n).)*', ''.join(masked)):
            text = src[m.start():m.end()]
            if '$' not in text and r'\[' not in text and r'\begin' not in text:
                continue
            if not re.search(r'\b(?:defin(?:e|es|ed|ition)|denot(?:e|es|ed)|call(?:ed)?|assign|mean|say|generated|following expression|is the|are the|said to be|let|we (?:set|put|use|write|assume|consider)|throughout|from now on|recursively)\b', text, re.I):
                continue
            if any(a <= m.start() < b for a,b in getattr(self,'wrapper_declarations',[])):
                continue
            ident = 'definition-context-'+str(m.start())
            node = self.add(ident,'definition_context',[(m.start(),m.end())],origin='source-defining-paragraph')
            owners = sorted(r for r, rr in heading.items() if any(x <= m.start() < y for x, y in rr))
            if owners:
                cue = defterms.standing(text)
                if cue and cue[1] == 'paper' or self.PAPER_WIDE.search(text):
                    node['proof_paragraph_of'] = owners       # inside a heading proof, but announced paper-wide
                else:
                    node['proof_local_to'] = owners
            providers.add(ident)
        # The paper-wide provider set (formerly a 'conservative-source-definition-context'
        # dependency of every result) stays available as a node flag, not as edges.
        for target in sorted(providers):
            self.nodes[target]['paper_definition_provider'] = True
        self.credit_definitions(sorted(providers))

    # Cues that extend a defining paragraph inside a proof to the whole paper (with defterms.standing's paper scope).
    PAPER_WIDE = re.compile(r'\b(?:from\s+now\s+on|henceforth|hereafter|in\s+the\s+sequel|throughout\s+(?:the|this)\s+(?:paper|article)|'
                            r'(?:for|in)\s+the\s+rest\s+of\s+(?:the|this)\s+(?:paper|article))\b', re.I)

    # Binding policy for a key defined by several providers: 'nearest' credits the
    # last provider before the use (else the first after it); 'all' credits each.
    DEFINITION_BINDING = 'nearest'
    # Whether providers are themselves credited with the (earlier) providers they use.
    DEFINITION_CHAIN = True
    # Scope of a bare single-letter definition: 'off' (not credited; the hand check found most such
    # matches spurious), 'section' (nearest preceding in the same section) or 'paper'.
    LETTER_SCOPE = 'off'
    # Layer 2 ('definition-in-scope'): every provider EARLIER than the result, plus standing assumptions
    # in scope. Never a later provider (a later one is credited only by use, in layer 1).
    IN_SCOPE = True
    # Layer 1, later providers: kept only when defterms.later_credit accepts them (iteration 3). False restores
    # the iteration-2 behaviour (experiments only).
    LATER_RULE = True
    # Recall rules: credit a provider when the result cites a label inside it (method
    # 'source-definition-label'); read 'where $X = ...$' in providers as a definition of X.
    # Both helped on the first held-out sample (label: +7 credits, 7 right; where: +1, right).
    LABEL_KEYS = True
    WHERE_KEYS = True

    def credit_definitions(self, providers):
        """Two separately labelled layers of definition credits per result (each edge carries `layer`).

        Layer 1, 'definition-use': a provider is credited when the result's statement or proof uses
        something it defines (defterms.provider_keys: emphasised terms, defined symbols, variables
        introduced by 'let', macros declared inside it); the edge records the matched key and the source
        span of the use. Earlier or later providers alike, but a later one only through a key that is
        not a mere 'let'-variable, and never for a symbol the result defines itself.
        Layer 2, 'definition-in-scope': every remaining provider that precedes the result (method
        'source-definition-in-scope'), and standing assumptions whose scope covers it
        ('source-standing-assumption'). Positional, no matched term; never a later provider.
        Real citations (explicit-label etc.) are separate edges and unaffected.
        """
        import bisect
        src = self.source.clean
        defines = {}
        body = re.search(r'\\begin\s*\{document\}', src)
        preamble = lambda p: bool(body) and self.nodes[p]['ranges'][-1][1] <= body.start()
        bodies = defterms.macro_bodies(src)
        with_args = defterms.macro_with_arguments(src)
        providers = [p for p in providers if not self.hidden(p)]
        for p in providers:
            n = self.nodes[p]
            if preamble(p):
                n['defines'] = []      # preamble text defines nothing a result uses (macros have their own edges)
                continue
            keys = []
            for a,b in n['ranges']:
                keys += defterms.provider_keys(self.visible(a, b), where=self.WHERE_KEYS, labels=self.LABEL_KEYS)
            # A cited label of a Definition/Notation environment is a real citation (explicit-label), not an
            # inferred credit; only labels of displays inside a defining paragraph become keys.
            # Labels of results and sections are not definitions either.
            keys = sorted({(k, v) for k, v in keys if k != 'label' or not any(
                self.nodes[t]['kind'] in {'definition', 'notation', 'convention', 'section'} | RESULTS | ASSUMPTION_KINDS
                for t in self.labels.get(v, ()))})
            # A bare macro that only aliases a letter ('\\fii' -> '\\varphi') is a letter; a bare macro that takes
            # arguments ('\\norm') is a wrapper, not a symbol.
            keys = [(('letter' if defterms.letter_key(bodies[v]) and not re.search(r'[_^(]', bodies[v]) else k), v)
                    if k in ('symbol', 'variable') and v in bodies else (k, v) for k, v in keys
                    if not (k in ('symbol', 'variable') and v in with_args)]
            keys = sorted(set(keys))
            n['defines'] = [dict(kind=k, key=v) for k,v in keys]
            if keys:
                defines[p] = keys
        by_key = collections.defaultdict(list)
        for p, keys in defines.items():
            for k in keys:
                by_key[k].append((self.nodes[p]['ranges'][0][0], p))
        for k in by_key:
            by_key[k].sort()
        matcher = defterms.Matcher(sorted(by_key), bodies)
        # Section boundaries scope single-letter symbols and section-wide standing assumptions.
        sections = sorted([m.start() for m in re.finditer(r'\\(?:section|chapter)\*?\s*[\[{]', src)]
                          + [h['start'] for h in self.macro_headings if h['level'] <= 1])
        subsections = sorted([m.start() for m in re.finditer(r'\\(?:(?:sub)?section|chapter)\*?\s*[\[{]', src)]
                             + [h['start'] for h in self.macro_headings if h['level'] <= 2])
        same_section = lambda x, y: bisect.bisect_right(sections, x) == bisect.bisect_right(sections, y)
        same_subsection = lambda x, y: bisect.bisect_right(subsections, x) == bisect.bisect_right(subsections, y)
        # Section titles, for the later-provider rule (defterms.later_credit): the enclosing top-level and
        # lowest-level section of a position, and whether it lies after \\appendix.
        heads = []
        for m in re.finditer(r'\\(chapter|section|subsection|subsubsection)\*?\s*(?:\[[^\]]*\]\s*)?(?=\{)', src):
            title, _ = argument(src, m.end())
            heads.append((m.start(), m.group(1) in ('chapter', 'section'), re.sub(r'\s+', ' ', title or '')))
        heads += [(h['start'], h['level'] <= 1, re.sub(r'\s+', ' ', h['title'])) for h in self.macro_headings if h['level'] <= 3]
        heads.sort(key=lambda h: h[0])
        tops = [h for h in heads if h[1]]
        app_at = [m.start() for m in re.finditer(r'\\appendix\b|\\begin\s*\{appendices\}', src)]
        head_at = [h[0] for h in heads]
        top_at = [h[0] for h in tops]
        def placed(x):
            i, j = bisect.bisect_right(top_at, x) - 1, bisect.bisect_right(head_at, x) - 1
            return (tops[i][2] if i >= 0 else None), (heads[j][2] if j >= 0 else None), (i if i >= 0 else None)
        def in_intro(x):
            top, _, i = placed(x)
            return i is None or i == 0 or bool(defterms.INTRO_SECTION.search(top))
        def later_ok(k, p, at_result):
            q = self.nodes[p]
            a = q['ranges'][0][0]
            top, low, _ = placed(a)
            return defterms.later_credit(
                k[0], k[1], src[a:q['ranges'][0][1]], q['kind'] in ('definition', 'notation', 'convention'), top, low,
                bool(app_at) and a > app_at[0], in_intro(at_result))
        results = sorted((n for n in self.nodes.values() if n['kind'] in RESULTS), key=lambda r: r['id'])
        standing = {}
        for p in providers:
            n = self.nodes[p]
            a = n['ranges'][0][0]
            if preamble(p):
                continue
            cue = defterms.standing(src[a:n['ranges'][0][1]])
            if cue:
                n['standing_assumption'] = dict(cue=cue[0], scope=cue[1])
                standing[p] = (a, cue, src.find(cue[0], a))
        # Whether a standing-assumption paragraph also defines something outside its assumption sentence.
        standing_rest = {}
        for p, (a, cue, at) in standing.items():
            text = src[a:self.nodes[p]['ranges'][0][1]]
            k = at - a
            lo = max(text.rfind('.', 0, k), text.rfind('\n\n', 0, k)) + 1
            hi = text.find('.', k + len(cue[0]))
            rest = text[:lo] + ' ' + (text[hi + 1:] if hi >= 0 else '')
            standing_rest[p] = bool(rest.strip()) and bool(defterms.provider_keys(rest, where=self.WHERE_KEYS, labels=self.LABEL_KEYS))
        # A proof-local paragraph (inside a heading proof, no paper-wide cue) serves only that proof's results.
        local_ok = lambda p, user: 'proof_local_to' not in self.nodes[p] or user in self.nodes[p]['proof_local_to']
        users = list(results)
        if self.DEFINITION_CHAIN:
            users += [self.nodes[p] for p in providers]
        for n in sorted(users, key=lambda n: n['id']):
            spans = merge(n['ranges'] + n['proof_ranges'])
            hits = matcher.find([(a, src[a:b] if self.hidden(n['id']) else self.visible(a, b)) for a,b in spans])
            own = set(); own_labels = set()
            if n['kind'] in RESULTS:
                for a,b in spans:
                    own |= defterms.own_keys(src[a:b])
                    own_labels |= {m[1].strip() for m in re.finditer(r'\\label\s*\{([^{}]+)\}', src[a:b])}
            credits = {}
            for k, (at, end) in sorted(hits.items(), key=lambda x: (x[1], x[0])):
                if k[0] in ('symbol', 'variable', 'function') and k[1] in own:
                    continue           # the result defines this symbol itself
                if k[0] == 'label' and k[1] in own_labels:
                    continue           # the result carries this label itself; a paragraph citing it is not its source
                options = [(pos, p) for pos, p in by_key[k] if p != n['id'] and not any(x <= at < y for x,y in self.nodes[p]['ranges'])
                           and not any(a <= pos < b for a,b in spans) and local_ok(p, n['id'])]
                if k[0] in ('letter', 'function'):
                    # A single letter binds only to the nearest preceding definition (a bare letter: in the same
                    # section), and only for results; a provider's own letters are not chained.
                    options = [o for o in options if o[0] <= at and (k[0] == 'function' or self.LETTER_SCOPE == 'paper' or same_section(o[0], at))][-1:] if n['kind'] in RESULTS else []
                    if k[0] == 'letter' and self.LETTER_SCOPE == 'off':
                        options = []
                if k[0] == 'variable':
                    # 'Let $X$ be ...' introduces a variable: only an earlier introduction binds a use.
                    options = [o for o in options if o[0] < spans[0][0]]
                if n['kind'] not in RESULTS:
                    # A provider is chained only to earlier providers (definitions build on earlier ones).
                    options = [o for o in options if o[0] < spans[0][0]]
                if not options:
                    continue
                # A paragraph that merely wraps a Definition/Notation environment yields to the environment.
                envs = [o for o in options if self.nodes[o[1]]['kind'] != 'definition_context']
                options = [o for o in options if not (self.nodes[o[1]]['kind'] == 'definition_context' and any(
                    a <= x < y <= b for a,b in self.nodes[o[1]]['ranges'] for e in envs for x,y in self.nodes[e[1]]['ranges']))]
                if n['kind'] in RESULTS and self.LATER_RULE:
                    # A provider after the result is kept only as a likely forward reference (defterms.later_credit).
                    options = [o for o in options if o[0] <= spans[0][0] or later_ok(k, o[1], spans[0][0])]
                    if not options:
                        continue
                if self.DEFINITION_BINDING == 'nearest':
                    before = [o for o in options if o[0] <= at]
                    options = [before[-1] if before else options[0]]
                for pos, p in options:
                    credits.setdefault(p, []).append((k, at, end))
            for p, uses in sorted(credits.items()):
                kind, key = uses[0][0]
                self.edge(n['id'], p, 'source-definition-' + kind, uses[0][1], uses[0][2], term=key, layer='definition-use',
                          matched_terms=sorted({v for (_, v), _, _ in uses}), provider_position='later' if self.nodes[p]['ranges'][0][0] > spans[0][0] else 'earlier',
                          **({'later_reason': later_ok(uses[0][0], p, spans[0][0])} if n['kind'] in RESULTS and self.LATER_RULE and self.nodes[p]['ranges'][0][0] > spans[0][0] else {}))
            if n['kind'] not in RESULTS or not self.IN_SCOPE:
                continue
            start = n['ranges'][0][0] if n['ranges'] else -1
            for p in providers:
                if p in credits or p == n['id'] or preamble(p) or not local_ok(p, n['id']):
                    continue
                pos = self.nodes[p]['ranges'][0][0]
                if not pos < start or any(a <= start < b for a,b in self.nodes[p]['ranges']):
                    continue
                if p in standing:
                    a, cue, at = standing[p]
                    if cue[1] == 'paper' or (cue[1] == 'section' and same_section(a, start)) or same_subsection(a, start):
                        self.edge(n['id'], p, 'source-standing-assumption', at, at + len(cue[0]), term=cue[0], scope=cue[1],
                                  layer='definition-in-scope', provider_position='earlier')
                        continue
                    # Out of the assumption's scope: the positional layer carries only the paragraph's ordinary
                    # definitions, if it has any outside the assumption sentence; never the assumption itself.
                    if not standing_rest[p]:
                        continue
                    self.edge(n['id'], p, 'source-definition-in-scope', layer='definition-in-scope', provider_position='earlier',
                              role='definitions-only', assumption_out_of_scope=dict(cue=cue[0], scope=cue[1]))
                    continue
                self.edge(n['id'], p, 'source-definition-in-scope', layer='definition-in-scope', provider_position='earlier')

    def edge(self, owner, target, method, at=None, end=None, **extra):
        if target == owner:
            return
        if target not in self.nodes:
            return
        # Discarded (untypeset) source supplies nothing to typeset text: no hidden provider, and no use
        # found inside discarded text. Hidden nodes keep their spans and their own edges as evidence.
        if self.discarded and owner in self.nodes and not self.hidden(owner) and (
                self.hidden(target) or (at is not None and self.discarded(at))):
            return
        edge = dict(target=target, method=method, **extra)
        if at is not None:
            edge['evidence'] = self.source.spans(at, end if end is not None else at+1)
        self.edges[owner].append(edge)

    def scan_all(self):
        import bisect
        src = self.source.clean
        global_nonprose = [(m.start(),m.end()) for pattern in (CITE, self.reference_re, self.label_re) for m in pattern.finditer(src)]
        bibliography, opening = [], None
        for token in re.finditer(r'\\(begin|end)\s*\{thebibliography\}', src):
            if self.eq_inside(token.start()) or self.discarded(token.start()):
                continue
            if token[1] == 'begin':
                opening = token.start()
            elif opening is not None:
                bibliography.append((opening, token.end()))
                opening = None
        global_nonprose.extend(bibliography)
        cited_names = attached_citations(src, self.source.files)
        citation_starts = sorted(cited_names)
        self.claim_proof_scopes = sorted({(a, b) for a, b, _, _ in self.proof_units} |
                                        {span for node in self.nodes.values() for span in node['proof_ranges']})
        self.claim_owner_scopes = sorted({span for node in self.nodes.values()
                                          if node['kind'] in RESULTS - {'claim'} and not node.get('excluded') and not self.hidden(node['id'])
                                          for span in merge(node['proof_ranges'])})
        # Existing provider edges and uses are projected by source occurrence,
        # not only node identity (proofs have changed owners after expansion).
        oldedges = collections.defaultdict(list)
        for old in self.doc['nodes']:
            for e in old.get('dependencies', []):
                if e.get('relation') in ('scope',):
                    continue
                for a,b in self.source.ranges(e['evidence']) if e.get('evidence') else []:
                    oldedges[a].append((b,e))
        oldstarts = sorted(oldedges)
        for ident, n in list(self.nodes.items()):
            for a,b in merge(n['ranges']+n['proof_ranges']):
                # Hidden nodes keep their own references as evidence; elsewhere discarded text is blank.
                text = src[a:b] if self.hidden(ident) else self.visible(a, b)
                for m in self.reference_re.finditer(text):
                    for label, stop in reference_keys(m, text):
                        if re.search(r'#\d',label):
                            self.templates[ident].append(dict(reference=label,evidence=self.source.spans(a+m.start(),a+stop)))
                            continue
                        target, sites, method = self.lookup_label(label)
                        if target:
                            self.edge(ident, target, 'explicit-label', a+m.start(), a+stop, label=label,
                                      **({'resolution_method': method} if method else {}))
                        else:
                            self.unresolved[ident].append(dict(kind='ambiguous-label' if sites else 'missing-label', reference=label,
                                                               candidates=sorted({site[0] for site in sites}), evidence=self.source.spans(a+m.start(),a+stop),
                                                               **({'declaration_count': len(sites)} if sites else {})))
                # Custom reference commands containing an exact known literal label.
                for m in re.finditer(r'\\([A-Za-z@]+)\*?\s*\{([^{}]+)\}', text):
                    if (m[1] in ('label', 'begin', 'end') or m[1] in self.label_commands or a+m.start() in self.display_label_declarations
                            or CITE.match(m.group()) or self.reference_re.match(m.group())):
                        continue
                    if m[2] in self.labels:
                        target, _, method = self.lookup_label(m[2])
                        if target:
                            self.edge(ident,target,'custom-label',a+m.start(),a+m.end(),label=m[2],
                                      **({'resolution_method': method} if method else {}))
                for m in CITE.finditer(text):
                    for key in m[1].split(','):
                        self.external[ident].append(dict(kind='citation', key=key.strip(), evidence=self.source.spans(a+m.start(),a+m.end())))
                for start in citation_starts[bisect_left(citation_starts, a):bisect_left(citation_starts, b)]:
                    if self.eq_inside(start) or any(left <= start < right for left, right in bibliography) or (
                            not self.hidden(ident) and self.discarded(start)):
                        continue
                    for end, key, evidence, citation in cited_names[start]:
                        if end <= b:
                            self.external_named[ident].append(dict(reference=src[start:end], source='citation', key=key,
                                                                   evidence=self.source.spans(*evidence), citation_evidence=self.source.spans(*citation)))
                            self.external[ident].append(dict(kind='citation', key=key, evidence=self.source.spans(*citation)))
                for m in NAMED.finditer(text):
                    if a+m.start() in cited_names or any(x <= a+m.start() < y for x,y in global_nonprose):
                        continue
                    if '$' in m.group() and not re.fullmatch(r'\d+(?:\.\d+)*',m[2]) and m[2] not in self.labels:
                        continue
                    typ = m[1].lower().rstrip('.')
                    kind = ALIASES.get(typ, typ)
                    kind = {'fig':'figure','def':'definition','appendix':'section'}.get(kind,kind)
                    name = m[2]
                    if name.lower() in {'is','of','in','and','for','the','this','a','an','with','that','above','below','to','on','from','as','we','by','shows','implies','states','gives','says','applies','holds','can','will','was','are','be','it','our','also','has','does','yields'} and not (len(name)==1 and name.isupper()):
                        continue
                    # Ordinary prose following a kind word is not a named reference.
                    if name[0].islower() and name not in self.labels and not self.names.get((kind,name.casefold())):
                        continue
                    literal, sites, resolution = self.lookup_label(name) if name in self.labels else (None, [], None)
                    hits = {literal} if literal else {site[0] for site in sites} if sites else self.names.get((kind,name),set()) or self.names.get((kind,name.casefold()),set())
                    restatements = self.restatements.get(' '.join(m.group().replace('~', ' ').split()), ())
                    if any(left <= a+m.start() < right for target in restatements for left, right in self.nodes[target]['ranges']):
                        continue
                    family = False
                    if not hits and len(name) == 1 and name.isalpha():
                        # A suffix explicitly generated by a case counter names
                        # a family such as Claims 1A, 2A, ... ('Claim A').
                        family_hits = {p['id'] for p in self.nodes.values() if p['kind'] == kind and re.fullmatch(r'\d+'+re.escape(name),p.get('number',''))}
                        if family_hits:
                            hits = family_hits
                            family = True
                    scoped, scope_needed, scope_method = self.scoped_claim(name, a+m.start(), a+m.end()) if kind == 'claim' and name.isdigit() else (None, False, None)
                    if scoped:
                        direct_hits = self.labels.get(name) or self.names.get((kind, name), set())
                        self.edge(ident, scoped, 'named-reference', a+m.start(), a+m.end(), reference=m.group(), resolution_method=scope_method,
                                  **({'_inherited_binding': True} if direct_hits == {scoped} else {}))
                    elif scope_needed:
                        self.unresolved[ident].append(dict(kind='ambiguous-proof-local-claim', reference=m.group(), candidates=sorted(hits), evidence=self.source.spans(a+m.start(),a+m.end())))
                    elif not hits and len(restatements) == 1:
                        self.edge(ident, restatements[0], 'named-reference', a+m.start(), a+m.end(), reference=m.group(),
                                  resolution_method='literal-restatement')
                    elif self.unattached_citation_cue(a+m.start(), a+m.end()):
                        self.unresolved[ident].append(dict(kind='unresolved-named', reference=m.group(), candidates=sorted(hits),
                                                           reason='citation not syntactically attached to the named result',
                                                           evidence=self.source.spans(a+m.start(), a+m.end())))
                    elif family:
                        for target in sorted(hits):
                            self.edge(ident,target,'named-counter-family',a+m.start(),a+m.end(),reference=m.group())
                    elif len(hits) == 1 and (not sites or literal):
                        self.edge(ident,next(iter(hits)),'named-reference',a+m.start(),a+m.end(),reference=m.group(),
                                  **({'resolution_method': resolution} if resolution else {}))
                    else:
                        self.unresolved[ident].append(dict(kind='ambiguous-named' if hits else 'unresolved-named',reference=m.group(),candidates=sorted(hits),evidence=self.source.spans(a+m.start(),a+m.end())))
                for at in self.use_starts[bisect.bisect_left(self.use_starts,a):bisect.bisect_left(self.use_starts,b)]:
                    for end,use in self.uses_at[at]:
                        if end > b or use.get('status') == 'declaration':
                            continue
                        target = self.defs.get(use.get('definition'))
                        if target:
                            self.edge(ident,target,'cached-definition-use',at,end,name=use['name'])
                        elif use.get('status') == 'no_definition_found':
                            self.definition_gaps[ident].append(dict(name=use['name'], evidence=self.source.spans(at,end)))
                for at in oldstarts[bisect.bisect_left(oldstarts,a):bisect.bisect_left(oldstarts,b)]:
                    for end,e in oldedges[at]:
                        if end > b:
                            continue
                        target = self.defs.get(e.get('definition')) or self.proof_owner.get(e.get('target')) or e.get('target')
                        if target not in self.nodes and target in self.old and self.oldranges[target]:
                            old = self.old[target]
                            # Referenced context is materialized and scanned in a later pass.
                            self.add(target, old['kind'], self.oldranges[target], origin='cached-dependency-context')
                        self.edge(ident,target,'cached-'+e.get('relation','reference'),at,end)
                if self.lex_re and n['kind'] != 'macro':
                    for m in self.lex_re.finditer(text):
                        name = m.group()
                        at = a+m.start()
                        providers = []
                        for d in self.lexical[name]:
                            supplying = self.nodes[self.defs[d['id']]]['ranges']
                            if any(x <= at < y for x,y in supplying) or self.hidden(self.defs[d['id']]):
                                continue
                            scoped = any(s['file'] == p['file'] and s['start'] <= p['start'] < p['end'] <= s['end'] for s in d.get('scope',{}).get('ranges',[]) for p in self.source.spans(at,a+m.end()))
                            prior = [x for s in [d.get('binding_span',d['span'])] for x,y in self.source.ranges(s) if x <= at]
                            if scoped and prior:
                                width = sum(s['end']-s['start'] for s in d.get('scope',{}).get('ranges',[]))
                                providers.append((width,-max(prior),self.defs[d['id']]))
                        if providers:
                            providers.sort()
                            best = [p for p in providers if p[:2] == providers[0][:2]]
                            if len({p[2] for p in best}) == 1:
                                self.edge(ident,best[0][2],'lexical-scoped-definition',at,a+m.end(),name=name)
                for m in re.finditer(r'\\[A-Za-z@]+',text):
                    options = [(pos,target) for pos,target in self.macros.get(m.group(),[]) if pos <= a+m.start() and not self.hidden(target)]
                    if options:
                        self.edge(ident,max(options)[1],'local-macro',a+m.start(),a+m.end(),name=m.group())
                # Included files have a dependency even if they contain no refs.
                for inc in self.source.includes:
                    if a <= inc['expanded_start'] < inc['expanded_end'] <= b and inc['resolved']:
                        self.edge(ident, self.owner_at(inc['expanded_start']) or ident, 'included-source')
            if n['kind'] == 'section':
                for other in self.nodes.values():
                    if other['id'] != ident and other['kind'] in RESULTS | {'definition','notation','algorithm','figure','table'} and any(a <= x < y <= b for a,b in n['ranges'] for x,y in other['ranges']):
                        self.edge(ident,other['id'],'section-contents')
        # Deduplicate evidence and diagnostics; order remains deterministic.
        for table in (self.edges,self.unresolved,self.external,self.definition_gaps,self.templates,self.external_named):
            for nid, items in table.items():
                import json
                table[nid] = list({json.dumps(x,sort_keys=True):x for x in items}.values())
        self.relabel_hypothesis_references()

    def unattached_citation_cue(self, start, end):
        """Keep old, unconfirmed external cues unresolved rather than guessing an internal target."""
        src = self.source.clean
        tail = src[end:end+200]
        prefix = src[max(0, start-200):start]
        if (re.match(r'[\s~${}^*(),.;]*(?:(?:in|of|from)[\s~]*)?\\(?:[A-Za-z]*cite)', tail)
                or re.match(r'\s*from[~\s]+the[~\s]+same[~\s]+paper', tail) or re.search(r'\btheir\s*$', prefix)
                or re.search(r'of[~\s]+Article[~\s]+[IVX]+', tail) or re.search(r'Article[~\s]+[IVX]+[~\s]*\(\s*$', prefix)
                or re.search(r'(?:Graphs?|Combin|Journal|Math)\b.*\b(?:19|20)\d{2}\b', tail, re.S)
                or any(left <= start < right for left, right in self.cited_titles)):
            return True
        preceding = list(CITE.finditer(prefix))
        return bool(preceding and re.fullmatch(r'[\s~,;()]*|\s*\(\s*see\s+(?:in\s+particular\s+)?(?:the\s+)?proof\s+of\s*',
                                               prefix[preceding[-1].end():], re.I))

    # ---- Citations of another result's hypotheses or notation -----------------------------------
    # "Under the assumptions of Theorem X", "with the notation of Lemma X", "in the setting of X",
    # "let u be as in Lemma X" adopt X's hypotheses or notation; they do not use X's conclusion. Such a
    # citation keeps its edge (target, evidence) but its method becomes 'hypothesis-reference' (the
    # original method is kept as 'citation_method'), so it is not counted as a dependency. Checking the
    # hypotheses in order to apply X ("all the conditions in Proposition X are satisfied", "we are in
    # the setting of Lemma X") stays a dependency. Deterministic regular expressions on the source text
    # immediately before (and after) the citation; no model.
    HYPOTHESIS_METHODS = ('explicit-label', 'cached-reference', 'named-reference', 'custom-label')
    HYPOTHESIS_NAME = r'(?:(?:Theorems?|Thms?\.?|Lemmas?|Lem\.?|Propositions?|Props?\.?|Corollar(?:y|ies)|Cor\.?|Claims?|Remarks?|Sections?|Steps?|Definitions?)\s*|\(|)$'
    HYPOTHESIS_BEFORE = (
        # adopting the hypotheses or notation (the diagnosis' strict pattern, 10 of 10 right)
        re.compile(r'\b(?:under|with|assume[sd]?|assuming|keep|retain)\s+(?:that\s+)?(?:we\s+are\s+under\s+)?(?:all\s+)?(?:the\s+)?(?:same\s+)?(?:standing\s+)?(?:assumptions?|hypothes[ie]s|conditions|setting|notations?)\s+(?:of|in|as\s+in|from)\s+(?:the\s+)?' + HYPOTHESIS_NAME, re.I),
        # "In the setting of Theorem X, ..." (not "we are in the setting of", which checks it)
        re.compile(r'(?:^|[.;:,]\s*|\b(?:and|but|now|that|then)\s+)in\s+the\s+(?:same\s+)?(?:setting|situation|framework)\s+(?:of|as\s+in)\s+(?:the\s+)?' + HYPOTHESIS_NAME, re.I),
        # "(assumption of Theorem X)", "contradicts the assumptions of Theorem X"
        re.compile(r'(?:\(|\bcontradict\w*\s+)(?:the\s+|our\s+)?(?:standing\s+)?(?:assumptions?|hypothes[ie]s)\s+(?:of|in)\s+(?:the\s+)?' + HYPOTHESIS_NAME, re.I),
        # "let u, v be as in Lemma X"
        re.compile(r'\blet\b[^.;]{0,80}?\b(?:be|are)\s+as\s+(?:in|given\s+in|defined\s+in)\s+(?:the\s+)?' + HYPOTHESIS_NAME, re.I),
    )
    HYPOTHESIS_APPLIED = re.compile(r'^[^\w]{0,12}(?:\([a-z0-9ivx]{1,4}\)\s*)?(?:are|is|were|was|will\s+be|can\s+be|hold|holds)\s+(?:\w+\s+){0,2}?(?:satisfied|fulfilled|met|verified|valid|true)\b', re.I)
    HYPOTHESIS_CHECKING = re.compile(r'\b(?:are|is|be|being|were|was)\s+(?:now\s+|thus\s+|therefore\s+|hence\s+|then\s+|indeed\s+|exactly\s+|precisely\s+)?in\s+the\s+(?:same\s+)?(?:setting|situation|framework)\b[^.;]*$', re.I)

    # Notation references that do not start with "let": "u and c are functions as in (i) of Theorem X",
    # "for the same polynomials P as in Theorem X". A noun naming an object, then "as in" the result.
    HYPOTHESIS_NOTATION = (
        re.compile(r'\b(?:functions?|polynomials?|operators?|constants?|sets?|domains?|spaces?|measures?|sequences?|maps?|mappings?|weights?|kernels?|coefficients?|parameters?|data|curves?|surfaces?|metrics?|famil(?:y|ies)|exponents?|potentials?|matri(?:x|ces)|vectors?\s+fields?|cut-?offs?|notations?|symbols?|set-?ups?|set\s+up)\s+(?:\$[^$]{1,60}\$\s+)?(?:(?:be|are|is)\s+)?(?:as|given|defined|introduced)\s+in\s+(?:[^\s.;]{1,30}\s+of\s+)?(?:the\s+)?' + HYPOTHESIS_NAME, re.I),
        # "With $t_*$ as in Lemma X, define", "define $Z(t)$ as in Lemma X"
        re.compile(r'\bwith\s+\$[^$]{1,60}\$(?:\s*(?:,|and)\s*\$[^$]{1,60}\$){0,4}\s+(?:as\s+in|given\s+in|defined\s+in)\s+(?:the\s+)?' + HYPOTHESIS_NAME, re.I),
        re.compile(r'\bdefine\s+(?:the\s+\w+\s+)?\$[^$]{1,60}\$\s+as\s+in\s+(?:the\s+)?' + HYPOTHESIS_NAME, re.I),
        # "where $A, B, C$ are as in Lemma X"
        re.compile(r'\bwhere\s+(?:\$[^$]{1,80}\$\s*(?:,|and)?\s*){1,6}(?:is|are)\s+(?:defined\s+|given\s+|chosen\s+)?as\s+in\s+(?:the\s+)?' + HYPOTHESIS_NAME, re.I),
        # "x and y are the same as in Lemma X", "F is the same as that in Lemma X"
        re.compile(r'\b(?:is|are)\s+(?:exactly\s+)?the\s+same\s+as\s+(?:that|those|the\s+ones?)?\s*(?:in|of)\s+(?:the\s+)?' + HYPOTHESIS_NAME, re.I),
        re.compile(r'\bthe\s+same\s+(?!(?:[\w-]+\s+){0,2}?(?:proofs?|arguments?|reasoning|methods?|ideas?|techniques?|way|manner|lines|computations?|strategy|approach)\b)(?:[\w-]+\s+){0,2}(?:\$[^$]{1,60}\$\s+)?as\s+in\s+(?:the\s+)?' + HYPOTHESIS_NAME, re.I),
    )

    def hypothesis_reference(self, at, end):
        src = self.source.clean
        before = re.sub(r'\s+', ' ', re.sub(r'~', ' ', src[max(0, at-160):at]))
        after = re.sub(r"\s+", " ", src[end:end+80])
        if not any(rx.search(before) for rx in self.HYPOTHESIS_BEFORE + self.HYPOTHESIS_NOTATION):
            return False
        if self.HYPOTHESIS_APPLIED.search(after) or self.HYPOTHESIS_CHECKING.search(before):
            return False
        return True

    # ---- Other citations that are not uses of the cited result's conclusion --------------------------
    # proof-hint (not a logical dependency; it helps the
    # reader recover the proof, like a hint): "as in the proof of X", "the proof of X carries
    # over", "arguing as in X", "similarly to (the proof of) X", "following the argument of X", "by the same
    # argument as in X". The pattern must end at the citation, so in "as in the proof of X, by Lemma Y we
    # get" only X is a hint and Y stays a dependency; "by (the proof of) Lemma X we have" stays a dependency.
    # forward-mention: "which will be used in the proof of X", "from which we prove X".
    # Each keeps its edge and evidence; method becomes the kind, the original method is citation_method.
    # One reference token. Each token is matched atomically, so the scan is linear: the old form let an
    # abbreviated name's period ("Lem.") match in two places, and a long list followed by prose backtracked
    # exponentially. Python 3.9 has no atomic groups or possessive quantifiers, so
    # atomicity is emulated with a lookahead that captures the token and a back-reference that consumes it: a
    # lookahead is never re-entered on backtracking. Alternatives that share a prefix are ordered longest first
    # ("lemmata" before "lemmas?", "(ii)" before "("), so committing to the first match covers the same strings.
    CITE_TOKEN = (r'(?=(?P<tok>\\(?:[a-zA-Z]*ref|nameref)\*?\s*\{[^{}]*\}(?:\s*\([^()]{0,6}\))?|\([a-z0-9ivx]{1,4}\)|\s+|[~(\[{,;]|\\[,;:! ]'
                  r'|\b\d+(?:\.\d+)*[a-z]?\b|\b(?:and|or|both|resp\.?)\b'
                  r'|\b(?:theorems?|thms?\.?|lemmata|lemmas?|lems?\.?|propositions?|props?\.?|corollar(?:y|ies)|cors?\.?|claims?|facts?|observations?|remarks?|steps?|sections?)\.?))(?P=tok)')
    CITE_TAIL = re.compile(r'(?:' + CITE_TOKEN + r')+$', re.I)
    # The scope of a hint (or forward-mention / reduction) cue is the citation list it directly governs. CITE_TAIL
    # strips the whole run of references between the cue and the citation; the scope ends inside that run at
    # "; " and at a two-item ", and" / ", or" ("similar to (4.2), and Proposition 2.7, we get": the cue governs
    # the equation, Proposition 2.7 is a separate object). A series "X, Y, and Z" (an earlier comma in the run)
    # and a comma-free list "Lemmas X and Y" stay one governed list.
    SCOPE_BREAK = re.compile(r';|,\s*(?:and|or)\b', re.I)

    @staticmethod
    def _mask(text):
        """Blank brace groups and short parentheses (keeping length) so their commas are not list commas."""
        return re.sub(r'\{[^{}]*\}|\([^()]{0,12}\)', lambda m: ' ' * len(m[0]), text)

    def scoped_before(self, raw):
        """`raw` with its trailing reference run stripped, ending where the governing cue's scope ends."""
        m = self.CITE_TAIL.search(raw)
        if not m:
            return raw + ' '
        tail = self._mask(raw[m.start():])
        breaks = list(self.SCOPE_BREAK.finditer(tail))
        if breaks:
            b = breaks[-1]
            if b[0] == ';' or ',' not in tail[:b.start()]:
                return raw[:m.start() + b.end()] + ' '
        return raw[:m.start()] + ' '

    def list_break(self, gap):
        """Whether a cf./see-also gap leaves the cue's reference list at "; " or a two-item ", and" / ", or"."""
        gap = self._mask(gap)
        breaks = list(self.SCOPE_BREAK.finditer(gap))
        return bool(breaks) and (breaks[-1][0] == ';' or ',' not in gap[:breaks[-1].start()])

    PW = r'(?:proofs?|arguments?|reasoning|derivations?|computations?|methods?|ideas?|techniques?|lines|approach|strategy|steps)'
    OF = r'(?:of|in|for|from|used\s+in|given\s+in|employed\s+in)'
    HINT_PROOF = r'(?:[\w-]+\s+){0,4}?' + PW + r'\s+' + OF + r'\s+(?:the\s+)?$'
    HINT_OPT = r'(?:(?:that|those|the\s+ones?|what\s+(?:was|we)\s+(?:done|did))\s+)?(?:(?:in|for|of)\s+)?(?:the\s+)?(?:(?:[\w-]+\s+){0,3}?' + PW + r'\s+' + OF + r'\s+)?(?:the\s+)?$'
    PROOF_HINT = (
        # "as in the proof of X", "as was done in the first step of the proof of X"
        re.compile(r'\b(?:as|like)\s+(?:(?:was|we\s+did|is|are)\s+)?(?:(?:done|carried\s+out)\s+)?(?:in|for)\s+(?:the\s+)?' + HINT_PROOF, re.I),
        # "similarly to (the proof of) X", "analogously to", "identical to that of X", "along the lines of"
        re.compile(r'(?:\b(?:similar(?:ly)?|analogous(?:ly)?|identical(?:ly)?|in\s+the\s+same\s+(?:way|manner|fashion)|along\s+the\s+(?:same\s+)?lines|parallel(?:s|ing)?)\s+(?:to|as|with|of|in|for)\s+(?:in\s+)?|\b(?:proofs?|arguments?|reasoning|computations?)\s+(?:[\w-]+\s+){0,3}?(?:is|are)\s+(?:almost\s+|essentially\s+|nearly\s+|exactly\s+|basically\s+)?the\s+same\s+as\s+(?:in\s+)?)' + HINT_OPT, re.I),
        # "arguing as in X", "proceeding similarly to X", "we argue exactly as in the proof of X"
        re.compile(r'\b(?:argu(?:e|ing)|proceed(?:ing|s)?|reason(?:ing)?|work(?:ing)?)\s+(?:(?:exactly|verbatim|essentially|precisely|now|again|then|just)\s+)?(?:as|like|similarly(?:\s+(?:to|as))?|analogously(?:\s+to)?)\s+(?:(?:in|for|to|with)\s+)?' + HINT_OPT, re.I),
        # "following / mimicking / adapting / repeating / modifying the proof of X"
        re.compile(r'\b(?:following|we\s+follow|follow\s+(?=the\b|closely\b)|mimic(?:k?ing|s)?|imitat(?:e|ing|es)|adapt(?:ing|s)?|repeat(?:ing|s)?|modif(?:y|ying|ies)|go(?:ing)?\s+through|redo(?:ing)?|copy(?:ing)?)\s+(?:(?:closely|exactly|verbatim|carefully|again|now)\s+)?(?:the|an?|that|those)\s+' + HINT_PROOF, re.I),
        # "by the same argument as in X", "the same proof as for X", "a similar argument to that of X"
        re.compile(r'\b(?:same|similar|analogous)\s+(?:[\w-]+\s+){0,2}?' + PW + r'\s+(?:as|to)\s+' + HINT_OPT, re.I),
        # "the proof now proceeds as in Step 2 of Theorem X"
        re.compile(r'\b(?:argu(?:e|es|ing)|proceed(?:s|ing)?|reason(?:ing)?)\s+(?:(?:now|then|again|exactly|essentially)\s+)?as\s+in\s+[^.;]{0,40}?\b(?:of|in)\s+(?:the\s+)?$', re.I),
        # "integrating by parts twice as in Lemma X", "estimating as in the proof of X"
        re.compile(r'\b(?:integrat|differentiat|expand|comput|calculat|rewrit|decompos|split|iterat|estimat|argu|proceed|reason)\w*\b[^.;,$]{0,40}?\bas\s+(?:in|for)\s+(?:the\s+)?(?:(?:[\w-]+\s+){0,3}?' + PW + r'\s+' + OF + r'\s+)?(?:the\s+)?$', re.I),
        # "apply the same arguments used to prove X"
        re.compile(r'\b(?:same|similar|analogous)\s+(?:[\w-]+\s+){0,2}?' + PW + r'\s+(?:used|employed|given|developed)\s+(?:to\s+(?:prove|show|establish)|in|for)\s+(?:the\s+)?(?:proofs?\s+of\s+)?(?:the\s+)?$', re.I),
        # "using the methods in the proof of X", "follows from the arguments used in the proof of X"
        re.compile(r'\b(?:using|use|employ\w*|with|via|from)\s+(?:the\s+)?(?:same\s+)?(?:methods?|ideas?|techniques?|arguments?|strategy|approach|reasoning)\s+(?:used\s+|developed\s+|given\s+)?(?:of|in|from|for)\s+(?:the\s+)?(?:(?:[\w-]+\s+){0,3}?proofs?\s+(?:of|in)\s+)?(?:the\s+)?$', re.I),
    )
    # Sentence-initial "As in X, we consider ...": the method of X is reused (needs the comma after X).
    HINT_LEADING = re.compile(r'(?:^|[.;:]\s+|\\begin\s*\{proof\}(?:\[[^\]]*\])?\s*|\]\s*|\$\$\s*|\\end\s*\{[^{}]*\}\s*)(?:(?:and|but|now|then|here|thus|again)\s+)?(?:just\s+|exactly\s+|precisely\s+)?as\s+(?:in|for)\s+(?:the\s+)?$', re.I)
    HINT_LEADING_AFTER = re.compile(r'^\s*(?:\([^()]{0,8}\)\s*)?,')
    # "the proof of X carries over / goes through / can be adapted / is similar"
    HINT_SUBJECT = re.compile(r'\b(?:the\s+)?(?:[\w-]+\s+){0,2}?(?:proofs?|arguments?)\s+(?:of|in|for)\s+(?:the\s+)?$', re.I)
    HINT_VERB = re.compile(r'^[^\w$]{0,3}(?:\([^()]{0,8}\)\s*)?(?:(?:also|still|then|now|again|easily|readily|directly)\s+)?(?:carr(?:y|ies)\s+over|goes?\s+through|works?\s+(?:verbatim|similarly|here|also|as\s+well|in\s+this)|can\s+be\s+(?:\w+\s+)?(?:adapted|repeated|modified|followed|carried|extended|reproduced|mimicked)|(?:is|are)\s+(?:almost\s+|essentially\s+|very\s+|quite\s+)?(?:similar|analogous|identical|the\s+same|adaptable)|extends?\s+(?:to|verbatim|directly|immediately)|adapts)\b', re.I)
    FORWARD_MENTION = (
        re.compile(r'\b(?:will|shall|would)\s+(?:also\s+|only\s+|then\s+|later\s+)?(?:be\s+)?(?:used|needed|useful|crucial|important|essential|employed|applied|required|invoked|instrumental|fundamental|helpful)\s+(?:[\w-]+\s+){0,4}?(?:in|for|to\s+(?:prove|show|establish|obtain|derive)|when\s+proving|towards?)\s+(?:the\s+)?(?:[\w-]+\s+){0,2}?(?:(?:proofs?|derivation)\s+of\s+)?(?:the\s+)?$', re.I),
        re.compile(r'\b(?:from|with|using|by)\s+which\s+(?:we|one)\s+(?:(?:will|can|shall|then|finally|immediately|easily|now)\s+)*(?:prove|deduce|derive|obtain|conclude|get|establish|complete|finish|show)\s+(?:(?:the\s+)?proofs?\s+of\s+)?(?:the\s+)?$', re.I),
        # "which is a key step to prove the separation of variables (see Theorem X)"
        re.compile(r'\b(?:key|main|crucial|essential|central|fundamental)\s+(?:step|ingredient|tool|estimate|point|role)s?\s+(?:(?:in\s+order\s+)?to(?:wards)?|in|for)\b[^.;()]{0,120}?\(\s*see\s+$', re.I),
        re.compile(r'\b(?:is|are|was|were)\s+(?:only\s+|also\s+|mainly\s+)?(?:used|needed|required|employed|applied|invoked)\s+(?:later\s+|below\s+|only\s+)?(?:in|for)\s+(?:the\s+)?(?:[\w-]+\s+){0,2}?proofs?\s+of\s+(?:the\s+)?$', re.I),
    )

    # see-also-reference: a citation governed by
    # "cf." or "see also" -- the cue directly before the reference, or heading a parenthetical,
    # footnote or list of references: "(cf. Lemma 6.11 and Theorem 7.2)", "See also Theorem 7.3, which ...".
    # Plain "see Theorem X" is not covered. The cue's scope is the reference list that follows it: it ends at a
    # closing parenthesis or brace that closes the cue's group, at ; : ! ? or a sentence end, at a paragraph or
    # environment boundary, and at any word that is not part of a list of references (so "cf. [X], and by Lemma
    # Y we get" leaves Y a dependency).
    # Only "cf." (cf, \cf, cf.~, {cf.}) and "see also" are cues. A comparison ("compare
    # with", "comparing X with Y") is an ordinary citation and stays a dependency.
    SEE_ALSO_CUE = re.compile(r'(?<![\w@])(?:\\?cf\b\.?|see\s+also\b)', re.I)
    # A TeX group around the cue alone, "{cf.}", "\emph{see also}", "{\it cf.}": its closing brace is not the
    # end of the citation group ("({cf.}~(R1) in Figure 1)").
    # Only a text group: not a sub/superscript ("$A^{cf}$ in (6)" is not a cue, 2111.15511), only text-style
    # macros, and the cue must carry its period or be "see also".
    SEE_ALSO_CUE_OPEN = re.compile(r'(?:\\(?:emph|text(?:it|rm|bf|sl|up|normal)?|mbox)\s*|(?:^|[^^_\\{A-Za-z@]))\{\s*(?:\\(?:it|em|rm|bf|sl|sf|normalfont)\b\s*)?$')
    SEE_ALSO_CUE_CLOSE = re.compile(r'^\s*\}')
    SEE_ALSO_DROP = re.compile(r'\\(?:[a-zA-Z]*cite[a-zA-Z]*|bibentry|[cC]ref|[cC]refrange|[aA]utoref|[vV]ref|[eE]qref|ref|pageref|nameref)\*?(?:\s*\[[^\[\]]*\])*\s*\{[^{}]*\}|\$[^$]{0,40}\$|\\(?:[,;:! ]|S\b|/)|\\(?:text(?:rm|it|bf)?|emph|rm|it|bf|em|mbox)\b')
    SEE_ALSO_STOP = re.compile(r'[;:!?]|\.\s+[A-Z]|\n\s*\n|\\(?:begin|end|item|par)\b|\\\\', re.S)
    SEE_ALSO_WORDS = frozenset((
        'also e g eg i ie for instance example examples the a an and or as well resp respectively in of with to at on '
        'its our their this that these those there therein below above later especially particularly particular notably '
        'more generally general details detail further similar related same '
        'lemma lemmas lemmata lem theorem theorems thm thms proposition propositions prop props corollary corollaries cor '
        'claim claims remark remarks rem example examples definition definitions def defn section sections sect sec '
        'chapter chapters ch appendix eq eqs equation equations formula formulas formulae inequality inequalities '
        'estimate estimates identity identities proof proofs discussion statement statements part parts item items '
        'step steps page pages p pp assertion assertions case cases property properties result results fact facts '
        'observation observations display line lines footnote figure fig table ref refs reference references paper '
        'book subsection subsections paragraph conjecture problem question hypothesis hypotheses condition conditions '
        'note notes exercise exercises'
    ).split())

    def see_also(self, at):
        """Whether the citation starting at `at` lies inside the scope of a cf./see-also cue."""
        window = self.source.clean[max(0, at - 320):at]
        cues = list(self.SEE_ALSO_CUE.finditer(window))
        if not cues:
            return False
        cue = cues[-1]
        gap = window[cue.end():]
        if (cue[0].endswith('.') or cue[0][-1:].lower() == 'o') and self.SEE_ALSO_CUE_OPEN.search(window[:cue.start()]) \
                and self.SEE_ALSO_CUE_CLOSE.match(gap):
            gap = gap[self.SEE_ALSO_CUE_CLOSE.match(gap).end():]
        gap = self.SEE_ALSO_DROP.sub(' ', gap).replace('~', ' ')
        gap = re.sub(r'\bthe\s+(?:following|preceding|previous)\b', ' ', gap, flags=re.I)
        if self.SEE_ALSO_STOP.search(gap) or self.list_break(gap):
            return False
        depth = 0
        for c in gap:
            depth += c in '([{'
            depth -= c in ')]}'
            if depth < 0:
                return False
        return all(w.lower() in self.SEE_ALSO_WORDS or len(w) == 1 for w in re.findall(r'[A-Za-z]+', gap))

    # reduction-reference: a result whose STATEMENT reduces another result X to itself --
    # "it suffices to prove Theorem X for ...", "it is enough to show X", "Theorem X follows once/if ...",
    # "the proof of Theorem X reduces to ...", "to prove Theorem X it suffices to" -- does not use X; X uses it.
    # Every citation of X by that result, in its statement and in its own proof ("assume that Theorem X is true
    # for that small class", "we now apply Theorem X to the new pair"), gets this kind. X's citation of the
    # result stays a dependency.
    REDUCTION_BEFORE = (
        re.compile(r'\b(?:it|this)\s+(?:therefore\s+|thus\s+|hence\s+|then\s+|now\s+|only\s+)?(?:suffices|is\s+(?:therefore\s+|thus\s+|hence\s+|then\s+)?(?:enough|sufficient))\s+(?:(?:for\s+us\s+)?to\s+)(?:(?:only|just)\s+)?(?:prove|show|establish|verify|check|obtain)\s+(?:(?:that|only)\s+)?(?:the\s+)?(?:(?:assertions?|statements?|claims?|conclusions?|proof)\s+(?:of|in)\s+)?(?:the\s+)?$', re.I),
    )
    REDUCTION_TO_PROVE = re.compile(r'\b(?:in\s+order\s+)?to\s+(?:prove|show|establish)\s+(?:the\s+)?$', re.I)
    REDUCTION_AFTER = re.compile(r'^[\s,)]*(?:\([^()]{0,8}\)\s*)?(?:(?:then\s+|therefore\s+|thus\s+)?(?:follows|holds|is\s+true|is\s+valid)\s+(?:(?:once|if|provided|as\s+soon\s+as)\b)|(?:(?:can|may)\s+be\s+)?reduc(?:es|ed)\s+to\b)', re.I)
    REDUCTION_IT_SUFFICES = re.compile(r'^[\s,)]*(?:\([^()]{0,8}\)\s*)?,?\s*(?:it|we\s+see\s+that\s+it)\s+(?:suffices|is\s+(?:enough|sufficient))\b', re.I)

    def reduction_targets(self, owner):
        """Results that the owner's statement reduces to the owner (cached per owner)."""
        cache = self.__dict__.setdefault('_reduction_cache', {})
        if owner in cache:
            return cache[owner]
        found = set()
        node = self.nodes.get(owner)
        src = self.source.clean
        if node and node['kind'] in RESULTS:
            stmt = node['ranges']
            for e in self.edges[owner]:
                if e.get('citation_method', e['method']) not in self.HYPOTHESIS_METHODS or e['target'] not in self.nodes or e['target'] == owner:
                    continue
                if self.nodes[e['target']]['kind'] not in RESULTS:
                    continue
                for a, b in (r for s in e.get('evidence') or () for r in self.source.ranges(s)):
                    if not any(x <= a < y for x, y in stmt):
                        continue
                    raw = re.sub(r'\s+', ' ', re.sub(r'~|\\[,;:! ]', ' ', src[max(0, a - 240):a]))
                    before = self.scoped_before(raw)
                    after = re.sub(r'\s+', ' ', re.sub(r'~|\\[,;:! ]', ' ', src[b:b + 120]))
                    if any(rx.search(before) for rx in self.REDUCTION_BEFORE) or self.REDUCTION_AFTER.search(after) \
                            or (self.REDUCTION_TO_PROVE.search(before) and self.REDUCTION_IT_SUFFICES.search(after)):
                        found.add(e['target'])
        cache[owner] = found
        return found

    def citation_kind(self, owner, at, end, target):
        src = self.source.clean
        raw = re.sub(r'\s+', ' ', re.sub(r'~|\\[,;:! ]', ' ', src[max(0, at-240):at]))
        before = self.scoped_before(raw)
        after = re.sub(r'\s+', ' ', src[end:end+120])
        if any(rx.search(before) for rx in self.PROOF_HINT) or (self.HINT_SUBJECT.search(before) and self.HINT_VERB.search(after)) \
                or (self.HINT_LEADING.search(before) and self.HINT_LEADING_AFTER.search(after)):
            return 'proof-hint'
        if any(rx.search(before) for rx in self.FORWARD_MENTION):
            return 'forward-mention'
        if self.hypothesis_reference(at, end):
            return 'hypothesis-reference'
        if target in self.reduction_targets(owner):
            return 'reduction-reference'
        if self.see_also(at):
            return 'see-also-reference'
        # Shared section proof: one heading proof attached to several results it names. A citation of
        # another co-named result there is a dependency only if that result's own sub-part of the
        # section (its titled proof or sub-heading) ends before the citation; otherwise it is the
        # shared text naming its own targets ('shared-proof-reference').
        for pieces, co, done in self.shared_scopes.get(owner, ()):
            if target in co and any(x <= at < y for x, y in pieces):
                if target in done and done[target] <= at:
                    return None
                # 'the proofs of A and B, from which we easily prove T': later in the same sentence the
                # owner is said to follow from the cited result, so the citation is a prerequisite of T.
                if self.follows_owner(owner, end):
                    return None
                # Only with positive evidence that the text names the co-proved result as something being
                # proved ('we prove X', 'X can be proved by', 'in the case of X'); 'according to X' applies it.
                if self.shared_announcement(before, after):
                    return 'shared-proof-reference'
                return None
        return None

    # A shared section proof names its co-proved results; it also applies them. Announcing cues (before the
    # citation, in its sentence, with no applying word in between, or right after it) mark the former.
    SHARED_ANNOUNCE = re.compile(r'\b(?:prov(?:e|es|ed|en|ing)|proofs?|show(?:s|n|ing)?|establish\w*|deduc\w*|conclud\w*|deriv\w*|finish\w*|complet\w*|obtain\w*|reduc\w*|lead(?:s|ing)?\s+to|turn(?:s|ing)?\s+to|deal(?:s|ing)?\s+with|address\w*|in\s+the\s+case\s+of|(?:is|are)\s+(?:just|exactly|precisely|simply)|restat\w*)\b', re.I)
    SHARED_APPLY = re.compile(r'\b(?:according\s+to|by|from|using|uses?|thanks\s+to|appl(?:y|ying|ied|ies)|in\s+view\s+of|due\s+to|because|since|via|invok\w*|ensures?|implies|imply|gives?|yields?|combin\w*|together\s+with|with\s+the\s+help\s+of)\b', re.I)
    SHARED_AFTER = re.compile(r'^[\s,)]*(?:\([^()]{0,8}\)\s*)?(?:(?:can|will|may|could)\s+(?:then\s+|now\s+|also\s+)?be\s+(?:\w+\s+)?(?:proved|proven|shown|obtained|established|deduced|derived)|(?:is|are)\s+(?:then\s+|now\s+|thus\s+)?(?:proved|proven|shown|established|obtained|(?:an?\s+(?:\w+\s+)?)?consequences?\b)|stems?\s+from|follows?\b)', re.I)

    SHARED_BACKWARD = re.compile(r'(?:shown|proved|proven|established|obtained|derived|deduced)\s+(?:in|by|at)\s+(?:the\s+)?$', re.I)

    SHARED_CONSEQUENCE = re.compile(r'(?:\bfrom\s+which|\bwhence|\bwhich\s+(?:together\s+)?(?:imply|implies|yield|yields|give|gives))\b[^.;]{0,100}?\\[A-Za-z]*ref\*?\s*\{([^{}]*)\}', re.I)

    def follows_owner(self, owner, end):
        """Whether the citation ending at `end` is followed, in its sentence, by 'from which ... <owner>'."""
        rest = self.source.clean[end:end + 400]
        rest = re.split(r'[.;!?](?=\s)|\n\s*\n', rest)[0]
        own = {l for l, ids in self.labels.items() if ids == {owner}}
        return any(any(x.strip() in own or x in own for x in m[1].split(',')) for m in self.SHARED_CONSEQUENCE.finditer(rest))

    def shared_announcement(self, before, after):
        sentence = re.split(r'(?:[.;:!?](?=\s)|\\end\s*\{[^{}]*\}|\\\]|\$\$)', before)[-1]
        found = list(self.SHARED_ANNOUNCE.finditer(sentence))
        # 'As shown in Theorem B', 'proved in Lemma C': a past participle pointing back at where the
        # cited result was established applies it; it does not announce it.
        if found and self.SHARED_BACKWARD.match(sentence, found[-1].start()):
            return False
        if found and len(sentence) - found[-1].end() <= 120 and not self.SHARED_APPLY.search(sentence[found[-1].end():]):
            return True
        return bool(self.SHARED_AFTER.search(after))

    def relabel_hypothesis_references(self):
        for owner in sorted(self.edges):
            if owner not in self.nodes:
                continue
            own = self.nodes[owner]['ranges'] + self.nodes[owner]['proof_ranges']
            for e in self.edges[owner]:
                if e['method'] not in self.HYPOTHESIS_METHODS or not e.get('evidence') or e['target'] not in self.nodes:
                    continue
                ranges = sorted(r for s in e['evidence'] for r in self.source.ranges(s))
                ranges = [r for r in ranges if any(x <= r[0] < y for x, y in own)] or ranges
                if not ranges:
                    continue
                # The cf./see-also rule covers every internal citation, equations, items and sections
                # included ("(cf. (4.1) and (4.2))"); the other kinds stay limited to results.
                if self.nodes[e['target']]['kind'] not in RESULTS:
                    kind = 'see-also-reference' if self.see_also(ranges[0][0]) else None
                else:
                    kind = self.citation_kind(owner, *ranges[0], e['target'])
                if kind:
                    e['citation_method'] = e['method']; e['method'] = kind

    def guard_new_reference_cycles(self):
        """Keep inherited dependencies before testing newly resolved bindings for cycles."""
        adjacency = {ident: set() for ident in self.edges}
        pending = []
        for ident, edges in self.edges.items():
            for edge in edges:
                inherited = edge.pop('_inherited_binding', False)
                if is_dependency(edge):
                    if inherited or not edge.get('resolution_method'):
                        adjacency[ident].add(edge['target'])
                    else:
                        pending.append((ident, edge))
        pending.sort(key=lambda binding: binding[1]['resolution_method'] in NEW_REFERENCE_METHODS)
        for ident, edge in pending:
            target = edge['target']
            if target in adjacency[ident]:
                continue
            seen, todo = set(), [target]
            while todo:
                current = todo.pop()
                if current == ident:
                    edge.update(citation_method=edge['method'], method='cyclic-reference', statement_only=True)
                    break
                if current not in seen:
                    seen.add(current)
                    todo.extend(adjacency.get(current, ()))
            else:
                adjacency[ident].add(target)

    def serial_node(self, ident):
        n = self.nodes[ident]
        context = [edge for edge in self.edges[ident] if edge['method'] in CONTEXT_LINK_METHODS]
        return {**{k:v for k,v in n.items() if k not in ('ranges','proof_ranges')},
                'proof_status': 'attached-source-proof' if n['proof_ranges'] else 'source-delegates-or-discusses-proof' if any(e['method']=='source-proof-context' for e in self.edges[ident]) else 'no-attached-source-proof' if n['kind'] in RESULTS else 'not-a-result',
                'statement': [self.source.part(a,b) for a,b in n['ranges']],
                'proof': [self.source.part(a,b) for a,b in merge(n['proof_ranges'])],
                'dependencies': [edge for edge in self.edges[ident] if edge['method'] not in CONTEXT_LINK_METHODS],
                **({'context_links': context} if context else {}), 'unresolved_internal':self.unresolved[ident],
                'external_citations':self.external[ident], 'definition_gaps':self.definition_gaps[ident],
                'parameterized_reference_templates':self.templates[ident], 'external_named_references':self.external_named[ident]}

    def closure(self, root):
        """SCC condensation gives dependency order without hiding cyclic references."""
        # Iterative Tarjan (same visiting order as the recursive form); it never touches the
        # process recursion limit, so later work in the same process is unaffected.
        index = {}; low = {}; stack = []; onstack = set(); components = []
        def successors(v):
            return iter(sorted({e['target'] for e in self.edges[v] if is_dependency(e)}))
        index[root] = low[root] = 0; stack.append(root); onstack.add(root)
        work = [(root, successors(root))]
        while work:
            v, it = work[-1]
            for w in it:
                if w not in index:
                    index[w] = low[w] = len(index); stack.append(w); onstack.add(w)
                    work.append((w, successors(w)))
                    break
                elif w in onstack:
                    low[v] = min(low[v], index[w])
            else:
                work.pop()
                if work:
                    u = work[-1][0]; low[u] = min(low[u], low[v])
                if low[v] == index[v]:
                    comp = []
                    while True:
                        w = stack.pop(); onstack.remove(w); comp.append(w)
                        if w == v:
                            break
                    components.append(sorted(comp))
        return components

    def context_targets(self, ids):
        """Packet context: one-hop targets of the non-dependency edges (proof hints, forward mentions, ...)
        leaving the closure ids, not traversed further. Both packet writers use this."""
        inside = set(ids)
        return sorted({e['target'] for i in ids for e in self.edges[i]
                       if not is_dependency(e) and e['target'] in self.nodes and e['target'] not in inside})

    def packet_context(self, ids, serialized):
        statement_only = {edge['target'] for ident in ids for edge in self.edges[ident] if edge.get('statement_only')}
        out = []
        for ident in self.context_targets(ids):
            node = serialized[ident]
            if ident in statement_only:
                parts = []
                for a, b in self.nodes[ident]['ranges']:
                    nested = merge((left, right) for left, right, _, _ in self.proof_units if a < left < right < b)
                    for start, end in nested + [(b, b)]:
                        if a < start:
                            parts.append(self.source.part(a, start))
                        a = end
                node = dict(node, statement=parts, proof=[], dependencies=[], proof_status='statement-only-context')
                node.pop('context_links', None)
            out.append(node)
        return out
