"""The default test path must compile once and reuse the same executable."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
import io

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
import shared_tests
from verify_docs_examples import run


class SharedTests(unittest.TestCase):
    def setUp(self):
        # These builds are mocked; keep their progress text out of real runs.
        self.enterContext(redirect_stdout(io.StringIO()))

    def test_one_build_then_cache_reuse_and_input_invalidation(self):
        with tempfile.TemporaryDirectory() as temporary:
            binary = Path(temporary) / 'tests'
            (binary.parent / 'apn_mojo.mojoc').write_text('prepared dependency')
            source = Path(temporary) / 'suite.mojo'
            source.write_text('def main():\n    pass\n')
            commands = []

            def compile_once(command, timeout, **kwargs):
                commands.append(command)
                Path(command[-1]).write_text('compiled executable')
                return dict(returncode=0, stdout='', stderr='', seconds=0)

            with (patch.object(shared_tests.config, 'APN_PACKAGE_DIR', binary.parent),
                  patch.object(shared_tests, 'inputs', return_value={'source': 'first'}) as inputs,
                  patch.object(shared_tests, 'stage', return_value=(source, ['example'])),
                  patch.object(shared_tests, 'programs', return_value={'example': ''}),
                  patch('verify_docs_examples.run', side_effect=compile_once)):
                first = shared_tests.build(binary)
                second = shared_tests.build(binary)
                self.assertEqual(first.record['sha256'], second.record['sha256'])
                self.assertEqual(len(commands), 1)
                self.assertEqual(commands[0][:2], ['mojo', 'build'])
                self.assertNotIn('precompile', commands[0])
                inputs.return_value = {'source': 'changed'}
                shared_tests.build(binary)
                self.assertEqual(len(commands), 2)

    def test_failed_compilation_never_falls_back_or_replaces_binary(self):
        with tempfile.TemporaryDirectory() as temporary:
            binary = Path(temporary) / 'tests'
            binary.write_text('old executable')
            (binary.parent / 'apn_mojo.mojoc').write_text('prepared dependency')
            with (patch.object(shared_tests.config, 'APN_PACKAGE_DIR', binary.parent),
                  patch.object(shared_tests, 'inputs', return_value={}),
                  patch.object(shared_tests, 'stage', return_value=(Path(temporary) / 'suite.mojo', [])),
                  patch.object(shared_tests, 'programs', return_value={}),
                  patch('verify_docs_examples.run', return_value=dict(returncode=1, stderr='error')) as compile_source,
                  self.assertRaises(SystemExit)):
                shared_tests.build(binary)
            self.assertEqual(compile_source.call_count, 1)
            self.assertEqual(binary.read_text(), 'old executable')

    def test_launchers_preserve_arguments_and_share_binary(self):
        with tempfile.TemporaryDirectory(prefix='suite space ') as temporary:
            root = Path(temporary)
            binary = root / 'tests'
            binary.write_text(f'#!{sys.executable}\nimport json,os,sys\n'
                              'print(json.dumps([os.environ["CVC5_MOJO_TEST_CASE"], '
                              'os.environ["CVC5_MOJO_TRACE"], sys.argv[1:]]))\n')
            binary.chmod(0o755)
            binary.with_suffix('.json').write_text(json.dumps(dict(cases=['first', 'second'], sha256=shared_tests.digest(binary))))
            suite = shared_tests.Suite(binary)
            for case in ('first', 'second'):
                launcher = root / case
                trace = root / (case + '.calls')
                record = suite.launcher(case, launcher, trace=trace)
                result = run([str(launcher), 'one arg', 'π'], 10)
                self.assertEqual(result['returncode'], 0, result['stderr'])
                self.assertEqual(json.loads(result['stdout']), [case, str(trace), ['one arg', 'π']])
                self.assertEqual(record['shared_binary'], str(binary))
            with self.assertRaises(ValueError):
                suite.launcher('missing', root / 'missing')

    def test_second_compiler_invocation_is_rejected_before_start(self):
        with patch.dict(os.environ, {shared_tests.ENV: '/unused/test-binary'}):
            for action in ('build', 'run', 'precompile'):
                with self.subTest(action=action), self.assertRaisesRegex(RuntimeError, 'second Mojo compilation'):
                    run(['/some/prefix/bin/mojo', action, 'fixture.mojo'], 1)

    def test_inventory_covers_runtime_fixtures_but_not_compile_failures(self):
        programs = shared_tests.programs()
        for path in (shared_tests.ROOT / 'tests/smoke').glob('test_*.mojo'):
            self.assertIn(path.relative_to(shared_tests.ROOT).as_posix(), programs)
        for path in shared_tests.data('examples.json')['examples']:
            self.assertIn(path, programs)
        self.assertFalse(any('compile_fail/' in path for path in programs))
        with tempfile.TemporaryDirectory() as temporary:
            _, cases = shared_tests.stage(Path(temporary))
            self.assertEqual(len(cases), len(set(cases)))
            self.assertIn('test_term.test_get_real', cases)
            self.assertIn('model/wrong_value', cases)


if __name__ == '__main__':
    unittest.main()
