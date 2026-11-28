"""Setup tests use temporary paths and process doubles; never download packages."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import bootstrap


class BootstrapTests(unittest.TestCase):
    def test_public_dependency_metadata_matches_bootstrap_lock(self):
        root = Path(bootstrap.__file__).resolve().parent
        self.assertEqual(bootstrap.locked_versions(root / 'requirements.txt'),
                         bootstrap.locked_versions(root / 'requirements.lock'))

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.lock = self.root / 'requirements.lock'
        self.lock.write_text('textual==1.0.0\nrich==15.0.0\n', encoding='utf-8')
        self.environment = self.root / 'environment'
        self.python = bootstrap.environment_python(self.environment)

    def executable(self):
        self.python.parent.mkdir(parents=True, exist_ok=True)
        self.python.touch()

    def test_healthy_environment_does_not_run_pip_or_create_venv(self):
        self.executable()
        with patch.object(bootstrap, 'healthy', return_value=True), patch.object(bootstrap.subprocess, 'run') as run:
            self.assertEqual(bootstrap.prepare(self.environment, self.lock), self.python)
            run.assert_not_called()

    def test_failed_install_retries_existing_environment_next_launch(self):
        self.executable()
        calls = []

        def interrupted(command, **kwargs):
            calls.append(command)
            if 'install' in command:
                raise subprocess.CalledProcessError(1, command)

        with patch.object(bootstrap, 'healthy', return_value=False), patch.object(bootstrap.subprocess, 'run', side_effect=interrupted):
            with self.assertRaises(subprocess.CalledProcessError):
                bootstrap.prepare(self.environment, self.lock)
        self.assertEqual(len(calls), 2)
        self.assertIn('ensurepip', calls[0])
        self.assertIn('install', calls[1])
        with patch.object(bootstrap, 'healthy', side_effect=[False, True]), patch.object(bootstrap.subprocess, 'run') as run:
            bootstrap.prepare(self.environment, self.lock)
            self.assertEqual(run.call_count, 3)
            self.assertIn('ensurepip', run.call_args_list[0].args[0])
            self.assertIn('install', run.call_args_list[1].args[0])
            self.assertEqual(run.call_args_list[2].args[0][-2:], ['pip', 'check'])

    def test_new_environment_created_before_install(self):
        with patch.object(bootstrap, 'healthy', side_effect=[False, True]), patch.object(bootstrap.subprocess, 'run') as run:
            bootstrap.prepare(self.environment, self.lock)
            commands = [call.args[0] for call in run.call_args_list]
            self.assertEqual(commands[0][-3:], ['-m', 'venv', str(self.environment)])
            self.assertIn('ensurepip', commands[1])
            self.assertIn('install', commands[2])
            self.assertEqual(commands[3][-2:], ['pip', 'check'])

    def test_repair_forces_reinstall_even_when_healthy(self):
        self.executable()
        with patch.object(bootstrap, 'healthy', return_value=True), patch.object(bootstrap.subprocess, 'run') as run:
            bootstrap.prepare(self.environment, self.lock, repair=True)
            self.assertIn('--force-reinstall', run.call_args_list[1].args[0])

    def test_post_install_import_failure_is_not_success(self):
        self.executable()
        with patch.object(bootstrap, 'healthy', return_value=False), patch.object(bootstrap.subprocess, 'run'):
            with self.assertRaisesRegex(RuntimeError, 'import check failed'):
                bootstrap.prepare(self.environment, self.lock)

    def test_lock_rejects_ranges_and_duplicate_normalized_names(self):
        for value in ('textual>=1\n', 'textual==1.0.0\nFoo_Bar==1\nfoo-bar==2\n', ''):
            with self.subTest(value=value):
                self.lock.write_text(value, encoding='utf-8')
                with self.assertRaises(ValueError):
                    bootstrap.locked_versions(self.lock)

    def test_probe_failure_or_timeout_requests_repair(self):
        self.executable()
        for error in (OSError('broken executable'), subprocess.TimeoutExpired('python', 30)):
            with self.subTest(error=error), patch.object(bootstrap.subprocess, 'run', side_effect=error):
                self.assertFalse(bootstrap.healthy(self.python, {'textual': '1.0.0'}))


if __name__ == '__main__':
    unittest.main()
