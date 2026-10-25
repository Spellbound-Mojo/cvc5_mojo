"""One Mojo executable for every runnable test and documentation example.

Each fixture still runs in a fresh process. Tiny launchers select its entry
point through the environment, preserving its existing argv and exit status.
Compiler-rejection fixtures and alternate compiler settings are separate checks.
"""
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil

from docs_contract import ROOT, data
from bindgen import config, translate
import owner_construction

ENV = 'CVC5_MOJO_TEST_BINARY'
DEFAULT_BINARY = ROOT / 'build/shared-tests/tests'
OPTIMIZATION = 0


def model_source(helper):
    return '''from std.testing import assert_true
from cvc5_mojo import Kind, Solver, Result, Term, TermManager

''' + helper + '''
def main() raises:
    var tm = TermManager()
    var solver = Solver(tm)
    solver.setOption("produce-models", "true")
    var x = tm.mkConst(tm.getBooleanSort(), "x")
    solver.assertFormula(x)
    assert_true(_checked_sat(solver).isSat())
    assert_true(_checked_value(solver, x).getBooleanValue())
'''


def programs():
    """Discover the same committed sources as the individual suite runners."""
    paths = sorted((ROOT / 'tests/smoke').glob('test_*.mojo'))
    paths += sorted(config.CVC5_TESTS_DIR.glob('test_*.mojo'))
    translation = json.loads(config.TRANSLATION_FILE.read_text())
    paths += [config.CVC5_EXAMPLES_DIR / (translate.example_name(Path(name)) + '.mojo')
              for name, spec in translation['examples'].items()
              if 'run' in spec or 'left_out' in spec]
    paths += [ROOT / name for name in data('examples.json')['examples']]
    paths += [ROOT / 'tests/binding' / name for name in
              ('controls.mojo', 'overhead.mojo', 'statistics_overhead.mojo')]
    result = {p.relative_to(ROOT).as_posix(): p.read_text() for p in paths}
    helper = translate.SUPPORT['model']
    for name, body in {
        'correct': helper,
        'false_assertion': helper.replace('solver.getValue(assertion).getBooleanValue()', 'False'),
        'wrong_value': helper.replace('var value = solver.getValue(term)',
                                     'var value = solver.getTermManager().mkBoolean(False)'),
    }.items():
        result['model/' + name] = model_source(body)
    return result


def stage(folder):
    """Copy fixtures unchanged into distinct modules; generate only dispatch."""
    folder.mkdir(parents=True, exist_ok=True)
    owner_construction.generate(folder)
    translation = json.loads(config.TRANSLATION_FILE.read_text())
    imports, branches, cases = ['from std.os import getenv'], [], []
    for index, (key, source) in enumerate(programs().items()):
        # Timing inventory checks identify these entry points by module name.
        module = Path(key).stem if key.startswith('tests/binding/') else f'fixture_{index:03d}'
        (folder / (module + '.mojo')).write_text(source)
        imports.append(f'import {module}')
        entries = [(key, 'main')]
        path = Path(key)
        if path.parent == Path('tests/cvc5'):
            entries += [(f'{path.stem}.{name}', name)
                        for name in translation['files'][path.stem + '.py']['run']]
        for selector, function in entries:
            cases.append(selector)
            branches += [f'    if selected == {json.dumps(selector)}:',
                         f'        {module}.{function}()', '        return']
    assert len(cases) == len(set(cases)), 'Duplicate shared test selector'
    source = folder / 'suite.mojo'
    source.write_text('\n'.join(imports + ['', 'def main() raises:',
                      '    var selected = getenv("CVC5_MOJO_TEST_CASE")', *branches,
                      '    raise Error("Unknown shared test: " + selected)', '']))
    return source, cases


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs():
    paths = [p for name in ('src', 'tests', 'docs/examples')
             for p in (ROOT / name).rglob('*.mojo')]
    paths += list((ROOT / 'bindgen').rglob('*.py'))
    paths += [Path(__file__), ROOT / 'scripts/owner_construction.py', config.TRANSLATION_FILE,
              config.SNAPSHOT_FILE, ROOT / 'docs/examples.json', ROOT / 'pixi.lock',
              ROOT / 'pixi.toml', config.APN_PACKAGE_DIR / 'apn_mojo.mojoc']
    compiler = shutil.which('mojo')
    if compiler:
        paths.append(Path(compiler))
    return {str(p): digest(p) for p in sorted(set(paths))}


def build(binary=DEFAULT_BINARY, *, timeout=900, rebuild=False):
    """At most ONE compiler invocation. No package precompile or JIT runs."""
    from verify_docs_examples import run
    binary = Path(binary).resolve()
    receipt = binary.with_suffix('.json')
    if not (config.APN_PACKAGE_DIR / 'apn_mojo.mojoc').is_file():
        raise SystemExit('Prepare dependencies first: pixi run --locked fetch')
    hashes = inputs()
    if not rebuild and binary.exists() and receipt.exists():
        try:
            record = json.loads(receipt.read_text())
            if record['inputs'] == hashes and record['sha256'] == digest(binary):
                print('REUSE shared Mojo executable: ' + str(binary), flush=True)
                return Suite(binary)
        except (ValueError, KeyError):
            pass
    binary.parent.mkdir(parents=True, exist_ok=True)
    source, cases = stage(binary.parent / 'sources')
    pending = binary.with_suffix('.pending')
    # Upstream translations intentionally discard results and retain constant
    # branches. Match their existing warning policy; packaging keeps --Werror.
    command = ['mojo', 'build', f'-O{OPTIMIZATION}', '-D', 'ASSERT=all',
               '-D', 'CVC5_MOJO_RUNTIME_TRACE=1', '-I', str(ROOT / 'src'),
               '-I', str(ROOT / 'tests/smoke'), '-I', str(ROOT / 'docs/examples/consumer'),
               str(source), '-o', str(pending)]
    print(f'BUILD 1/1: {len(programs())} programs in one Mojo executable (O0, assertions enabled)', flush=True)
    result = dict(command=command, **run(command, timeout, stderr_limit=None))
    (binary.parent / 'build.json').write_text(json.dumps(result, indent=2) + '\n')
    if result['returncode'] != 0:
        pending.unlink(missing_ok=True)
        raise SystemExit('Shared test compilation failed; no further builds attempted:\n' + result['stderr'])
    pending.replace(binary)
    receipt.write_text(json.dumps(dict(inputs=hashes, sha256=digest(binary), cases=cases,
                                     optimization=OPTIMIZATION, assertions=True, compile=result), indent=2) + '\n')
    return Suite(binary)


class Suite:
    def __init__(self, binary):
        self.binary = Path(binary).resolve()
        self.record = json.loads(self.binary.with_suffix('.json').read_text())
        if digest(self.binary) != self.record['sha256']:
            raise ValueError('Shared test binary differs from its build receipt')

    def launcher(self, case, path, *, trace=None):
        if case not in self.record['cases']:
            raise ValueError('Case not in shared executable: ' + case)
        path = Path(path).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('#!/bin/sh\n'
                        f'export CVC5_MOJO_TEST_CASE={shlex.quote(case)}\n'
                        f'export CVC5_MOJO_TRACE={shlex.quote(str(trace) if trace else "")}\n'
                        f'exec {shlex.quote(str(self.binary))} "$@"\n')
        path.chmod(0o755)
        return dict(returncode=0, stdout='', stderr='', seconds=0,
                    shared_binary=str(self.binary), sha256=self.record['sha256'], case=case)


def from_environment():
    return Suite(os.environ[ENV]) if os.environ.get(ENV) else None
