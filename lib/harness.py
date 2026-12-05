"""Shared pieces for problem solving and the judge: OpenRouter chat calls, the read-only file tools,
the JSON reply parser, and loading a decomposed result as task files.

Set OPENROUTER_API_KEY in the environment. Every call pins one provider endpoint with fallbacks off,
sends no temperature (the model's default), and writes a receipt to the run directory.
"""
import fnmatch
import gzip
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# ------------------------------------------------------------------ models (public OpenRouter ids)
WRITER = dict(model='moonshotai/kimi-k3.1-pro', provider='deepinfra/bf16', max_tokens=131072, reasoning={'effort': 'xhigh'},
              quantizations=['bf16'])
CHECKER = dict(model='deepseek/deepseek-v4.1-flash-1017', provider='deepinfra/fp8', max_tokens=262144, reasoning={'effort': 'xhigh'},
               quantizations=['fp8'])
JUDGE = dict(model='openai/gpt-6.2-sol', provider=None, max_tokens=131072, reasoning={'effort': 'high'}, quantizations=None)

TRIES, BACKOFF, TIMEOUT = 6, (20, 40, 80, 160, 300), 5400
TOOL_ROUNDS, TOOL_CALLS = 8, 24
READ_LINES, READ_CHARS, LINE_CHARS, SEARCH_HITS = 300, 24000, 4000, 40
LIST_MAX, PATTERN_MAX = 400, 200
MAX_REQUEST_CHARS = 600_000      # beyond this the model must answer without further tools
HARD_REQUEST_CHARS = 1_200_000   # never sent


class Failure(RuntimeError):
    pass


# ------------------------------------------------------------------ transport
def post(body):
    key = os.environ.get('OPENROUTER_API_KEY')
    if not key:
        raise Failure('set OPENROUTER_API_KEY')
    req = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', data=json.dumps(body).encode(),
                                 headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return 200, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, {'error': {'message': e.read().decode(errors='replace')[-3000:]}}
    except Exception as e:  # noqa: BLE001  timeouts, resets
        return None, {'error': {'message': repr(e)}}


def chat(m, messages, tools=None, log=None):
    body = dict(model=m['model'], messages=messages, max_tokens=m['max_tokens'], reasoning=m['reasoning'], usage={'include': True})
    if m.get('provider'):
        body['provider'] = dict(order=[m['provider']], only=[m['provider']], allow_fallbacks=False, require_parameters=True,
                                **({'quantizations': m['quantizations']} if m.get('quantizations') else {}))
    if tools:
        body['tools'] = tools
    chars = len(json.dumps(messages))
    if chars > HARD_REQUEST_CHARS:
        raise Failure(f'conversation reached {chars} characters; not sent')
    err = None
    for attempt in range(1, TRIES + 1):
        t0 = time.time()
        status, raw = post(body)
        err = (raw.get('error') or {}).get('message') if isinstance(raw, dict) else 'non-object reply'
        choice = (raw.get('choices') or [{}])[0] if not err else {}
        msg = choice.get('message') or {}
        if status == 200 and not err and (msg.get('content') or msg.get('tool_calls') or choice.get('finish_reason') == 'length'):
            usage = raw.get('usage') or {}
            if log is not None:
                log.append(dict(model=m['model'], served_by=raw.get('provider'), finish=choice.get('finish_reason'),
                                prompt_tokens=usage.get('prompt_tokens'), completion_tokens=usage.get('completion_tokens'),
                                cost=usage.get('cost'), secs=round(time.time() - t0, 1), tool_calls=len(msg.get('tool_calls') or [])))
            return msg, choice.get('finish_reason')
        if status == 402:
            raise Failure(f'credit refusal: {err}')
        if attempt < TRIES:
            time.sleep(BACKOFF[attempt - 1])
    raise Failure(f'{TRIES} tries failed (last HTTP {status}): {str(err)[:300]}')


# ------------------------------------------------------------------ read-only tools over the mounted files
TOOLS = [
    {'type': 'function', 'function': {'name': 'list_files', 'description': 'List every readable file (path, lines, bytes).',
                                      'parameters': {'type': 'object', 'properties': {}}}},
    {'type': 'function', 'function': {
        'name': 'read_file', 'description': f'Read numbered lines start_line..end_line (1-based, inclusive) of one file; at most '
                                            f'{READ_LINES} lines and {READ_CHARS} characters per call; a line longer than {LINE_CHARS} '
                                            'characters is cut. To read further into one long line, give start_line only (or '
                                            'end_line = start_line) and start_char (0-based) to get that line from start_char on.',
        'parameters': {'type': 'object', 'properties': {'path': {'type': 'string'}, 'start_line': {'type': 'integer'},
                                                        'end_line': {'type': 'integer'}, 'start_char': {'type': 'integer'}},
                       'required': ['path']}}},
    {'type': 'function', 'function': {
        'name': 'search', 'description': f'Case-insensitive literal search (separate alternatives with |); returns at most {SEARCH_HITS} matches as '
                                         'path:line:char: text (300 characters around the match). path_glob (optional, e.g. '
                                         'mount/source-files/*.tex) limits the files.',
        'parameters': {'type': 'object', 'properties': {'pattern': {'type': 'string'}, 'path_glob': {'type': 'string'}},
                       'required': ['pattern']}}},
]


class Mount:
    """Read-only, in-memory view of the task files, the decomposer graph and the paper source."""

    def __init__(self, files):
        self.files = {k: v.splitlines() for k, v in files.items()}
        self.log = []

    def call(self, name, args):
        try:
            out = getattr(self, 't_' + name)(**(args or {}))
        except TypeError as error:
            out = f'error: bad arguments ({error})'
        except AttributeError:
            out = f'error: no tool {name}'
        self.log.append(dict(tool=name, args=args, chars=len(out)))
        return out

    def t_list_files(self):
        items = sorted(self.files.items())
        out = [f'{p}\t{len(lines)} lines\t{sum(len(x) + 1 for x in lines)} bytes' for p, lines in items[:LIST_MAX]]
        return '\n'.join(out) + (f'\n[... {len(items) - LIST_MAX} more files; use search with path_glob]' if len(items) > LIST_MAX else '')

    def t_read_file(self, path, start_line=1, end_line=None, start_char=None):
        path = str(path)
        path = path[2:] if path.startswith('./') else path
        if path not in self.files:
            return f'error: no such file {path!r}; use list_files'
        lines = self.files[path]
        try:
            a = max(1, int(start_line or 1))
            b = min(len(lines), int(end_line) if end_line else a + READ_LINES - 1, a + READ_LINES - 1)
            c = None if start_char is None else max(0, int(start_char))
        except (TypeError, ValueError):
            return 'error: start_line, end_line and start_char must be integers'
        if c is not None:
            if a > len(lines):
                return f'error: {path} has {len(lines)} lines'
            s = lines[a - 1]
            piece = s[c:c + READ_CHARS]
            more = f' [... line continues; next start_char {c + READ_CHARS} of {len(s)}]' if c + READ_CHARS < len(s) else ''
            return f'{path} line {a}, characters {c}-{c + len(piece)} of {len(s)}\n{piece}{more}'
        out, n = [], 0
        for i in range(a, b + 1):
            s = lines[i - 1]
            if len(s) > LINE_CHARS:
                s = s[:LINE_CHARS] + f' [... line cut at {LINE_CHARS} of {len(s)} characters; read on with start_char]'
            row = f'{i}: {s}'
            if n + len(row) > READ_CHARS:
                out.append(f'[... stopped at line {i - 1}: {READ_CHARS}-character limit per call]')
                break
            out.append(row)
            n += len(row) + 1
        return f'{path} lines {a}-{b} of {len(lines)}\n' + '\n'.join(out)

    def t_search(self, pattern, path_glob=None):
        pattern = str(pattern)[:PATTERN_MAX]
        alts = [re.sub(r'\\(.)', r'\1', a).lower() for a in re.split(r'(?<!\\)\|', pattern)]
        alts = [a for a in alts if a]
        if not alts:
            return 'error: empty pattern'
        hits = []
        for p, lines in sorted(self.files.items()):
            if path_glob and not fnmatch.fnmatch(p, str(path_glob)):
                continue
            for i, s in enumerate(lines, 1):
                low = s.lower()
                found = [j for j in (low.find(a) for a in alts) if j >= 0]
                if found:
                    j = min(found)
                    hits.append(f'{p}:{i}:{j}: {s[max(0, j - 100):j + 200]}')
                    if len(hits) >= SEARCH_HITS:
                        return '\n'.join(hits) + f'\n[... stopped at {SEARCH_HITS} matches]'
        return '\n'.join(hits) or 'no matches'


def converse(m, messages, mount, log):
    """One model turn with the bounded tool loop. Appends to messages; returns (final text, finish reason)."""
    calls, cut = 0, False
    for rnd in range(TOOL_ROUNDS + 1):
        last = rnd == TOOL_ROUNDS or calls >= TOOL_CALLS or len(json.dumps(messages)) > MAX_REQUEST_CHARS
        if last and rnd:
            messages.append(dict(role='user', content='The tool budget for this turn is spent. Give your final answer now, without tool calls.'))
        msg, finish = chat(m, messages, TOOLS if mount else None, log)
        tc = msg.get('tool_calls') or []
        cut = cut or finish == 'length'
        if not tc or (last and rnd) or not mount:
            text = msg.get('content') or ''
            messages.append(dict(role='assistant', content=text))
            return text, 'length' if cut else finish
        messages.append(dict(role='assistant', content=msg.get('content') or '', tool_calls=tc))
        for t in tc:
            calls += 1
            fn = t.get('function') or {}
            try:
                args = json.loads(fn.get('arguments') or '{}')
            except ValueError:
                args = None
            if calls > TOOL_CALLS:
                out = 'error: tool-call budget spent; answer now'
            else:
                out = mount.call(fn.get('name'), args) if isinstance(args, dict) else 'error: arguments are not a JSON object'
            messages.append(dict(role='tool', tool_call_id=t.get('id'), content=out))
    raise AssertionError('unreachable')


# ------------------------------------------------------------------ parsing and file layout
def parse(text):
    """One JSON object: strict parse, then with control characters, then the single object in a code fence."""
    text = text or ''
    try:
        obj = json.loads(text, strict=False)
    except ValueError:
        start = text.find('{')
        if start < 0:
            raise ValueError('no JSON object')
        obj, end = json.JSONDecoder(strict=False).raw_decode(text, start)
        rest = (text[:start] + ' ' + text[end:]).replace('`', ' ').split()
        if rest not in ([], ['json']):
            raise ValueError('text outside the object')
    if not isinstance(obj, dict):
        raise ValueError('not a JSON object')
    return obj


def trim(text, key):
    """Prose before the JSON (often with TeX braces) defeats a first-brace parse: start at the object that opens with key."""
    m = re.search(r'\{\s*"' + re.escape(key) + '"', text or '')
    return text[m.start():] if m else text


def inline(files, names):
    return '\n\n'.join(f'===== FILE: {n} =====\n{files[n]}' for n in names if files.get(n) is not None)


def nonblank(x):
    return isinstance(x, str) and bool(x.strip())


def task_files(decomposition, node):
    """task.md, human_proof.md and packet.md for one result of a decomposed paper."""
    d = Path(decomposition)
    nodes = json.loads(gzip.decompress((d / 'graph.json.gz').read_bytes()))['nodes']
    n = nodes[node]
    return {'task.md': '# Statement to prove\n\n' + '\n\n'.join(p['text'].strip() for p in n['statement']) + '\n',
            'human_proof.md': '\n\n'.join(p['text'] for p in n['proof']) + '\n',
            'packet.md': (d / 'packets' / f'{node}.md').read_text()}


def mount_files(decomposition, source):
    """mount/decomposition.jsonl (every graph node) and mount/source-files/<file> (the paper's LaTeX source)."""
    d = Path(decomposition)
    nodes = json.loads(gzip.decompress((d / 'graph.json.gz').read_bytes()))['nodes']
    files = {'mount/decomposition.jsonl': '\n'.join(json.dumps(dict(v, id=k), ensure_ascii=False) for k, v in nodes.items()) + '\n'}
    if source:
        root = Path(source)
        for p in sorted(root.rglob('*')):
            if p.is_file() and p.suffix.lower() in {'.tex', '.sty', '.cls', '.bib', '.bbl', '.def', '.cfg', '.txt', '.pdf_tex', '.pstex_t'}:
                files[f'mount/source-files/{p.relative_to(root).as_posix()}'] = p.read_text(errors='replace')
    return files


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=1) + '\n')
