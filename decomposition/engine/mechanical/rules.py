"""Three candidate structuring rules for a version 2 (17 Nov 2026). NO model calls.

None of this changes the canonical extraction: round5/document.py and round7/extraction/graph.py are imported
unchanged; the rules run on the mechanical document before graph construction (styled proofs) or in a subclass of
the round 7 Graph (prose definitions, restated results). structure.py applies them only when asked (--rules).

  defs     prose definitions: emphasised terms in defining sentences, 'we let X denote', 'X := ...',
           'Notation.' paragraphs, supplied to a result only when the defined term occurs in it (or in the closure)
  proofs   styled proofs: '{\\bf Proof.}', '\\noindent\\textit{Proof of Theorem \\ref{x}.}', proof macros (\\proof, \\pf,
           \\prf defined to print 'Proof'), environments declared with \\newenvironment that print 'Proof'
  restate  restated results: thmtools 'restatable' environments and their \\name* copies, results whose title is a
           reference to another result ('[Theorem~\\ref{x}]', '(restated)'), results with identical statement text;
           a copy is linked to its original and the two share the proof
"""
import bisect, collections, re
from pathlib import Path
from common import *
import sys
sys.path.insert(0, str(R7X)); sys.path.insert(0, str(R5))
import document as r5doc
from graph import Graph, RESULTS, REF, merge
from source import argument, title_kind

ALL = ('defs', 'proofs', 'restate')
STATS = collections.defaultdict(dict)   # paper -> per-rule receipts (counts and examples), written by structure.py

# --------------------------------------------------------------------------------------------- rule 2: styled proofs
PROOFWORD = r'(?:Proofs?|PROOFS?|Preuve|D[\\\'e{}]*monstration|Demonstration|Beweis)'
STYLE = r'(?:\{\s*(?:\\noindent\s*)?\\(?:bf|it|em|sl|sc|bfseries|itshape|scshape|slshape|upshape|textbf|textit)\b\s*|\\(?:textbf|textit|emph|textsl|textsc|underline)\s*\{\s*|\\(?:paragraph|subparagraph)\*?\s*\{\s*)'
SPACING = ('noindent', 'par', 'medskip', 'smallskip', 'bigskip')
def lead(spacing=SPACING):
    """What may precede a run-in header on its line: spacing commands, including a paper's own zero-argument macros
    whose body is nothing but spacing (2611.05433: \\def\\f{\\noindent}, then '\\f {\\bf Proof.}')."""
    sp = '|'.join(sorted(set(spacing), key=lambda s: (-len(s), s)))
    return (r'(?m)(?:^|\\end\s*\{[^}]*\}|\\\\|\\(?:' + sp + r')(?![A-Za-z@]))[ \t]*(?:\\(?:' + sp + r')(?![A-Za-z@])\s*|\{\s*\\noindent\s*\}\s*)*')
LEAD = lead()
def header_re(spacing=SPACING):
    return re.compile(lead(spacing) + '(?P<style>' + STYLE + r')(?:\\noindent\s*)?(?P<word>' + PROOFWORD + r')(?![A-Za-z])')
HEADER = header_re()
PLAIN = re.compile(r'(?m)^[ \t]*(?:\\noindent\s*)?(?P<word>Proof)(?P<punct>[.:])\s')
QED_TOKENS = r'\\(?:qed|QED|qedsymbol|endproof|qedsquare|blacksquare|Box|square|openbox|rule\s*\{[^}]*\}\s*\{[^}]*\}|hbox\s*\{\s*\$\\Box\$\s*\}|diamond|lozenge|blacklozenge|qedhere|halmos)(?![A-Za-z@])|(?<![A-Za-z])q\.\s?e\.\s?d\.'
THEOREM_LIKE = {'theorem', 'lemma', 'proposition', 'corollary', 'fact', 'observation', 'definition', 'remark', 'example', 'conjecture', 'notation', 'convention', 'proof', 'question', 'problem'}
SECTION = re.compile(r'\\(?:chapter|section|subsection|subsubsection|appendix|bibliography|printbibliography)\b|\\begin\s*\{thebibliography\}')


def group(text, at):
    """Brace group at `at` (after whitespace), reading '\\\\' as a line break rather than an escape: source.argument
    reads the '\\\\}' of '\\newcommand{\\bol}{\\hfill\\square\\\\}' (1204.4430) as an escaped brace."""
    while at < len(text) and text[at].isspace(): at += 1
    if at >= len(text) or text[at] != '{': return None, at
    depth = 0; i = at
    while i < len(text):
        ch = text[i]
        if ch == '\\': i += 2; continue
        if ch == '{': depth += 1
        elif ch == '}':
            depth -= 1
            if not depth: return text[at + 1:i], i + 1
        i += 1
    return None, at


def macro_decls(text):
    """Zero-argument macro declarations: name -> body (\\newcommand family and \\def without parameters)."""
    out = {}
    for m in re.finditer(r'\\(?:newcommand|renewcommand|providecommand|DeclareRobustCommand)\*?\s*(?:\{\s*(\\[A-Za-z@]+)\s*\}|(\\[A-Za-z@]+))\s*(\[[^\]]*\])?', text):
        if m[3]: continue
        body, _ = group(text, m.end())
        if body is not None: out[m[1] or m[2]] = body
    for m in re.finditer(r'\\(?:gdef|edef|xdef|def)\s*(\\[A-Za-z@]+)\s*\{', text):
        body, _ = group(text, m.end() - 1)
        if body is not None: out[m[1]] = body
    return out


def env_decls(text):
    """\\newenvironment{X}{begin}{end}: name -> (begin code, end code)."""
    out = {}
    for m in re.finditer(r'\\(?:newenvironment|renewenvironment)\*?\s*\{([^}]+)\}\s*(\[[^\]]*\])?\s*(\[[^\]]*\])?', text):
        b, at = argument(text, m.end())
        if b is None: continue
        e, _ = argument(text, at)
        out[m[1].strip()] = (b, e or '')
    return out


def plain(body):
    return re.sub(r'\s+', ' ', re.sub(r'\\[A-Za-z@]+\*?|[{}$~\\]', ' ', body)).strip()


def says_proof(body):
    return bool(re.fullmatch(r'\W*' + PROOFWORD + r'\b[\s.:]*(?:\(?\s*(?:sketch|outline)\s*\)?)?[\s.:]*\W*', plain(body), re.I))


def decl_ranges(text):
    out = []
    for m in re.finditer(r'\\(?:newcommand|renewcommand|providecommand|DeclareRobustCommand|newenvironment|renewenvironment)\*?|\\(?:gdef|edef|xdef|def)\s*\\[A-Za-z@]+', text):
        at = m.end(); end = at
        for _ in range(4):
            body, nxt = argument(text, at)
            if body is None:
                opt, nxt2 = argument(text, at, '[', ']')
                if opt is None:
                    if re.match(r'\s*\\[A-Za-z@]+', text[at:]) and end == m.end():
                        at = at + re.match(r'\s*\\[A-Za-z@]+', text[at:]).end(); continue
                    break
                at = nxt2; continue
            at = end = nxt
        out.append((m.start(), end))
    return out


class Cover:
    """Membership in a union of half-open ranges [x, y), by bisection over the merged ranges."""
    def __init__(self, ranges):
        merged = []
        for x, y in sorted(r for r in ranges if r[0] < r[1]):
            if merged and x <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], y)
            else:
                merged.append([x, y])
        self.starts = [x for x, _ in merged]; self.ends = [y for _, y in merged]

    def __contains__(self, at):
        i = bisect.bisect_right(self.starts, at) - 1
        return i >= 0 and at < self.ends[i]


class EnvIndex:
    """Environment events of one file, walked once in header order.
    open_at(a): the stack of environments open strictly before a (same pop rule as a fresh walk);
    closing_end(e, a): the first \\end{e} after a not matched by a \\begin{e} after a."""
    def __init__(self, events):
        self.events = events; self.i = 0; self.stack = []; self.at = None
        self.by_name = collections.defaultdict(list)
        for x, y, t, e in events:
            self.by_name[e].append((x, 1 if t == 'begin' else -1))
        self.balance = {}; self.where = {}
        for e, evs in self.by_name.items():
            bal = [0]
            for _, d in evs: bal.append(bal[-1] + d)
            where = collections.defaultdict(list)
            for k, v in enumerate(bal): where[v].append(k)
            self.balance[e] = bal; self.where[e] = where

    def open_at(self, a):
        assert self.at is None or a >= self.at      # headers are visited in increasing position
        self.at = a
        events, stack = self.events, self.stack
        while self.i < len(events) and events[self.i][0] < a:
            x, y, t, e = events[self.i]; self.i += 1
            if t == 'begin': stack.append((e, x))
            else:
                ix = next((j for j in range(len(stack) - 1, -1, -1) if stack[j][0] == e), None)
                if ix is not None: stack.pop(ix)
        return stack

    def closing_end(self, e, a):
        evs = self.by_name.get(e, [])
        j = bisect.bisect_right(evs, (a, 2))                 # first event of e strictly after a
        want = self.balance[e][j] - 1
        ks = self.where[e].get(want, [])
        n = bisect.bisect_right(ks, j)                      # first prefix index > j whose balance drops below the start
        return evs[ks[n] - 1][0] if n < len(ks) else None


class Spans:
    """r5doc.span for one file with indexed line numbers (and byte offsets, for ASCII text): the same record,
    without counting from the start of the file at every proof."""
    def __init__(self, doc, file):
        self.doc, self.file = doc, file
        self.text = doc['files'][file]['text']
        self.newlines = [m.start() for m in re.finditer('\n', self.text)]
        self.ascii = self.text.isascii()

    def __call__(self, start, end):
        text = self.text
        if not self.ascii:
            return r5doc.span(self.doc, self.file, start, end)
        if not (0 <= start < end <= len(text)): raise ValueError('invalid span')
        return {'file': self.file, 'start': start, 'end': end, 'line_start': bisect.bisect_left(self.newlines, start) + 1,
                'line_end': bisect.bisect_left(self.newlines, end - 1) + 1, 'byte_start': start, 'byte_end': end, 'sha256': r5doc.sha(text[start:end])}


def styled_proofs(doc):
    """Add proof nodes for proofs the parser misses. Ownership is decided afterwards by structure.attach_proofs
    (title naming a label, nesting, nearest preceding result), exactly as for \\begin{proof}."""
    alltext = '\n'.join(r5doc.mask(f['text']) for f in doc['files'].values())
    macros = macro_decls(alltext); envs = env_decls(alltext)
    head_macros = {n for n, b in macros.items() if says_proof(b) and not re.fullmatch(r'\s*\\(?:begin|end)\s*\{[^}]*\}\s*', b)}
    head_macros |= {n for n, b in macros.items() if re.fullmatch(r'\s*\\begin\s*\{(?:proof|pf)\*?\}\s*', b)}
    end_wrappers = {n for n, b in macros.items() if re.fullmatch(r'\s*\\end\s*\{(?:proof|pf)\*?\}\s*', b)}
    for n in ('\\pf', '\\prf', '\\Proof', '\\dem', '\\demo', '\\bpf', '\\bprf'):     # used at line starts, defined in a class file we do not have
        if n not in macros and len(re.findall(r'(?m)^[ \t]*' + re.escape(n) + r'(?![A-Za-z@])', alltext)) >= 2: head_macros.add(n)
    head_macros.add('\\proof')              # \\proof ... \\endproof: plain-TeX spelling of the proof environment (amsthm or local)
    qed_macros = {n for n, b in macros.items() if re.search(QED_TOKENS, b) and len(plain(b)) <= 3 and n not in head_macros} | end_wrappers
    # one level of indirection: \\newcommand{\\eof}{\\quad\\halmos} where \\halmos draws the box (hep-th/9311152)
    qed_macros |= {n for n, b in macros.items() if n not in head_macros and len(plain(b)) <= 3 and
                   any(re.search(re.escape(q) + r'(?![A-Za-z@])', b) for q in qed_macros)}
    proof_envs = {n for n, (b, e) in envs.items() if says_proof(b) and n not in ('proof', 'pf')}
    # \\newenvironment{Prf}{\\noindent{\\emph{Proof of}}}{..}: the printed title follows as a brace group (2605.28080)
    proof_of_envs = {n for n, (b, e) in envs.items() if re.fullmatch(r'\W*' + PROOFWORD + r'\s+of\W*', plain(b), re.I) and n not in ('proof', 'pf')}
    proof_envs |= proof_of_envs
    spacing = set(SPACING) | {n[1:] for n, b in macros.items()
                              if re.fullmatch(r'\s*(?:\\(?:' + '|'.join(SPACING) + r')(?![A-Za-z@])\s*)+', b)}
    header = header_re(spacing); lead_re = lead(spacing)
    envkind = {k: k for k in r5doc.KINDS} | r5doc.ALIASES
    for m in re.finditer(r'\\newtheorem\*?\s*\{([^}]+)\}(?:\s*\[[^]]+\])?\s*\{([^}]+)\}', alltext):
        kind = title_kind(m[2], r5doc.KINDS)
        if kind: envkind[m[1]] = kind
    qed_re = re.compile(QED_TOKENS + r'|' + '|'.join(re.escape(n) + r'(?![A-Za-z@])' for n in sorted(qed_macros)) if qed_macros else QED_TOKENS)
    head_re = re.compile(lead_re + '(?P<macro>' + '|'.join(re.escape(n) for n in sorted(head_macros)) + r')(?![A-Za-z@])') if head_macros else None
    existing = collections.defaultdict(list)
    for n in doc['nodes']:
        if n['kind'] != 'context':
            s = n['spans'][0]; existing[s['file']].append((s['start'], s['end'], n['kind']))
    added = []; receipts = []
    for file in doc['active_files']:
        rec = doc['files'][file]; text = rec['text']; clean = r5doc.mask(text)
        if Path(file).suffix.lower() in {'.bbl', '.bib', '.sty', '.cls'}: continue
        begin_doc = re.search(r'\\begin\s*\{document\}', clean)
        lo = begin_doc.end() if begin_doc else 0
        decls = decl_ranges(clean)
        in_decl = Cover(decls)
        in_proof = Cover((a, b) for a, b, k in existing[file] if k == 'proof')
        # environment events, for enclosing environments and theorem-like boundaries
        events = [(m.start(), m.end(), m[1], m[2].strip()) for m in re.finditer(r'\\(begin|end)\s*\{([^}]+)\}', clean) if m.start() not in in_decl]
        bounds = sorted([m.start() for m in SECTION.finditer(clean) if m.start() > lo] +
                        [a for a, _, t, e in events if t == 'begin' and (envkind.get(e.rstrip('*')) in THEOREM_LIKE or e in proof_envs)] +
                        [m.start() for m in re.finditer(r'\\end\s*\{document\}', clean)])
        heads = []
        for m in header.finditer(clean):
            a = m.start('style'); body_open = clean.find('{', a)
            group, gend = argument(clean, body_open)
            if group is None: continue
            rest = group[group.find(m['word']) + len(m['word']):] if m['word'] in group else ''
            if not re.match(r'\s*(?:[.:]|$|of\b|\(|\\|~)', rest): continue           # 'Proofs from The Book', 'Proof theory'
            if m['word'].lower().startswith('proofs') and not re.match(r'\s*of\b', rest): continue
            title = rest.strip()
            heads.append((a, gend, title, 'styled-text'))
        for m in PLAIN.finditer(clean):
            heads.append((m.start('word'), m.end('punct'), '', 'plain-text'))
        if head_re:
            for m in head_re.finditer(clean):
                a = m.start('macro'); b = m.end('macro')
                opt, oend = argument(clean, b, '[', ']')
                heads.append((a, oend if opt is not None else b, opt or '', 'proof-macro'))
        for e in proof_envs:
            for m in re.finditer(r'\\begin\s*\{' + re.escape(e) + r'\}', clean):
                end = re.compile(r'\\end\s*\{' + re.escape(e) + r'\}').search(clean, m.end())
                if not end: continue
                opt, _ = argument(clean, m.end(), '[', ']')
                if e in proof_of_envs and opt is None:
                    opt, _ = argument(clean, m.end())
                    if opt is None: opt = clean[m.end():m.end() + 160].split('\n', 1)[0]     # '\\begin{Prf}\\emph{Theorem~\\ref{x}}'
                    opt = 'of ' + opt
                heads.append((m.start(), m.end(), opt or '', 'declared-environment:' + e + ':' + str(end.end())))
        heads = sorted({h[0]: h for h in heads}.values())
        starts = [h[0] for h in heads]
        # v2 fix 2: a proof of a nested claim (title mentions a claim, or the header follows \end{<claim env>}) does not
        # end the enclosing proof; the claim proof itself ends at its first end-of-proof mark (2611.05433).
        claim_envs = {e for e, k in envkind.items() if k == 'claim'} | {'claim', 'clm', 'cl', 'Claim'}
        def claimish(pos, title):
            if re.search(r'(?i)claim', title or ''): return True
            back = clean[max(0, pos - 200):pos]
            return bool(re.search(r'\\end\s*\{(' + '|'.join(re.escape(e) for e in sorted(claim_envs)) + r')\*?\}[\s\\a-z{}]*$', back))
        claim_heads = {h[0] for h in heads if claimish(h[0], h[2])}
        claim_bounds = {a for a, _, t, e in events if t == 'begin' and e.rstrip('*') in ('proof', 'pf') and claimish(a, argument(clean, clean.find('}', a) + 1, '[', ']')[0] or '')}
        # Indexed boundaries (positions sorted; the unclaimed lists drop nested-claim boundaries).
        bounds_any = bounds; bounds_unclaimed = [x for x in bounds if x not in claim_bounds]
        starts_any = starts; starts_unclaimed = [x for x in starts if x not in claim_heads]
        text_end = len(clean.rstrip())
        envs_at = EnvIndex(events)
        span_of = Spans(doc, file)
        def first_after(xs, v):
            k = bisect.bisect_right(xs, v)
            return [xs[k]] if k < len(xs) else []
        for i, (a, hend, title, how) in enumerate(heads):
            if a < lo or a in in_decl or a in in_proof: continue
            if how.startswith('declared-environment:'):
                b = int(how.rsplit(':', 1)[1]); end_reason = 'environment end'; how = how.rsplit(':', 1)[0]
            else:
                # enclosing environment: the innermost one open at the header
                stack = [s for s in envs_at.open_at(a) if s[0] != 'document']
                enclosing = envs_at.closing_end(stack[-1][0], a) if stack else None
                is_claim = a in claim_heads
                limit = min(first_after(bounds_any if is_claim else bounds_unclaimed, hend) + first_after(starts_any if is_claim else starts_unclaimed, a)
                            + ([enclosing] if enclosing else []) + [text_end])
                qeds = [q for q in qed_re.finditer(clean, hend, limit) if re.match(r'[\s$}\])\\.]*(?:$|\n|\\end|\\par|\\medskip|\\bigskip|\\smallskip|\\vspace|\\\\)', clean[q.end():q.end() + 40]) or
                        re.search(r'\\hfill\s*\$?\s*(?:\{\s*)?$', clean[max(hend, q.start() - 12):q.start()])]
                if qeds:
                    b = (qeds[0] if is_claim else qeds[-1]).end(); end_reason = 'qed marker'
                    while b < limit and clean[b] in '$}': b += 1
                    # '\\hfill\n$\\Box\n $' (2404.11772): the math group closes after whitespace; take it if the span is unbalanced
                    gap = re.match(r'\s{1,3}\$', clean[b:limit])
                    if gap and len(re.findall(r'(?<!\\)\$', clean[a:b])) % 2: b += gap.end()
                else:
                    b = limit
                    # no end-of-proof mark: stop after the last 'This completes the proof ...' sentence, not at the
                    # transition prose before the next result ('We have proven the following theorem:', astro-ph/9812063)
                    done = list(re.finditer(r'(?i)\b(?:(?:this|which|that|thus|hence)\s+(?:completes|concludes|finishes|ends)|we\s+have\s+(?:completed|concluded|finished))\s+the\s+proof\b(?!\s+of\s+(?:\(|part|step|case|claim|the\s+claim|\$|item|assertion))[^\n]{0,160}?\.(?=\s|$)|\bthe\s+proof\s+is\s+(?:now\s+)?(?:complete|completed|finished|concluded)\b[^\n]{0,160}?\.(?=\s|$)', clean[hend:limit]))
                    if done and clean[hend + done[-1].end():limit].strip(): b = hend + done[-1].end(); end_reason = 'closing sentence'
                    else: end_reason = 'next result, heading or proof'
                    while b > hend and clean[b - 1].isspace(): b -= 1
            if b - hend < 15: continue
            node = {'id': 'sp%05d' % (len(added) + 1), 'kind': 'proof', 'spans': [span_of(a, b)], 'labels': r5doc.LABEL.findall(clean[a:b]),
                    'dependencies': [], 'provides': [], 'uses': [], 'ignored_symbols': [], 'reviewed': False, 'parent': None, 'proof_of': None,
                    'styled_title': 'Proof ' + title if re.search(r'\bof\b|\\[A-Za-z]*ref|\d', title) else '', 'styled_proof': dict(header=how, end=end_reason)}
            added.append(node); receipts.append(dict(file=file, line=node['spans'][0]['line_start'], header=clean[a:hend][:80], how=how, end=end_reason, chars=b - a))
    doc['nodes'].extend(added)
    announced = announced_proofs(doc)
    STATS[doc['paper_id']]['proofs'] = dict(styled_proofs_found=len(added), header_macros=sorted(head_macros), qed_macros=sorted(qed_macros),
                                            proof_environments=sorted(proof_envs), receipts=receipts, announced=announced)
    return added


ANNOUNCE = re.compile(r'(?i)\b(?:we\s+(?:now\s+|next\s+|shall\s+(?:now\s+)?|will\s+(?:now\s+)?|can\s+now\s+|are\s+now\s+ready\s+to\s+|turn\s+to\s+)?'
                      r'(?:prove|show|give\s+(?:a|the)\s+proof\s+of|present\s+the\s+proof\s+of|the\s+proof\s+of)|(?:now|next)\s+we\s+(?:prove|show)|'
                      r'(?:we\s+are\s+)?(?:now\s+)?ready\s+to\s+(?:prove|show))\s+(?:the\s+)?(?:main\s+)?'
                      r'(?:Theorem|Lemma|Proposition|Corollary|Claim|Thm\.?|Prop\.?|Lem\.?|Cor\.?)~?\s*\\(?:ref|cref|Cref|autoref)\s*\{([^{}]+)\}')


def announced_proofs(doc):
    """'We now prove Theorem~\\ref{x}.' in the paragraph directly before an untitled proof (nothing but prose between the
    previous result or proof and this one): give the proof the title 'Proof of \\ref{x}', so structure.attach_proofs
    (rule 1, titles naming a label) gives it to x. Only one reference in the sentence; x must be a known result."""
    labels = {lab for n in doc['nodes'] if n['kind'] in RESULT_KINDS for lab in n.get('labels', [])}
    units = collections.defaultdict(list)
    for n in doc['nodes']:
        if n['kind'] in RESULT_KINDS | {'proof'}: units[n['spans'][0]['file']].append(n)
    out = []
    for file, us in units.items():
        text = r5doc.mask(doc['files'][file]['text'])
        us.sort(key=lambda n: n['spans'][0]['start'])
        for i, p in enumerate(us):
            if p['kind'] != 'proof' or not i or p.get('styled_title'): continue
            a = p['spans'][0]['start']
            if not p.get('styled_proof'):
                m = re.match(r'\\begin\s*\{[^}]*\}\s*(\[((?:[^\[\]]|\[[^\]]*\])*)\])?', text[a:a + 600])
                if m and (m.group(2) or '').strip(): continue                   # titled proof: its own title decides
            prev_end = us[i - 1]['spans'][0]['end']
            if prev_end > a: continue                                           # nested inside a result
            gap = text[prev_end:a]
            if re.search(r'\\(?:sub)*section\b|\\paragraph\b', gap): continue    # a heading in between: heading rules decide
            gap = re.sub(r'\\(?:noindent|par|medskip|smallskip|bigskip|newline)(?![A-Za-z@])|\\vspace\*?\s*\{[^}]*\}', ' ', gap)
            para = re.split(r'\n[ \t\r]*\n', gap.strip())[-1] if gap.strip() else ''
            hits = list(ANNOUNCE.finditer(para))
            if not hits: continue
            m = hits[-1]
            sentence = para[m.start():]
            sentence = sentence[:re.search(r'\.(?=\s|$)|$', sentence[m.end() - m.start():]).start() + m.end() - m.start()]
            if m[1].strip() not in labels or len(re.findall(r'\\(?:ref|cref|Cref|autoref)\s*\{', sentence)) != 1: continue
            p['styled_title'] = 'Proof of \\ref{' + m[1].strip() + '}'
            out.append(dict(file=file, proof=p['id'], target=m[1].strip(), sentence=sentence[:160]))
    return out


def envkinds(doc):
    alltext = '\n'.join(r5doc.mask(f['text']) for f in doc['files'].values())
    envkind = {k: k for k in r5doc.KINDS} | r5doc.ALIASES
    for m in re.finditer(r'\\newtheorem\*?\s*\{([^}]+)\}(?:\s*\[[^]]+\])?\s*\{([^}]+)\}', alltext):
        kind = title_kind(m[2], r5doc.KINDS)
        if kind: envkind[m[1]] = kind
    return envkind


RESULT_KINDS = {'theorem', 'lemma', 'proposition', 'corollary', 'claim', 'fact', 'observation'}


def restatables(doc):
    """Rule 3, document part: thmtools \\begin{restatable}[title]{env}{name} is a result of env's kind (the parser does
    not see it at all); a later line holding only \\name* (or \\name) is a restated copy. The copy is its own result
    node, so the proof written after it attaches to it; RuleGraph then links copy and original and shares the proof."""
    envkind = envkinds(doc); out = []; receipts = []
    for file in doc['active_files']:
        clean = r5doc.mask(doc['files'][file]['text'])
        for m in re.finditer(r'\\begin\s*\{restatable\*?\}\s*(\[[^\]]*\])?\s*\{([^}]+)\}\s*\{([^}]+)\}', clean):
            env, name = m[2].strip(), m[3].strip()
            kind = envkind.get(env.rstrip('*'))
            end = re.compile(r'\\end\s*\{restatable\*?\}').search(clean, m.end())
            if not end or kind not in RESULT_KINDS: continue
            orig = {'id': 'rs%05d' % (len(out) + 1), 'kind': kind, 'spans': [r5doc.span(doc, file, m.start(), end.end())], 'labels': r5doc.LABEL.findall(clean[m.start():end.end()]),
                    'dependencies': [], 'provides': [], 'uses': [], 'ignored_symbols': [], 'reviewed': False, 'parent': None, 'restatable_name': name}
            out.append(orig); receipts.append(dict(kind='original', file=file, line=orig['spans'][0]['line_start'], env=env, name=name))
            if not re.fullmatch(r'[A-Za-z@]+', name): continue
            for f2 in doc['active_files']:
                c2 = r5doc.mask(doc['files'][f2]['text'])
                for c in re.finditer(r'(?m)^[ \t]*(\\' + re.escape(name) + r'\*?)[ \t]*$', c2):
                    copy = {'id': 'rs%05d' % (len(out) + 1), 'kind': kind, 'spans': [r5doc.span(doc, f2, c.start(1), c.end(1))], 'labels': [],
                            'dependencies': [], 'provides': [], 'uses': [], 'ignored_symbols': [], 'reviewed': False, 'parent': None, 'restatement_of': orig['id']}
                    out.append(copy); receipts.append(dict(kind='copy', file=f2, line=copy['spans'][0]['line_start'], name=name, original=orig['id']))
    doc['nodes'].extend(out)
    STATS[doc['paper_id']]['restatable'] = receipts
    return out


# ------------------------------------------------------------------------------------------ rule 1: prose definitions
EMPH = re.compile(r'\\(?:emph|textit|textsl|defn|dfn|defin|deff|term|keyword|df)\s*\{|\{\s*\\(?:em|it|sl|itshape)\s+')   # bold is left out: algorithm keywords ('{\\bf then}')
CUE = re.compile(r'\b(?:is|are|be)\s+(?:called|said|termed|known\s+as|referred\s+to|defined)\b|\bwe\s+(?:will\s+|shall\s+)?(?:call|say|define|term|refer|name|write|denote|use)\b|'
                 r'\b(?:called|termed|named|denoted|defined)\b|\bdefine[sd]?\b|\bdenote[sd]?\b|\bmeans?\b|\bif\b|\bwhen(?:ever)?\b|\bsuch\s+that\b|\bprovided\b|\bwhere\b|'
                 r'\b(?:is|are)\s+(?:a|an|the|said)\b|\bof\b|:=|=:|\\coloneqq|\\eqqcolon|\\stackrel\s*\{\s*(?:\\rm\s*)?def|\\overset\s*\{\s*(?:\\rm\s*)?def|\\equiv', re.I)
NOT_TERMS = set('then else if for while return do input output step case note remark claim proof theorem lemma definition '
                'not only all any cannot must every each exactly and or i.e. e.g. also both none no some one two first second last same different every precisely necessarily always never very sufficiently strictly at least at most and only if if and only if iff here there this that these those our we new see cf etc'.split())
SYMDEF = [re.compile(p, re.I) for p in [
    r'\blet\s+(\$[^$]{1,80}\$)\s+(?:denote|stand\s+for|be\s+(?:the|a|an)\b)',
    r'\bwe\s+(?:regard|view|call|define)\s+(\$[^$]{1,60}\$)\s+(?:as|to\s+be|the)\b',
    r'(\$[^$]{1,60}\$)\s+is\s+called\b',
    r'\bwe\s+(?:let|write|use)\s+(\$[^$]{1,80}\$)\s+(?:denote|for|to\s+denote|stand)',
    r'\bdenote\s+by\s+(\$[^$]{1,80}\$)',
    r'(\$[^$]{1,80}\$)\s+(?:denotes|stands\s+for|will\s+denote|is\s+defined\s+(?:as|by|to\s+be))',
    r'\$([^$]{1,60}?)\s*(?::=|\\coloneqq|\\stackrel\s*\{[^}]*def[^}]*\}\s*\{?=\}?|\\overset\s*\{[^}]*def[^}]*\}\s*\{?=\}?)[^$]*\$']]
NOTATION_HEAD = re.compile(r'(?:\\paragraph\*?\s*\{|\{\s*\\(?:bf|it|em|sc)\s+|\\(?:textbf|textit|emph|textsc)\s*\{)\s*(?:Notation|Notations|Conventions?|Terminology)\b|^\s*(?:Notation|Conventions?|Terminology)\s*[.:]', re.I | re.M)
NOTATION_SECTION = re.compile(r'\\(?:sub)*section\*?\s*\{\s*(?:Notation|Notations|Conventions?|Terminology|Notation and (?:conventions|terminology)|Conventions and notation)\s*\}', re.I)


def term_key(raw):
    """Plain defined phrase from an emphasised group, or None. Math pieces are dropped ('$r$-coloring' -> 'coloring')."""
    t = re.sub(r'\$[^$]*\$|\\\(.*?\\\)', ' ', raw)
    t = re.sub(r'\\[A-Za-z@]+\*?', ' ', t); t = re.sub(r'[{}~\\]', ' ', t)
    t = re.sub(r'^[\s\-]+|[\s\-,.;:()]+$', '', re.sub(r'\s+', ' ', t)).lower()
    if len(t) < 3 or not re.search(r'[a-z]{3}', t) or t in NOT_TERMS or len(t.split()) > 5: return None
    if all(w in NOT_TERMS for w in t.split()): return None
    return t


def term_pattern(t):
    words = [re.escape(w) for w in re.split(r'[\s\-]+', t) if w]
    stem = words[-1]
    last = stem[:-1] + r'(?:y|ies)' if stem.endswith('y') else stem + r'(?:s|es)?'
    return r'(?<![A-Za-z])' + r'[\s~\-]+(?:\\[A-Za-z]+\s*\{?)?'.join(words[:-1] + [last]) + r'(?![A-Za-z])'


def sym_key(math):
    s = re.sub(r'\s+', '', math.strip('$'))
    s = re.sub(r'\\(?:left|right|big|Big|bigg|Bigg)', '', s)
    return s if len(s) >= 2 and not re.fullmatch(r'[A-Za-z]', s) else None


class RuleGraph(Graph):
    """Round 7 Graph plus the 'defs' and 'restate' rules. The base class is unchanged."""
    RULES = ()

    def __init__(self, doc, rules=()):
        self.rules = set(rules); self.receipts = collections.defaultdict(list)
        super().__init__(doc)

    def attach_proofs(self):
        super().attach_proofs()
        # Styled proofs are part of the default structuring (25 Nov 2026); nodes without 'styled_proof' are untouched.
        src = self.source.clean
        owned_ranges = [(a, b) for n in self.nodes.values() for a, b in n['proof_ranges']]
        results = sorted(((min(a for a, b in n['ranges']), max(b for a, b in n['ranges']), n) for n in self.nodes.values() if n['kind'] in RESULTS and n['ranges']), key=lambda x: x[0])
        lab = {}
        for a, b, n in results:
            for l in re.findall(r'\\label\s*\{([^}]+)\}', src[a:b]): lab.setdefault(l.strip(), n)
        proof_starts = sorted([a for a, b in owned_ranges] + [a for pid, old in self.old.items() if old['kind'] == 'proof' for a, b in self.oldranges[pid]])
        for pid, old in self.old.items():
            if not old.get('styled_proof') or old.get('proof_of') or not self.oldranges[pid]: continue
            a, b = self.oldranges[pid][0][0], self.oldranges[pid][-1][1]
            if any(x <= a < y for x, y in owned_ranges): continue
            title = old.get('styled_title') or ''
            from attachments import proved_part     # 'X implies Y' names Y, as in every other proof-title pass
            named = [lab[x.strip()] for x in re.findall(r'\{([^{}]+)\}', proved_part(title, lab)) if x.strip() in lab]
            target = named[0] if named else None
            if not target and not title:
                prev = [r for r in results if r[1] <= a]
                if prev:
                    pa, pb, n = prev[-1]
                    between = [s for s in proof_starts if pb <= s < a] + [r[0] for r in results if pb <= r[0] < a]
                    if not between and not n['proof_ranges'] and not re.search(r'\\(?:sub)*section\b', src[pb:a]): target = n
            if target:
                target['proof_ranges'] = merge(target['proof_ranges'] + self.oldranges[pid]); owned_ranges += self.oldranges[pid]
                self.receipts['proofs_graph_stage'].append(dict(proof=pid, owner=target['id'], by='title' if named else 'adjacency'))
        # pipeline-v2 attachments.extract quarantines every attached proof that does not open with \begin{proof} as
        # 'upstream nonstandard proof extent requires scope judgment'. A styled proof closed by its own end-of-proof
        # mark or environment end has a mechanical extent: drop that entry. One closed only by the next result or
        # heading keeps it.
        closed = {(r[0], r[1]) for pid, old in self.old.items() if (old.get('styled_proof') or {}).get('end') in ('qed marker', 'environment end')
                  for r in self.oldranges[pid]}
        self.attachment_pending = [p for p in self.attachment_pending if not (
            p.get('reason') == 'upstream nonstandard proof extent requires scope judgment' and p.get('span')
            and (p['span']['start'], p['span']['end']) in closed)]

    def scan_all(self):
        super().scan_all()
        if 'defs' not in self.rules: return
        # A prose definition supplies its own text and the definitions/macros it uses, not the results it mentions
        # ('as in Theorem 2.1'): those edges cut dependency precision from 99.9% to 92.1% against model-built documents.
        for ident, n in self.nodes.items():
            if n.get('origin') == 'prose-definition':
                self.edges[ident] = [e for e in self.edges[ident] if self.nodes.get(e['target'], {}).get('kind') not in RESULTS]

    def definition_context(self):
        super().definition_context()
        if 'restate' in self.rules: self.restatements()
        if 'defs' in self.rules: self.prose_definitions()

    # ---- rule 3, part 2: link copies to originals; share the proof
    def restatements(self):
        src = self.source.clean
        results = [n for n in self.nodes.values() if n['kind'] in RESULTS]
        lab = {}
        for n in results:
            for a, b in n['ranges']:
                for l in re.findall(r'\\label\s*\{([^}]+)\}', src[a:b]): lab.setdefault(l.strip(), n['id'])
        pairs = []
        for n in results:
            old = self.old.get(n['id'], {})
            if old.get('restatement_of'): pairs.append((old['restatement_of'], n['id'], 'restatable copy')); continue
            title = n.get('title') or ''
            refs = [x.strip() for m in REF.finditer(title) for x in m[1].split(',')] + [x.strip() for m in re.finditer(r'\\[A-Za-z]*[rR]ef[a-z]*\*?\s*\{([^{}]+)\}', title) for x in m[1].split(',')]
            refs = [r for r in dict.fromkeys(refs) if r in lab and lab[r] != n['id']]
            rest = plain(re.sub(r'\\[A-Za-z]*[rR]ef[a-z]*\*?\s*\{[^{}]*\}', ' ', title)).lower()
            words = set(re.findall(r'[a-z]+', rest))
            ok = words <= {'theorem', 'thm', 'lemma', 'lem', 'proposition', 'prop', 'corollary', 'cor', 'claim', 'restated', 'restatement', 'restate', 'of', 'again', 'repeated',
                           'see', 'from', 'section', 'above', 'below', 'in', 'the', 'and', 'main', 'result', 'part', 'recalled', 'repeat'}
            restated_word = bool(re.search(r'restat|again|repeat', rest)) or 'restat' in (n.get('environment') or '').lower()
            if len(refs) == 1 and ok:
                pairs.append((lab[refs[0]], n['id'], 'title names the original'))
            elif restated_word and ok and refs:
                pairs.append((lab[refs[0]], n['id'], 'title says restated'))
        # identical statement text (labels, titles and layout removed); a single macro statement is expanded once
        def body(n):
            t = ' '.join(src[a:b] for a, b in n['ranges'])
            t = re.sub(r'^\s*\\begin\s*\{[^}]*\}\s*(?:\[[^\]]*\])?|\\end\s*\{[^}]*\}\s*$|\\label\s*\{[^}]*\}', ' ', t)
            t = t.strip()
            if re.fullmatch(r'\\[A-Za-z@]+\*?', t) and self.macros.get(t.rstrip('*')):
                pos, mid = max(self.macros[t.rstrip('*')]); a, b = self.nodes[mid]['ranges'][0]
                decl = src[a:b]; t = decl[decl.find('{', decl.find(t.rstrip('*')) + len(t.rstrip('*'))):]
            return re.sub(r'[\s{}~]+', '', t)
        seen = {}
        for n in sorted(results, key=lambda n: n['ranges'][0][0]):
            if n['kind'] == 'claim': continue      # identical claims recur under different case hypotheses (hand read: 6 of 6 false)
            k = body(n)
            if len(k) < 40: continue
            if k in seen and not any(c == n['id'] for _, c, _ in pairs): pairs.append((seen[k], n['id'], 'identical statement'))
            else: seen.setdefault(k, n['id'])
        done = set()
        for orig, copy, why in pairs:
            if frozenset((orig, copy)) in done or orig == copy or orig not in self.nodes: continue
            done.add(frozenset((orig, copy)))
            o, c = self.nodes[orig], self.nodes[copy]
            c['restatement_of'] = orig; o.setdefault('restated_as', []).append(copy)
            moved = None
            if c['proof_ranges'] and not o['proof_ranges']: o['proof_ranges'] = list(c['proof_ranges']); moved = 'copy -> original'
            elif o['proof_ranges'] and not c['proof_ranges']: c['proof_ranges'] = list(o['proof_ranges']); moved = 'original -> copy'
            self.edge(copy, orig, 'restatement-of')
            self.receipts['restate'].append(dict(kind='pair', why=why, original=orig, copy=copy, proof_shared=moved,
                                                 original_at=self.source.spans(o['ranges'][0][0], o['ranges'][0][0] + 1)[0], copy_at=self.source.spans(c['ranges'][0][0], c['ranges'][0][0] + 1)[0]))

    # ---- rule 1: prose definitions, supplied where the defined term occurs
    def prose_definitions(self):
        src = self.source.clean
        bd = re.search(r'\\begin\s*\{document\}', src); lo = bd.end() if bd else 0
        occupied = sorted((a, b) for n in self.nodes.values() if n['kind'] in RESULTS | {'proof'} for a, b in n['ranges'] + n['proof_ranges'])
        masked = list(src)
        for a, b in occupied: masked[a:b] = ['\n'] * (b - a)
        masked = ''.join(masked)
        provided = [(a, b) for n in self.nodes.values() if n['kind'] in {'definition', 'notation', 'convention', 'definition_context'} for a, b in n['ranges']]
        terms = collections.defaultdict(set)      # key -> provider ids
        symbols = collections.defaultdict(set)
        global_ids = []
        notation_sections = []
        for m in NOTATION_SECTION.finditer(src):
            stop = re.compile(r'\\(?:sub)*section\*?\s*\{|\\chapter\b').search(src, m.end())
            notation_sections.append((m.start(), stop.start() if stop else len(src)))
        for m in re.finditer(r'(?s)\S(?:(?!\r?\n[ \t]*\r?\n).)*', masked):
            a, b = m.start(), m.end()
            if a < lo or any(x <= a < y for x, y in self.wrapper_declarations): continue
            text = src[a:b]
            if re.match(r'\s*\\(?:begin\s*\{(?:thebibliography|figure|table)\}|bibitem|title|author)', text): continue
            found_terms, found_syms = [], []
            for e in EMPH.finditer(text):
                open_at = e.end() - 1 if text[e.end() - 1] == '{' else e.start()
                group, gend = argument(text, open_at)
                if group is None: continue
                if text[e.end() - 1] != '{': group = group[group.find(' ') + 1:] if ' ' in group else ''
                key = term_key(group)
                if not key: continue
                sa = max(text.rfind('. ', 0, e.start()), text.rfind('\n', 0, e.start()), 0); sb = text.find('. ', gend); sb = len(text) if sb < 0 else sb
                sentence = text[sa:sb]
                if not CUE.search(sentence): continue
                found_terms.append(key)
            for p in SYMDEF:
                for s in p.finditer(text):
                    k = sym_key(s[1])
                    if k: found_syms.append(k)
            notation = bool(NOTATION_HEAD.search(text[:200])) or any(x <= a < y for x, y in notation_sections)
            if notation and len(plain(re.sub(r'\\(?:sub)*section\*?\s*\{[^}]*\}|\\label\s*\{[^}]*\}', ' ', text))) < 40: notation = False   # a heading alone
            if not (found_terms or found_syms or notation): continue
            ident = 'prose-definition-' + str(a)
            if any(x <= a and b <= y for x, y in provided): continue     # already supplied to every result by the base rule
            if ident not in self.nodes:
                self.add(ident, 'definition_context', [(a, b)], origin='prose-definition', name=', '.join(sorted(set(found_terms + found_syms)))[:300],
                         defined_terms=sorted(set(found_terms)), defined_symbols=sorted(set(found_syms)), notation_paragraph=notation)
            for k in found_terms: terms[k].add(ident)
            for k in found_syms: symbols[k].add(ident)
            if notation: global_ids.append(ident)
            self.receipts['defs'].append(dict(id=ident, at=self.source.spans(a, a + 1)[0], terms=sorted(set(found_terms)), symbols=sorted(set(found_syms)), notation=notation,
                                              text=text[:240]))
        if not terms and not symbols and not global_ids: return
        term_res = {k: re.compile(term_pattern(k), re.I) for k in terms}
        sym_res = {k: re.compile(r'(?<![A-Za-z\\])' + re.escape(k) + r'(?![A-Za-z])') for k in symbols}
        squash = lambda t: re.sub(r'\s+', '', t)
        # the term must occur in the user's text (statement or proof), outside the provider itself
        users = [n for n in self.nodes.values() if n['kind'] in RESULTS or n.get('origin') == 'prose-definition']
        edges = 0
        for n in users:
            spans_ = merge(n['ranges'] + n['proof_ranges'])
            text = ' '.join(src[a:b] for a, b in spans_)
            text_plain = re.sub(r'\\(?:emph|textit|textbf)\s*\{([^{}]*)\}', r'\1', text)
            sq = squash(text)
            for k, rx in term_res.items():
                if rx.search(text_plain):
                    for t in terms[k]:
                        if t != n['id'] and not any(x <= self.nodes[t]['ranges'][0][0] < y for x, y in spans_): self.edge(n['id'], t, 'prose-definition-term', name=k); edges += 1
            for k, rx in sym_res.items():
                if rx.search(sq):
                    for t in symbols[k]:
                        if t != n['id'] and not any(x <= self.nodes[t]['ranges'][0][0] < y for x, y in spans_): self.edge(n['id'], t, 'prose-definition-symbol', name=k); edges += 1
            if n['kind'] in RESULTS:
                for t in global_ids: self.edge(n['id'], t, 'notation-paragraph')
        self.receipts['defs_summary'] = dict(providers=len({i for v in list(terms.values()) + list(symbols.values()) for i in v} | set(global_ids)), terms=len(terms), symbols=len(symbols),
                                             notation_paragraphs=len(set(global_ids)), edges=edges)
