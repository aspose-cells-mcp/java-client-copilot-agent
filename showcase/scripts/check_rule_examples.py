#!/usr/bin/env python3
"""Compile every complete Java example in the rule files, and optionally run it.

Checks the RIGHT examples in examples/error-correction.md and the fixture examples/src/Example.java
against the pinned Aspose.Cells jar with the showcase compiler settings (javac --release 17, lint,
-Werror). With --run, each compiled program also runs in its own folder (stdin closed, 120 s limit)
and must exit cleanly and write at least one file under output/. Run it after changing the rules.

  python showcase/scripts/check_rule_examples.py [--jar <aspose-cells jar>] [--run]
"""
import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from compile_copilot import compile_answer, default_jar  # noqa: E402

VERSION = '26.12'


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--jar', type=Path, default=None)
    parser.add_argument('--run', action='store_true', help='also run each compiled program')
    args = parser.parse_args()
    jar = args.jar or default_jar(VERSION)
    text = (ROOT/'examples'/'error-correction.md').read_text(encoding='utf-8')
    text += '\n```java\n' + (ROOT/'examples'/'src'/'Example.java').read_text(encoding='utf-8') + '```\n'
    failed = 0
    with tempfile.TemporaryDirectory(prefix='cells-rule-examples-') as temporary:
        result = compile_answer(text, Path(temporary), version=VERSION, jar=jar)
        if result['status'] == 'unavailable':
            print('unavailable:', result.get('reason'))
            return 2
        for block in result['results']:
            line = f"block {block['block']:2} {block['source_file']:28} compile {block['status']}"
            if block['status'] != 'passed':
                failed += 1
                print(line)
                print('   ' + block['diagnostics'][:1500].replace('\n', '\n   '))
                continue
            if args.run and block['source_file'] != 'Example.java':
                project = Path(temporary)/f"block-{block['block']}"
                separator = ';' if os.name == 'nt' else ':'
                try:
                    run = subprocess.run(
                        ['java', '-cp', f"{project/'classes'}{separator}{jar}", block['source_file'][:-5]],
                        cwd=project, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
                    outputs = [p for p in (project/'output').rglob('*') if p.is_file()] \
                        if (project/'output').is_dir() else []
                    ok = run.returncode == 0 and outputs
                    line += f"  run {'passed' if ok else 'failed'} ({len(outputs)} output files)"
                    if not ok:
                        failed += 1
                        line += '\n   ' + (run.stdout + run.stderr)[-1500:].replace('\n', '\n   ')
                except subprocess.TimeoutExpired:
                    failed += 1
                    line += '  run timeout'
            print(line)
    print('all passed' if not failed else f'{failed} failed')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
