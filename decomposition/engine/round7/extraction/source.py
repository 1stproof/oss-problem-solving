"""Literal TeX inclusion with reversible original-source coordinates; never executes TeX."""
import bisect
import hashlib
from functools import lru_cache
import posixpath
import re
from pathlib import Path


def digest(text):
    return hashlib.sha256(text.encode('utf-8', 'surrogateescape')).hexdigest()


def normalized_label(key):
    return re.sub(r'[ \t\r\n]+', ' ', key).strip(' ')


# The one theorem-title classifier (\newtheorem{env}{Title}), shared by the legacy parser, the styled-proof
# rules and the graph. Explicit precedence, never set order: results first (a 'Definition-Theorem' or a
# 'Claim Lemma' states a result), then the other kinds. A kind matches when its name occurs in the title.
TITLE_KIND_ORDER = ('theorem', 'proposition', 'lemma', 'corollary', 'claim', 'fact', 'observation', 'conjecture',
                    'definition', 'notation', 'convention', 'remark', 'example', 'algorithm', 'figure', 'table',
                    'equation', 'parameter', 'proof_step', 'proof', 'context', 'bibliography')


def title_kind(title, kinds):
    """-> the first kind of `kinds` in TITLE_KIND_ORDER (then any others, sorted) named in title, or None."""
    t = title.lower()
    order = [k for k in TITLE_KIND_ORDER if k in kinds] + sorted(set(kinds) - set(TITLE_KIND_ORDER))
    return next((k for k in order if k in t), None)


def mask(text):
    chars = list(text)
    # `\\` and `\%` are consumed as escapes first, so a comment starts at a `%` preceded by an even run of backslashes.
    pattern = r'(?m)(?P<esc>\\[\\%])|%[^\r\n]*|\\begin\{comment\}.*?\\end\{comment\}|\\verb(?P<sep>[^A-Za-z\s]).*?(?P=sep)|\\begin\{verbatim\*?\}.*?\\end\{verbatim\*?\}|\\iffalse\b.*?\\fi\b'
    for m in re.finditer(pattern, text, re.S):
        if m.group('esc'):
            continue
        chars[m.start():m.end()] = ['\n' if c == '\n' else ' ' for c in m.group()]
    return ''.join(chars)


def argument(text, at, left='{', right='}'):
    while at < len(text) and text[at].isspace():
        at += 1
    if at >= len(text) or text[at] != left:
        return None, at
    begin = at + 1
    depth = 1
    at += 1
    while at < len(text):
        if text[at] == left and text[at - 1] != '\\':
            depth += 1
        if text[at] == right and text[at - 1] != '\\':
            depth -= 1
            if depth == 0:
                return text[begin:at], at + 1
        at += 1
    return None, begin - 1


class Source:
    def __init__(self, files, main, assets=None):
        self.span.cache_clear()
        self.assets = assets or {}
        self.files = {k: v['text'] if isinstance(v, dict) else v for k, v in files.items()}
        self.main = main
        self.parts = []
        self.segments = []
        self.includes = []
        self.issues = []
        self.length = 0
        self.active = []
        self.loaded_packages = set()
        self.expand(main, ())
        self.text = ''.join(self.parts)
        self.clean = mask(self.text)
        self.starts = [s['expanded_start'] for s in self.segments]
        self.line_starts = {f: [0] + [m.end() for m in re.finditer('\n', t)] for f, t in self.files.items()}
        self.positions = {}
        for seg in self.segments:
            self.positions.setdefault(seg['file'], []).append(seg)

    def resolve(self, owner, target, suffixes=('', '.tex')):
        target = target.strip().replace('\\jobname', str(Path(self.main).with_suffix('')))
        for base in (posixpath.dirname(owner), ''):
            for suffix in suffixes:
                name = posixpath.normpath(posixpath.join(base, target + suffix))
                if name in self.files:
                    return name
        return None

    def resolve_asset(self, owner, target, prefixes=()):
        for base in (posixpath.dirname(owner), ''):
            for prefix in ('',)+tuple(prefixes):
                for suffix in ('', '.pdf', '.eps', '.png', '.jpg', '.jpeg', '.ps', '.pstex'):
                    name = posixpath.normpath(posixpath.join(base, prefix, target+suffix))
                    if name in self.assets:
                        return dict(reference=target, file=name, **self.assets[name])
        return None

    def append(self, file, a, b):
        if a == b:
            return
        self.segments.append(dict(expanded_start=self.length, expanded_end=self.length+b-a, file=file, start=a, end=b))
        self.parts.append(self.files[file][a:b])
        self.length += b-a

    def expand(self, file, chain):
        if file in chain:
            self.issues.append(dict(kind='include_cycle', chain=list(chain)+( [file])))
            return
        self.active.append(file)
        raw = self.files[file]
        clean = mask(raw)
        # Only the main document's terminator ends the stream, not subfiles' wrappers.
        end = re.search(r'\\end\s*\{document\}', clean)
        limit = end.start() if end else len(raw)
        endinput = re.search(r'\\endinput\b',clean)
        if endinput:
            limit = min(limit,endinput.start())
        pattern = r'\\(?P<cmd>input|include|subfile|usepackage|RequirePackage|documentclass)\b(?:\s*\[[^\]]*\])?\s*(?:\{(?P<brace>[^{}]+)\}|(?P<bare>[^\s{}%]+))'
        cursor = 0
        for m in re.finditer(pattern, clean[:limit]):
            self.append(file, cursor, m.start())
            cmd = m['cmd']
            targets = (m['brace'] or m['bare']).split(',')
            package = cmd in ('usepackage', 'RequirePackage', 'documentclass')
            # Retain inclusion commands as provenance and for standalone TeX users.
            self.append(file, m.start(), m.end())
            for target in targets:
                child = self.resolve(file, target, ('', '.cls') if cmd == 'documentclass' else ('', '.sty') if package else ('', '.tex', '.ltx'))
                receipt = dict(file=file, start=m.start(), end=m.end(), command=cmd, target=target.strip(), resolved=child, expanded_start=self.length)
                self.includes.append(receipt)
                if child:
                    if package and child in self.loaded_packages:
                        receipt['already_loaded'] = True
                    else:
                        if package:
                            self.loaded_packages.add(child)
                        self.expand(child, chain+(file,))
                elif not package:
                    asset = self.resolve_asset(file, target)
                    if asset:
                        receipt['asset'] = asset
                    else:
                        self.issues.append(dict(kind='missing_include', **receipt))
                # Standard installed packages are not missing local source.
                receipt['expanded_end'] = self.length
            cursor = m.end()
        self.append(file, cursor, limit)

    @lru_cache(maxsize=200000)
    def span(self, file, a, b):
        text = self.files[file]
        return dict(file=file, start=a, end=b,
                    byte_start=len(text[:a].encode('utf-8', 'surrogateescape')),
                    byte_end=len(text[:b].encode('utf-8', 'surrogateescape')),
                    line_start=bisect.bisect_right(self.line_starts[file], a),
                    line_end=bisect.bisect_right(self.line_starts[file], max(a, b-1)),
                    sha256=digest(text[a:b]))

    def spans(self, a, b):
        out = []
        i = max(0, bisect.bisect_right(self.starts, a)-1)
        for s in self.segments[i:]:
            if s['expanded_start'] >= b:
                break
            lo, hi = max(a, s['expanded_start']), min(b, s['expanded_end'])
            if lo < hi:
                x, y = s['start']+lo-s['expanded_start'], s['start']+hi-s['expanded_start']
                if out and out[-1]['file'] == s['file'] and out[-1]['end'] == x:
                    out[-1] = self.span(s['file'], out[-1]['start'], y)
                else:
                    out.append(self.span(s['file'], x, y))
        return out

    def ranges(self, span):
        """Map original extent including inserted children; retain each repeated include."""
        out = []
        file, a, b = span['file'], span['start'], span['end']
        for s in self.positions.get(file, []):
            lo, hi = max(a, s['start']), min(b, s['end'])
            if lo < hi:
                out.append((s['expanded_start']+lo-s['start'], s['expanded_start']+hi-s['start'], lo, hi))
        if not out:
            return []
        # Separate repeated occurrences, join gaps belonging to child inclusions.
        groups = []
        previous_end = None
        for x, y, original_start, original_end in out:
            if groups and previous_end == original_start and x >= groups[-1][1] and all(z['file'] != file for z in self.segments if groups[-1][1] <= z['expanded_start'] < x):
                groups[-1] = (groups[-1][0], y)
            else:
                groups.append((x, y))
            previous_end = original_end
        for r in self.includes:
            if r['file'] == file and a <= r['start'] < r['end'] <= b and r['expanded_start'] < r['expanded_end']:
                for i, (x, y) in enumerate(groups):
                    if x <= r['expanded_start'] <= y:
                        groups[i] = (x, max(y, r['expanded_end']))
                        break
        return groups

    def part(self, a, b):
        return dict(text=self.text[a:b], spans=self.spans(a, b))
