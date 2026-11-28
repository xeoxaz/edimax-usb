"""Offline verification of the stock-gated mixed repeat; no hardware access."""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--check', action='store_true', help='Verify an existing summary without rewriting it')
    args = parser.parse_args()
    run = args.directory.resolve()
    lab = Path(__file__).resolve().parent
    failure = json.loads((run/'stock-association/failure.json').read_text())
    expected = 'Stock baseline below 98% gateway delivery; refusing a firmware comparison'
    if not failure == {'error': expected, 'type': 'RuntimeError'}:
        raise AssertionError()
    ping = json.loads((run/'stock-association/mixed-ping-summary.json').read_text())
    if not ping == {'sent': 600, 'received': 410, 'profile': 'stock'}:
        raise AssertionError()
    if not '600 packets transmitted, 410 received' in (run / 'stock-association/ping.txt').read_text():
        raise AssertionError()
    if not (run / 'experiment-exit-code.txt').read_text().strip() == '1':
        raise AssertionError()
    if not not (run / 'experimental-status.jsonl').exists():
        raise AssertionError()
    if not not (run / 'native-association').exists():
        raise AssertionError()
    statuses = {}
    for name in ('stock-status.jsonl', 'restored-status.jsonl'):
        rows = [json.loads(line) for line in (run/name).read_text().splitlines()]
        if not (rows[0]['checksum_bit'] and rows[0]['init_ready_bit']):
            raise AssertionError()
        counts = rows[-1]['counts']
        if not (counts.get('c650', 0) > 0 and counts.get('c750', 0) > 0):
            raise AssertionError()
        if not (not counts.get('9650', 0) and (not counts.get('9750', 0))):
            raise AssertionError()
        statuses[name] = {'status': rows[0], 'counts': counts, 'sha256': sha(run/name)}
    protocol = run/'stock-association/protocol'
    for name in ('events.jsonl', 'transactions.jsonl', 'attempts.jsonl'):
        if not (protocol / name).stat().st_size == 0:
            raise AssertionError()
    if not (run / 'stock-association/programs.jsonl').stat().st_size == 0:
        raise AssertionError()
    derivation = json.loads((run/'source-derivation.json').read_text())
    if not sha(lab / 'reliability/run_mixed_repeat.sh') == derivation['derivative_sha256']:
        raise AssertionError()
    for entry in derivation['source_files']:
        if not sha(lab.parent / entry['path']) == entry['sha256']:
            raise AssertionError(entry['path'])
    script = (lab/'reliability/run_mixed_repeat.sh').read_text()
    if not script.index('exercise_association.py" stock') < script.index('insmod "$native/driver/edimax_h2c.ko"'):
        raise AssertionError()
    if not script.index('exercise_association.py" stock') < script.index('load_image "$candidate"'):
        raise AssertionError()
    if not 'set -euo pipefail' in script:
        raise AssertionError()
    if not 'Stock restoration verified; helper unloaded' in (run / 'run.log').read_text():
        raise AssertionError()
    analysis = json.loads((run/'transport-analysis.json').read_text())
    if not analysis['sha256'] == sha(run / 'usbmon.txt'):
        raise AssertionError()
    if not analysis['analyzer_sha256'] == sha(lab / 'analyze_usb.py'):
        raise AssertionError()
    if not (not analysis['malformed_records'] and analysis['window'] is None):
        raise AssertionError()
    if not analysis['capture_statistics']['delta']['text_lost'] == 0:
        raise AssertionError()
    if not analysis['negative_status_counts'] == {'-2': 15}:
        raise AssertionError()
    report = {'verification_passed': True, 'experiment_passed': False,
              'ping_sent': 600, 'ping_received': 410, 'loss_percent': 100*190/600,
              'failed_gate': expected, 'experiment_exit_code': 1,
              'custom_image_stage_reached': False, 'helper_load_stage_reached': False,
              'stage_evidence': 'Verified harness aborts on failed stock command before helper insertion and candidate load; no experimental status or native association directory exists',
              'loaded_manifest_interpretation': 'Planned candidate metadata copied before stock test, not evidence that the candidate was loaded',
              'native_events_recorded': 0, 'custom_events_recorded': 0, 'programs_executed': 0,
              'stock_and_recovery': statuses, 'source_hashes_verified': len(derivation['source_files']),
              'capture_statistics': analysis['capture_statistics'],
              'negative_captured_usb_statuses': analysis['negative_status_counts'],
              'rx_first_descriptor_full_capture': analysis['rx_first_descriptor']['counts'],
              'scope': 'Whole capture includes stock initialization, failed stock test and restoration; no measurement window reconstructed',
              'limits': ['15 ENOENT bulk-IN cancellation statuses are retained, not reported as measurement failures',
                         'CRC counts cover the entire lifecycle, not just ping measurement; no packet/AP identity inferred',
                         'Zero capture text loss does not make usbmon an electrical USB analyzer',
                         'This failed stock gate provides no new patched-versus-stock mixed comparison']}
    if args.check:
        if not json.loads((run / 'failure-summary.json').read_text()) == report:
            raise AssertionError()
    else:
        with (run/'failure-summary.json').open('x') as file:
            file.write(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'verification_passed': True, 'experiment_passed': False, 'loss_percent': report['loss_percent'],
                      'custom_image_stage_reached': False, 'stock_restored': True}))


if __name__ == '__main__':
    main()
