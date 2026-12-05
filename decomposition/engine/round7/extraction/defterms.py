"""Which source definitions a result actually uses. Deterministic; no model calls.

A definition provider (a Definition/Notation/Convention environment or a
defining paragraph) is credited to a result only when the result's statement or
proof contains something the provider defines:

  term    an emphasised phrase (\\emph, \\textit, \\textbf, {\\em ..}, ...) in a
          sentence with a defining cue, or the optional title of a definition
          environment; matched case-insensitively, plurals allowed;
  symbol  the defined side of ':=', '=:', '\\coloneqq', '\\stackrel{def}{=}', or
          the math in 'denote by $X$', '$X$ denotes', 'we write $X$',
          'let $X$ denote', 'we say $x \\in X$'; matched literally after removing
          whitespace; a single letter or Greek letter binds only to the nearest
          preceding definition in the same section (graph.py);
  macro   a command declared inside the provider (\\newcommand, \\def, ...).

The matched key and the position of its use are the edge's evidence.
"""
import re

from source import argument

# ---------------------------------------------------------------- terms
EMPH = re.compile(r'\\(?:emph|textit|textsl|textbf|defn|dfn|defin|deff|term|keyword|df|bf|it|em)\s*\{|'
                  r'\{\s*\\(?:em|it|sl|itshape|bf|bfseries|slshape)(?![A-Za-z])\s*')
CUE = re.compile(r'\b(?:is|are|be)\s+(?:called|said|termed|known\s+as|referred\s+to|defined)\b|'
                 r'\bwe\s+(?:will\s+|shall\s+)?(?:call|say|define|term|refer|name|write|denote|use)\b|'
                 r'\b(?:called|termed|named|denoted|defined)\b|\bdefine[sd]?\b|\bdenote[sd]?\b|\bmeans?\b|'
                 r'\bif\b|\bwhen(?:ever)?\b|\bsuch\s+that\b|\bprovided\b|\bwhere\b|'
                 r'\b(?:is|are)\s+(?:a|an|the|said)\b|\bof\b|:=|=:|\\coloneqq|\\eqqcolon|'
                 r'\\stackrel\s*\{\s*(?:\\rm\s*)?def|\\overset\s*\{\s*(?:\\rm\s*)?def|\\equiv', re.I)
NOT_TERMS = set('then else if for while return do input output step case note remark claim proof theorem lemma definition '
                'not only all any cannot must every each exactly and or i.e. e.g. also both none no some one two first second '
                'last same different precisely necessarily always never very sufficiently strictly at least at most only iff '
                'here there this that these those our we new see cf etc i ii iii iv v vi a b c the of in on is are be to '
                'note notation notations convention conventions terminology preliminaries proposition corollary example '
                'question problem conjecture observation fact assumption hypothesis'.split())


# Single words too generic to identify one definition ('set', 'connected').
GENERIC = set('set sets map maps function functions space spaces graph graphs group groups ring field module element '
              'connected component subset point points sequence sequences number numbers vertex vertices edge edges '
              'measure operator matrix vector order class family collection system solution solutions condition '
              'property case value values term terms constant constants bound bounds packing tree trees path paths '
              'domain region curve surface weight weights norm norms estimate type pair pairs '
              'bounded continuous compact smooth finite infinite positive negative nonnegative measurable open closed '
              'dense regular uniform small large'.split())


def term_key(raw):
    """Plain defined phrase from an emphasised group, or None ('$t$-admissible pair' -> 'admissible pair')."""
    t = re.sub(r'\$[^$]*\$|\\\(.*?\\\)', ' ', raw)
    t = re.sub(r'\\[A-Za-z@]+\*?', ' ', t)
    t = re.sub(r'[{}~\\]', ' ', t)
    t = re.sub(r'^[\s\-]+|[\s\-,.;:()\'"`]+$', '', re.sub(r'\s+', ' ', t)).lower()
    if len(t) < 3 or not re.search(r'[a-z]{3}', t) or t in NOT_TERMS or len(t.split()) > 5:
        return None
    if all(w in NOT_TERMS for w in re.split(r'[\s\-]+', t)):
        return None
    if re.search(r'[^a-z0-9\s\-\']', t):
        return None
    if ' ' not in t and '-' not in t and (t in GENERIC or t.rstrip('s') in GENERIC):
        return None
    words = t.split()
    if words[0] in EDGE_FIRST or words[-1] in EDGE_LAST:     # 'let', 'converges pointwise to': a clause, not a name
        return None
    return t


EDGE_FIRST = set('let such if then we for suppose assume since because when where so thus hence'.split())
EDGE_LAST = set('to of that by with and or the a an is are for in on be from as at which'.split())


def term_pattern(t):
    words = [re.escape(w) for w in re.split(r'[\s\-]+', t) if w]
    stem = words[-1]
    last = stem[:-1] + r'(?:y|ies)' if stem.endswith('y') else stem + r'(?:s|es)?'
    return r'(?<![A-Za-z])(?<![A-Za-z]-)' + r'[\s~\-]+(?:\\[A-Za-z]+\s*\{?)?'.join(words[:-1] + [last]) + r'(?![A-Za-z])'


def emphasised_terms(text):
    out = []
    groups = []
    for e in EMPH.finditer(text):
        brace = e.end() - 1 if text[e.end() - 1] == '{' else e.start()
        group, _ = argument(text, brace)
        groups.append(group or '')
    # Emphasis spanning whole clauses is the italic style of a remark or statement, not a defined term.
    if any(len(re.sub(r'\$[^$]*\$', ' x ', g).split()) > 8 for g in groups):
        return out
    for e in EMPH.finditer(text):
        brace = e.end() - 1 if text[e.end() - 1] == '{' else e.start()
        group, gend = argument(text, brace)
        if group is None:
            continue
        if text[e.end() - 1] != '{':       # {\em phrase}: drop the switch itself
            group = re.sub(r'^\s*\\[A-Za-z]+\s*', '', group)
        key = term_key(group)
        if not key:
            continue
        sa = max(text.rfind('. ', 0, e.start()), text.rfind('\n\n', 0, e.start()), 0)
        sb = text.find('. ', gend)
        sentence = text[sa:len(text) if sb < 0 else sb]
        if CUE.search(sentence):
            out.append(key)
    return out


ENV_TITLE = re.compile(r'\\begin\s*\{[^}]+\}\s*\[([^\]]{3,80})\]')

# ---------------------------------------------------------------- symbols
DEF_OP = re.compile(r':=|\\coloneqq|\\colonequals|\\defeq|\\eqdef|\\stackrel\s*\{\s*(?:\\[a-z]+\s*)?\{?\s*(?:\\[a-z]+\s*)?def[^}]*\}+\s*\{?\s*=\s*\}?|'
                    r'\\overset\s*\{\s*(?:\\[a-z]+\s*)?\{?\s*(?:\\[a-z]+\s*)?def[^}]*\}+\s*\{?\s*=\s*\}?|=:|\\eqqcolon|\\equalscolon')
LEFT_OP = re.compile(r'=:|\\eqqcolon|\\equalscolon')
# A defined side ends at math or list boundaries and at relations at brace depth 0.
STOP = re.compile(r'\$|\\\[|\\\]|\\\(|\\\)|&|\\\\|,|;|<|>|=|\\(?:quad|qquad|le|leq|ge|geq|in|text|mbox|label|begin|end|forall|qquad|colon|mid|subset|subseteq|sim|approx|lesssim|gtrsim)(?![A-Za-z])|:(?!=)|\n')
PROSE_SYM = [re.compile(p, re.I | re.S) for p in [
    r'\blet\s+\$([^$]{1,80})\$\s+(?:denote|stand\s+for|be\s+defined)',
    r'\blet\s+\$([^$]{1,80})\$\s+be\s+(?:a|an|the|any)\s+(?=[a-z])',
    r'\bdenote[sd]?\s+(?:it\s+|this\s+|them\s+)?by\s+\$([^$]{1,80})\$',
    r'\$([^$]{1,80})\$\s*,?\s+(?:denotes|stands\s+for|will\s+(?:denote|stand)|(?:is\s+|which\s+is\s+)?defined\s+(?:as|by|to\s+be)|is\s+called)',
    r'\\(?:emph|textit|textbf)\s*\{[^{}]{2,60}\}\s*(?:,\s*)?(?:denoted\s+(?:by\s+)?)?\$([^$]{1,40})\$',
    r'\{\\(?:em|it|bf)\s+[^{}]{2,60}\}\s*(?:,\s*)?(?:denoted\s+(?:by\s+)?)?\$([^$]{1,40})\$',
    r'\bwe\s+(?:will\s+|shall\s+)?(?:write|use|define|call)\s+\$([^$]{1,80})\$(?!\s+in\s+terms\b|\s+as\s+(?:a|an)\s+(?:sum|product|combination|integral|series)\b)',
    r'\bwe\s+(?:will\s+|shall\s+)?say\s+(?:that\s+)?\$([^$]{1,80})\$',
    r'\b(?:we\s+)?(?:let|set|put)\s+\$([^$=<>]{1,60}?)\s*=[^$]*\$',
    r'\bdefine[sd]?\b[^.$]{0,60}?(?:\$\$?|\\\[|\\begin\s*\{(?:equation|align|gather|multline)\*?\})\s*(?:\\label\s*\{[^}]*\}\s*)?([^$=<>]{1,60}?)\s*=',
    r'\b(?:is|be|denote|by)\s+the\s+(?:(?!(?:of|on|in|from|for|over|to)\s)[a-z\-]+\s+){1,3}\$([^$]{1,40})\$\s+(?:generated|defined|given|consisting|formed|spanned|obtained)\b']]
# Patterns that merely introduce a variable ('Let $X$ be a ...', 'set $X = ...$'): their keys are kind
# 'variable', credited only from a provider EARLIER than the use (a later 'let $x^*$ be optimal' is local).
WEAK = {1, 8}
SUBJECT = 3        # '$X$ denotes / is defined as': X must be the subject
# 'where $X = ...$' (an inline definition after a display). Used for the result's own definitions always,
# and for providers only when WHERE_KEYS is on (graph.py).
WHERE = re.compile(r'\bwhere\s+\$([^$=<>]{1,40}?)\s*(?:=|:=|\\coloneqq)[^$]*\$', re.I | re.S)
WHERE_KEYS = False
PROSE_TERM = re.compile(r'\b(?:is|are)\s+(?:said\s+to\s+be|called|termed|referred\s+to\s+as)\s+(?:an?\s+|the\s+)?'
                        r'([A-Za-z][A-Za-z\-]+(?:\s+[A-Za-z][A-Za-z\-]+){0,2}?)\s*,?\s+(?:if|when|whenever|provided|in\s+case|iff)\b')
# Standing assumptions bind every later result in their scope, whatever it mentions.
STANDING = re.compile(r'\b(?:throughout|from\s+now\s+on|for\s+the\s+rest\s+of|in\s+the\s+rest\s+of|in\s+the\s+remainder\s+of|'
                      r'unless\s+(?:otherwise\s+)?(?:stated|specified|mentioned|noted)|henceforth|hereafter|'
                      r'(?:in|for)\s+this\s+(?:paper|article|section|chapter)\s*,?\s*we\s+(?:always\s+)?(?:assume|suppose|fix|consider|work))\b', re.I)
SECTION_SCOPE = re.compile(r'\b(?:this|the\s+(?:present|current))\s+(?:section|subsection|chapter)\b|\bthe\s+rest\s+of\s+(?:this|the)\s+(?:section|subsection|proof)\b', re.I)


def standing(text):
    """(cue, scope) when a sentence OPENS with a standing-assumption cue ('Throughout the paper we assume',
    'From now on', 'Henceforth'); mid-sentence 'here and throughout' remarks are notation, not assumptions."""
    for m in STANDING.finditer(text):
        before = text[:m.start()]
        if before.strip() and not re.search(r'(?:[.!?:]|\\\\|\}|\]|\n\s*\n)\s*$', before) and not re.search(r'\n\s*$', before):
            continue
        sentence_end = text.find('.', m.end())
        tail = text[m.start(): len(text) if sentence_end < 0 else sentence_end + 1]
        if re.search(r'\bsubsection\b', tail, re.I):
            return m.group(), 'subsection'
        return m.group(), 'section' if SECTION_SCOPE.search(tail) else 'paper'
    return None


GREEK = set('alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa lambda mu nu xi pi varpi rho varrho '
            'sigma varsigma tau upsilon phi varphi chi psi omega Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega '
            'ell partial nabla infty emptyset varnothing hbar imath jmath'.split())


def squash(t):
    t = re.sub(r'\\(?:left|right|bigl|bigr|Bigl|Bigr|biggl|biggr|big|Big|bigg|Bigg)(?![A-Za-z])', '', t)
    t = re.sub(r'\\[,;:!> ]|~', '', t)
    return re.sub(r'\s+', '', t)


STANDARD = re.compile(r'(?:\\mathbb\{?[RCNZQHTPF]\}?|\\(?:R|C|N|Z|Q|Rn|RR|CC|NN|ZZ|QQ|real|reals|complex|naturals|integers))(?:[\^_].*)?')


def sym_ok(k):
    if len(k) < 2 or re.fullmatch(r'[A-Za-z0-9]|\d+|[^A-Za-z\\]+', k) or STANDARD.fullmatch(k):
        return False
    m = re.fullmatch(r'\\([A-Za-z]+)', k)
    if m and m[1] in GREEK:
        return False
    if re.fullmatch(r'\\(?:mathcal|mathbb|mathbf|mathrm|mathfrak|mathscr|bm|boldsymbol|operatorname)\{?[A-Za-z]?\}?', k):
        return False
    if not re.search(r'[A-Za-z]{2}|\\[A-Za-z]|[_^]', k):     # '(a,b)', 'x+y': bare letters bind nothing
        return False
    if k.count('{') != k.count('}') or k.count('(') != k.count(')') or k.count('[') != k.count(']'):
        return False
    if re.fullmatch(r'(?:\\d|\\mathrm\{d\}|d)\\[A-Za-z]+', k):      # a differential ('d\\mu'), not a name
        return False
    if re.fullmatch(r'\\(?:' + DECORATIONS + r')', k):     # a bare accent ('\\tilde') names nothing
        return False
    if re.match(r'\(|\[|\\\{|\\langle|\\left|\\big', k):    # '(T_t)_{t>0}', '\\{V_1,...\\}': a tuple or family, not a name
        return False
    return True


DECORATIONS = 'tilde|widetilde|bar|overline|hat|widehat|check|dot|ddot|vec|breve|acute|grave|underline|mathring|overrightarrow|overleftarrow'


TOKEN = re.compile(r'\\[A-Za-z@]+\*?|\\.|.', re.S)
OPEN, CLOSE = {'(', '{', '[', '\\{', '\\langle'}, {')', '}', ']', '\\}', '\\rangle'}


def side(text, at, step):
    """Defined side of an operator: backwards (step=-1) or forwards (+1) from `at` to a boundary at depth 0."""
    if step < 0:
        lo = max(0, at - 160)
        window = text[lo:at]
        levels = [0]
        for m in TOKEN.finditer(window):
            t, end = m.group(), m.end()
            if t in OPEN:
                levels.append(end)
            elif t in CLOSE:
                if len(levels) > 1:
                    levels.pop()
                else:
                    levels[-1] = end
            elif STOP.fullmatch(t) or t == '\\\\':
                levels[-1] = end
        return window[levels[-1]:]
    window = text[at:at + 160]
    depth = 0
    for m in TOKEN.finditer(window):
        t = m.group()
        if t in OPEN:
            depth += 1
        elif t in CLOSE:
            depth -= 1
            if depth < 0:
                return window[:m.start()]
        elif depth == 0 and (STOP.fullmatch(t) or t in ('\\\\', '.')):
            return window[:m.start()]
    return window


def symbol_keys(text, where=False):
    """[(kind, key)]: 'symbol' (multi-token) and 'letter' (a single letter or Greek letter) keys."""
    maths = []
    for m in DEF_OP.finditer(text):
        maths.append((side(text, m.end(), +1) if LEFT_OP.fullmatch(m.group()) else side(text, m.start(), -1), 'symbol'))
    for i, p in enumerate(PROSE_SYM):
        for m in p.finditer(text):
            math = m[1]
            if 'say' in p.pattern:      # 'we say $x \\in X$': the defined class is X
                parts = re.split(r'\\in(?![A-Za-z])|\\notin(?![A-Za-z])', math)
                if len(parts) != 2:
                    continue
                math = parts[1]
            if i == SUBJECT and re.search(r'\b(?:on|in|of|for|from|to|with|over|at|into|onto|under|by|and)\s*$', text[:m.start()]):
                continue       # 'the convolution on $X$ is defined by': $X$ is not what is defined
            maths.append((math, 'variable' if i in WEAK else 'symbol'))
    if where:
        maths += [(m[1], 'variable') for m in WHERE.finditer(text)]
    keys = []
    for math, kind in maths:
        math = defined_side(math)
        k = letter_key(math)
        if k:
            keys.append(('letter' if '(' not in k else 'function', k))
        else:
            keys += [(kind, k) for k in sym_variants(math)]
    return keys


RELATION = re.compile(r'=|\\(?:in|notin|subset|subseteq|subsetneq|supset|supseteq|ni|to|mapsto|colon|le|leq|ge|geq|sim|equiv)(?![A-Za-z])|<|>|:(?!=)')


def defined_side(math):
    """The defined object of a captured math group: the part before a top-level relation
    ('\\Gamma=(V,E)' -> '\\Gamma', 'x^\\star \\in P' -> 'x^\\star')."""
    depth = 0
    for m in TOKEN.finditer(math):
        t = m.group()
        if t in OPEN:
            depth += 1
        elif t in CLOSE:
            depth -= 1
        elif depth == 0 and RELATION.fullmatch(t):
            return math[:m.start()]
    return math


def letter_key(math):
    """A single (Latin or Greek) letter, possibly applied to a short argument ('q', 'C(r)'): section-scoped.
    A decorated or font-changed letter ('\\hat{\\mathbf{x}}', '\\tilde u') is still a single letter."""
    k = squash(math).strip('.,;')
    bare = squash(re.sub(r'\\(?:' + DECORATIONS + r'|mathbf|mathrm|mathcal|mathbb|mathfrak|mathscr|mathsf|mathit|bm|boldsymbol|bf|rm|cal)(?![A-Za-z])|[{}]', ' ', math)).strip('.,;')
    if bare != k and re.fullmatch(r"(?:[A-Za-z]|\\[A-Za-z]+)'*", bare) and (bare[:1] != '\\' or bare[1:].rstrip("'") in GREEK):
        return k
    if re.fullmatch(r'(?:[A-Za-z]|\\[A-Za-z]+)(?:\([^()]{1,20}\))?', k) and (k[:1] != '\\' or re.match(r'\\([A-Za-z]+)', k)[1] in GREEK
                                                                       or len(re.match(r'\\([A-Za-z]+)', k)[1]) <= 2):
        return k
    return None


def sym_variants(math):
    """Defined-symbol keys: the defined math with whitespace collapsed (token boundaries kept), plus its
    head without an argument ('Mf(x)' -> 'Mf', '\\ME(G)' -> '\\ME')."""
    if DEF_OP.search(math):            # handled by the operator rule
        return []
    k = re.sub(r'\s+', ' ', math).strip(' .,;')
    out = []
    if sym_ok(squash(k)):
        out.append(k)
        h = re.fullmatch(r'(\\[A-Za-z]+|[A-Za-z][A-Za-z]+)\s*(?:\([^()]*\)|\{[^{}]*\})', k)
        if h and sym_ok(h[1]) and h[1] not in ('\\mathcal', '\\mathbb', '\\mathbf', '\\mathrm', '\\operatorname'):
            out.append(h[1])
    return out


# ---------------------------------------------------------------- macros
MACRO_DECL = re.compile(r'\\(?:newcommand|renewcommand|providecommand|DeclareRobustCommand|DeclareMathOperator)\*?\s*'
                        r'(?:\{\s*(\\[A-Za-z@]+)\s*\}|(\\[A-Za-z@]+))|\\(?:gdef|edef|xdef|def)\s*(\\[A-Za-z@]+)')


def macro_keys(text):
    return [next(g for g in m.groups() if g) for m in MACRO_DECL.finditer(text)]


# ---------------------------------------------------------------- provider keys and matching
def provider_keys(text, where=None, labels=False):
    """Sorted unique (kind, key) pairs a provider's source text defines."""
    where = WHERE_KEYS if where is None else where
    keys = set(('term', k) for k in emphasised_terms(text))
    keys |= set(('term', k) for k in (term_key(m[1]) for m in PROSE_TERM.finditer(text)) if k)
    head = ENV_TITLE.match(text.lstrip())
    if head:
        t = term_key(head[1])
        if t:
            keys.add(('term', t))
    keys |= set(symbol_keys(text, where))
    keys |= set(('macro', k) for k in macro_keys(text))
    if labels:      # LABEL_KEYS (graph.py): a result that cites a display labelled inside the provider uses it
        keys |= set(('label', m[1].strip()) for m in re.finditer(r'\\label\s*\{([^{}]+)\}', text))
    return sorted(keys)


def own_keys(text):
    """Symbols a result's own statement or proof defines ('where $a_0 = ...$', 'let $x^*$ be optimal'):
    a provider elsewhere is not credited for them."""
    out = {k for kind, k in symbol_keys(text, where=True) if kind in ('symbol', 'variable', 'function')}
    return out | {re.sub(r'\s*(?:\([^()]*\)|\{[^{}]*\})$', '', k) for k in out}


# ---------------------------------------------------------------- token canonical form
TEX_TOKEN = re.compile(r'\\[A-Za-z@]+\*?|\\.|[^\s~]')
SKIP = re.compile(r'\\(?:left|right|bigl|bigr|Bigl|Bigr|biggl|biggr|big|Big|bigg|Bigg|displaystyle|textstyle|,|;|:|!|>| )$')


def macro_with_arguments(src):
    """Names of paper macros declared with arguments ('\\newcommand{\\norm}[1]{...}'): a bare use is a wrapper, not a symbol."""
    out = set()
    for m in MACRO_DECL.finditer(src):
        name = next(g for g in m.groups() if g)
        if m[3] and re.match(r'\s*#', src[m.end():]) or not m[3] and re.match(r'\s*\[\s*[1-9]', src[m.end():]):
            out.add(name)
    return out


def macro_bodies(src):
    """Zero-argument paper macros with short bodies: name -> body (the last declaration wins, as in TeX)."""
    out = {}
    for m in MACRO_DECL.finditer(src):
        name = next(g for g in m.groups() if g)
        at = m.end()
        if m[3]:
            if src[at:at + 1] != '{' and not re.match(r'\s*\{', src[at:]):
                continue
            at = src.index('{', at)
        elif re.match(r'\s*\[', src[at:]):
            continue
        body, _ = argument(src, at)
        if body is not None and len(body) <= 60 and '#' not in body:
            out[name] = body
    return out


def tokens(text, offset=0, expand=None, depth=0):
    """[(token, start, end)] with whitespace and spacing commands dropped, short paper macros expanded
    (the expansion carries the macro's position) and braces around a single token removed."""
    out = []
    for m in TEX_TOKEN.finditer(text):
        t = m.group()
        if SKIP.match(t):
            continue
        if expand and t in expand and depth < 2:
            for x, _, _ in tokens(expand[t], 0, expand, depth + 1):
                out.append((x, offset + m.start(), offset + m.end()))
            continue
        out.append((t, offset + m.start(), offset + m.end()))
        if t == '}' and len(out) >= 3 and out[-3][0] == '{' and out[-2][0] not in ('{', '}'):
            mid = out[-2]
            del out[-3:]
            out.append(mid)
    return out


LABELISH = re.compile(r'\\(?:label|[cC]?ref|eqref|[aA]utoref|pageref|nameref|[a-zA-Z]*cite[a-zA-Z]*|bibitem|input|include|url|href)\*?\s*(?:\[[^\]]*\]\s*)*\{([^{}]*)\}')


REFS = re.compile(r'\\(?:[cC]ref|[eE]qref|ref|[aA]utoref|[vV]ref|pageref|nameref)\*?\s*\{([^{}]+)\}')


class Matcher:
    """Finds the first use of each key in a user's text (source coordinates). An occurrence lying inside a
    longer key's occurrence is the longer notion's use ('amalgamation' inside 'amalgamation property',
    '\\tilde' inside '\\tilde{V}') and does not count for the shorter key."""

    def __init__(self, keys, expand=None):
        self.expand = expand or {}
        self.res = {}
        self.symbols = []
        self.labels = {}
        for kind, key in keys:
            if kind == 'term':
                self.res[kind, key] = re.compile(term_pattern(key), re.I)
            elif kind == 'macro':
                self.res[kind, key] = re.compile(re.escape(key) + r'(?![A-Za-z@])')
            elif kind == 'label':
                self.labels[key] = (kind, key)
            else:
                toks = [t for t, _, _ in tokens(key, 0, self.expand)]
                if toks:
                    self.symbols.append(((kind, key), toks))

    def occurrences(self, segments):
        """[(start, end, key)] of every occurrence of every key."""
        occ = []
        for off, text in segments:
            if self.labels:
                for m in REFS.finditer(text):
                    for lab in m[1].split(','):
                        k = self.labels.get(lab.strip())
                        if k:
                            occ.append((off + m.start(), off + m.end(), k))
            # Label, reference and citation keys are identifiers, not uses ('\\label{lem:circle-packing}').
            text = LABELISH.sub(lambda m: m.group()[:m.start(1) - m.start()] + ' ' * len(m[1]) + '}', text)
            # Mask the wrapper in place, so a term inside it keeps its source offsets.
            plain = re.sub(r'\\(?:emph|textit|textbf)\s*\{([^{}]*)\}',
                           lambda m: ' ' * (m.start(1) - m.start()) + m[1] + ' ' * (m.end() - m.end(1)), text)
            for k, rx in self.res.items():
                for m in rx.finditer(plain if k[0] == 'term' else text):
                    occ.append((off + m.start(), off + m.end(), k))
            if not self.symbols:
                continue
            toks = tokens(text, off, self.expand)
            joined = '\x00' + '\x00'.join(t for t, _, _ in toks) + '\x00'
            starts, at = [], 1
            for t, _, _ in toks:
                starts.append(at)
                at += len(t) + 1
            index = {s: i for i, s in enumerate(starts)}
            for key, ktoks in self.symbols:
                needle = '\x00' + '\x00'.join(ktoks) + '\x00'
                pos = joined.find(needle)
                while pos >= 0:
                    i = index[pos + 1]
                    j = i + len(ktoks) - 1
                    before = toks[i - 1][0] if i else ''
                    after = toks[j + 1][0] if j + 1 < len(toks) else ''
                    # A key starting/ending with a letter must not continue a letter run ('BMf', 'Mfg').
                    if not ((ktoks[0].isalpha() and before.isalpha()) or (ktoks[-1].isalpha() and after.isalpha())):
                        occ.append((toks[i][1], toks[j][2], key))
                    pos = joined.find(needle, pos + 1)
        return occ

    def find(self, segments):
        """{(kind,key): (start,end)} of the first use of each key not inside a longer key's occurrence."""
        spans = {}
        for a, b, k in self.occurrences(segments):
            spans.setdefault((a, b), set()).add(k)
        hits, reach = {}, -1
        # Spans by start, longer first: a span is shadowed when an earlier-listed (distinct) span reaches its end.
        for (a, b) in sorted(spans, key=lambda x: (x[0], -x[1])):
            if reach < b:
                for k in sorted(spans[a, b]):
                    if k not in hits or (a, b) < hits[k]:
                        hits[k] = (a, b)
            reach = max(reach, b)
        return hits


# ---- Later providers (layer 1). A provider that comes AFTER the result is credited by use only when the
# credit is likely to be a real forward reference, not a local reuse of a name. Chosen from a sample of the
# 743 later credits of iteration 2 (see out/defs/REPORT.md, iteration 3).
NOTATION_SECTION = re.compile(r'notation|convention|preliminar|terminolog|background|set-?up\b|definitions|basic\s+(?:facts|notions)|framework|appendix', re.I)
INTRO_SECTION = re.compile(r'intro|main\s+result|overview|statement\s+of', re.I)
# A paragraph that recalls something defined elsewhere ('Recall the kernel $K$ defined by (3.2)') is not its source.
RECALL = re.compile(r'^\s*(?:\\(?:sub)*section\*?\s*\{[^{}]*\}\s*|\\paragraph\*?\s*\{[^{}]*\}\s*|\\noindent\s*)*'
                    r'(?:\\begin\s*\{[A-Za-z*]+\}\s*(?:\[[^\]]*\]\s*)?)?(?:\\label\s*\{[^}]*\}\s*)?'
                    r'(?:Recall|We\s+(?:first\s+|now\s+|briefly\s+)?recall|Let\s+us\s+(?:first\s+|now\s+)?recall|As\s+(?:in|before)|Remember)\b')
# Emphasised words that are verbs or function words, never a notion.
LATER_GENERIC = set('define defined defines does let sum union set map step'.split())
_LETTER = r'(?:[A-Za-z]|\\(?:%s))' % '|'.join(sorted(GREEK - {'partial', 'nabla', 'infty', 'emptyset', 'varnothing', 'hbar', 'imath', 'jmath'}, key=lambda g: (-len(g), g)))
_DEC = r'(?:\\(?:tilde|hat|bar|wt|widetilde|widehat|overline|underline|check|dot|ddot|vec|mathcal|mathbb|mathbf|mathrm|mathfrak|mathscr|bm|boldsymbol|cal|c[A-Z]|f[A-Z]|b[A-Z])\s*)'
_IDX = r'(?:[\w*\\]|\\[A-Za-z]+|\{[^{}()]{0,12}\})'
LOCAL_SYMBOL = re.compile(r'^(?:%s|\{)*%s\}*(?:[_^]%s){0,2}$' % (_DEC, _LETTER, _IDX))


def local_symbol(key):
    """A letter with at most a short index or decoration ('y_1', 'b_0', '\\tilde v_k', 'c_{\\xi,t}'): the kind of
    name a paper reuses locally. Not: 'C^\\infty_c(M)', '\\He^n', '\\CMO', 'K_t^s(z,w)'."""
    return bool(LOCAL_SYMBOL.match(re.sub(r'\s+', '', key)))


def recalls(text):
    return bool(RECALL.match(text))


def later_credit(kind, key, provider_text, provider_formal, provider_section, provider_subsection, provider_appendix,
                 result_intro):
    """Whether a layer-1 credit from a result to a LATER provider is kept. Returns the reason or None.
    Never: a paragraph that recalls, a generic word. Kept: a cited label inside the provider; a formal
    Definition/Notation environment; a provider in an appendix or a notation/preliminaries section; a
    multi-word term; a result in the introduction / main-results section, by a term or a non-local symbol."""
    if recalls(provider_text):
        return None
    if kind == 'term' and (key.split()[0] in LATER_GENERIC or re.match(r'step\s*\d', key)):
        return None
    if kind == 'label':
        return 'cited-label'
    if provider_formal:
        return 'definition-environment'
    if provider_appendix or any(s and NOTATION_SECTION.search(s) for s in (provider_section, provider_subsection)):
        return 'notation-section'
    if kind == 'term' and len(key.split()) >= 2:
        return 'multi-word-term'
    if result_intro and (kind == 'term' or (kind in ('symbol', 'function', 'macro') and not local_symbol(key))):
        return 'introduction-result'
    return None
