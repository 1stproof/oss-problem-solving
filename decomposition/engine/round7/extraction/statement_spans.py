"""Conservative source-only checks on statement boundaries."""
import re

import eqnum


ENVIRONMENT = re.compile(r'(?<!\\)(?:\\\\)*\\(begin|end)\s*\{([^{}]+)\}')
DELIMITER = re.compile(r'(?<!\\)(?:\\\\)*(\\(?:left|right)(?![A-Za-z@]))')
BRACE = re.compile(r'\\(?:[A-Za-z@]+|[^A-Za-z@])|[{}]')
DISPLAY_TOKEN = re.compile(r'(?<!\\)(?:\\\\)*(\\[\[\]]|\$+)')
RELATION = r'(?:[=<>]|\\(?:leq?|geq?|approx|sim|equiv|neq|simeq)(?![A-Za-z@]))'
START = re.compile(r'^(?:[+-]|' + RELATION + r')')
END = re.compile(r'(?:[+\-([=<>]|' + RELATION + r'|\\(?:left\s*)?\\\{)$')
FORMAT = re.compile(r'\\(?:tag\*?\s*\{[^{}]*\}|(?:nonumber|notag|quad|qquad|displaystyle|hfill|allowdisplaybreaks)\b|[ ,;:!])|&')


def unbalanced(tokens, opens):
    depth = 0
    for token in tokens:
        depth += 1 if token == opens else -1
        if depth < 0:
            return True
    return depth != 0


def display_tokens(text):
    inline = False
    dollars = False
    for match in DISPLAY_TOKEN.finditer(text):
        token = match[1]
        if token[0] != '$':
            if not inline:
                yield token, match.start(1)
            continue
        at = match.start(1)
        while at < match.end():
            if not inline and match.end() - at >= 2:
                yield '$$', at
                dollars = not dollars
                at += 2
            else:
                if not dollars:
                    inline = not inline
                at += 1


def boundary_issues(text, kind):
    out = []
    envs = []
    bad_env = False
    open_display = None
    bad_display = False
    for match in ENVIRONMENT.finditer(text):
        if match[1] == 'begin':
            envs.append(match[2])
        elif not envs or envs.pop() != match[2]:
            bad_env = True
    for token, _ in display_tokens(text):
        if token == open_display:
            open_display = None
        elif open_display is None and token != r'\]':
            open_display = r'\]' if token == r'\[' else token
        else:
            bad_display = True
    if kind == 'equation':
        if unbalanced(DELIMITER.findall(text), r'\left'):
            out.append('equation-unbalanced-left-right')
        if unbalanced((token for token in BRACE.findall(text) if token in '{}'), '{'):
            out.append('equation-unbalanced-braces')
        if bad_env or envs or bad_display or open_display:
            out.append('equation-unbalanced-environment')
    else:
        if bad_env or any(env not in eqnum.DISPLAY for env in envs):
            out.append('result-unbalanced-environment')
        if open_display or any(env in eqnum.DISPLAY for env in envs):
            out.append('result-open-display')
    return out


def adjacent_chains(src, displays, inside, label_re, raw=None):
    extra = eqnum.bracket_displays(src, inside, eqnum.stop(src), label_re, unnumbered=True)
    dollars = [at for token, at in display_tokens(src[:eqnum.stop(src)]) if token == '$$' and not inside(at)]
    extra += [dict(start=left, end=right + 2, body=(left + 2, right))
              for left, right in zip(dollars[::2], dollars[1::2])]
    existing = {display['start']: display for display in displays}
    for display in extra:
        existing.setdefault(display['start'], display)
    groups = []
    for display in sorted(existing.values(), key=lambda entry: entry['start']):
        if groups and display['start'] < groups[-1][-1]['end']:
            continue
        if groups and connected(src, groups[-1][-1], display, label_re, raw):
            groups[-1].append(display)
        else:
            groups.append([display])
    return (group for group in groups if len(group) > 1)


def connected(src, left, right, label_re, raw):
    a, b = left['end'], right['start']
    if src[a:b].strip() or (raw is not None and re.sub(r'%[^\r\n]*', '', raw[a:b]).strip()):
        return False
    bodies = [FORMAT.sub('', label_re.sub('', src[slice(*entry['body'])])).strip() for entry in (left, right)]
    first, second = bodies
    if not first or not second or first.endswith(('.', ';', '!')):
        return False
    if END.search(first):
        return True
    if not START.match(second) or not re.search(RELATION, first):
        return False
    return not re.search(RELATION, second.split(',', 1)[0]) if second[0] in '+-' else True
