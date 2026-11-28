"""Verify the public snapshot or a local original evidence checkout, read-only."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def confined(root, name):
    if not isinstance(name, str) or '\\' in name or '\n' in name or '\r' in name:
        raise ValueError(f'Invalid inventory path: {name!r}')
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()) or Path(name).is_absolute():
        raise ValueError(f'Inventory path escapes its root: {name!r}')
    return path


def check_bytes(data, expected, label, size=None):
    if size is not None and len(data) != size:
        raise ValueError(f'Length mismatch: {label}')
    if digest(data) != expected:
        raise ValueError(f'SHA-256 mismatch: {label}')


def original_sources(root, revision, sources):
    """Read original blobs in one Git process, without checking out or executing."""
    if not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise ValueError('Expected a full immutable baseline commit ID')
    names = sorted(sources)
    for name in names:
        path = confined(root, name)
        if path.suffix not in ('.py', '.sh', '.md'):
            raise ValueError(f'Only source/documentation upgrades are permitted: {name}')
    if not names:
        return
    requests = ''.join(f'{revision}:{name}\n' for name in names).encode()
    process = subprocess.run(['git', 'cat-file', '--batch'], cwd=root, input=requests,
                             capture_output=True, check=True, timeout=60)
    stream = io.BytesIO(process.stdout)
    for name in names:
        header = stream.readline().split()
        if len(header) != 3 or header[1] != b'blob':
            raise ValueError(f'Baseline source unavailable: {name}')
        data = stream.read(int(header[2]))
        if stream.read(1) != b'\n':
            raise ValueError('Truncated Git blob response')
        check_bytes(data, sources[name]['original_sha256'], f'baseline:{name}')


def evidence_reader(root, upgrades):
    """Read active evidence or an explicitly retired, hash-verified archive."""
    root = Path(root).resolve()
    archives = []
    for entry in upgrades.get('retired_archives', []):
        prefix = entry['prefix']
        if not isinstance(prefix, str) or not prefix.endswith('/') or prefix == '/':
            raise ValueError('Retired archive requires a confined directory prefix')
        if confined(root, prefix).relative_to(root).as_posix() + '/' != prefix:
            raise ValueError('Noncanonical retired archive prefix')
        if any(prefix.startswith(old) or old.startswith(prefix) for old, _ in archives):
            raise ValueError('Overlapping retired archive prefixes')
        archive_path = confined(root, entry['path'])
        data = archive_path.read_bytes()
        check_bytes(data, entry['sha256'], entry['path'])
        members = {}
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                for info in archive.infolist():
                    name = info.filename
                    if confined(root, name).relative_to(root).as_posix() != name:
                        raise ValueError(f'Noncanonical retired archive member: {name}')
                    if not name.startswith(prefix) or info.is_dir():
                        raise ValueError(f'Unexpected retired archive member: {name}')
                    if name in members:
                        raise ValueError(f'Duplicate retired archive member: {name}')
                    members[name] = archive.read(info)
        except zipfile.BadZipFile as exc:
            raise ValueError('Invalid retired archive') from exc
        archives.append((prefix, members))

    def read(name):
        confined(root, name)
        for prefix, members in archives:
            if name.startswith(prefix):
                if name not in members:
                    raise ValueError(f'Missing retired evidence: {name}')
                return members[name]
        return confined(root, name).read_bytes()

    return read


def publication_path(root, name):
    """Require portable, canonical paths within the public snapshot."""
    if not isinstance(name, str) or not name or ':' in name:
        raise ValueError(f'Invalid publication path: {name!r}')
    path = confined(root, name)
    if path.relative_to(root).as_posix() != name or path.is_symlink():
        raise ValueError(f'Noncanonical publication path: {name}')
    return path


def ignored_runtime_path(relative):
    parts = relative.parts
    return (parts[0] in ('.git', 'target', 'out', '.pytest_cache', '.ruff_cache')
            or parts[0].startswith('.venv')
            or '__pycache__' in parts
            or parts[:2] == ('observer', 'data'))


def publication_entry(root, entry):
    if not isinstance(entry, dict):
        raise ValueError('Invalid publication entry')
    name = entry['path']
    path = publication_path(root, name)
    if name == 'publication-files.json' or ignored_runtime_path(Path(name)):
        raise ValueError(f'Forbidden inventory entry: {name}')
    if not isinstance(entry['sha256'], str) or not re.fullmatch(r'[0-9a-f]{64}', entry['sha256']):
        raise ValueError(f'Invalid publication SHA-256: {name}')
    if type(entry['bytes']) is not int or entry['bytes'] < 0:
        raise ValueError(f'Invalid publication byte count: {name}')
    original = entry.get('original_sha256')
    if original is not None and (not isinstance(original, str) or not re.fullmatch(r'[0-9a-f]{64}', original)):
        raise ValueError(f'Invalid original SHA-256: {name}')
    if 'transformation' in entry and (not isinstance(entry['transformation'], str) or not entry['transformation'].strip()):
        raise ValueError(f'Invalid publication transformation: {name}')
    return name, path


def verify_publication(root):
    """Check published bytes, without claiming checks of withheld raw evidence."""
    manifest = json.loads((root / 'publication-files.json').read_text(encoding='utf8'))
    scope = manifest['scope']
    if not isinstance(scope, str) or not scope.strip():
        raise ValueError('Public snapshot requires an explicit verification scope')
    files = manifest['files']
    omitted = manifest.get('omitted', [])
    if not isinstance(files, list) or not files or not isinstance(omitted, list):
        raise ValueError('Public snapshot requires files and an omitted-file list')
    seen = set()
    folded = set()
    sanitized = 0
    for entry in files:
        name, path = publication_entry(root, entry)
        if name.casefold() in folded:
            raise ValueError(f'Duplicate publication entry: {name}')
        seen.add(name)
        folded.add(name.casefold())
        check_bytes(path.read_bytes(), entry['sha256'], name, entry['bytes'])
        if entry.get('original_sha256') not in (None, entry['sha256']) or entry.get('transformation'):
            sanitized += 1
    omitted_seen = set()
    for entry in omitted:
        # Omitted records identify retained local evidence; they are not checked
        # against public bytes and cannot be reported as verified artifacts.
        if not isinstance(entry, dict):
            raise ValueError('Invalid omitted-file record')
        name = entry['path']
        publication_path(root, name)
        original = entry['original_sha256']
        if not isinstance(original, str) or not re.fullmatch(r'[0-9a-f]{64}', original):
            raise ValueError(f'Invalid omitted-file SHA-256: {name}')
        if type(entry['bytes']) is not int or entry['bytes'] < 0:
            raise ValueError(f'Invalid omitted-file byte count: {name}')
        if not isinstance(entry['reason'], str) or not entry['reason'].strip():
            raise ValueError(f'Omitted evidence requires a reason: {name}')
        key = name.casefold()
        if key in folded or key in omitted_seen:
            raise ValueError(f'Duplicate or published omitted-file record: {name}')
        omitted_seen.add(key)
    actual = set()
    # Prune only known runtime directories. All other files must be inventoried.
    for directory, folders, filenames in os.walk(root):
        relative_dir = Path(directory).relative_to(root)
        folders[:] = [name for name in folders
                      if not ignored_runtime_path(relative_dir / name)]
        for folder in folders:
            publication_path(root, (relative_dir / folder).as_posix())
        for filename in filenames:
            relative = relative_dir / filename
            name = relative.as_posix()
            if name == 'publication-files.json' or ignored_runtime_path(relative):
                continue
            publication_path(root, name)
            actual.add(name)
    extra = actual - seen
    if extra:
        raise ValueError('Unexpected public snapshot files: ' + ', '.join(sorted(extra)))
    return {'verification_scope': scope, 'public_files_verified': len(seen),
            'sanitized_public_files': sanitized, 'omitted_original_files': len(omitted),
            'original_raw_artifact_verification': 'not performed by public snapshot check'}


def verify(root=ROOT):
    root = Path(root).resolve()
    if (root / 'publication-files.json').is_file():
        return verify_publication(root)
    upgrades = json.loads((root / 'tools/source-upgrades.json').read_text(encoding='utf8'))
    sources = upgrades['sources']
    read = evidence_reader(root, upgrades)
    original_sources(root, upgrades['baseline_commit'], sources)
    for name, change in sources.items():
        check_bytes(read(name), change['current_sha256'], name)

    artifacts = 0
    revised = 0
    for manifest_name, expected_hash in upgrades['manifests'].items():
        manifest = confined(root, manifest_name)
        data = manifest.read_bytes()
        check_bytes(data, expected_hash, manifest_name)
        seen = set()
        for entry in json.loads(data)['files']:
            path = confined(manifest.parent, entry['path'])
            name = path.relative_to(root).as_posix()
            if name in seen:
                raise ValueError(f'Duplicate inventory entry: {name}')
            seen.add(name)
            change = sources.get(name)
            if change:
                if change['original_sha256'] != entry['sha256']:
                    raise ValueError(f'Upgrade does not match recorded source: {name}')
                revised += 1
            else:
                check_bytes(read(name), entry['sha256'], name, entry['bytes'])
            artifacts += 1

    archive = root / 'firmware-research/backups/2026-11-02-windows-baseline'
    data = (archive / 'SHA256.csv').read_bytes()
    check_bytes(data, upgrades['recovery_manifest_sha256'], 'recovery inventory')
    rows = list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
    if len(rows) != 17:
        raise ValueError('Expected all 17 recovery files')
    for row in rows:
        suffix = row['Path'].replace('\\', '/').split('/backups/2026-11-02-windows-baseline/', 1)[1]
        check_bytes(confined(archive, suffix).read_bytes(), row['Hash'].lower(), suffix)
    return {'recorded_artifacts': artifacts, 'upgraded_sources_in_inventories': revised,
            'unchanged_artifacts': artifacts - revised, 'recovery_files': len(rows),
            'versioned_sources': len(sources), 'baseline_commit': upgrades['baseline_commit']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        result = verify(args.root)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        parser.exit(1, f'Evidence verification failed: {exc}\n')
    print(json.dumps({'passed': True, **result}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
