#!/usr/bin/env python3
"""Run every Java answer of a showcase run against the real Aspose.Cells for Java jar.

Compilation proves that an answer builds; only running it shows that it writes the file the question asks
for. For each java block:

- the program runs in its own folder with a time limit and no console input (stdin is closed). Answers
  follow rule J9 and create the sample workbook they read; when the code names an input file it does not
  create (for example "book1.xlsx"), the checker writes a small sample of that type first (workbooks via
  the Aspose.Cells jar, CSV, JSON and text directly);
- it passes when it exits cleanly, writes at least one file, every file it writes has a valid signature,
  and the files include a type the question expects (`expected_outputs` in questions.json). A question may
  also list `required_calls`: regular expressions the code must match, for behaviour the output alone
  cannot show (for example a formula that must be calculated).

Code that starts processes or opens network connections is listed but not run.

  python showcase/scripts/check_runtime.py [--showcase <showcase.md>] [--jar <jar>] [--only <id>]

Writes runtime-check.md next to the showcase; working files stay in showcase/runs/runtime-check/.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VERSION = '26.12'
FENCE = re.compile(r'^```java[ \t]*\n(.*?)^```[ \t]*$', re.M | re.S)
PUBLIC_CLASS = re.compile(r'^public\s+(?:final\s+)?class\s+(\w+)', re.M)
LITERAL = re.compile(r'"((?:[^"\\\n]|\\.)*)"')
LINT = ['--release', '17', '-Xlint:deprecation,removal,unchecked,rawtypes', '-Werror', '-encoding', 'UTF-8']
SKIP_UNSAFE = re.compile(r'Runtime\.getRuntime\(\)|ProcessBuilder|HttpClient|HttpURLConnection|new\s+Socket|URI\.create'
                         r'|DriverManager\.getConnection')

ZIP = [b'PK\x03\x04']
OLE = [b'\xd0\xcf\x11\xe0']
SIGNATURES = {'xlsx': ZIP, 'xlsm': ZIP, 'xltx': ZIP, 'xltm': ZIP, 'xlsb': ZIP, 'ods': ZIP, 'docx': ZIP,
              'pptx': ZIP, 'xps': ZIP, 'numbers': ZIP, 'epub': ZIP, 'zip': ZIP,
              'xls': OLE, 'xlt': OLE, 'doc': OLE, 'ppt': OLE,
              'pdf': [b'%PDF'], 'png': [b'\x89PNG'], 'jpg': [b'\xff\xd8'], 'jpeg': [b'\xff\xd8'],
              'gif': [b'GIF8'], 'bmp': [b'BM'], 'tif': [b'II*\x00', b'MM\x00*'], 'tiff': [b'II*\x00', b'MM\x00*'],
              'emf': [b'\x01\x00\x00\x00']}
MARKUP = {'svg', 'html', 'htm', 'xml', 'mhtml', 'mht'}
TEXT = {'csv', 'tsv', 'txt', 'json', 'md', 'sql', 'tex'}
WORKBOOK = {'xlsx', 'xls', 'xlsm', 'xlsb', 'ods', 'xltx', 'xltm', 'xlt'}
NOT_INPUT = re.compile(r'out|result|converted|generated|rendered|saved|export|target|dest', re.I)

SAMPLE_JAVA = r"""
import com.aspose.cells.SaveFormat;
import com.aspose.cells.Workbook;
import com.aspose.cells.Worksheet;

public class MakeSample {
    public static void main(String[] args) throws Exception {
        Workbook workbook = new Workbook();
        Worksheet sheet = workbook.getWorksheets().get(0);
        String[] headers = {"Region", "Product", "Units", "Price"};
        Object[][] rows = {{"East", "Apples", 120, 1.5}, {"West", "Pears", 80, 2.0}, {"East", "Pears", 95, 2.1},
                           {"North", "Apples", 60, 1.4}, {"West", "Apples", 150, 1.6}};
        for (int c = 0; c < headers.length; c++) sheet.getCells().get(0, c).putValue(headers[c]);
        for (int r = 0; r < rows.length; r++)
            for (int c = 0; c < headers.length; c++) sheet.getCells().get(r + 1, c).putValue(rows[r][c]);
        sheet.getCells().get("E1").putValue("Total");
        for (int r = 2; r <= rows.length + 1; r++) sheet.getCells().get("E" + r).setFormula("=C" + r + "*D" + r);
        workbook.getWorksheets().add();
        workbook.getWorksheets().get(1).getCells().get("A1").putValue("Second sheet");
        workbook.calculateFormula();
        workbook.save(args[0], SaveFormat.AUTO);
    }
}
"""
CSV = 'Region,Product,Units,Price\nEast,Apples,120,1.5\nWest,Pears,80,2.0\nEast,Pears,95,2.1\n'
JSON = ('[{"Region": "East", "Product": "Apples", "Units": 120, "Price": 1.5},'
        ' {"Region": "West", "Product": "Pears", "Units": 80, "Price": 2.0}]\n')


def run(command, cwd, timeout=180, env=None):
    try:
        done = subprocess.run(command, cwd=cwd, capture_output=True, text=True, encoding='utf-8',
                              errors='replace', timeout=timeout, env=env, stdin=subprocess.DEVNULL)
        output = '\n'.join(l for l in (done.stdout + '\n' + done.stderr).splitlines() if not l.startswith('Picked up '))
        return done.returncode, output.strip()
    except subprocess.TimeoutExpired:
        return 'timeout', f'timed out after {timeout} s'


def default_jar():
    if os.environ.get('ASPOSE_CELLS_JAR'):
        return Path(os.environ['ASPOSE_CELLS_JAR'])
    return Path.home()/'.m2'/'repository'/'com'/'aspose'/'aspose-cells'/VERSION/f'aspose-cells-{VERSION}.jar'


def load_cases(path):
    data = json.loads(path.read_text(encoding='utf-8'))
    return {case['query_id']: case for case in data['cases']}


def sections(text):
    found = {}
    for part in re.split(r'(?=<a id="[^"]+"></a>)', text):
        m = re.match(r'<a id="([^"]+)"></a>', part)
        if m:
            found[m.group(1)] = part
    return found


def extension(name):
    return name.rsplit('.', 1)[-1].lower() if '.' in name else ''


def input_names(code):
    """File names in string literals that the program may read but does not create itself."""
    names = []
    for value in LITERAL.findall(code):
        base = re.split(r'[\\/]', value)[-1]
        ext = extension(base)
        if not value or ' ' in value or value.startswith(('\\', '/')) or ':' in value:
            continue
        if ext not in WORKBOOK | {'csv', 'json', 'txt', 'tsv'} or NOT_INPUT.search(base):
            continue
        names.append(value.replace('\\', '/'))
    return names


def provide_inputs(code, folder, make_workbook):
    """Write the inputs the code names, inside the run folder only; return their relative paths."""
    written = []
    for name in dict.fromkeys(input_names(code)):
        target = folder/name
        if not target.resolve().is_relative_to(folder.resolve()) or target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        ext = extension(name)
        if ext in ('csv', 'txt'):
            target.write_text(CSV, encoding='utf-8')
        elif ext == 'tsv':
            target.write_text(CSV.replace(',', '\t'), encoding='utf-8')
        elif ext == 'json':
            target.write_text(JSON, encoding='utf-8')
        elif not make_workbook(target):
            continue
        written.append(target.relative_to(folder).as_posix())
    return written


def check_file(path):
    ext = extension(path.name)
    data = path.read_bytes()
    if not data:
        return 'empty'
    if ext in SIGNATURES:
        return None if any(data.startswith(s) for s in SIGNATURES[ext]) else 'not a valid ' + ext
    if ext == 'svg':
        return None if b'<svg' in data[:4000] else 'not a valid svg'
    if ext in MARKUP:
        return None if data.lstrip(b'\xef\xbb\xbf \r\n\t').startswith(b'<') or b'<html' in data[:2000].lower() \
            else 'not a valid ' + ext
    if ext == 'json':
        return None if data.lstrip(b'\xef\xbb\xbf \r\n\t')[:1] in (b'{', b'[') else 'not a valid json'
    return None


def first_error(text):
    for line in text.splitlines():
        if re.search(r'Exception|Error|error:', line):
            return line.strip()[:220]
    return (text.splitlines() or [''])[-1][:220]


def local(text, folder):
    """Keep machine-specific paths out of the published report."""
    for base in dict.fromkeys([str(folder), Path(folder).as_posix()]):
        for prefix in (base + '\\', base + '/', base):
            text = text.replace(prefix, '')
    return text.replace(str(Path.home()), '~')


def snapshot(folder):
    return {p: (p.stat().st_size, p.stat().st_mtime_ns) for p in folder.rglob('*') if p.is_file()}


def judge(case, code, produced, inputs, problems):
    """Return a failure note, or None when the outputs satisfy the question."""
    if problems:
        return '; '.join(problems)
    written = [p for p in produced if p.name not in {Path(i).name for i in inputs}]
    if not written:
        return 'no output file written'
    expected = set(t.lower() for t in (case or {}).get('expected_outputs', []))
    types = {extension(p.name) for p in written}
    if expected and not types & expected:
        return f'no {"/".join(sorted(expected))} output written'
    for required in (case or {}).get('required_calls', []):
        if not re.search(required['pattern'], code):
            return f'runs, but does not call {required["label"]}'
    return None


class Runner:
    def __init__(self, jar, work):
        self.jar, self.work = jar, work
        self.sample = None

    def make_workbook(self, target):
        """Write a small sample workbook of the target's type with the Aspose.Cells jar."""
        if self.sample is None:
            folder = self.work/'_sample'
            (folder/'src').mkdir(parents=True, exist_ok=True)
            (folder/'src'/'MakeSample.java').write_text(SAMPLE_JAVA, encoding='utf-8')
            code, text = run(['javac', '--release', '17', '-cp', str(self.jar), '-d', str(folder/'classes'),
                              str(folder/'src'/'MakeSample.java')], folder)
            self.sample = folder/'classes' if code == 0 else False
            if code != 0:
                print('sample workbook helper does not compile:', first_error(text), file=sys.stderr)
        if not self.sample:
            return False
        code, _ = run(['java', '-Djava.awt.headless=true', '-cp', os.pathsep.join([str(self.jar), str(self.sample)]),
                       'MakeSample', str(target)], target.parent)
        return code == 0 and target.is_file()

    def run_block(self, case, code, folder):
        """Return (status, note, outputs, console)."""
        cls = (PUBLIC_CLASS.search(code) or [None, 'Example'])[1]
        (folder/'src').mkdir(parents=True)
        (folder/'src'/f'{cls}.java').write_text(code, encoding='utf-8')
        result, text = run(['javac', *LINT, '-cp', str(self.jar), '-d', str(folder/'classes'),
                            str(folder/'src'/f'{cls}.java')], folder)
        text = local(text, folder)
        if result != 0:
            return 'fail', 'does not compile: ' + first_error(text), [], text
        work = folder/'run'
        work.mkdir()
        inputs = provide_inputs(code, work, self.make_workbook)
        before = snapshot(work)
        started = time.time()
        result, text = run(['java', '-Djava.awt.headless=true',
                            '-cp', os.pathsep.join([str(self.jar), str(folder/'classes')]), cls], work)
        text = local(text, folder)
        elapsed = time.time() - started
        after = snapshot(work)
        produced = sorted(p for p, info in after.items() if before.get(p) != info)
        outputs, problems = [], []
        for path in produced:
            problem = check_file(path)
            rel = path.relative_to(work).as_posix()
            outputs.append(rel + (f' ({problem})' if problem else ''))
            if problem:
                problems.append(f'{rel}: {problem}')
        given = f' with input {", ".join(f"`{i}`" for i in inputs)}' if inputs else ''
        if result == 'timeout':
            return 'fail', f'timed out{given}', outputs, text
        if result != 0:
            return 'fail', f'exited with code {result}{given}: {first_error(text)}', outputs, text
        failure = judge(case, code, produced, inputs, problems)
        if failure:
            return 'fail', failure + given, outputs, text
        return 'passed', f'ran in {elapsed:.0f} s{given}; {len(produced)} file(s) written', outputs, text


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    p.add_argument('--showcase', type=Path, default=ROOT/'showcase'/'runs'/'published-01'/'showcase.md')
    p.add_argument('--questions', type=Path, default=ROOT/'showcase'/'inputs'/'questions.json')
    p.add_argument('--jar', type=Path, default=default_jar())
    p.add_argument('--work', type=Path, default=ROOT/'showcase'/'runs'/'runtime-check')
    p.add_argument('--report', type=Path, help='default: runtime-check.md next to the showcase')
    p.add_argument('--only', action='append', help='run only these query ids (repeatable)')
    a = p.parse_args()
    if not a.jar.is_file():
        sys.exit(f'Jar not found: {a.jar} (run `mvn -B -q compile` in examples/ or set ASPOSE_CELLS_JAR)')
    for tool in ('javac', 'java'):
        if not shutil.which(tool):
            sys.exit(f'{tool} is not on PATH')
    work = a.work.resolve()
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    runner = Runner(a.jar.resolve(), work)
    cases = load_cases(a.questions)
    answers = sections(a.showcase.read_text(encoding='utf-8'))
    rows, details = [], []
    for cid, body in answers.items():
        if a.only and cid not in a.only:
            continue
        question = (re.search(r'^### (.+)$', body, re.M) or [None, '?'])[1]
        blocks = FENCE.findall(body)
        if not blocks:
            rows.append((cid, '', 'no code', 'conceptual answer'))
            continue
        for index, code in enumerate(blocks, 1):
            label = str(index) if len(blocks) > 1 else ''
            if SKIP_UNSAFE.search(code):
                status, note, outputs, text = 'not run', 'starts processes or opens network connections', [], ''
            elif not re.search(r'\bstatic\s+void\s+main\s*\(', code):
                status, note, outputs, text = 'not run', 'fragment without main (not a runnable program)', [], ''
            else:
                status, note, outputs, text = runner.run_block(cases.get(cid), code, work/f'{cid}-{index}')
            rows.append((cid, label, status, note))
            print(cid, label, status, '' if status == 'passed' else note, flush=True)
            if status == 'fail' or outputs:
                details += [f'## {cid}{" block " + label if label else ""}: {question}', '',
                            f'Result: **{status}**: {note}', '']
                if outputs:
                    details += ['Files written: ' + ', '.join(f'`{o}`' for o in outputs), '']
                if status == 'fail' and text:
                    details += ['Console output:', '', '```text', text[-2500:], '```', '']

    counts = {}
    for _, _, s, _ in rows:
        counts[s] = counts.get(s, 0) + 1
    java_version = run(['java', '-version'], work)[1].splitlines()[0]
    try:
        shown = a.showcase.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        shown = a.showcase.name
    summary = ', '.join(f'{v} {k}' for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
    report = ['# Runtime check', '',
              f'Showcase: `{shown}` · jar: `{a.jar.name}` · Java: `{java_version}`', '',
              'Every Java block was compiled with the showcase settings and run with no arguments and no console '
              'input. Answers create the sample workbook they read (rule J9); when the code names an input file it '
              'does not create, the checker writes a small sample of that type first. A block passes when it exits '
              'cleanly, writes a file of a type the question expects, every file it writes has a valid signature, '
              'and it makes any call the question requires. This shows that the code runs and writes the requested '
              'kind of file; it does not check the file content against the question. Without a license, '
              'Aspose.Cells runs in evaluation mode. Generated with `python showcase/scripts/check_runtime.py`.', '',
              f'Summary: {summary}.', '',
              '| Case | Block | Result | Notes |', '| --- | --- | --- | --- |']
    report += [f'| {c} | {b} | {s} | {n.replace("|", "/")} |' for c, b, s, n in rows]
    report += ['', *details]
    report_path = a.report or a.showcase.with_name('runtime-check.md')
    report_path.write_text('\n'.join(report).rstrip() + '\n', encoding='utf-8')
    print(f'\nSummary: {summary}\nReport: {report_path.resolve()}')
    if counts.get('fail'):
        sys.exit(1)


if __name__ == '__main__':
    main()
