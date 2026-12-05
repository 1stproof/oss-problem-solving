#!/usr/bin/env python3
"""Problem solving: turn one decomposed result into a checked "prove this" task.

    python3 -B solve.py --decomposition DECOMP_DIR --node n00224 --source SOURCE_DIR --out RUN_DIR

DECOMP_DIR is the output of decomposition/decompose.py for the paper; SOURCE_DIR is the paper's unpacked LaTeX
source (optional, read through the tools only). OPENROUTER_API_KEY must be set. Run under `ulimit -v 1048576`.

The loop:
  1. Writer, blind: the statement alone -> my_proof.md (an independent attempt, archived, never revised).
  2. Writer, full evidence (statement, paper proof, packet, its own attempt; graph and source through read-only
     tools): a self-contained statement as handed out (task_revised.md when it had to be revised), a complete
     reference proof, and private audit files. Mechanical format failures go back to the writer, at most twice.
  3. Checker: two independent calls of the strict prompt. The task is rejected if either call reports a
     blocking defect.
  4. If the writer excluded the statement or the checker rejected it: ONE repair round in the same writer
     conversation (prompts/repair.md, with the exclusion or the checker's report), then two fresh checker calls.
     Accepted only if both find no blocking defect.
The final task is then graded once, separately and blind, by the judge (../judge/judge.py).
"""
import argparse
import difflib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'lib'))
sys.dont_write_bytecode = True
import harness as H  # noqa: E402

PROMPTS = HERE / 'prompts'
WRAPPER = '# Statement to prove\n'
MAX_FIX = 2
CHECK_TRIES = 3
AUTHOR_FILES = ('result.json', 'errors.json', 'conventions.md', 'human_steps.md', 'reference.md', 'task_revised.md',
                'additions.md', 'exclusion.md')
AUTHOR_PROMPT = ('Return a JSON object as specified in the instructions. The evidence files follow; the unabridged decomposer '
                 'graph and the paper source are mounted for bounded read-only lookups through the tools.\n\n')
CHECK_IFACE = ("\n\nINTERFACE FOR THIS RUN. You have no shell. The files named above are inlined in the user message, each under a "
               "'===== FILE: <path> =====' header. The paper's decomposer graph (mount/decomposition.jsonl, and "
               "mount/paper-decomposition.md when present) and its LaTeX source (mount/source-files/) are readable only through the "
               "tools list_files, read_file (at most %d lines per call) and search. You have at most %d rounds of tool calls; then give "
               "your final answer: the one JSON object specified above, in English, and nothing else." % (H.READ_LINES, H.TOOL_ROUNDS))
CHECK_USER = ('Hunt for errors in this task. The statement as handed out is {which}. Reply with the one JSON object specified '
              '(keys "verification.json" and "verification.md"), in English.')


def fix_message(problem, last):
    return ("The harness checked your reply mechanically and found a problem:\n- " + problem +
            "\n\nReturn the whole JSON object again, corrected, as the instructions specify; JSON only." +
            (' This is the last fix round.' if last else ''))


def repair_message(failure_files):
    body = '\n\n'.join(f'BEGIN FILE {k}\n{v}\nEND FILE {k}' for k, v in failure_files.items())
    return ('The draft you returned was not accepted. ' + (PROMPTS / 'repair.md').read_text().strip() +
            '\n\nThe files the policy names follow.\n\n' + body + '\n\nReply with the one JSON object only.')


# ------------------------------------------------------------------ mechanical gates on the writer's replies
def gate(text, finish, task):
    """-> (author dict, review files or None, problem string or None, excluded bool)"""
    if finish == 'length':
        return None, None, 'reply cut at the output limit', False
    try:
        parsed = H.parse(text)
    except ValueError as error:
        return None, None, f'reply is not one parsable JSON object ({str(error)[:200]})', False
    author = {k: parsed.get(k) for k in AUTHOR_FILES}
    report = author.get('result.json')
    if not isinstance(report, dict) or type(report.get('exclude')) is not bool:
        return author, None, 'author: missing or malformed result', False
    if report['exclude']:
        return author, None, f"author exclusion: {report.get('exclude_reason') or 'reason missing'}; {report.get('defect') or ''}", True
    if report.get('reference_complete') is not True or not H.nonblank(author.get('reference.md')):
        return author, None, 'author: missing complete reference', False
    if report.get('computer_search_run') is not False:
        return author, None, 'author: computational claim cannot be supported here', False
    if (not isinstance(author.get('errors.json'), dict) or not isinstance(author['errors.json'].get('errors'), list)
            or not H.nonblank(author.get('conventions.md')) or not H.nonblank(author.get('human_steps.md'))):
        return author, None, 'author: missing required private audit artifacts', False
    revised = H.nonblank(author.get('task_revised.md'))
    if report.get('revised') is not revised or (revised and not H.nonblank(author.get('additions.md'))):
        return author, None, 'author: mismatched revision or missing explanation of additions', False
    slip = report.get('slip_correction')
    if slip is not None:
        if not (isinstance(slip, dict) and all(H.nonblank(slip.get(k)) for k in ('original', 'corrected', 'proof_line'))):
            return author, None, 'author: malformed slip_correction record', False
        if not revised or slip['original'] not in task or slip['corrected'] not in author['task_revised.md']:
            return author, None, 'author: slip_correction does not match task.md and task_revised.md verbatim', False
    problem = author['task_revised.md'].strip() + '\n' if revised else task
    reference = author['reference.md'].strip() + '\n'
    if not problem.startswith(WRAPPER):
        problem = WRAPPER + '\n' + problem
    if reference.strip() in problem:
        return author, None, 'author: handout includes the private reference', False
    review = {'reference.md': reference}
    if revised:
        review.update({'task_revised.md': problem, 'additions.md': author['additions.md']})
    return author, review, None, False


def repair_gate(text, finish):
    if finish == 'length':
        return None, 'repair reply cut at the output limit'
    try:
        fix = H.parse(text)
    except ValueError as error:
        return None, f'repair reply is not one parsable JSON object ({str(error)[:200]})'
    report = fix.get('result.json')
    if not isinstance(report, dict) or type(report.get('repairable')) is not bool:
        return None, 'repair: missing or malformed result'
    if not report['repairable']:
        raise H.Failure('repair: the writer found no minimal repair keeping the intent: ' + (fix.get('additions.md') or '')[:300])
    if not all(H.nonblank(fix.get(k)) for k in ('task_revised.md', 'reference.md', 'additions.md')):
        return None, 'repair: missing repaired handout, reference or additions'
    problem, reference = fix['task_revised.md'].strip() + '\n', fix['reference.md'].strip() + '\n'
    if not problem.startswith(WRAPPER):
        problem = WRAPPER + '\n' + problem
    if reference.strip() in problem:
        return None, 'repair: handout includes the private reference'
    return dict(report=report, review={'reference.md': reference, 'task_revised.md': problem, 'additions.md': fix['additions.md']}), None


# ------------------------------------------------------------------ the strict checker
def check_once(files, review, mount_src, log):
    names = ['task.md'] + [n for n in ('task_revised.md', 'additions.md') if n in review] + ['reference.md', 'human_proof.md', 'packet.md']
    vfiles = dict({k: v for k, v in files.items() if k != 'my_proof.md'}, **review)
    which = 'task_revised.md' if 'task_revised.md' in review else 'task.md'
    system = (PROMPTS / 'checker_strict.md').read_text() + CHECK_IFACE
    for _ in range(CHECK_TRIES):
        msgs = [dict(role='system', content=system), dict(role='user', content=CHECK_USER.format(which=which) + '\n\n' + H.inline(vfiles, names))]
        text, finish = H.converse(H.CHECKER, msgs, H.Mount(dict(mount_src, **{n: vfiles[n] for n in names})), log)
        if finish == 'length':
            continue
        try:
            obj = H.parse(H.trim(text, 'verification.json'))
            vj = obj.get('verification.json', obj)
            if isinstance(vj, str):
                vj = json.loads(vj)
            defects = [d for d in vj['defects'] if isinstance(d, dict)]
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        blocking = [d for d in defects if str(d.get('severity', '')).strip().lower() == 'blocking']
        return dict(good=not blocking, blocking=blocking, verification_json=vj, verification_md=obj.get('verification.md', ''))
    raise H.Failure(f'checker: no parsable verdict in {CHECK_TRIES} fresh tries')


def check(files, review, mount_src, log):
    """two independent strict calls; reject if either finds a blocking defect"""
    runs = [check_once(files, review, mount_src, log) for _ in range(2)]
    return all(r['good'] for r in runs), runs


# ------------------------------------------------------------------ one result
def solve(files, mount_src, out):
    log, trail = [], []
    rec = dict(accepted=False, route=None, trail=trail, calls=log)
    # 1. blind attempt
    msgs = [dict(role='system', content=(PROMPTS / 'writer_phase1.md').read_text()),
            dict(role='user', content='Return a JSON object as specified in the instructions.\n\nBEGIN FILE task.md\n' +
                 files['task.md'] + '\nEND FILE task.md')]
    text, finish = H.converse(H.WRITER, msgs, None, log)
    try:
        files['my_proof.md'] = H.parse(text).get('my_proof.md')
    except ValueError:
        files['my_proof.md'] = None
    if not H.nonblank(files['my_proof.md']):
        raise H.Failure('attempt: missing independent proof attempt')
    H.save(out / 'my_proof.md', files['my_proof.md'])
    # 2. writer with the evidence
    msgs = [dict(role='system', content=(PROMPTS / 'writer.md').read_text()),
            dict(role='user', content=AUTHOR_PROMPT + H.inline(files, ['task.md', 'human_proof.md', 'packet.md', 'my_proof.md']))]
    mount = H.Mount(dict(mount_src, **files))
    text, finish = H.converse(H.WRITER, msgs, mount, log)
    author, review, problem, excluded = gate(text, finish, files['task.md'])
    trail.append(dict(step='writer', problem=problem))
    k = 0
    while problem and not excluded and k < MAX_FIX:
        k += 1
        msgs.append(dict(role='user', content=fix_message(problem, k == MAX_FIX)))
        text, finish = H.converse(H.WRITER, msgs, mount, log)
        author, review, problem, excluded = gate(text, finish, files['task.md'])
        trail.append(dict(step=f'fix-{k}', problem=problem))
    if problem and not excluded:
        raise H.Failure(f'format: {problem}')
    # 3. checker
    if excluded:
        failure_files = {'author_result.json': json.dumps(author.get('result.json'), ensure_ascii=False, indent=1),
                         'exclusion.md': author.get('exclusion.md') or ''}
        original = files['task.md']
    else:
        ok, runs = check(files, review, mount_src, log)
        trail.append(dict(step='check-1', good=[r['good'] for r in runs]))
        rec['check_1'] = runs
        if ok:
            rec.update(accepted=True, route='first draft', review=review)
        else:
            bad = next(r for r in runs if not r['good'])
            failure_files = {}
            if 'task_revised.md' in review:
                failure_files['previous_task_revised.md'] = review['task_revised.md']
            failure_files.update({'previous_reference.md': review['reference.md'],
                                  'verification.json': json.dumps(bad['verification_json'], ensure_ascii=False, indent=1),
                                  'verification.md': bad['verification_md']})
            original = review.get('task_revised.md') or files['task.md']
    # 4. one repair round in the same conversation
    if not rec['accepted']:
        msgs.append(dict(role='user', content=repair_message(failure_files)))
        text, finish = H.converse(H.WRITER, msgs, mount, log)
        fixed, problem = repair_gate(text, finish)
        if problem:
            msgs.append(dict(role='user', content=fix_message(problem, True)))
            text, finish = H.converse(H.WRITER, msgs, mount, log)
            fixed, problem = repair_gate(text, finish)
            if problem:
                raise H.Failure(f'format: {problem}')
        review = fixed['review']
        rec['repair'] = dict(fixed['report'], diff=''.join(difflib.unified_diff(
            original.splitlines(True), review['task_revised.md'].splitlines(True), 'statement (before)', 'statement (repaired)', n=1)))
        ok, runs = check(files, review, mount_src, log)
        trail.append(dict(step='check-2', good=[r['good'] for r in runs]))
        rec['check_2'] = runs
        if not ok:
            raise H.Failure('checker rejected the repaired task')
        rec.update(accepted=True, route='after repair', review=review)
    for name, value in rec['review'].items():
        H.save(out / name, value)
    for name in ('errors.json', 'conventions.md', 'human_steps.md'):
        if author and author.get(name) is not None:
            H.save(out / 'private' / name, author[name])
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--decomposition', type=Path, required=True)
    ap.add_argument('--node', required=True)
    ap.add_argument('--source', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    files = H.task_files(args.decomposition, args.node)
    for name, value in files.items():
        H.save(args.out / name, value)
    try:
        rec = solve(files, H.mount_files(args.decomposition, args.source), args.out)
    except H.Failure as error:
        rec = dict(accepted=False, reason=str(error))
    rec.pop('review', None)
    H.save(args.out / 'result.json', rec)
    print(json.dumps({k: rec.get(k) for k in ('accepted', 'route', 'reason')}))


if __name__ == '__main__':
    main()
