"""Create or repair the observer environment before launching the application."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / 'observer' / 'requirements.lock'
ENVIRONMENT = ROOT / '.venv-observer'
PROBE = '''
import importlib.metadata, json, sys
expected = json.loads(sys.argv[1])
for name, version in expected.items():
    if importlib.metadata.version(name) != version:
        raise RuntimeError('Dependency version mismatch: ' + name)
from textual.app import App
from rich.text import Text
'''


def locked_versions(path):
    versions = {}
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        match = re.fullmatch(r'([A-Za-z0-9_.-]+)==([A-Za-z0-9_.+!-]+)', line)
        if not match:
            raise ValueError(f'Expected an exact package pin in {path.name}: {line}')
        name, version = match.groups()
        normalized = re.sub(r'[-_.]+', '-', name).lower()
        if normalized in versions:
            raise ValueError(f'Duplicate package pin: {name}')
        versions[normalized] = version
    if not versions or 'textual' not in versions:
        raise ValueError('The dependency lock must include textual')
    return versions


def environment_python(environment):
    return environment / ('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')


def healthy(python, versions):
    if not python.is_file():
        return False
    try:
        result = subprocess.run(
            [str(python), '-I', '-c', PROBE, json.dumps(versions)],
            capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def prepare(environment=ENVIRONMENT, lock=LOCK, *, repair=False):
    versions = locked_versions(lock)
    python = environment_python(environment)
    if not python.is_file():
        subprocess.run([sys.executable, '-m', 'venv', str(environment)], check=True)
    if repair or not healthy(python, versions):
        # An interrupted venv creation can leave Python present but pip absent.
        # ensurepip uses the interpreter's bundled wheels and needs no network.
        subprocess.run([str(python), '-m', 'ensurepip', '--upgrade'], check=True)
        command = [str(python), '-m', 'pip', '--disable-pip-version-check',
                   'install', '--require-virtualenv', '--no-input', '-r', str(lock)]
        if repair:
            command.append('--force-reinstall')
        # No success marker is written: the next launch checks the actual
        # environment again, including after interrupted or failed installs.
        subprocess.run(command, check=True)
        subprocess.run([str(python), '-m', 'pip', 'check'], check=True)
        if not healthy(python, versions):
            raise RuntimeError('Dependency installation completed but the observer import check failed')
    return python


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--setup-only', action='store_true', help='prepare dependencies without opening the observer')
    parser.add_argument('--repair', action='store_true', help='reinstall every locked dependency')
    args = parser.parse_args(argv)
    try:
        python = prepare(repair=args.repair)
        if args.setup_only:
            print('Observer environment is ready.')
            return 0
        return subprocess.run([str(python), str(ROOT / 'observer' / 'app.py')], cwd=ROOT).returncode
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f'Observer setup failed: {exc}\nRerun launch.bat to retry, or launch.bat --repair to reinstall dependencies.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
