"""Offline final transport analysis of six completed alternating trials.

Creates new *-transport-final.json files and transport-summary.json. Never
overwrites existing evidence and never opens USB.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    root = args.directory.resolve()
    analyzer = Path(__file__).with_name('analyze_usb.py')
    trials = [root / f"trial-{n}-{'stock' if n % 2 else 'patched'}" for n in range(1, 7)]
    output = root / 'transport-summary.json'
    if output.exists():
        raise FileExistsError(output)
    for trial in trials:
        result = json.loads((trial/'result.json').read_text())
        if not (result['completed'] and result['cleanup']['passed']):
            raise AssertionError(trial)
        if not result['ping']['transmitted'] == 600:
            raise AssertionError(trial)
        for suffix in ('-usbmon.txt', '-usbmon-before.txt', '-usbmon-after.txt',
                       '-kernel-before.log', '-kernel-after.log'):
            if not Path(str(trial) + suffix).is_file():
                raise AssertionError(str(trial) + suffix)
        if not not Path(str(trial) + '-transport-final.json').exists():
            raise AssertionError(trial)
    summaries = []
    for trial in trials:
        final = Path(str(trial) + '-transport-final.json')
        subprocess.run([sys.executable, str(analyzer), str(trial) + '-usbmon.txt',
                        '--trial', str(trial), '--output', str(final)], check=True)
        data = json.loads(final.read_text()); result = json.loads((trial/'result.json').read_text())
        if not data['analyzer_sha256'] == digest(analyzer):
            raise AssertionError()
        if not data['sha256'] == digest(Path(str(trial) + '-usbmon.txt')):
            raise AssertionError()
        if not not data['malformed_records']:
            raise AssertionError()
        radio = data['radio_correlations']
        if not radio['distinct_reply_sequences'] == result['ping']['received']:
            raise AssertionError(trial)
        gaps = sorted((x for x in radio['missing_sequence_ranges'] if x['reply_bracket_seconds'] is not None),
                      key=lambda x: x['reply_bracket_seconds'], reverse=True)
        summaries.append({'trial': trial.name, 'profile': result['profile'], 'ping': result['ping'],
                          'signal': result['signal'], 'native_events': result['native_events'],
                          'sequence_gaps': result['sequence_gaps'],
                          'captured_usb_records': data['records'],
                          'captured_negative_status_counts': data['negative_status_counts'],
                          'captured_measurement_negative_status_count': data['measurement_negative_status_count'],
                          'text_lost_delta': data['capture_statistics']['delta']['text_lost'],
                          'rx_first_descriptor_measurement': data['rx_first_descriptor']['by_phase'].get('measurement', {}),
                          'rcr_observations': data['receive_configuration_observations'],
                          'deauthentication_events': radio['measurement_deauthentication_events'],
                          'sampled_wpa_states': radio['sample_state_counts'],
                          'longest_missing_sequence_reply_brackets': gaps[:3],
                          'analysis_file': final.name, 'analysis_sha256': digest(final)})
    report = {'analysis_schema_version': 1, 'analyzer_sha256': digest(analyzer),
              'orchestrator_sha256': digest(Path(__file__)), 'trials': summaries,
              'total_text_lost': sum(x['text_lost_delta'] for x in summaries),
              'limits': ['No negative captured USB status is not proof of no USB error when text records were lost',
                         'Hardware RX CRC flags are first-descriptor observations, not USB CRCs or identified gateway packets',
                         'AP low-ack deauthentication follows or overlaps loss; the underlying cause is not isolated',
                         'The workload has mailbox polling but no custom program execution, unlike the historical mixed test',
                         'Sequential RF conditions and direct /mnt/c trace-writing overhead remain confounders']}
    with output.open('x') as file:
        file.write(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'summary': str(output), 'trials': len(summaries), 'total_text_lost': report['total_text_lost']}))


if __name__ == '__main__':
    main()
