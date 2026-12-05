"""Mechanical equation numbering: what LaTeX prints, read from the source only.

Never executes TeX. The caller (graph.py) walks one ordered event stream that also
steps theorem counters, so counters shared between theorems and equations agree.
This module supplies the pieces of that stream that concern equations:

* definition_ranges(): bodies of macro and environment definitions. Displays
  written inside them are templates, never equation nodes, and never numbered
  where they are written; invocations are counted instead.
* displays(): every display environment (literal, wrapper macro, \\let alias,
  user environment wrapping a math environment), split into rows with labels,
  \\tag, \\nonumber/\\notag.
* config events: \\numberwithin, \\counterwithin(*), \\counterwithout,
  \\@addtoreset, \\renewcommand/\\def of \\theequation, \\let\\c@equation,
  subequations, mathtools showonlyrefs, \\appendix is handled by the caller.
* render(): a \\theequation-style template with the current counters, or None
  when the template uses something that cannot be evaluated mechanically.
"""
import re
from source import argument, normalized_label

# Environments whose every row is numbered unless \nonumber/\notag/\tag.
ROWS = {'align', 'alignat', 'flalign', 'xalignat', 'xxalignat', 'gather', 'eqnarray', 'IEEEeqnarray', 'numcases'}
# Environments carrying one number for the whole display.
ONE = {'equation', 'multline', 'dmath', 'dseries'}
# Unnumbered display environments; \tag still prints in the amsmath ones.
UNNUMBERED = {'displaymath', 'math', 'dmath*', 'dseries*', 'IEEEeqnarray*'} | {x + '*' for x in ROWS | ONE}
DISPLAY = ROWS | ONE | UNNUMBERED
# amsmath environments are the ones mathtools' showonlyrefs governs.
AMS = {'align', 'alignat', 'flalign', 'xalignat', 'xxalignat', 'gather', 'equation', 'multline'}
DEF = re.compile(r'\\(?:(?:re)?newcommand|providecommand|DeclareRobustCommand|(?:New|Renew|Provide|Declare)DocumentCommand)\*?\s*(?:\{\s*(\\[A-Za-z@]+)\s*\}|(\\[A-Za-z@]+))'
                 r'|\\(?:gdef|edef|xdef|def)\s*(\\[A-Za-z@]+)'
                 r'|\\(?:(?:re)?newenvironment|(?:New|Renew|Provide|Declare)DocumentEnvironment)\*?\s*\{([^{}]+)\}')
SYMBOLS = {r'\ast': '*', r'\star': '⋆', r'\dagger': '†', r'\ddagger': '‡', r'\sharp': '♯', r'\flat': '♭', r'\natural': '♮',
           r'\prime': "'", r'\clubsuit': '♣', r'\spadesuit': '♠', r'\heartsuit': '♥', r'\diamondsuit': '♦', r'\bullet': '•',
           r'\S': '§', r'\dag': '†', r'\ddag': '‡', r'\circ': '∘', r'\triangle': '△', r'\square': '□', r'\Box': '□',
           r'\diamond': '⋄', r'\natural': '♮', r'\checkmark': '✓', r'\#': '#', r'\&': '&', r'\%': '%', r'\_': '_', r'\{': '{', r'\}': '}'}
ROMAN = [(1000, 'm'), (900, 'cm'), (500, 'd'), (400, 'cd'), (100, 'c'), (90, 'xc'), (50, 'l'), (40, 'xl'), (10, 'x'), (9, 'ix'), (5, 'v'), (4, 'iv'), (1, 'i')]


def roman(n):
    out = ''
    for v, s in ROMAN:
        while n >= v:
            out += s; n -= v
    return out


def stop(src):
    end = re.search(r'\\end\s*\{document\}', src)
    return end.start() if end else len(src)


def definition_ranges(src):
    """(start, end, name, bodies) of every definition; bodies are (a, b) ranges."""
    out = []
    for m in DEF.finditer(src):
        at = m.end(); bodies = []
        if m[4]:  # environment: [n][default]{begin}{end}; xparse: {spec}{begin}{end}
            if m.group().lstrip('\\').startswith(('New', 'Renew', 'Provide', 'Declare')):
                _, at = argument(src, at)
            for _ in range(2):
                opt, end = argument(src, at, '[', ']')
                if opt is not None:
                    at = end
            for _ in range(2):
                body, end = argument(src, at)
                if body is None:
                    break
                bodies.append((end - 1 - len(body), end - 1)); at = end
            if bodies:
                out.append((m.start(), at, m[4], bodies))
            continue
        name = m[1] or m[2] or m[3]
        if m.group().lstrip('\\').startswith(('New', 'Renew', 'Provide', 'Declare')):
            _, at = argument(src, at)
        if m[3]:
            brace = src.find('{', at)
            if brace < 0 or brace - at > 40:
                continue
            at = brace
        else:
            for _ in range(2):
                opt, end = argument(src, at, '[', ']')
                if opt is not None:
                    at = end
        body, end = argument(src, at)
        if body is not None:
            out.append((m.start(), end, name, [(end - 1 - len(body), end - 1)]))
    return out


class Inside:
    """Membership test for definition bodies (merged, sorted ranges)."""
    def __init__(self, ranges):
        merged = []
        for a, b in sorted(ranges):
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        self.starts = [a for a, b in merged]
        self.ranges = merged

    def __call__(self, at):
        import bisect
        i = bisect.bisect_right(self.starts, at) - 1
        return i >= 0 and self.ranges[i][0] <= at < self.ranges[i][1]


def math_wrappers(src, defs):
    """Zero-argument macros (and \\let aliases) that open or close a display."""
    tokens = {}
    for start, end, name, bodies in defs:
        if name.startswith('\\') and len(bodies) == 1:
            a, b = bodies[0]
            body = src[a:b].strip()
            params = src[start:a]
            if re.search(r'\[\s*[1-9]\s*\]|#', params + body):
                continue
            m = re.fullmatch(r'\\(begin)\s*\{([^{}]+)\}(.*)', body, re.S) or re.fullmatch(r'(.*?)\\(end)\s*\{([^{}]+)\}', body, re.S)
            if m and m.re.pattern.startswith('\\\\(begin)'):
                if m[2] in DISPLAY and not re.search(r'\\(?:begin|end)\s*\{', m[3]):
                    tokens[name] = ('begin', m[2], m[3])
            elif m and m[3] in DISPLAY and not re.search(r'\\(?:begin|end)\s*\{', m[1]):
                tokens[name] = ('end', m[3], '')
    for m in re.finditer(r'\\let\s*(\\[A-Za-z@]+)\s*=?\s*\\(end)?([A-Za-z]+\*?)(?![A-Za-z@])', src):
        if m[3] in DISPLAY:
            tokens[m[1]] = ('end' if m[2] else 'begin', m[3], '')
    return tokens


def user_environments(src, defs):
    """\\newenvironment{X}{... \\begin{M} prefix}{\\end{M} ...} with M a display."""
    envs = {}
    for start, end, name, bodies in defs:
        if name.startswith('\\') or len(bodies) != 2:
            continue
        (a1, b1), (a2, b2) = bodies
        opening = list(re.finditer(r'\\begin\s*\{([^{}]+)\}', src[a1:b1]))
        if opening and opening[-1][1] in DISPLAY and re.search(r'\\end\s*\{' + re.escape(opening[-1][1]) + r'\}', src[a2:b2]):
            m = opening[-1]
            envs[name] = dict(env=m[1], prefix=src[a1 + m.end():b1], before=src[a1:a1 + m.start()])
    return envs


def eaters_of(src, defs):
    """Macros whose body is empty, with their argument count (\\newcommand{\\comment}[1]{}, \\def\\ignore#1{})."""
    eaters = {}
    for start, end, nm, bodies in defs:
        if nm.startswith('\\') and len(bodies) == 1 and not src[bodies[0][0]:bodies[0][1]].strip():
            params = src[start:bodies[0][0]]
            n = re.search(r'\[\s*([1-9])\s*\]', params)
            n = int(n[1]) if n else len(re.findall(r'#[1-9]', params))
            if n:
                eaters[nm] = n
    return eaters


def eaten(text, eaters, inside=None, limit=None, whole=False):
    """(start, end) of the arguments of every eater invocation in text; with whole, one range per
    invocation, from the macro name through the last argument's closing brace."""
    out = []
    if not eaters:
        return out
    for m in re.finditer(r'\\[A-Za-z@]+', text[:limit] if limit is not None else text):
        if m.group() in eaters and not (inside and inside(m.start())):
            at = m.end(); args = []
            for _ in range(eaters[m.group()]):
                body, end = argument(text, at)
                if body is None:
                    break
                args.append((end - 1 - len(body), end)); at = end
            if whole and args:
                out.append((m.start(), args[-1][1]))
            else:
                out.extend(args)
    return out


def discarded_ranges(src, defs, inside):
    """Arguments of invocations of a macro whose body is empty (\\newcommand{\\comment}[1]{},
    \\def\\ignore#1{}): LaTeX never typesets them, so nothing inside numbers or steps a counter."""
    return eaten(src, eaters_of(src, defs), inside, stop(src))


def discarded_invocations(src, defs, inside):
    """Whole invocations of an empty-bodied macro, opener included (\\ignore{...} from the backslash
    through the closing brace): the macro name and its braces print nothing either."""
    return eaten(src, eaters_of(src, defs), inside, stop(src), whole=True)


def environment_openers(src, defs):
    """Macros whose body opens (or closes) more environments than it closes (opens):
    \\newcommand{\\openbigpmatrix}[1]{... \\begin{pmatrix}} nests what follows like \\begin{pmatrix}."""
    out = {}
    for start, end, nm, bodies in defs:
        if nm.startswith('\\') and len(bodies) == 1:
            body = src[bodies[0][0]:bodies[0][1]]
            net = len(re.findall(r'\\begin\s*\{', body)) - len(re.findall(r'\\end\s*\{', body))
            if net:
                out[nm] = net
    return out


def rows_of(src, a, b, openers=None):
    """Split a display body at top-level \\\\ into (start, end) rows."""
    rows = []; depth = 0; nest = 0; cursor = a; i = a
    env = re.compile(r'\\(begin|end)\s*\{[^{}]*\}')
    word = re.compile(r'\\[A-Za-z@]+')
    while i < b:
        c = src[i]
        if c == '\\':
            if src.startswith('\\\\', i) and depth == 0 and nest == 0:
                rows.append((cursor, i)); i += 2
                if i < b and src[i] == '*':
                    i += 1
                j = i
                while j < b and src[j].isspace():
                    j += 1
                if j < b and src[j] == '[':
                    _, e = argument(src, j, '[', ']')
                    if e > j:
                        i = e
                cursor = i
                continue
            m = env.match(src, i)
            if m:
                nest += 1 if m[1] == 'begin' else -1
                i = m.end(); continue
            if openers:
                w = word.match(src, i)
                if w and w.group() in openers:
                    nest = max(0, nest + openers[w.group()])
                    i = w.end(); continue
            i += 2; continue
        if c == '{':
            depth += 1
        elif c == '}':
            depth = max(0, depth - 1)
        i += 1
    rows.append((cursor, b))
    return rows


def tag_of(text):
    m = re.search(r'\\tag(\*?)\s*\{', text)
    if not m:
        return None
    body, _ = argument(text, m.end() - 1)
    return (body or '', bool(m[1]))


def clean_tag(text):
    """Printed tag text; None when a macro remains that only TeX can expand."""
    t = text
    for k in sorted(SYMBOLS, key=len, reverse=True):
        t = re.sub(re.escape(k) + r'(?![A-Za-z])\s*', SYMBOLS[k], t)
    t = re.sub(r'\\(?:textup|textrm|text|mathrm|mbox|textnormal|rm|mathnormal|textbf|mathbf|bf|textit|it|mathit|mathsf|textsf|emph|upshape|normalfont|scriptsize|small|footnotesize|relax|ensuremath)(?![A-Za-z])\s*', '', t)
    t = re.sub(r'\\[,;:! ]|~', '', t)
    t = t.replace('$', '').replace('{', '').replace('}', '')
    t = re.sub(r'\^\s*(?=[\'*])', '', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return None if '\\' in t or '#' in t else t


# Standard (non-user) TeX commands a tag may print as written.
STANDARD = set('''mathscr mathcal mathfrak mathbb mathbf mathrm mathit mathsf mathtt boldsymbol bm textbf textit textsf texttt textsc emph
alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa lambda mu nu xi pi varpi rho varrho sigma varsigma tau upsilon
phi varphi chi psi omega Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega ell hbar wp Re Im aleph infty partial nabla
heartsuit spadesuit clubsuit diamondsuit sharp flat natural dagger ddagger ast star bullet circ prime S P dag ddag
tilde hat bar check breve acute grave dot ddot vec widetilde widehat overline underline mathring
textup textrm text mbox textnormal rm bf it sf tt cal frak relax ensuremath scriptsize small footnotesize
cdot times pm mp le ge leq geq neq approx sim simeq equiv sub sup subset supset in notin cup cap wedge vee
rightarrow leftarrow to Rightarrow Leftarrow mapsto quad qquad langle rangle lbrack rbrack lfloor rfloor lceil rceil
left right big Big bigg Bigg bigl bigr Bigl Bigr vert Vert lvert rvert lVert rVert sum int prod log exp max min sup inf lim ldots cdots dots frac sqrt'''.split())


def literal_tag(text):
    """A tag whose remaining commands are all standard prints its own markup."""
    names = re.findall(r'\\([A-Za-z]+)', text)
    if '#' in text or not all(n in STANDARD for n in names):
        return None
    return re.sub(r'\s+', ' ', text.replace('$', '')).strip()


def normalize(value):
    """Comparable form of a printed number or an .aux label value."""
    if value is None:
        return ''
    return clean_tag(value) or re.sub(r'[\s{}$]', '', value)


# Classes whose \\appendix also renumbers equations per appendix section (checked with pdflatex:
# elsarticle prints A.1, revtex4-1 and svjour3 print A1).
APPENDIX_EQUATION = {'elsarticle': r'\thesection.\arabic{equation}', 'revtex4-1': r'\thesection\arabic{equation}',
                     'svjour3': r'\thesection\arabic{equation}'}
BOOKLIKE = {'book', 'report', 'amsbook', 'scrbook', 'scrreprt', 'memoir', 'extbook', 'extreport', 'thesis', 'ucthesis'}
SECTIONS = {'chapter': 0, 'section': 1, 'subsection': 2, 'subsubsection': 3}


def label_commands(src, defs):
    """\\label plus commands that only call it (\\def\\lab{\\label}, \\newcommand{\\eqlab}[1]{\\label{#1}}, \\let\\lab\\label)."""
    limit = stop(src)
    forms = {}
    nested = Inside([span for _, _, _, ranges in defs for span in ranges])
    for start, end, name, bodies in defs:
        if not name.startswith('\\') or len(bodies) != 1 or start >= limit or nested(start):
            continue
        a, b = bodies[0]
        header = DEF.match(src, start)
        params = re.sub(r'\s+', '', src[header.end():a - 1])
        body = re.sub(r'\s+', '', src[a:b])
        supported = (not params and body == r'\label') or (params in ('#1', '[1]') and body == r'\label{#1}')
        forms.setdefault(name[1:], set()).add(supported)
    for match in re.finditer(r'\\let\s*\\([A-Za-z@]+)\s*=?\s*(\\[A-Za-z@]+|[^\s])', src[:limit]):
        if not nested(match.start()):
            forms.setdefault(match[1], set()).add(match[2] == r'\label')
    return ['label'] + sorted(name for name, supported in forms.items() if name != 'label' and supported == {True})


def label_pattern(cmds):
    return re.compile(r'\\(?:' + '|'.join(re.escape(x) for x in cmds) + r')(?![A-Za-z@])\s*\{([^{}]+)\}')


# \[ and \] that are not the tail of an escaped backslash (\\[2pt] is a row break).
BRACKET = re.compile(r'(?<!\\)(?:\\\\)*\\([\[\]])')


def bracket_displays(src, inside, limit, label_re, unnumbered=False):
    """\\[ ... \\] displays that print a \\tag or carry a label (amsmath makes them equation*).

    An untagged, unlabelled \\[ ... \\] prints nothing and nothing can refer to it, so it stays
    prose as before; only the ones that matter for numbering and references join the inventory."""
    out = []; opened = None
    for m in BRACKET.finditer(src, 0, limit):
        at = m.end() - 2
        if inside(at):
            continue
        if m[1] == '[':
            opened = at
        elif opened is not None:
            body = src[opened + 2:at]
            if unnumbered or re.search(r'\\tag\*?\s*\{', body) or label_re.search(body):
                out.append(dict(start=opened, end=at + 2, env='equation*', written='\\[', body=(opened + 2, at), prefix='', before=''))
            opened = None
    return out


FORMULA_BODY = (r'\IfBooleanTF{#1}{\IfBooleanTF{#2}{\IfValueTF{#3}'
                r'{\begin{align}\label{#3}\begin{gathered}#4\end{gathered}\end{align}}{\begin{gather}#4\end{gather}}}'
                r'{\IfValueTF{#3}{\begin{align}\label{#3}\begin{aligned}#4\end{aligned}\end{align}}'
                r'{\begin{gather*}#4\end{gather*}}}}{\IfValueTF{#3}'
                r'{\begin{align}\label{#3}#4\end{align}}{\begin{align*}#4\end{align*}}}')


def argument_displays(src, inside, defs, limit):
    spellings = {}
    nested = Inside([span for _, _, _, ranges in defs for span in ranges])
    for start, end, name, bodies in defs:
        if not name.startswith('\\') or nested(start):
            continue
        spellings.setdefault(name, []).append((start, end))
    shadowed = {match[1] for match in re.finditer(r'\\let\s*(\\[A-Za-z@]+)', src[:limit]) if not nested(match.start())}

    def declared(name):
        options = spellings.get(name, [])
        if len(options) == 1 and name not in shadowed:
            start, end = options[0]
            return end, re.sub(r'\s+', '', src[start:end])
        return limit, ''

    formula_end, formula = declared(r'\formula')
    eqn_end, eqn = declared(r'\eqn')
    helper_end, helper = declared(r'\DKMSequation')
    formula_ok = formula == r'\NewDocumentCommand{\formula}{ssom}{' + FORMULA_BODY + '}'
    eqn_ok = eqn == r'\def\eqn#1$$#2$${\begin{equation}\label#1#2\end{equation}}'
    if eqn == r'\newcommand{\eqn}[1]{\begingroup\def\DKMSlabel{#1}\DKMSequation}':
        eqn_ok = helper == r'\def\DKMSequation#1$$#2$${\begin{equation}\label{\DKMSlabel}#2\end{equation}\endgroup}'
        eqn_end = max(eqn_end, helper_end)
    if not (formula_ok or eqn_ok):
        return
    occupied_until = 0
    for match in re.finditer(r'(?<!\\)(?:\\\\)*(\\(?:formula\*{0,2}|eqn))(?![A-Za-z@*])', src[:limit]):
        start = match.start(1)
        if start < occupied_until or inside(start):
            continue
        name, stars = match[1].rstrip('*'), match[1].count('*')
        if name == r'\formula' and formula_ok and start >= formula_end:
            key, after = argument(src, match.end(), '[', ']')
            body, end = argument(src, after)
            if body is None:
                continue
            left, right = end - len(body) - 1, end - 1
            env = 'align' if key else 'gather' if stars == 2 else 'gather*' if stars else 'align*'
        elif name == r'\eqn' and eqn_ok and start >= eqn_end:
            key, after = argument(src, match.end())
            opening = re.compile(r'\s*\$\$').match(src, after, limit)
            if key is None or opening is None:
                continue
            closing = re.compile(r'(?<!\\)(?:\\\\)*(\$\$)').search(src, opening.end(), limit)
            if closing is None or re.search(r'\\eqn\b|\\(?:begin|end)\s*\{document\}', src[opening.end():closing.start(1)]):
                continue
            left, right, end = opening.end(), closing.start(1), closing.end()
            env = 'equation'
        else:
            continue
        if key is not None and not re.fullmatch(r'[^{}#\\\[\]]+', key):
            continue
        occupied_until = end
        yield dict(start=start, end=end, env=env, written=name, body=(left, right), prefix='', before='',
                   macro_label=key, one_row=bool(stars and key))


def displays(src, inside, defs):
    """Ordered display environments: dict(start, end, env, body=(a, b), prefix, before)."""
    limit = stop(src)
    wrappers = math_wrappers(src, defs)
    users = user_environments(src, defs)
    tokens = []
    for m in re.finditer(r'\\(begin|end)\s*\{([^{}]+)\}', src[:limit]):
        name = m[2].strip()
        if (name in DISPLAY or name in users or name == 'empheq') and not inside(m.start()):
            env, end = name, m.end()
            if name == 'empheq' and m[1] == 'begin':
                opt, at = argument(src, end, '[', ']')
                inner, at2 = argument(src, at)
                if inner and inner.strip() in DISPLAY:
                    env, end = inner.strip(), at2
                else:
                    env = 'empheq?'
            tokens.append((m.start(), end, m[1], name, env, ''))
    lets = Inside([(m.start(), m.end()) for m in re.finditer(r'\\let\s*\\[A-Za-z@]+\s*=?\s*\\[A-Za-z@]+', src[:limit])])
    for m in re.finditer(r'\\[A-Za-z@]+', src[:limit]):
        tok = m.group()
        if inside(m.start()) or lets(m.start()):
            continue
        if tok in wrappers:
            typ, env, extra = wrappers[tok]
            tokens.append((m.start(), m.end(), typ, env, env, extra))
        elif tok in (r'\equation', r'\eqnarray', r'\endequation', r'\endeqnarray') and tok not in wrappers:
            typ = 'end' if tok.startswith(r'\end') else 'begin'
            env = tok[4:] if typ == 'end' else tok[1:]
            tokens.append((m.start(), m.end(), typ, env, env, ''))
    tokens.sort()
    out = []; stack = []
    for a, b, typ, name, env, extra in tokens:
        if typ == 'begin':
            stack.append((name, env, a, b, extra))
            continue
        ix = next((i for i in range(len(stack) - 1, -1, -1) if stack[i][0] == name), None)
        if ix is None:
            continue
        name0, env0, a0, b0, extra = stack.pop(ix)
        del stack[ix:]
        user = users.get(name0)
        real = user['env'] if user else env0
        out.append(dict(start=a0, end=b, env=real, written=name0, body=(b0, a),
                        prefix=user['prefix'] if user else extra, before=user['before'] if user else ''))
    out += bracket_displays(src, inside, limit, label_pattern(label_commands(src, defs)))
    out += argument_displays(src, inside, defs, limit)
    out.sort(key=lambda d: d['start'])
    # A display nested in another display is part of it (LaTeX would reject or ignore it).
    top = []; last_end = -1
    for d in out:
        if d['start'] < last_end:
            continue
        top.append(d); last_end = d['end']
    return top


# llncs.cls (TeX Live 2026, lines 1140-1183) declares these with \spn@wtheorem: on their own
# counters, on theorem's under envcountsame, numbered within section under envcountsect.
LLNCS = ['case', 'conjecture', 'corollary', 'definition', 'example', 'exercise', 'lemma', 'note', 'problem',
         'property', 'proposition', 'question', 'solution', 'remark']


def conditional_ranges(src, limit):
    r"""(start, end) of every \if@... ... \fi block (nested \if..\fi counted): code whose effect
    depends on a class option this parser does not evaluate."""
    out = []; stack = []
    for m in re.finditer(r'\\(if[A-Za-z@]*|fi)(?![A-Za-z@])', src[:limit]):
        if m[1] == 'fi':
            if stack:
                a, opened = stack.pop()
                if opened:
                    out.append((a, m.end()))
        elif m[1] not in ('ifthenelse',):
            stack.append((m.start(), m[1].startswith('if@')))
    return out


def class_theorems(src, documentclass):
    """Theorem environments a document class declares before the paper's own preamble."""
    if documentclass != 'llncs':
        return []
    m = re.search(r'\\documentclass\s*(?:\[([^\]]*)\])?\s*\{', src)
    opts = {x.strip() for x in (m[1] or '').split(',')} if m else set()
    sect = 'section' if 'envcountsect' in opts else None
    out = [dict(at=0, env='theorem', counter='theorem', within=sect, star=False, shared=False)]
    for e in LLNCS:
        if 'envcountsame' in opts:
            out.append(dict(at=0, env=e, counter='theorem', within=None, star=False, shared=True))
        else:
            out.append(dict(at=0, env=e, counter=e, within=sect, star=False, shared=False))
    return out


def theorem_declarations(src, in_body, limit=None):
    r"""Theorem-like declarations in source order: dict(at, env, counter, within, star, alias, format).

    \newtheorem / \spnewtheorem {env}[shared]{Title}[within] (a grouped title {\bf Lemma} is
    read balanced), thmtools \declaretheorem[sibling=, numberlike=, sharenumber=, numberwithin=,
    parent=, within=, numbered=no]{env}, and aliascnt \newaliascnt{alias}{target}, which makes
    the alias step and print its target's counter."""
    limit = stop(src) if limit is None else limit
    out = []
    for m in re.finditer(r'\\(newtheorem|spnewtheorem|declaretheorem|newaliascnt)(?![A-Za-z@])(\*?)', src[:limit]):
        if in_body(m.start()):
            continue
        at = m.end()
        if m[1] == 'newaliascnt':
            a, at = argument(src, at); b, at = argument(src, at)
            if a and b:
                out.append(dict(at=m.start(), env=None, counter=a.strip(), within=None, star=False, alias=b.strip(), format='\\the' + b.strip()))
            continue
        if m[1] == 'declaretheorem':
            opts, at2 = argument(src, at, '[', ']')
            env, at3 = argument(src, at2 if opts is not None else at)
            if env is None:
                continue
            if opts is None:
                opts, _ = argument(src, at3, '[', ']')
            o = {}
            for part in (opts or '').split(','):
                k, _, v = part.partition('=')
                o[k.strip()] = v.strip().strip('{}').strip()
            for e in env.split(','):
                e = e.strip()
                if not e:
                    continue
                shared = o.get('sibling') or o.get('numberlike') or o.get('sharenumber') or o.get('sharecounter')
                within = o.get('numberwithin') or o.get('parent') or o.get('within')
                out.append(dict(at=m.start(), env=e, counter=shared or e, within=None if shared else within,
                                star=o.get('numbered') == 'no', shared=bool(shared)))
            continue
        env, at = argument(src, at)
        if env is None:
            continue
        shared, at2 = argument(src, at, '[', ']')
        title, at3 = argument(src, at2 if shared is not None else at)
        if title is None:
            continue
        within, _ = argument(src, at3, '[', ']') if shared is None else (None, None)
        out.append(dict(at=m.start(), env=env.strip(), counter=(shared or env).strip(), within=within.strip() if within else None,
                        star=bool(m[2]), shared=shared is not None))
    return out


# Bounds on macro replay: counter effects of one invocation, and of all invocations together.
MACRO_EFFECTS = 10000
REPLAY_EFFECTS = 500000
MACRO_CALLS = 100000     # macro calls traversed while expanding, per paper


def simulate(src, theorem_steps=(), documentclass='', missing=(), parsed=None, within=None, theorem_numbers=None, section_numbers=None):
    """Number every display row as LaTeX prints it.

    theorem_steps: (position, counter) for numbered theorem-like environments, so a
    theorem declared on the equation counter steps it. missing: expanded positions of
    unreadable included files (their content could step the counter).
    Returns (displays, labels): each display carries rows with number/labels/evidence.
    """
    limit = stop(src)
    if parsed:
        defs, inside, found = parsed
    else:
        defs = definition_ranges(src)
        inside = Inside([r for d in defs for r in d[3]] + [(d[0], d[1]) for d in defs])
        found = displays(src, inside, defs)
    in_body = Inside([r for d in defs for r in d[3]])
    c = {}
    alias = {}                      # \let\c@equation\c@theorem
    parents = {'subsection': {'section'}, 'subsubsection': {'subsection'}, 'section': {'chapter'}}
    formats = {}
    fmt = [r'\arabic{equation}']
    for child, parent in sorted((within or {}).items()):
        parents.setdefault(child, set()).add(parent)
    book = documentclass in BOOKLIKE
    if book:
        fmt[0] = r'\BOOKCHAPTERPREFIX\arabic{equation}'
        parents.setdefault('equation', set()).add('chapter')
    state = dict(appendix=False, showonlyrefs=False, sub=None, issue=None)
    # Headings deeper than secnumdepth are unnumbered: 2 in book-like classes, 3 otherwise.
    c['secnumdepth'] = 2 if book else 3

    def name(x):
        x = x.strip()
        return alias.get(x, x)

    def value(x):
        return c.get(name(x), 0)

    def reset_children(x):
        todo = [x]; seen = set()
        while todo:
            p = todo.pop()
            for child, ps in sorted(parents.items()):
                if p in ps and child not in seen:
                    seen.add(child); c[name(child)] = 0; todo.append(child)

    def step(x, n=1):
        c[name(x)] = value(x) + n
        if n > 0:
            reset_children(x)

    def the(counter, depth=0):
        counter = counter.strip()
        if depth > 6:
            return None
        if counter == 'equation':
            return render(fmt[0], depth + 1)
        if counter == 'parentequation' and state['sub']:
            return state['sub']['parent']
        if counter in formats:
            return render(formats[counter], depth + 1)
        v = value(counter)
        if counter == 'section' and state['appendix'] and not book:
            return chr(64 + v) if 1 <= v <= 26 else str(v)
        if counter == 'chapter' and state['appendix'] and book:
            return chr(64 + v) if 1 <= v <= 26 else str(v)
        if counter == 'subsection':
            parent = the('section', depth + 1)
            return None if parent is None else parent + '.' + str(v)
        if counter == 'subsubsection':
            parent = the('subsection', depth + 1)
            return None if parent is None else parent + '.' + str(v)
        if counter == 'section' and book:
            parent = the('chapter', depth + 1)
            return None if parent is None else parent + '.' + str(v)
        return str(v)

    def styled(style, v):
        if style == 'arabic':
            return str(v)
        if style in ('Alph', 'alph'):
            if not 1 <= v <= 26:
                return None
            return chr((65 if style == 'Alph' else 97) + v - 1)
        if style in ('roman', 'Roman'):
            r = roman(v)
            return r.upper() if style == 'Roman' else r
        return None

    def render(template, depth=0):
        # TeX drops the spaces after a control word: \\thesubsection .\\arabic{x} prints 1.1.1.
        t = re.sub(r'(\\[A-Za-z@]+)\s+', r'\1', template)
        bad = []
        if r'\BOOKCHAPTERPREFIX' in t:
            chapter = the('chapter', depth + 1) if value('chapter') > 0 else ''
            if chapter is None:
                bad.append(r'\thechapter')
            t = t.replace(r'\BOOKCHAPTERPREFIX', chapter + '.' if chapter else '')

        def sub_style(m):
            r = styled(m[1], value(m[2]))
            if r is None:
                bad.append(m.group())
                return ''
            return r
        def sub_the(m):
            r = the(m[1], depth + 1)
            if r is None:
                bad.append(m.group())
                return ''
            return r
        t = re.sub(r'\\(?:number|the)\s*\\c@([A-Za-z@]+)', lambda m: str(value(m[1])), t)
        t = re.sub(r'\\the([A-Za-z@]+)', sub_the, t)
        t = re.sub(r'\\(arabic|Alph|alph|roman|Roman)\s*\{([^{}]+)\}', sub_style, t)
        t = re.sub(r'\\@(arabic|Alph|alph|roman|Roman)\s*\\c@([A-Za-z@]+)', sub_style, t)
        t = re.sub(r'\\(?:relax|textup|textrm|text|mathrm|mbox|textnormal|rm|upshape|normalfont)(?![A-Za-z])\s*', '', t)
        t = t.replace('{', '').replace('}', '').strip()
        if bad or '\\' in t or '#' in t:
            return None
        return t

    # Commands that only call \label (\def\lab{\label}, \newcommand{\eqlab}[1]{\label{#1}}).
    label_cmds = label_commands(src, defs)
    lets = {m[1][1:]: m[2] for m in re.finditer(r'\\let\s*(\\[A-Za-z@]+)\s*=?\s*\\(label|nonumber|notag)(?![A-Za-z@])', src[:limit])}
    # Commands that only call \nonumber / \notag (\def\nn{\nonumber}).
    nonumber_cmds = ['nonumber', 'notag'] + sorted({nm[1:] for start, end, nm, bodies in defs if nm.startswith('\\') and len(bodies) == 1
                                                     and re.fullmatch(r'\s*\\(?:nonumber|notag)\s*', src[bodies[0][0]:bodies[0][1]])} | {k for k, v in lets.items() if v != 'label'})
    nonumber_re = re.compile(r'\\(?:' + '|'.join(re.escape(x) for x in nonumber_cmds) + r')(?![A-Za-z@])')
    label_re = label_pattern(label_cmds)
    # Referenced labels, for mathtools' showonlyrefs.
    referenced = set()
    for m in re.finditer(r'\\(eqref|refeq|noeqref)\*?\s*\{([^{}]+)\}', src[:limit]):
        if not inside(m.start()):
            referenced.update(normalized_label(key) for key in (m[2].split(',') if m[1] == 'noeqref' else [m[2]]))

    events = []

    def ev(at, order, kind, payload=None):
        events.append((at, order, len(events), kind, payload))

    # \section{..}, and the environment form \begin{section}{..}
    for pattern in (r'\\(chapter|section|subsection|subsubsection|specialsection)(\*?)\s*(?:\[[^\]]*\]\s*)?\{',
                    r'\\begin\s*\{(chapter|section|subsection|subsubsection)(\*?)\}\s*(?:\[[^\]]*\]\s*)?\{'):
        for m in re.finditer(pattern, src[:limit]):
            if not m[2] and not inside(m.start()):
                ev(m.start(), 0, 'section', 'section' if m[1] == 'specialsection' else m[1])
    # \\appendix, and the environment form \\begin{appendix} (amsart and others accept both).
    for m in re.finditer(r'\\appendix(?![A-Za-z@])|\\begin\s*\{appendix\}', src[:limit]):
        if not inside(m.start()):
            ev(m.start(), 0, 'appendix')
    for m in re.finditer(r'\\(setcounter|addtocounter|stepcounter|refstepcounter)\s*\{([^{}]+)\}', src[:limit]):
        if inside(m.start()):
            continue
        arg = None
        if m[1] in ('setcounter', 'addtocounter'):
            arg, _ = argument(src, m.end())
            try:
                arg = int((arg or '').strip())
            except ValueError:
                ev(m.start(), 0, 'unknown-counter', m[2].strip()); continue
        ev(m.start(), 0, 'counter', (m[1], m[2].strip(), arg))
    for m in re.finditer(r'\\(numberwithin|counterwithin\*?|counterwithout\*?)\s*(?:\[([^\]]*)\])?\s*\{([^{}]+)\}\s*\{([^{}]+)\}', src[:limit]):
        if not inside(m.start()):
            ev(m.start(), 0, 'within', (m[1], m[2], m[3].strip(), m[4].strip()))
    for m in re.finditer(r'\\@addtoreset\s*\{([^{}]+)\}\s*\{([^{}]+)\}', src[:limit]):
        if not inside(m.start()):
            ev(m.start(), 0, 'within', ('addtoreset', None, m[1].strip(), m[2].strip()))
    for start, end, nm, bodies in defs:
        if nm.startswith(r'\the') and len(bodies) == 1 and not in_body(start):
            ev(start, 0, 'format', (nm[4:], src[bodies[0][0]:bodies[0][1]]))
    for m in re.finditer(r'\\let\s*\\c@([A-Za-z@]+)\s*=?\s*\\c@([A-Za-z@]+)', src[:limit]):
        if not in_body(m.start()):
            ev(m.start(), 0, 'alias', (m[1], m[2]))
    for m in re.finditer(r'\\mathtoolsset\s*\{', src[:limit]):
        body, _ = argument(src, m.end() - 1)
        if body and 'showonlyrefs' in body and not inside(m.start()):
            ev(m.start(), 0, 'showonlyrefs', not re.search(r'showonlyrefs\s*=\s*false', body))
    # autonum numbers only referenced equations, like showonlyrefs, counting any reference command.
    for m in re.finditer(r'\\usepackage\s*(?:\[[^\]]*\])?\s*\{([^{}]*)\}', src[:limit]):
        if 'autonum' in [x.strip() for x in m[1].split(',')] and not inside(m.start()):
            ev(m.start(), 0, 'showonlyrefs', True)
            for r in re.finditer(r'\\(?:eqref|ref|cref|Cref|autoref|labelcref|crefrange|Crefrange|pageref|nameref)\*?\s*\{([^{}]+)\}', src[:limit]):
                if not inside(r.start()):
                    referenced.update(x.strip() for x in r[1].split(','))
    for m in re.finditer(r'\\(begin|end)\s*\{subequations\}', src[:limit]):
        if not inside(m.start()):
            ev(m.start(), 0, 'subeq-' + m[1])
    # Every \newtheorem environment steps its counter, whether or not the caller
    # classifies it as a result (\newtheorem{constr}[equation]{Construction}).
    decl = {}
    # A counter the caller numbers within a parent and this module did not see declared
    # (llncs's \\spn@wtheorem under envcountsect) prints \\the<parent>.\\arabic{counter}.
    for child, parent in sorted((within or {}).items()):
        if child != 'equation' and parent:
            formats.setdefault(child, '\\the' + parent + '.\\arabic{' + child + '}')
    preset = class_theorems(src, documentclass)
    # When the class's theorem setup is known (llncs) and the class file itself is in the source,
    # its option-dependent branches (\\if@envcntsect ... \\else ... \\fi) are not read twice.
    branch = Inside(conditional_ranges(src, limit) if preset else [])
    if preset:
        events[:] = [e for e in events if not (e[3] == 'within' and branch(e[0]))]
    for t in preset + [t for t in theorem_declarations(src, in_body, limit) if not branch(t['at'])]:
        if t['star']:
            decl.pop(t['env'], None)
            continue
        if t['env']:
            decl[t['env']] = t['counter']
        if t.get('alias'):
            ev(t['at'], 0, 'alias', (t['counter'], t['alias']))
        if t['within']:
            parents.setdefault(t['counter'], set()).add(t['within'])
            ev(t['at'], 0, 'format', (t['counter'], '\\the' + t['within'] + '.\\arabic{' + t['counter'] + '}'))
        elif not t.get('shared') and not t.get('alias'):
            ev(t['at'], 0, 'format', (t['counter'], '\\arabic{' + t['counter'] + '}'))
        if t.get('format'):
            ev(t['at'], 0, 'format', (t['counter'], t['format']))
    steps = {}
    for at, counter in theorem_steps:
        # A \\begin{lemma} written inside a definition is a template; it steps where the definition is used.
        if not inside(at):
            steps[at] = counter
    for m in re.finditer(r'\\begin\s*\{([^{}]+)\}', src[:limit]):
        if m[1].strip() in decl and not inside(m.start()) and m.start() not in steps:
            steps[m.start()] = decl[m[1].strip()]
    # thmtools \\begin{restatable}[..]{theorem}{name} typesets (and steps) a theorem; \\name* restates it.
    for m in re.finditer(r'\\begin\s*\{restatable\}\s*(?:\[[^\]]*\]\s*)?\{([^{}]+)\}', src[:limit]):
        if m[1].strip() in decl and not inside(m.start()) and m.start() not in steps:
            steps[m.start()] = decl[m[1].strip()]
    # Commands and environments whose definition opens a numbered theorem
    # (\\newcommand{\\br}{\\begin{Result}}, \\newenvironment{conjecture}{\\begin{conj}}{\\end{conj}})
    # step its counter where they are used.
    opens = {}
    for start, end, nm, bodies in defs:
        if bodies and not in_body(start):
            m = re.search(r'\\begin\s*\{([^{}]+)\}', src[bodies[0][0]:bodies[0][1]])
            if m and m[1].strip() in decl and nm.strip('\\') not in decl:
                opens[nm] = decl[m[1].strip()]
    if opens:
        names = '|'.join(re.escape(x[1:]) for x in sorted(opens) if x.startswith('\\'))
        envs = '|'.join(re.escape(x) for x in sorted(opens) if not x.startswith('\\'))
        pattern = '|'.join(x for x in ((r'\\(' + names + r')(?![A-Za-z@])') if names else '', (r'\\begin\s*\{(' + envs + r')\}') if envs else '') if x)
        for m in re.finditer(pattern, src[:limit]):
            nm = ('\\' + m[1]) if names and m[1] else m.groups()[-1]
            if not inside(m.start()) and m.start() not in steps and nm in opens:
                steps[m.start()] = opens[nm]
    for at, counter in sorted(steps.items()):
        # The caller's counter wins at its own units (llncs class options); a theorem the
        # caller does not classify still steps the counter read here.
        ev(at, 0, 'theorem', counter)
    for at in missing:
        ev(at, 0, 'missing')
    # Commands whose body steps a counter or starts a section, replayed at each invocation in
    # body order (\\def\\Section#1{\\section{#1}\\setcounter{equation}{0}}; a macro holding a display).
    # A display wrapper (\\def\\be{\\begin{equation}\\stepcounter{equation}}) is not one of them:
    # its body after \\begin is the display's prefix, applied once at display-begin.
    direct = {}
    wrapper_names = set(math_wrappers(src, defs))
    effect = re.compile(r'\\(?:begin\s*\{(equation|align|gather|eqnarray|multline|alignat|flalign)\}(.*?)\\end\s*\{\1\}'
                        r'|(setcounter|addtocounter|stepcounter|refstepcounter)\s*\{([^{}#]+)\}'
                        r'|(chapter|section|subsection|subsubsection|specialsection)(?![A-Za-z@])(\*?))', re.S)
    eaters = eaters_of(src, defs)
    for start, end, nm, bodies in defs:
        if nm.startswith('\\') and len(bodies) == 1 and nm not in wrapper_names and not nm.startswith('\\the'):
            body = src[bodies[0][0]:bodies[0][1]]
            # What the body hands to a discarding macro (\\ignore{\\wrap{#1}}) never runs.
            dropped = eaten(body, eaters)
            if dropped:
                chars = list(body)
                for x, y in dropped:
                    chars[x:y] = ' ' * (y - x)
                body = ''.join(chars)
            effects = []
            for m in effect.finditer(body):
                if m[1]:
                    if m[1] in ONE:
                        n = 0 if re.search(r'\\(?:nonumber|notag|tag)\b', m[2]) else 1
                    else:
                        n = sum(1 for x, y in rows_of(m[2], 0, len(m[2])) if not re.search(r'\\(?:nonumber|notag|tag)\b', m[2][x:y]))
                    if n:
                        effects.append((m.start(), ('add', 'equation', n)))
                elif m[3]:
                    counter = m[4].strip()
                    if m[3] in ('setcounter', 'addtocounter'):
                        arg, _ = argument(body, m.end())
                        try:
                            arg = int((arg or '').strip())
                        except ValueError:
                            continue
                        effects.append((m.start(), ('set' if m[3] == 'setcounter' else 'add', counter, arg)))
                    else:
                        effects.append((m.start(), ('step', counter, 1)))
                elif not m[6]:
                    effects.append((m.start(), ('section', 'section' if m[5] == 'specialsection' else m[5], 1)))
            direct[nm] = (body, effects)
    # A macro that calls one of these inherits its effects at the call
    # (\\eqn{..} -> \\DKMSequation -> \\begin{equation}). Calls stay references; only
    # invocations in the document are expanded, each bounded, and so is the whole replay.
    calls = {nm: [(m.start(), m.group()) for m in re.finditer(r'\\[A-Za-z@]+', body) if m.group() != nm and m.group() in direct]
             for nm, (body, effects) in direct.items()}
    live = {nm for nm, (body, effects) in direct.items() if effects}
    grew = True
    while grew:
        grew = False
        for nm in sorted(set(direct) - live):
            if any(x in live for _, x in calls[nm]):
                live.add(nm); grew = True
    compact = {nm: [e for at, e in sorted(direct[nm][1] + [(at, ('call', x)) for at, x in calls[nm] if x in live], key=lambda y: y[0])]
               for nm in sorted(live)}
    replay_cache = {}
    budget = dict(calls=0, cached=0)

    def expand(root):
        """-> the effects of one invocation of root, or None when it recurses or exceeds a bound.
        Explicit stack (no Python recursion), so the result depends neither on the process recursion
        limit nor on what was built before. Bounded per paper: calls traversed and effects cached,
        as well as effects emitted per invocation."""
        if root in replay_cache:
            return replay_cache[root]
        frames = [[root, 0, []]]       # macro, next entry of compact[macro], effects so far
        onstack = {root}
        result = None
        while frames:
            frame = frames[-1]
            nm, i, out = frame
            sub = 'done'
            if out is not None and i < len(compact[nm]):
                e = compact[nm][i]
                frame[1] = i + 1
                if e[0] != 'call':
                    sub = [e]
                else:
                    budget['calls'] += 1
                    callee = e[1]
                    if budget['calls'] > MACRO_CALLS:
                        sub = None
                    elif callee in replay_cache:
                        sub = replay_cache[callee]
                    elif callee in onstack:
                        sub = None
                    else:
                        frames.append([callee, 0, []]); onstack.add(callee)
                        continue
                if sub is None or len(out) + len(sub) > MACRO_EFFECTS:
                    frame[2] = None
                else:
                    out.extend(sub)
                continue
            # frame finished (all entries done, or failed)
            frames.pop(); onstack.discard(nm)
            if out is not None:
                budget['cached'] += len(out)
                if budget['cached'] > REPLAY_EFFECTS:
                    out = None
            replay_cache[nm] = out
            if frames:
                parent = frames[-1]
                if parent[2] is not None:
                    if out is None or len(parent[2]) + len(out) > MACRO_EFFECTS:
                        parent[2] = None
                    else:
                        parent[2].extend(out)
            else:
                result = out
        return result
    if live:
        replayed = {d['start'] for d in found if 'macro_label' in d}
        for m in re.finditer(r'\\[A-Za-z@]+', src[:limit]):
            if m.group() in live and m.start() not in replayed and not inside(m.start()):
                ev(m.start(), 0, 'invoke', (m.group(), None))
    openers = environment_openers(src, defs)
    for index, d in enumerate(found):
        ev(d['start'], 1, 'display-begin', index)
        a, b = d['body']
        if d.get('one_row') or d['env'] in ONE or d['env'] in UNNUMBERED and d['env'].rstrip('*') in ONE or d['env'] in ('displaymath', 'math', 'empheq?'):
            spans = [(a, b)]
        else:
            spans = rows_of(src, a, b, openers)
        d['rows'] = []
        for i, (x, y) in enumerate(spans):
            text = (d['prefix'] if i == 0 else '') + src[x:y]
            row = dict(span=(x, y), labels=label_re.findall(text),  # as written: LaTeX keeps spaces inside \\label{..}
                       # Labels written in the source itself (not in a wrapper's prefix), with offsets.
                       label_sites=[(m.start(), m[1], bool(re.match(r'\\label(?![A-Za-z@])', m.group()))) for m in label_re.finditer(src, x, y)])
            if i == 0:
                key = d.get('macro_label')
                if key:
                    row['labels'].insert(0, key)
                elif d['prefix'].strip() == r'\label':
                    key, _ = argument(src, x)
                if key and key in row['labels']:
                    row['label_sites'].insert(0, (d['start'], key, False))
            d['rows'].append(row)
            ev(y, 2, 'row', (index, i))

    def mode(d, i):
        """How row i of display d is numbered: 'counter' when it steps the equation counter."""
        row = d['rows'][i]; x, y = row['span']
        text = (d['prefix'] if i == 0 else '') + src[x:y]
        env = d['env']
        if env == 'empheq?' or (tag_of(text) is not None and env not in ('eqnarray', 'eqnarray*', 'displaymath', 'math')):
            return 'other'
        if env in UNNUMBERED or nonumber_re.search(text):
            return 'other'
        if state['showonlyrefs'] and env in AMS and not any(normalized_label(key) in referenced for key in row['labels']):
            return 'other'
        return 'counter'

    discarded = Inside(discarded_ranges(src, defs, inside))
    labels = {}
    replayed = [0]
    for at, order, _, kind, payload in sorted(events):
        if discarded(at):
            if kind == 'row':
                d = found[payload[0]]; row = d['rows'][payload[1]]
                row.update(number=None, evidence='not-typeset')
            continue
        if kind == 'section':
            # Below secnumdepth a heading neither steps nor prints its counter (\@startsection).
            if SECTIONS.get(payload, 1) > value('secnumdepth'):
                if section_numbers is not None:
                    section_numbers[at] = (payload, '')
                continue
            step(payload)
            if section_numbers is not None:
                section_numbers[at] = (payload, the(payload))
        elif kind == 'appendix':
            state['appendix'] = True
            # \appendix redefines \thesection (\thechapter in book classes) to \Alph.
            formats.pop('chapter' if book else 'section', None)
            c['section'] = 0
            if book:
                c['chapter'] = 0
            reset_children('section')
            if documentclass in APPENDIX_EQUATION:
                fmt[0] = APPENDIX_EQUATION[documentclass]
                parents.setdefault('equation', set()).add('section')
                c[name('equation')] = 0
        elif kind == 'counter':
            op, counter, arg = payload
            if op == 'setcounter':
                c[name(counter)] = arg
            elif op == 'addtocounter':
                c[name(counter)] = value(counter) + arg
            else:
                step(counter)
        elif kind == 'unknown-counter':
            if name(payload) == name('equation'):
                state['issue'] = 'equation counter set to a value that is not a literal number'
        elif kind == 'within':
            op, style, child, parent = payload
            if op.startswith('counterwithout'):
                parents.get(child, set()).discard(parent)
                if child == 'equation' and not op.endswith('*'):
                    fmt[0] = r'\arabic{equation}'
                elif not op.endswith('*'):
                    formats.pop(child, None)
                continue
            parents.setdefault(child, set()).add(parent)
            if op in ('numberwithin', 'counterwithin'):
                template = '\\the' + parent + '.' + ((style.strip() if style else r'\arabic') + '{' + child + '}')
                if child == 'equation':
                    fmt[0] = template
                else:
                    formats[child] = template
        elif kind == 'format':
            counter, body = payload
            if counter == 'equation':
                fmt[0] = body
            elif counter in ('section', 'subsection', 'subsubsection', 'chapter', 'parentequation') or counter in c or True:
                formats[counter] = body
        elif kind == 'alias':
            alias[payload[0]] = name(payload[1])
        elif kind == 'showonlyrefs':
            state['showonlyrefs'] = payload
        elif kind == 'subeq-begin':
            step('equation')
            parent = render(fmt[0])
            state['sub'] = dict(parent=parent, saved=value('equation'), fmt=fmt[0])
            c[name('equation')] = 0
            fmt[0] = r'\theparentequation\alph{equation}'
        elif kind == 'subeq-end':
            if state['sub']:
                c[name('equation')] = state['sub']['saved']
                fmt[0] = state['sub']['fmt']
                state['sub'] = None
        elif kind == 'theorem':
            step(payload)
            if theorem_numbers is not None:
                # What the theorem prints: \the<counter> (\theequation for [equation]).
                printed = the(payload)
                if printed is None:
                    theorem_numbers[at] = (None, 'the theorem counter format uses a construction this parser does not evaluate')
                elif state['issue'] and state['issue'].startswith('an included file'):
                    theorem_numbers[at] = (None, 'an included file before this result is missing from the source; it may number results', printed)
                elif state['issue'] and state['issue'].startswith('the counter effects'):
                    theorem_numbers[at] = (None, state['issue'], printed)
                else:
                    theorem_numbers[at] = (printed, None)
        elif kind == 'missing':
            state['issue'] = 'an included file before this display is missing from the source; it may number equations'
        elif kind == 'invoke':
            effects = expand(payload[0])
            if effects is not None and replayed[0] + len(effects) > REPLAY_EFFECTS:
                effects = None
            if effects is None:
                state['issue'] = ('the counter effects of ' + payload[0] + ' recurse or exceed what this parser replays; '
                                  'numbers after it are not reliable')
                continue
            replayed[0] += len(effects)
            for op, counter, n in effects:
                if op == 'set':
                    c[name(counter)] = n
                elif op == 'add' and counter != 'equation':
                    c[name(counter)] = value(counter) + n
                elif op == 'section' and SECTIONS.get(counter, 1) > value('secnumdepth'):
                    if section_numbers is not None:
                        section_numbers[at] = (counter, '')
                else:   # step, section, and equation rows of a macro's own display
                    step(counter, n)
                    if op == 'section' and section_numbers is not None:
                        section_numbers[at] = (counter, the(counter))
        elif kind == 'display-begin':
            d = found[payload]

            def run_counters(text):
                for m in re.finditer(r'\\(setcounter|addtocounter|stepcounter|refstepcounter)\s*\{([^{}]+)\}(?:\s*\{(-?\d+)\})?', text):
                    if m[1] == 'setcounter':
                        c[name(m[2])] = int(m[3] or 0)
                    elif m[1] == 'addtocounter':
                        c[name(m[2])] = value(m[2]) + int(m[3] or 0)
                    else:
                        step(m[2])
            # A user environment's own preamble (\stepcounter{hyp} ...) runs before the display opens.
            run_counters(d['before'])
            # equation/multline step the counter when they open, and \label takes that value;
            # counter commands inside (a wrapper's \begin{equation}\stepcounter{equation}) come
            # after it and only change what is printed at the end. Rows of align-like
            # displays step at the end of each row instead.
            if len(d['rows']) == 1 and d['env'] in ONE and mode(d, 0) == 'counter':
                step('equation')
                d['rows'][0]['opened'] = render(fmt[0])
            run_counters(d['prefix'])
        elif kind == 'row':
            index, i = payload
            d = found[index]; row = d['rows'][i]
            x, y = row['span']
            text = (d['prefix'] if i == 0 else '') + src[x:y]
            env = d['env']
            tag = tag_of(text)
            starred = env in UNNUMBERED or env == 'empheq?'
            hidden = state['showonlyrefs'] and env in AMS | {e + '*' for e in AMS} and not any(normalized_label(key) in referenced for key in row['labels'])
            if 'opened' in row:
                # Stepped when the display opened; print the counter as it stands now.
                printed = render(fmt[0])
                if printed is None:
                    row.update(number=None, evidence='unknown', reason='\\theequation uses a construction this parser does not evaluate: ' + fmt[0][:80])
                elif state['issue']:
                    row.update(number=None, evidence='unknown', reason=state['issue'], counter_estimate=printed)
                else:
                    row.update(number=printed, evidence='equation-counter')
                    if row['opened'] != printed:
                        row['label_value'] = row['opened']
                for l in row['labels']:
                    labels.setdefault(l, row.get('label_value') or row['number'])
                continue
            if env == 'empheq?':
                row.update(number=None, evidence='unknown', reason='empheq with an unrecognised inner environment')
            elif tag is not None and env not in ('eqnarray', 'eqnarray*', 'displaymath', 'math'):
                expanded = re.sub(r'\\the([A-Za-z@]+)', lambda m: the(m[1]) or m.group(), tag[0])
                expanded = re.sub(r'\\ref\s*\{([^{}]+)\}', lambda m: labels.get(m[1].strip()) or m.group(), expanded)
                expanded = re.sub(r'\\eqref\s*\{([^{}]+)\}', lambda m: '(' + labels[m[1].strip()] + ')' if labels.get(m[1].strip()) else m.group(), expanded)
                printed = clean_tag(expanded)
                if printed is None:
                    printed = literal_tag(expanded)
                if printed is None:
                    row.update(number=None, evidence='unknown', reason='\\tag contains a macro that only TeX can expand: ' + tag[0][:80])
                elif hidden:
                    row.update(number=None, evidence='showonlyrefs-unreferenced', label_value=printed)
                else:
                    row.update(number=printed, evidence='explicit-tag')
            elif starred or nonumber_re.search(text):
                row.update(number=None, evidence='unnumbered')
                if not starred and row['labels']:
                    # LaTeX steps the counter tentatively and takes it back: such a label
                    # refers to the number the next numbered line will print.
                    c[name('equation')] = value('equation') + 1
                    row['label_value'] = render(fmt[0])
                    c[name('equation')] = value('equation') - 1
            elif hidden:
                row.update(number=None, evidence='showonlyrefs-unreferenced')
            else:
                step('equation')
                printed = render(fmt[0])
                if printed is None:
                    row.update(number=None, evidence='unknown', reason='\\theequation uses a construction this parser does not evaluate: ' + fmt[0][:80])
                elif state['issue']:
                    row.update(number=None, evidence='unknown', reason=state['issue'], counter_estimate=printed)
                else:
                    row.update(number=printed, evidence='equation-counter')
            for l in row['labels']:
                labels.setdefault(l, row['number'] if row['number'] is not None else row.get('label_value'))
    return found, labels
