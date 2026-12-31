"""Build one shared Mojo executable, then run every test against it.

Dependencies must already be prepared with `pixi run fetch`. C reference and
fault-injection helpers are built separately. Unchanged reruns reuse the binary.
"""
import argparse
import importlib
import json
import os
from pathlib import Path
import signal
import sys
import tempfile
import time
import unittest

from docs_contract import ROOT
from shared_tests import DEFAULT_BINARY, ENV, Suite, build, inputs, programs
from verify_docs_examples import cancel, run

SUITES = ('generator-tests', 'python-tests', 'smoke', 'leaks', 'contracts',
          'runtime-test', 'cvc5-tests', 'docs-test', 'benchmark-semantics')
RUNNERS = {'contracts': 'run_contract_tests', 'runtime-test': 'check_runtime_loading',
           'cvc5-tests': 'run_cvc5_tests', 'docs-test': 'verify_docs_examples'}


def python_tests(directories):
    records = []
    for directory in directories:
        # A new loader avoids retaining the previous discovery root.
        tests = unittest.TestLoader().discover(str(ROOT / directory))
        result = unittest.TextTestRunner(verbosity=1).run(tests)
        records.append(dict(directory=directory, tests=result.testsRun,
                            failures=len(result.failures), errors=len(result.errors),
                            skipped=len(result.skipped), passed=result.wasSuccessful()))
    return all(r['passed'] for r in records), records


def invoke(module, arguments):
    old = sys.argv
    sys.argv = [module, *map(str, arguments)]
    try:
        try:
            return int(importlib.import_module(module).main() or 0)
        except SystemExit as error:
            if not isinstance(error.code, (int, type(None))):
                print(error.code, file=sys.stderr, flush=True)
                return 1
            return int(error.code or 0)
    finally:
        sys.argv = old


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=('all', *SUITES), default='all')
    parser.add_argument('--binary', type=Path, default=DEFAULT_BINARY)
    parser.add_argument('--output', type=Path, help='Fresh report directory; default: a new build/test-results/run-*')
    parser.add_argument('--jobs', type=int, default=2, help='Concurrent test processes, never concurrent Mojo builds')
    parser.add_argument('--compile-timeout', type=int, default=900)
    parser.add_argument('--rebuild', action='store_true', help='Replace the cached executable with one fresh build')
    parser.add_argument('--build-only', action='store_true')
    parser.add_argument('--run-only', action='store_true', help='Require an existing up-to-date binary; never compile')
    parser.add_argument('--list', action='store_true', help='List programs without compiling or running')
    args, extra = parser.parse_known_args()
    if extra and args.suite not in RUNNERS:
        parser.error('additional arguments require --suite contracts, runtime-test, cvc5-tests or docs-test')
    if args.jobs < 1 or args.compile_timeout < 1 or (args.run_only and (args.rebuild or args.build_only)):
        parser.error('invalid job count, timeout or build/run selection')
    if args.list:
        print('\n'.join(programs()))
        return 0
    if args.run_only:
        suite = Suite(args.binary)
        if suite.record['inputs'] != inputs():
            parser.error('shared executable is stale; run without --run-only to rebuild once')
    else:
        suite = build(args.binary, timeout=args.compile_timeout, rebuild=args.rebuild)
    if args.build_only:
        return 0
    if args.output:
        folder = args.output.resolve()
        folder.mkdir(parents=True, exist_ok=False)
    else:
        parent = ROOT / 'build/test-results'
        parent.mkdir(parents=True, exist_ok=True)
        folder = Path(tempfile.mkdtemp(prefix='run-', dir=parent))
    os.environ[ENV] = str(suite.binary)
    records = []
    selected = SUITES if args.suite == 'all' else (args.suite,)
    for name in selected:
        print('RUN ' + name + ' using ' + str(suite.binary), flush=True)
        start = time.monotonic()
        details = None
        if name in ('generator-tests', 'python-tests'):
            completeness = None
            if name == 'generator-tests':
                completeness = run([sys.executable, '-m', 'bindgen.snapshot', '--check'], 300)
                print(completeness['stdout'] + completeness['stderr'], end='', flush=True)
            passed, details = python_tests(('tests/bindgen',) if name == 'generator-tests'
                                           else ('tests/binding', 'tests/soak', 'tests'))
            if completeness is not None:
                passed = passed and completeness['returncode'] == 0
                details.append(dict(name='check-api', passed=completeness['returncode'] == 0, run=completeness))
        elif name in ('smoke', 'leaks'):
            details = []
            for fixture in (('leaks',) if name == 'leaks' else ('raw', 'api', 'smoke', 'lifetimes', 'threads')):
                launcher = folder / name / fixture
                shared = suite.launcher(f'tests/smoke/test_{fixture}.mojo', launcher)
                executed = run([str(launcher)], 180)
                passed = executed['returncode'] == 0
                print(('PASS ' if passed else 'FAIL ') + fixture, flush=True)
                if not passed:
                    print(executed['stdout'] + executed['stderr'], flush=True)
                details.append(dict(name=fixture, passed=passed, compile=shared, run=executed))
            passed = all(r['passed'] for r in details)
        elif name == 'benchmark-semantics':
            details = []
            commands = [
                ('benchmark_binding_overhead', ['--operations', '32', '--warmup', '2', '--repetitions', '1', '--assertions',
                                               '--skip-traces', '--skip-allocations']),
                ('benchmark_statistics', ['--operations', '8', '--warmup', '2', '--repetitions', '1', '--skip-traces']),
                # Short graph lifetimes can finish during process startup on
                # hosted runners. Warm up both languages before the RSS window.
                ('run_matched_controls', ['--modes', 'datatype-declarations,datatypes,statistics,statistics-iter,synthesis,synthesis-copy',
                                          '--lifetime', 'round', '--operations', '100', '--warmup', '1000', '--repetitions', '1', '--optimization', '0']),
            ]
            for module, options in commands:
                code = invoke(module, ['--output', folder / module, '--route', 'source', *options])
                details.append(dict(name=module, passed=code == 0))
            passed = all(r['passed'] for r in details)
        else:
            passed = invoke(RUNNERS[name], ['--output', folder / name, '--jobs', args.jobs, *extra]) == 0
        records.append(dict(name=name, passed=passed, seconds=round(time.monotonic() - start, 1), details=details))
        report = dict(passed=all(r['passed'] for r in records), complete=len(records) == len(selected),
                      binary=str(suite.binary), binary_sha256=suite.record['sha256'],
                      configuration=dict(optimization=0, assertions=True, route='source'),
                      excluded='compiler-rejection fixtures, package import route, alternate compiler settings and sanitizers',
                      records=records)
        (folder / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(('TESTS PASS' if report['passed'] else 'TESTS FAILED') + ': ' + str(folder / 'report.json'), flush=True)
    return int(not report['passed'])


if __name__ == '__main__':
    signal.signal(signal.SIGINT, cancel)
    signal.signal(signal.SIGTERM, cancel)
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
