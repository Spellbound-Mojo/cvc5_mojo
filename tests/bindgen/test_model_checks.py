"""Native controls: the model checks must reject deliberately corrupted values."""
from pathlib import Path
import sys
import tempfile
import unittest

from bindgen import config

sys.path.insert(0, str(config.ROOT / 'scripts'))
from verify_docs_examples import run
from shared_tests import from_environment


class ModelCheckControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.folder = Path(cls.tmp.name)
        cls.suite = from_environment()
        if cls.suite is None:
            raise unittest.SkipTest('Use pixi run generator-tests to run model controls from the shared executable')

    def check(self, name, expected_error=None):
        binary = self.folder / name
        compiled = self.suite.launcher('model/' + name, binary)
        self.assertEqual(compiled['returncode'], 0, compiled['stderr'])
        executed = run([str(binary)], 30)
        if expected_error is None:
            self.assertEqual(executed['returncode'], 0, executed['stderr'])
        else:
            self.assertIsNotNone(executed['returncode'])
            self.assertGreater(executed['returncode'], 0, executed['stderr'])
            self.assertIn(expected_error, executed['stdout'] + executed['stderr'])

    def test_correct_model_passes(self):
        self.check('correct')

    def test_false_assertion_evaluation_fails(self):
        self.check('false_assertion', 'model violates an assertion')

    def test_wrong_model_value_of_the_same_sort_fails(self):
        self.check('wrong_value', 'model value disagrees with the evaluated term')


if __name__ == '__main__':
    unittest.main()
