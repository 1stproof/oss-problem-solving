"""Recognize named results that are syntactically attached to a citation."""
import collections
import re


CITE = re.compile(r'\\(?:[a-zA-Z]*cite[a-zA-Z]*|bibentry)\*?(?:\s*\[[^\]]*\])*\s*\{([^{}]+)\}')
SPACE = r'[\s~]'
NUMBER = r'(?:\d+(?:\.\d+)*[a-z]?|[A-Z](?:[A-Z]*|(?:\.\d+)+)|[IVXLCDM]+(?:\.\d+)+)'
NAME = (r'(?i:Theorem|Thm\.?|Lemma|Lem\.?|Proposition|Prop\.?|Corollary|Cor\.?|Definition|Def\.?|'
        r'Remark|Claim|Observation|Section|Sec\.?|Figure|Fig\.?|Table|Equation|Appendix|Chapter)')
RESULT = re.compile(r'(?<![\w\\])' + NAME + SPACE + r'+(?:\$' + NUMBER + r'\$|\(' + NUMBER + r'\)|' + NUMBER + r')(?!\w|\.\d)')
KEY = r'[\w:./+\-]+'
LOCATOR = (r'(?:\([a-z0-9ivx]+(?:--?[a-z0-9ivx]+)?\))?(?:' + SPACE + r'*(?:,?' + SPACE + r'*(?:pp?\.?)' + SPACE + r'*\d+(?:--?\d+)?|' +
           SPACE + r'+in' + SPACE + r'+Lecture' + SPACE + r'+\d+|' + SPACE + r'+from' + SPACE +
           r'+line' + SPACE + r'+\(\d+(?:\.\d+)*\)' + SPACE + r'+onwards))?')
JOIN = SPACE + r'*(?:,' + SPACE + r'*(?:(?:and|or)' + SPACE + r'+)?|' + SPACE + r'+(?:and|or)' + SPACE + r'+)(?:in' + SPACE + r'+)?'
PROOF_OF = r'(?:(?:the' + SPACE + r'+)?proof' + SPACE + r'+of' + SPACE + r'+)?'
CONTINUATION = re.compile(JOIN + PROOF_OF + r'(?:' + RESULT.pattern + '|' + NUMBER + ')' + LOCATOR)
SUFFIX = re.compile(LOCATOR + r'(?:' + JOIN + r'the following discussion)?')
INTRO = re.compile(SPACE + r'*(?:(?:[,.]?' + SPACE + r'*(?:in|of|from)' + SPACE + r'+)|,' + SPACE + r'*)?(?:\(' + SPACE + r'*)?')
BRACKET_KEY = re.compile(r'\[' + SPACE + r'*(' + KEY + r')' + SPACE + r'*,')
POSTNOTE = re.compile(SPACE + r'*\*\{([^{}]+)\}')
CITE_LOCATORS = re.compile(r'\[([^\[\]]+)\]')
CITE_FIRST = re.compile(SPACE + r'*(?:\(' + SPACE + r'*(?:(?i:c\.?f\.?|see)' + SPACE +
                        r'+)?|,' + SPACE + r'*(?:\\emph\{e\.g\.\}' + SPACE + r'*)?)' + SPACE + r'*')
CITE_LOCATION = re.compile(r'\bin[\s~]+$', re.I)
LINE = re.compile(SPACE + r'+at' + SPACE + r'+line' + SPACE + r'+\(\d+(?:\.\d+)*\)' + SPACE + r'*,' + SPACE + r'*')
THEREIN = re.compile(SPACE + r'+therein\b')
SENTENCE_BOUNDARY = re.compile(r'[.;?!](?=\s)|\n\s*\n')
SURNAME = r"[A-Z](?:[a-zA-Z-]|\\['`^\"]\{[a-zA-Z]\})+"
AUTHOR = re.compile(SPACE + r'+of' + SPACE + r'+' + SURNAME + SPACE + r'+and' + SPACE + r'+' + SURNAME + SPACE + r'+')
LOCATOR_END = re.compile(r'\([^()\n]*\)|[);\]]')
FOR_DETAILS = re.compile(r',' + SPACE + r'+for' + SPACE + r'+details(?:' + SPACE + r'+of' + SPACE + r'+such' + SPACE + r'+an' + SPACE + r'+argument)?' + SPACE + r'*\Z')


def attached_citations(text, files):
    """Map each named-result offset to its reference, key and literal evidence offsets."""
    keys = {key for cite in CITE.finditer(text) for key in re.findall(KEY, cite[1])}
    keys.update(re.findall(r'\\bibitem\s*(?:\[[^\[\]]*\]\s*)?\{(' + KEY + r')\}', text))
    for file, raw in files.items():
        if file.endswith('.bib'):
            keys.update(re.findall(r'@\w+\s*[{(]\s*(' + KEY + r')\s*,', raw))

    found = collections.defaultdict(list)

    def record(result, evidence, bibliography, citation):
        key = bibliography.strip()
        if re.fullmatch(KEY, key) and not re.search(r'\n[ \t\r]*\n', text[slice(*evidence)]):
            found[result.start()].append((result.end(), key, evidence, citation))

    def inside(start, end, bibliography, first, last):
        locator_list(text, start, end, lambda result: record(result, (first, last), bibliography, (first, last)))

    for cite in CITE.finditer(text):
        for note in CITE_LOCATORS.finditer(text, cite.start(), cite.start(1)):
            inside(*note.span(1), cite[1], cite.start(), cite.end())
        note = POSTNOTE.match(text, cite.end())
        if note:
            inside(*note.span(1), cite[1], cite.start(), note.end())
        lead = CITE_FIRST.match(text, cite.end())
        if lead:
            prefix = text[max(0, cite.start()-180):cite.start()]
            in_list = re.search(r'[\[;(][^\n\[\]();.?!]*$', prefix)
            if in_list or '(' in lead.group():
                for delimiter in LOCATOR_END.finditer(text, lead.end(), lead.end()+180):
                    if len(delimiter.group()) == 1:
                        end = delimiter.start()
                        detail = FOR_DETAILS.search(text[lead.end():end]) if delimiter.group() == ')' else None
                        locator_list(text, lead.end(), lead.end()+detail.start() if detail else end,
                                     lambda result: record(result, (cite.start(), end+1), cite[1], cite.span()))
                        break
            if ',' in lead.group():
                result, end = locator_extent(text, lead.end(), min(len(text), lead.end()+180))
                as_in = re.search(r'\bas[\s~]+in[\s~]+$', prefix, re.I)
                next_clause = as_in and re.match(SPACE + r'+we\b', text[end:end+25], re.I)
                if result and (next_clause or re.match(SPACE + r'*[.;](?=\s|$)', text[end:end+12])):
                    start = cite.start() - len(prefix) + as_in.start() if next_clause else cite.start()
                    for member in RESULT.finditer(text, result.start(), end):
                        record(member, (start, end), cite[1], cite.span())
        line = LINE.match(text, cite.end())
        location = CITE_LOCATION.search(text[max(0, cite.start()-16):cite.start()])
        if line and location and (result := RESULT.match(text, line.end())):
            record(result, (cite.start(), result.end()), cite[1], cite.span())

    for bracket in BRACKET_KEY.finditer(text):
        end = text.find(']', bracket.end(), bracket.end()+180)
        if bracket[1] in keys and end != -1:
            locator_list(text, bracket.end(), end, lambda result: record(result, (bracket.start(), end+1), bracket[1], bracket.span(1)))

    for result in RESULT.finditer(text):
        if therein := THEREIN.match(text, result.end()):
            prefix = text[max(0, result.start()-400):result.start()]
            boundaries = list(SENTENCE_BOUNDARY.finditer(prefix))
            cited = list(CITE.finditer(prefix, boundaries[-1].end() if boundaries else 0))
            if len(cited) == 1:
                cite, = cited
                offset = result.start() - len(prefix)
                citation = (offset+cite.start(), offset+cite.end())
                record(result, (citation[0], therein.end()), cite[1], citation)
        end = SUFFIX.match(text, result.end()).end()
        while continuation := CONTINUATION.match(text, end):
            end = continuation.end()
        intro = AUTHOR.match(text, end) or INTRO.match(text, end)
        cite = CITE.match(text, intro.end())
        if cite:
            record(result, (result.start(), cite.end()), cite[1], cite.span())
    return found


def locator_extent(text, start, end):
    lead = re.match(SPACE + r'*(?:(?i:Chapter)' + SPACE + r'+' + NUMBER + SPACE + r'*,' + SPACE + r'*)?' + PROOF_OF, text[start:end])
    start += lead.end()
    result = RESULT.match(text, start, end)
    if not result:
        return None, start
    stop = SUFFIX.match(text, result.end(), end).end()
    while continuation := CONTINUATION.match(text, stop, end):
        stop = continuation.end()
    return result, stop


def locator_list(text, start, end, record):
    result, stop = locator_extent(text, start, end)
    if result and not text[stop:end].strip(' \r\n\t~'):
        for member in RESULT.finditer(text, result.start(), end):
            record(member)
