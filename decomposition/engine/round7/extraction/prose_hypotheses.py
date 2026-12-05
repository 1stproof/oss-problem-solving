"""Literal, section-local antecedents for unnumbered prose hypotheses."""
import re

from statement_spans import ENVIRONMENT


NOUN = r'(?:assumptions?|conditions?|hypothes(?:is|es))'
COUNTS = dict(zip('one two three four five six seven eight nine ten'.split(), range(1, 11)))
KEY = r'\(([AH]\d{1,2})\)'
KEY_RANGE = KEY + r'(?:\s*(?:[-–]+|to|through)\s*' + KEY + ')?'
TEMPORAL = re.compile(r'\bthe\s+(above|previous|following)\s+(?:(\d{1,2}|' + '|'.join(COUNTS) + r')\s+)?' + NOUN + r'\b', re.I)
NAMED = re.compile(r'\b(?i:' + NOUN + r'|under|assume|assuming|satisf(?:y|ies|ying))\s+' + KEY_RANGE +
                   r'|' + KEY_RANGE + r'(?=\s+(?i:holds?|is satisfied|are satisfied)\b)')
STANDING = re.compile(r'\b(?:the|our)\s+standing\s+' + NOUN + r'\b', re.I)
STANDING_DECL = re.compile(r'^\s*(?:our|the)\s+standing\s+' + NOUN + r'\s+(?:is|are)\s+that\b', re.I)
INTRO = re.compile(r'\b(?:' + NOUN + r'|assume\s+(?:that|the following))\s*:\s*$', re.I)
PARAGRAPH = re.compile(r'\r?\n[ \t\r]*\n|\\par\b')
SECTION = re.compile(r'\\(?:part|chapter|(?:sub){0,2}section)\*?\s*(?=[\[{])')
LIST = {'enumerate', 'itemize', 'description'}
ITEM = re.compile(r'(?<!\\)(?:\\\\)*(\\item\b)(?:\s*\[([^\[\]]*)\])?')
MARKER = re.compile(r'^\s*(?:\\noindent\s*)?(?:\\(?:textbf|textit|emph)\s*\{\s*)?' + KEY + r'\}?\s*(?=[:.\s]|[A-Za-z])')


def requests(text):
    text = text.replace('~', ' ')
    for match in TEMPORAL.finditer(text):
        after = text[match.end():]
        if re.match(r'\s+(?:of|from|in)\b', after, re.I):
            continue
        mode, count = match[1].lower(), match[2]
        if mode == 'following' and re.match(r'\s*(?:(?:hold|are assumed)\s*)?[:\n]|\s*\\begin\{enumerate\}', after, re.I):
            continue
        yield match.start(), match.end(), mode, (int(count) if count.isdigit() else COUNTS[count.lower()]) if count else None, set()
    for match in NAMED.finditer(text):
        first, last = (match[1], match[2]) if match[1] else (match[3], match[4])
        keys = {first}
        if last:
            if first[0] == last[0] and int(first[1:]) <= int(last[1:]):
                keys = {first[0] + str(index) for index in range(int(first[1:]), int(last[1:]) + 1)}
            else:
                keys.add(last)
        yield match.start(), match.end(), 'named', None, keys
    for match in STANDING.finditer(text):
        if not re.match(r'\s+(?:of|from|in|(?:is|are)\s+that)\b', text[match.end():], re.I):
            yield match.start(), match.end(), 'standing', None, set()


def lists(src):
    events = [(m.start(1) - 1, m.end(), m[1], m[2]) for m in ENVIRONMENT.finditer(src)]
    events += [(m.start(1), m.end(), 'item', m[2]) for m in ITEM.finditer(src)]
    stack = []
    for start, end, action, name in sorted(events):
        if action == 'begin':
            stack.append((start, name, []))
        elif action == 'item' and stack and stack[-1][1] in LIST:
            label = re.fullmatch(KEY, (name or '').strip())
            stack[-1][2].append(label[1] if label else None)
        elif action == 'end' and stack:
            left, opened, labels = stack.pop()
            if opened != name:
                stack.clear()
            elif opened in LIST and labels:
                yield left, end, len(labels), {label for label in labels if label}


class Hypotheses:
    def __init__(self, src, blocked):
        self.src = src.replace('~', ' ')
        self.sections = [m.start() for m in SECTION.finditer(src)]
        self.candidates = []
        for start, end, count, keys in lists(src):
            if any(start < b and a < end for a, b in blocked):
                continue
            before = self.src[max(0, start - 650):start]
            previous_breaks = list(PARAGRAPH.finditer(before.rstrip()))
            offset = previous_breaks[-1].end() if previous_breaks else 0
            intro = before[offset:]
            if INTRO.search(intro) and not ENVIRONMENT.search(intro) and not SECTION.search(intro):
                a = start - len(intro.lstrip())
                mode = 'standing' if re.search(r'\bstanding\s+' + NOUN, intro, re.I) else 'introduced'
            else:
                a, mode = start, 'bare-list'
            if mode != 'bare-list' or keys:
                self.candidates.append((a, end, count, keys, mode))
        previous = 0
        group = []
        for stop, following in [*(match.span() for match in PARAGRAPH.finditer(src)), (len(src), len(src))]:
            text = self.src[previous:stop]
            marker = MARKER.match(text)
            start = previous + len(text) - len(text.lstrip())
            previous = following
            available = not SECTION.search(text) and not any(start < b and a < stop for a, b in blocked)
            if available and STANDING_DECL.match(text) and not ENVIRONMENT.search(text):
                self.candidates.append((start, stop, 1, set(), 'standing'))
            if marker and available:
                group.append((start, stop, marker[1]))
            elif text.strip() and group:
                self.add_group(group)
                group = []
        if group:
            self.add_group(group)

    def add_group(self, group):
        keys = {key for _, _, key in group}
        if len(keys) == len(group):
            self.candidates.append((group[0][0], group[-1][1], len(group), keys, 'keyed-paragraph'))

    def antecedents(self, start, mode, count, keys):
        if mode == 'following':
            return []
        limit = max(start - 3500, max((head for head in self.sections if head < start), default=0))
        return sorted({(a, b) for a, b, size, labels, kind in self.candidates
                       if limit <= a < b <= start and (count is None or count == size) and
                       (keys <= labels if mode == 'named' else kind == 'standing' if mode == 'standing' else kind in ('standing', 'introduced'))})
