"""Run explicit offline suites without USB access or network changes.

Windows runs portable firmware tests and the Windows observer. Linux-only
transport tests run with --platform linux in Linux/WSL. From Windows, --platform
all also runs the Linux suite through WSL. Historical evidence generators are
excluded from all test discovery.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def python_for(platform):
    suffix = 'Scripts/python.exe' if platform == 'windows' else 'bin/python'
    candidate = ROOT / '.venv-observer' / suffix
    return str(candidate) if candidate.is_file() else sys.executable


def commands(platform, python):
    checks = []
    if platform == 'windows':
        checks.append(('Observer tests', ROOT, [python, '-B', '-m', 'unittest',
                                               'discover', '-s', 'observer', '-v']))
        portable = (
            ('native-extension', ('test_build',)),
            ('unified-extension', ('test_programs', 'test_edimax_program')),
            ('crystallink/reliability', ('test_metrics',)),
            ('crystallink', ('test_analyze_usb',)),
        )
        for folder, modules in portable:
            checks.append((folder + ' portable tests', ROOT / 'firmware-research' / folder,
                           [python, '-B', '-m', 'unittest', *modules, '-v']))
    else:
        # These explicit directories contain simulated-transport unit tests.
        # Never discover live-experiments or native-extension/firmware: their
        # historical simulator scripts can overwrite recorded evidence.
        for folder in ('native-extension', 'unified-extension',
                       'crystallink/reliability', 'crystallink'):
            checks.append((folder + ' offline tests', ROOT,
                           [python, '-B', '-m', 'unittest', 'discover', '-s',
                            'firmware-research/' + folder, '-v']))
    checks.extend([
        ('Regression tests', ROOT, [python, '-B', '-m', 'unittest', 'discover',
                                   '-s', 'tests', '-p', 'test_*.py', '-v']),
        ('Evidence integrity', ROOT, [python, '-B', 'tools/verify_evidence.py']),
    ])
    return checks


def run_checks(checks):
    failed = []
    for label, directory, command in checks:
        print('Running ' + label, flush=True)
        try:
            result = subprocess.run(command, cwd=directory,
                env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'), timeout=300)
            if result.returncode:
                failed.append(f'{label} (exit {result.returncode})')
        except (OSError, subprocess.TimeoutExpired) as error:
            failed.append(f'{label}: {error}')
    if failed:
        print('Failed checks: ' + '; '.join(failed), file=sys.stderr)
        return 1
    print('All selected offline checks passed.')
    return 0


def main(argv=None):
    native = 'windows' if sys.platform == 'win32' else 'linux'
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform', choices=('windows', 'linux', 'all'), default=native)
    args = parser.parse_args(argv)
    if native == 'linux' and args.platform != 'linux':
        parser.error('Run the Windows or combined matrix from Windows.')
    selected = []
    if args.platform in (native, 'all'):
        selected.extend(commands(native, python_for(native)))
    if native == 'windows' and args.platform in ('linux', 'all'):
        selected.append(('Linux offline suite through WSL', ROOT,
                         ['wsl', '--exec', 'python3', '-B', 'tools/verify.py',
                          '--platform', 'linux']))
    return run_checks(selected)


if __name__ == '__main__':
    raise SystemExit(main())
