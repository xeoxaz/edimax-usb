"""Negative integrity checks use temporary fixtures, never historical evidence."""
import hashlib
import io
import warnings
import zipfile
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import verify_evidence as evidence


class EvidenceTests(unittest.TestCase):
    def test_rejects_corruption_in_normal_and_optimized_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'tools').mkdir()
            manifest = {'files': [{'path': 'sample.bin', 'bytes': 3,
                                   'sha256': evidence.digest(b'YES')}]}
            raw = json.dumps(manifest).encode()
            (root / 'manifest.json').write_bytes(raw)
            (root / 'sample.bin').write_bytes(b'BAD')
            config = {'baseline_commit': '0' * 40, 'sources': {},
                      'manifests': {'manifest.json': evidence.digest(raw)}}
            (root / 'tools/source-upgrades.json').write_text(json.dumps(config))
            for flags in ([], ['-O'], ['-OO']):
                with self.subTest(flags=flags):
                    result = subprocess.run([sys.executable, '-B', *flags,
                                             str(ROOT / 'tools/verify_evidence.py'), '--root', str(root)],
                                            capture_output=True, text=True, timeout=10)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('SHA-256 mismatch: sample.bin', result.stderr)
                    self.assertNotIn('"passed": true', result.stdout)

    def test_rejects_escape_and_binary_source_overrides(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ('../outside', str(root.parent / 'outside'), 'line\nbreak', 'back\\slash'):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    evidence.confined(root, name)
            with self.assertRaisesRegex(ValueError, 'Only source'):
                evidence.original_sources(root, '0' * 40, {'firmware.bin': {}})

    def test_original_source_must_match_baseline_git_blob(self):
        data = b'original source'
        output = b'0' * 40 + b' blob ' + str(len(data)).encode() + b'\n' + data + b'\n'
        result = subprocess.CompletedProcess([], 0, stdout=output)
        with tempfile.TemporaryDirectory() as folder, patch.object(evidence.subprocess, 'run', return_value=result):
            root = Path(folder)
            evidence.original_sources(root, '1' * 40, {'client.py': {'original_sha256': evidence.digest(data)}})
            with self.assertRaisesRegex(ValueError, 'baseline:client.py'):
                evidence.original_sources(root, '1' * 40, {'client.py': {'original_sha256': '0' * 64}})

    def archive_fixture(self, root, entries):
        stream = io.BytesIO()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', UserWarning)
            with zipfile.ZipFile(stream, 'w') as archive:
                for name, data in entries:
                    archive.writestr(name, data)
        data = stream.getvalue()
        (root / 'retired.zip').write_bytes(data)
        return {'retired_archives': [{'path': 'retired.zip', 'prefix': 'retired-controller/',
                                      'sha256': evidence.digest(data)}]}

    def test_retired_archive_reads_only_explicit_prefix(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = self.archive_fixture(root, [('retired-controller/report.bin', b'original')])
            read = evidence.evidence_reader(root, config)
            self.assertEqual(read('retired-controller/report.bin'), b'original')
            with self.assertRaisesRegex(ValueError, 'Missing retired evidence'):
                read('retired-controller/missing.bin')
            with self.assertRaises(FileNotFoundError):
                read('active/missing.bin')
            (root / 'active.bin').write_bytes(b'active')
            self.assertEqual(read('active.bin'), b'active')

    def test_retired_archive_corruption_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = self.archive_fixture(root, [('retired-controller/report.bin', b'original')])
            with (root / 'retired.zip').open('ab') as archive:
                archive.write(b'corruption')
            with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch: retired.zip'):
                evidence.evidence_reader(root, config)

    def test_retired_archive_rejects_duplicate_and_escaped_members(self):
        bad_entries = [
            [('retired-controller/a', b'one'), ('retired-controller/a', b'two')],
            [('active/a', b'wrong scope')],
            [('../outside', b'escape')],
            [('retired-controller/../active', b'noncanonical')],
        ]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for entries in bad_entries:
                with self.subTest(entries=entries):
                    config = self.archive_fixture(root, entries)
                    with self.assertRaises(ValueError):
                        evidence.evidence_reader(root, config)

    def test_length_and_hash_are_both_checked(self):
        evidence.check_bytes(b'abc', hashlib.sha256(b'abc').hexdigest(), 'fixture', 3)
        with self.assertRaisesRegex(ValueError, 'Length mismatch'):
            evidence.check_bytes(b'abc', evidence.digest(b'abc'), 'fixture', 4)


if __name__ == '__main__':
    unittest.main()
