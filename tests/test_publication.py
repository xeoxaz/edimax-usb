"""Public snapshot integrity tests use isolated temporary files."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('public_evidence', Path(__file__).resolve().parents[1] / 'tools/verify_evidence.py')
evidence = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evidence)


class PublicationTests(unittest.TestCase):
    def fixture(self, root):
        (root / 'sample.bin').write_bytes(b'YES')
        config = {'scope': 'Public snapshot bytes only; withheld originals are not checked',
                  'files': [{'path': 'sample.bin', 'sha256': evidence.digest(b'YES'), 'bytes': 3}],
                  'omitted': [{'path': 'private.bin', 'original_sha256': evidence.digest(b'private'),
                               'bytes': 7, 'reason': 'private hardware trace'}]}
        self.save(root, config)
        return config

    def save(self, root, config):
        (root / 'publication-files.json').write_text(json.dumps(config), encoding='utf8')

    def test_public_snapshot_works_without_original_git_history(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = self.fixture(root)
            config['files'][0].update(original_sha256=evidence.digest(b'OLD'), transformation='Identifiers removed')
            self.save(root, config)
            with patch.object(evidence.subprocess, 'run', side_effect=AssertionError('Git must not run')):
                result = evidence.verify(root)
            self.assertEqual(result['public_files_verified'], 1)
            self.assertEqual(result['sanitized_public_files'], 1)
            self.assertEqual(result['omitted_original_files'], 1)
            self.assertIn('not performed', result['original_raw_artifact_verification'])
            self.assertNotIn('recorded_artifacts', result)

    def test_same_length_corruption_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.fixture(root)
            (root / 'sample.bin').write_bytes(b'BAD')
            with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                evidence.verify(root)

    def test_missing_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.fixture(root)
            (root / 'sample.bin').unlink()
            with self.assertRaises(FileNotFoundError):
                evidence.verify(root)

    def test_escape_noncanonical_and_duplicate_names_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ('../outside', '/outside', 'C:/outside', './sample.bin', 'folder/../sample.bin', 'back\\slash'):
                with self.subTest(name=name):
                    config = self.fixture(root)
                    config['files'][0]['path'] = name
                    self.save(root, config)
                    with self.assertRaises(ValueError):
                        evidence.verify(root)
            config = self.fixture(root)
            config['files'].append(dict(config['files'][0]))
            self.save(root, config)
            with self.assertRaisesRegex(ValueError, 'Duplicate'):
                evidence.verify(root)

    def test_unexpected_file_is_rejected_but_runtime_files_are_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.fixture(root)
            for name in ('.git/config', '.venv-observer/runtime', '__pycache__/cached.pyc', 'observer/data/current.db', 'target/debug/binary'):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'runtime')
            self.assertEqual(evidence.verify(root)['public_files_verified'], 1)
            (root / 'private.bin').write_bytes(b'private')
            with self.assertRaisesRegex(ValueError, 'Unexpected public snapshot files'):
                evidence.verify(root)

    def test_omission_metadata_cannot_hide_published_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = self.fixture(root)
            config['omitted'][0]['path'] = 'sample.bin'
            self.save(root, config)
            with self.assertRaisesRegex(ValueError, 'published omitted-file'):
                evidence.verify(root)
            config = self.fixture(root)
            config['omitted'].append(dict(config['omitted'][0]))
            self.save(root, config)
            with self.assertRaisesRegex(ValueError, 'Duplicate'):
                evidence.verify(root)


if __name__ == '__main__':
    unittest.main()
