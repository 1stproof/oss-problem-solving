#!/usr/bin/env python3
"""The judge: one blind grade of a finished task under the four-point good-task rubric (RUBRIC.md).

    python3 -B judge.py TASK_DIR --decomposition DECOMP_DIR [--source SOURCE_DIR]

TASK_DIR holds task.md, reference.md, human_proof.md, packet.md and, when the statement was revised,
task_revised.md and additions.md (the layout problem_solving/solve.py writes). The judge sees no writer
conversation, no checker report and no blind attempt. Writes TASK_DIR/judge.json. OPENROUTER_API_KEY must be set.
Run under `ulimit -v 1048576`.

This is the independent final check. It is separate from the strict checker inside the problem-solving loop:
the checker decides whether a draft goes back for repair; the judge decides afterwards whether the task is good.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'lib'))
sys.dont_write_bytecode = True
import harness as H  # noqa: E402

IFACE = ("\n\nINTERFACE FOR THIS RUN. You have no shell. The files named above are inlined in the user message, each under a "
         "'===== FILE: <path> =====' header. The paper's decomposer graph (mount/decomposition.jsonl, and "
         "mount/paper-decomposition.md when present) and its LaTeX source (mount/source-files/) are readable only through the "
         "tools list_files, read_file (at most %d lines per call) and search. You have at most %d rounds of tool calls; then give "
         "your final answer: the one JSON object specified above, in English, and nothing else." % (H.READ_LINES, H.TOOL_ROUNDS))
PROMPT = ('Grade this task under the rubric. The statement as handed out is {which}. Reply with the one JSON object the rubric '
          'specifies (keys "verification.json" and "verification.md"), in English.')
CRIT = ('true_statement', 'proof_complete', 'understandable', 'not_trivialized')
TRIES = 3


def sanitize(text):
    """blind to earlier verdicts: neutral wording if a draft's own text mentions 'the verifier'"""
    return re.sub(r"\bverifier\b", 'reviewer', text, flags=re.I)


def grade(task_dir, mount_src, log):
    d = Path(task_dir)
    files = {n: sanitize((d / n).read_text()) for n in ('task.md', 'task_revised.md', 'additions.md', 'reference.md',
                                                         'human_proof.md', 'packet.md') if (d / n).exists()}
    names = ['task.md'] + [n for n in ('task_revised.md', 'additions.md') if n in files] + ['reference.md', 'human_proof.md', 'packet.md']
    which = 'task_revised.md' if 'task_revised.md' in files else 'task.md'
    system = (HERE / 'RUBRIC.md').read_text() + IFACE
    for _ in range(TRIES):
        msgs = [dict(role='system', content=system), dict(role='user', content=PROMPT.format(which=which) + '\n\n' + H.inline(files, names))]
        text, finish = H.converse(H.JUDGE, msgs, H.Mount(dict(mount_src, **files)), log)
        if finish == 'length':
            continue
        try:
            obj = H.parse(H.trim(text, 'verification.json'))
            vj = obj.get('verification.json', obj)
            if isinstance(vj, str):
                vj = json.loads(vj)
            if type(vj.get('good')) is not bool:
                continue
        except (ValueError, TypeError, AttributeError):
            continue
        crit = {c: vj.get(c) for c in CRIT}
        label = 'good' if vj['good'] and not any(v is False for v in crit.values()) else 'not-good'
        return dict(outcome=label, failed_criteria=[i + 1 for i, c in enumerate(CRIT) if crit[c] is False],
                    verification_json=vj, verification_md=obj.get('verification.md', ''))
    return dict(outcome='no-data', why=f'no parsable verdict in {TRIES} fresh tries')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('task_dir', type=Path)
    ap.add_argument('--decomposition', type=Path, required=True)
    ap.add_argument('--source', type=Path)
    args = ap.parse_args()
    log = []
    verdict = grade(args.task_dir, H.mount_files(args.decomposition, args.source), log)
    verdict['calls'] = log
    H.save(args.task_dir / 'judge.json', verdict)
    print(json.dumps({k: verdict.get(k) for k in ('outcome', 'failed_criteria')}))


if __name__ == '__main__':
    main()
