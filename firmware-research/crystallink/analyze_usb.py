"""Offline usbmon text analysis; never opens USB or changes source evidence.

Linux 1u format: https://docs.kernel.org/usb/usbmon.html
The exact tested mon_text.c uses (monotonic seconds & 0xfff), hence 4096s wrap.
Status on S records is not a completion status: -115 is normal submission.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import statistics

WRAP_US = 4096 * 1_000_000
CANCELLATIONS = {-2: 'ENOENT', -104: 'ECONNRESET', -108: 'ESHUTDOWN'}
ERROR_NAMES = {-32: 'EPIPE', -71: 'EPROTO', -84: 'EILSEQ', -110: 'ETIMEDOUT',
               -19: 'ENODEV', -75: 'EOVERFLOW', **CANCELLATIONS}


def parse_line(line):
    words = line.split()
    if len(words) < 6:
        raise ValueError('Short usbmon record')
    tag, stamp, event, pipe, status = words[:5]
    if event not in ('S', 'C', 'E'):
        raise ValueError('Unknown event type')
    match = re.fullmatch(r'([BCIZ][io]):(\d+):(\d+):(\d+)', pipe)
    if not match:
        raise ValueError('Expected usbmon 1u address')
    kind, bus, device, ep = match.groups()
    if kind.startswith('Z'):
        raise ValueError('Isochronous format is outside this analyzer scope')
    setup = None
    if event == 'S' and kind.startswith('C') and status == 's':
        if len(words) < 11:
            raise ValueError('Truncated SETUP record')
        setup = dict(zip(('request_type', 'request', 'value', 'index', 'length'),
                         (int(w, 16) for w in words[5:10])))
        length = int(words[10])
        status_value = None
    else:
        status_value = int(status.split(':')[0])
        length = int(words[5])
    prefix = b''
    if '=' in words:
        prefix = bytes.fromhex(''.join(words[words.index('=') + 1:]))[:24]
    return {'tag': tag, 'timestamp_us': int(stamp), 'event': event,
            'pipe': pipe, 'kind': kind, 'bus': int(bus), 'device': int(device),
            'endpoint_address': int(ep) | (0x80 if kind.endswith('i') else 0),
            'status': status_value, 'length': length, 'setup': setup, 'prefix': prefix}


def rx_descriptor(prefix, urb_length):
    """First CU RX descriptor only; exact rtl8192cu/trx.h DWORD0 definitions."""
    if len(prefix) < 24:
        return None
    word = int.from_bytes(prefix[:4], 'little')
    packet_length = word & 0x3fff
    driver_info_length = ((word >> 16) & 0xf) * 8
    shift = (word >> 24) & 3
    required = 24 + driver_info_length + shift + packet_length
    return {'packet_length': packet_length, 'driver_info_length': driver_info_length,
            'shift': shift, 'crc_flag': bool(word & (1 << 14)), 'icv_flag': bool(word & (1 << 15)),
            'layout_consistent': packet_length > 0 and required <= urb_length,
            'required_bytes_first_frame': required, 'urb_bytes': urb_length,
            'trailing_urb_bytes': urb_length - required}


def read_json(path):
    return json.loads(Path(path).read_text())


def numbered_lines(path):
    with path.open() as source:
        yield from enumerate(source, 1)


def trial_window(trial):
    if trial is None:
        return None
    result = read_json(trial / 'result.json')
    rows = [json.loads(line) for line in (trial / 'telemetry.jsonl').read_text().splitlines() if line]
    pairs = [(row['time'], row['monotonic_ns'] / 1e9) for row in rows]
    if not pairs:
        raise ValueError('No telemetry clock anchors')
    offsets = [epoch - mono for epoch, mono in pairs]
    offset = statistics.median(offsets)
    return {'start_seconds': result['measurement_started_epoch'] - offset,
            'end_seconds': result['measurement_finished_epoch'] - offset,
            'anchor_seconds': pairs[0][1], 'trial_completed': result['completed'],
            'epoch_minus_monotonic_seconds': offset,
            'anchor_offset_spread_seconds': max(offsets) - min(offsets),
            'method': 'Telemetry epoch/monotonic pairs; measurement boundaries mapped by median offset'}


def align_timestamp(stamp, anchor):
    """Nearest 4096-second cycle to an independently recorded monotonic anchor."""
    return stamp + round((anchor * 1e6 - stamp) / WRAP_US) * WRAP_US


def phase_at(seconds, window):
    if window is None:
        return 'unclassified_no_measurement_window'
    if seconds < window['start_seconds']:
        return 'before_measurement'
    if seconds > window['end_seconds']:
        return 'after_measurement'
    return 'measurement'


def error_class(status, phase, setup=None):
    if (status == -32 and setup and setup['request'] == 6 and
            setup['request_type'] == 0x81 and setup['value'] in (0x2100, 0x2200)):
        return 'HID_descriptor_probe_stall'
    if status in CANCELLATIONS and phase == 'after_measurement':
        return 'post_measurement_cancellation_status'
    if status in CANCELLATIONS:
        return 'cancellation_status_not_excluded'
    return 'transfer_error'


def capture_stats(before, after):
    if not before or not after or not before.exists() or not after.exists():
        return {'available': False, 'text_loss_verified_zero': False}
    def parse(path):
        values = path.read_text().split()
        if len(values) % 2:
            raise ValueError('Malformed usbmon statistics')
        return {values[i]: int(values[i + 1]) for i in range(0, len(values), 2)}
    a, b = parse(before), parse(after)
    delta = {key: b[key] - a[key] for key in ('events', 'text_lost') if key in a and key in b}
    return {'available': True, 'before': a, 'after': b, 'delta': delta,
            'counter_reset_detected': any(n < 0 for n in delta.values()),
            'text_loss_verified_zero': delta.get('text_lost') == 0,
            'scope': 'Bus-global text statistics; absence of loss is not hardware bus attestation'}


def kernel_delta(before, after, window):
    if not before or not after or not before.exists() or not after.exists():
        return {'available': False}
    a, b = before.read_text().splitlines(), after.read_text().splitlines()
    if b[:len(a)] == a:
        new, method = b[len(a):], 'complete_prefix'
    elif a and a[-1] in b:
        # Verify overlap, not merely one potentially repeated log message.
        index = len(b) - 1 - b[::-1].index(a[-1])
        overlap = min(len(a), index + 1)
        if a[-overlap:] != b[index + 1 - overlap:index + 1]:
            return {'available': True, 'aligned': False, 'reason': 'Nonmatching kernel log overlap'}
        new, method = b[index + 1:], 'matching_suffix_overlap'
    else:
        return {'available': True, 'aligned': False, 'reason': 'No reliable kernel log overlap'}
    interesting = []
    for line in new:
        if re.search(r'usb|vhci|rtl8192|wlu1', line, re.I) and re.search(
                r'error|fail|reset|disconnect|deauth|disassoc|timeout|timed out', line, re.I):
            match = re.match(r'^\[\s*(\d+\.\d+)\]', line)
            seconds = float(match[1]) if match else None
            phase = phase_at(seconds, window) if seconds is not None else 'unknown_timestamp'
            interesting.append({'line': line, 'monotonic_seconds': seconds, 'phase': phase})
    return {'available': True, 'aligned': True, 'method': method, 'new_lines': len(new),
            'diagnostic_lines': interesting,
            'scope': 'Kernel messages are diagnostics; deauthentication is not automatically a USB error'}


def radio_correlations(trial, window, kernel_after):
    """Correlate recorded timestamps without assigning a causal explanation."""
    if trial is None or window is None:
        return {'available': False}
    rows = [json.loads(line) for line in (trial / 'telemetry.jsonl').read_text().splitlines() if line]
    result = read_json(trial / 'result.json')
    replies = []
    pattern = re.compile(r'^\[([\d.]+)\].*?bytes from .*?icmp_seq=(\d+).*?time[=<]([\d.]+) ms')
    for line in (trial / 'ping.txt').read_text().splitlines():
        match = pattern.search(line)
        if match:
            replies.append({'epoch': float(match[1]), 'seq': int(match[2]), 'rtt_ms': float(match[3])})
    by_seq = {}
    for reply in replies:
        by_seq.setdefault(reply['seq'], reply)
    missing = [seq for seq in range(1, result['ping']['transmitted'] + 1) if seq not in by_seq]
    ranges = []
    for seq in missing:
        if ranges and seq == ranges[-1]['last_seq'] + 1:
            ranges[-1]['last_seq'] = seq
        else:
            ranges.append({'first_seq': seq, 'last_seq': seq})
    for entry in ranges:
        prior = by_seq.get(entry['first_seq'] - 1)
        following = by_seq.get(entry['last_seq'] + 1)
        entry.update({'missing_count': entry['last_seq'] - entry['first_seq'] + 1,
                      'preceding_reply': prior, 'following_reply': following,
                      'reply_bracket_seconds': following['epoch'] - prior['epoch'] if prior and following else None})
    samples = []
    counter_names = ('tx retries', 'tx failed', 'rx drop misc', 'beacon loss', 'tx packets', 'rx packets')
    counters = {name: [] for name in counter_names}
    for row in rows:
        status = row.get('status', {})
        match = re.search(r'^wpa_state=(.*)$', status.get('stdout', ''), re.M)
        state = match[1] if status.get('returncode') == 0 and match else 'UNAVAILABLE'
        samples.append({'epoch': row['time'], 'state': state})
        for name in counter_names:
            match = re.search(r'^\s*' + re.escape(name) + r':\s*(\d+)', row.get('station', {}).get('stdout', ''), re.M)
            if match:
                counters[name].append({'epoch': row['time'], 'value': int(match[1])})
    spans = []
    for index, sample in enumerate(samples):
        if sample['state'] != 'COMPLETED':
            if not spans or not spans[-1]['open']:
                spans.append({'first_noncompleted_sample': sample, 'last_noncompleted_sample': sample,
                              'previous_completed_sample': samples[index - 1] if index else None,
                              'next_completed_sample': None, 'open': True})
            else:
                spans[-1]['last_noncompleted_sample'] = sample
        elif spans and spans[-1]['open']:
            spans[-1]['next_completed_sample'] = sample
            spans[-1]['open'] = False
    for span in spans:
        span.pop('open')
    counter_summary = {}
    for name, values in counters.items():
        changes = [(a, b, b['value'] - a['value']) for a, b in zip(values, values[1:])]
        counter_summary[name] = {'samples': len(values), 'first': values[0] if values else None,
                                 'last': values[-1] if values else None,
                                 'sum_observed_nondecreasing_increments': sum(delta for _, _, delta in changes if delta >= 0),
                                 'decreases_or_resets': [{'before': a, 'after': b} for a, b, delta in changes if delta < 0]}
    deauth = []
    if kernel_after and kernel_after.exists():
        lines = kernel_after.read_text().splitlines()
        associated = []
        for line in lines:
            match = re.match(r'^\[\s*(\d+\.\d+)\] wlu1: associated$', line)
            if match:
                associated.append(float(match[1]))
        for line in lines:
            match = re.match(r'^\[\s*(\d+\.\d+)\] wlu1: (.*(?:deauthenticat|disassoc).*)$', line)
            if not match:
                continue
            seconds = float(match[1]);phase = phase_at(seconds, window)
            if phase != 'measurement':
                continue
            epoch = seconds + window['epoch_minus_monotonic_seconds']
            reason = re.search(r'Reason:\s*(\d+)', line)
            preceding = [r for r in replies if r['epoch'] <= epoch]
            following = [r for r in replies if r['epoch'] > epoch]
            next_assoc = next((t for t in associated if t > seconds), None)
            brackets = [entry for entry in ranges if entry['preceding_reply'] and entry['following_reply'] and
                        entry['preceding_reply']['epoch'] <= epoch <= entry['following_reply']['epoch']]
            deauth.append({'kernel_line': line, 'monotonic_seconds': seconds, 'mapped_epoch': epoch,
                           'seconds_after_measurement_start': seconds - window['start_seconds'],
                           'reason': int(reason[1]) if reason else None,
                           'local_choice': 'by local choice' in line,
                           'next_kernel_associated_seconds': next_assoc,
                           'until_next_kernel_associated_seconds': next_assoc - seconds if next_assoc else None,
                           'last_reply_before': max(preceding, key=lambda r: r['epoch']) if preceding else None,
                           'first_reply_after': min(following, key=lambda r: r['epoch']) if following else None,
                           'missing_sequence_ranges_bracketing_event': brackets})
    return {'available': True, 'recorded_replies': len(replies), 'distinct_reply_sequences': len(by_seq),
            'missing_sequence_count': len(missing), 'missing_sequence_ranges': ranges,
            'noncompleted_sample_spans': spans, 'sample_state_counts': dict(Counter(s['state'] for s in samples)),
            'station_counter_observations': counter_summary, 'measurement_deauthentication_events': deauth,
            'limits': ['Reply timestamps bound gaps; individual missing request transmission times were not captured',
                       'Two-second telemetry can miss short disconnections; kernel events supplement it',
                       'Counter decreases indicate resets/wrap/reassociation; positive increments are observations, not a complete loss count',
                       'rtl8192cu reported TX ACK/retry counters are not reliable proof of RF delivery',
                       'Correlation with AP low-ack deauthentication does not identify its underlying cause',
                       'USB/IP, mailbox polling, filesystem tracing, scheduling and RF conditions remain possible confounders']}


def analyze(path, bus=1, device=2, window=None):
    endpoints = defaultdict(lambda: {'submissions': 0, 'completions': 0, 'submission_errors': 0,
                                    'successful_completion_bytes': 0, 'completion_statuses': Counter(),
                                    'phase_completion_statuses': defaultdict(Counter)})
    control = Counter()
    pending = {}
    negatives = []
    malformed = []
    orphan_completions = overwritten = ignored = records = 0
    first = last = None
    duration_wraps = 0
    previous_raw = None
    rx_counts = Counter()
    rx_phase = defaultdict(Counter)
    rcr_observations = []
    for number, line in numbered_lines(path):
        if not line.strip():
            continue
        try:
            row = parse_line(line)
        except (ValueError, IndexError) as exc:
            malformed.append({'line': number, 'error': str(exc)})
            continue
        if row['bus'] != bus or row['device'] != device:
            ignored += 1
            continue
        raw_stamp = row['timestamp_us']
        if previous_raw is not None and raw_stamp < previous_raw - WRAP_US / 2:
            duration_wraps += 1
        previous_raw = raw_stamp
        if window:
            stamp = align_timestamp(raw_stamp, window['anchor_seconds'])
        else:
            stamp = raw_stamp + duration_wraps * WRAP_US
        first = stamp if first is None else first
        last = stamp
        phase = phase_at(stamp / 1e6, window)
        records += 1
        key = row['pipe']
        state = endpoints[key]
        event = row['event']
        if event == 'S':
            state['submissions'] += 1
            if row['tag'] in pending:
                overwritten += 1
            pending[row['tag']] = row
            setup = row['setup']
            if setup:
                if setup['request_type'] in (0xc0, 0x40) and setup['request'] == 5 and setup['index'] == 0:
                    control['realtek_register_read' if setup['request_type'] == 0xc0 else 'realtek_register_write'] += 1
                elif setup['request'] == 6 and setup['request_type'] & 0x60 == 0:
                    control[f"standard_get_descriptor_type_{setup['value'] >> 8:02x}"] += 1
                else:
                    control[f"type_{setup['request_type']:02x}_request_{setup['request']:02x}"] += 1
            continue
        submit = pending.pop(row['tag'], None)
        if submit is None:
            orphan_completions += 1
        if event == 'C':
            state['completions'] += 1
            state['completion_statuses'][str(row['status'])] += 1
            state['phase_completion_statuses'][phase][str(row['status'])] += 1
            if row['status'] == 0:
                state['successful_completion_bytes'] += row['length']
        else:
            state['submission_errors'] += 1
        if event == 'C' and row['status'] == 0 and submit and submit['pipe'] == row['pipe']:
            setup = submit['setup']
            if (setup and setup['request'] == 5 and setup['request_type'] in (0xc0, 0x40) and
                    setup['value'] == 0x0608 and setup['index'] == 0 and setup['length'] == 4):
                payload = row['prefix'] if setup['request_type'] == 0xc0 else submit['prefix']
                if len(payload) >= 4:
                    value = int.from_bytes(payload[:4], 'little')
                    rcr_observations.append({'line': number, 'timestamp_us': raw_stamp, 'phase': phase,
                                             'access': 'read' if setup['request_type'] == 0xc0 else 'write',
                                             'value_hex': f'{value:08x}', 'accept_crc_error_bit8': bool(value & (1 << 8)),
                                             'accept_icv_error_bit9': bool(value & (1 << 9))})
        if event == 'C' and row['kind'] == 'Bi' and row['endpoint_address'] == 0x81 and row['status'] == 0:
            rx_counts['successful_bulk81_completions'] += 1
            rx = rx_descriptor(row['prefix'], row['length'])
            if rx is None:
                rx_counts['missing_24_byte_prefix'] += 1
            else:
                rx_counts['first_descriptor_decoded'] += 1
                if not rx['layout_consistent']:
                    rx_counts['inconsistent_first_frame_length'] += 1
                else:
                    for count in (rx_counts, rx_phase[phase]):
                        count['layout_consistent_first_descriptors'] += 1
                        count['crc_flag_set'] += int(rx['crc_flag'])
                        count['icv_flag_set'] += int(rx['icv_flag'])
                        count['crc_and_icv_set'] += int(rx['crc_flag'] and rx['icv_flag'])
                        count['neither_flag_set'] += int(not rx['crc_flag'] and not rx['icv_flag'])
                        count['trailing_urb_bytes_present'] += int(rx['trailing_urb_bytes'] > 0)
        if row['status'] is not None and row['status'] < 0:
            setup = submit['setup'] if submit else None
            negatives.append({'line': number, 'timestamp_us': raw_stamp,
                              'monotonic_seconds': stamp / 1e6 if window else None,
                              'event': event, 'pipe': key, 'status': row['status'],
                              'errno': ERROR_NAMES.get(row['status'], 'unmapped'), 'phase': phase,
                              'classification': error_class(row['status'], phase, setup),
                              'setup': setup})
    measurement_errors = [x for x in negatives if x['phase'] == 'measurement']
    return {'analysis_schema_version': 1,
            'analyzer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'file': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'bus': bus, 'device_address': device, 'identity_source': 'Caller selection; usbmon alone does not carry VID/PID on every record',
            'records': records, 'ignored_other_device_records': ignored, 'malformed_records': malformed,
            'capture_duration_seconds': (last - first) / 1e6 if first is not None else None,
            'timestamp_wraps': duration_wraps, 'endpoints': dict(endpoints),
            'control_submissions': dict(control), 'negative_completions_or_submission_errors': negatives,
            'negative_status_counts': dict(Counter(str(x['status']) for x in negatives)),
            'measurement_negative_status_count': len(measurement_errors) if window else None,
            'unmatched_completions_or_errors': orphan_completions,
            'submission_tags_reused_before_completion': overwritten,
            'pending_at_capture_end': len(pending),
            'receive_configuration_observations': rcr_observations,
            'rx_first_descriptor': {'counts': dict(rx_counts),
                                    'by_phase': {k: dict(v) for k, v in rx_phase.items()},
                                    'source': 'Exact WSL kernel rtl8192cu/trx.h:71-100; usb.h RTL_RX_DESC_SIZE=24; usb.c noagg path',
                                    'scope': 'Successful bulk81 URB first descriptor only, length-consistency checked; no frame payload retained',
                                    'limits': ['CRC flag means hardware reported a receive FCS error; it is not a USB CRC failure',
                                               'ICV is the descriptor integrity-check flag; it does not identify authentication root cause',
                                               'No AP, destination, gateway or ping identity is inferred from truncated payload',
                                               'Counts omit missing capture records, earlier hardware drops and any later aggregate frames',
                                               'Counts are not total radio frame loss or a direct measure of ping loss']},
            'window': window,
            'limitations': ['usbmon observes HCD requests/completions, not an external electrical bus analyzer',
                            'Unmatched records may result from capture boundaries; they are not automatically USB errors',
                            'Payloads may be truncated to 32 bytes; lengths are URB metadata, not captured-payload lengths',
                            'Successful USB completion does not prove over-the-air Wi-Fi delivery',
                            'Post-measurement cancellation statuses are separated, not silently discarded',
                            'No observed interrupt URB does not prove the descriptor endpoint is unusable']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('usbmon', type=Path)
    parser.add_argument('--trial', type=Path, help='Completed trial directory with result.json and telemetry.jsonl')
    parser.add_argument('--bus', type=int, default=1)
    parser.add_argument('--device', type=int, default=2)
    parser.add_argument('--stats-before', type=Path)
    parser.add_argument('--stats-after', type=Path)
    parser.add_argument('--kernel-before', type=Path)
    parser.add_argument('--kernel-after', type=Path)
    parser.add_argument('--output', type=Path, help='New JSON output file; never overwrites existing evidence')
    args = parser.parse_args()
    window = trial_window(args.trial)
    result = analyze(args.usbmon, args.bus, args.device, window)
    if args.trial:
        prefix = args.trial.parent / args.trial.name
        args.stats_before = args.stats_before or Path(str(prefix) + '-usbmon-before.txt')
        args.stats_after = args.stats_after or Path(str(prefix) + '-usbmon-after.txt')
        args.kernel_before = args.kernel_before or Path(str(prefix) + '-kernel-before.log')
        args.kernel_after = args.kernel_after or Path(str(prefix) + '-kernel-after.log')
    result['capture_statistics'] = capture_stats(args.stats_before, args.stats_after)
    result['kernel'] = kernel_delta(args.kernel_before, args.kernel_after, window)
    result['radio_correlations'] = radio_correlations(args.trial, window, args.kernel_after)
    serialized = json.dumps(result, indent=2) + '\n'
    if args.output:
        with args.output.open('x') as target:
            target.write(serialized)
        print(json.dumps({'output': str(args.output), 'records': result['records'],
                          'negative_status_counts': result['negative_status_counts'],
                          'measurement_negative_status_count': result['measurement_negative_status_count'],
                          'capture_statistics': result['capture_statistics']}))
    else:
        print(serialized, end='')
    return int(bool(result['malformed_records']))


if __name__ == '__main__':
    raise SystemExit(main())
