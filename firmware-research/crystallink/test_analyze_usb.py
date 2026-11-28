import tempfile
import unittest
from pathlib import Path
import json

from analyze_usb import analyze, align_timestamp, error_class, parse_line, phase_at, radio_correlations, rx_descriptor, WRAP_US


class UsbmonTests(unittest.TestCase):
    def test_setup_fields(self):
        r = parse_line('abc 123 S Ci:1:002:0 s c0 05 0080 0000 0004 4 <')
        self.assertEqual(r['setup'], {'request_type': 192, 'request': 5, 'value': 128, 'index': 0, 'length': 4})
        self.assertIsNone(r['status'])

    def test_interrupt_interval_status(self):
        r = parse_line('abc 123 C Ii:1:002:4 -32:1 0')
        self.assertEqual((r['status'], r['endpoint_address']), (-32, 132))

    def test_rx_first_descriptor_crc_and_length(self):
        prefix = bytes.fromhex('df400484') + bytes(20)
        r = rx_descriptor(prefix, 279)
        self.assertEqual((r['packet_length'], r['driver_info_length'], r['shift']), (223, 32, 0))
        self.assertTrue(r['crc_flag'])
        self.assertFalse(r['icv_flag'])
        self.assertTrue(r['layout_consistent'])
        self.assertEqual(r['trailing_urb_bytes'], 0)
        self.assertFalse(rx_descriptor(prefix, 278)['layout_consistent'])
        self.assertIsNone(rx_descriptor(prefix[:23], 279))

    def test_submission_minus115_is_not_error_and_truncation_is_ok(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / 'trace.txt'
            p.write_text('abc 100 S Bo:1:002:2 -115 512 = 00112233\nabc 200 C Bo:1:002:2 0 512 >\n')
            result = analyze(p)
        self.assertEqual(result['negative_status_counts'], {})
        self.assertEqual(result['endpoints']['Bo:1:002:2']['successful_completion_bytes'], 512)

    def test_hid_stall_matches_completed_setup(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / 'trace.txt'
            p.write_text('abc 100 S Ci:1:002:0 s 81 06 2200 0000 00ff 255 <\nabc 200 C Ci:1:002:0 -32 0\n')
            result = analyze(p)
        self.assertEqual(result['negative_completions_or_submission_errors'][0]['classification'], 'HID_descriptor_probe_stall')

    def test_cancellations_excluded_only_after_verified_window(self):
        self.assertEqual(error_class(-2, 'measurement'), 'cancellation_status_not_excluded')
        self.assertEqual(error_class(-2, 'after_measurement'), 'post_measurement_cancellation_status')
        self.assertEqual(error_class(-71, 'after_measurement'), 'transfer_error')

    def test_4096_second_wrap_and_boundaries(self):
        self.assertEqual(align_timestamp(100, 4096.5), WRAP_US + 100)
        window = {'start_seconds': 1, 'end_seconds': 2}
        self.assertEqual(phase_at(1.5, window), 'measurement')
        self.assertEqual(phase_at(2.1, window), 'after_measurement')

    def test_incomplete_capture_not_asserted_transport_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / 'trace.txt'
            p.write_text('abc 100 C Bi:1:002:1 0 10 = 0000\ndef 200 S Bi:1:002:1 -115 512 <\n')
            result = analyze(p)
        self.assertEqual(result['unmatched_completions_or_errors'], 1)
        self.assertEqual(result['pending_at_capture_end'], 1)
        self.assertEqual(result['negative_status_counts'], {})

    def test_radio_gap_correlations_do_not_assign_cause_or_lose_reset(self):
        with tempfile.TemporaryDirectory() as folder:
            r = Path(folder)
            (r/'result.json').write_text(json.dumps({'ping': {'transmitted': 4}}))
            (r/'ping.txt').write_text('[101.0] 64 bytes from 192.0.2.1: icmp_seq=1 ttl=64 time=2.0 ms\n'
                                      '[104.0] 64 bytes from 192.0.2.1: icmp_seq=4 ttl=64 time=3.0 ms\n')
            rows = [{'time': 101, 'status': {'returncode': 0, 'stdout': 'wpa_state=COMPLETED\n'},
                     'station': {'stdout': 'tx retries: 5\n'}},
                    {'time': 103, 'status': {'returncode': 0, 'stdout': 'wpa_state=DISCONNECTED\n'},
                     'station': {'stdout': 'tx retries: 0\n'}},
                    {'time': 105, 'status': {'returncode': 0, 'stdout': 'wpa_state=COMPLETED\n'},
                     'station': {'stdout': 'tx retries: 2\n'}}]
            (r/'telemetry.jsonl').write_text('\n'.join(json.dumps(x) for x in rows))
            kernel = r/'kernel.log'
            kernel.write_text('[ 2.0] wlu1: deauthenticated from aa (Reason: 34=DISASSOC_LOW_ACK)\n'
                              '[ 3.0] wlu1: associated\n')
            result = radio_correlations(r, {'start_seconds': 1, 'end_seconds': 5,
                                            'epoch_minus_monotonic_seconds': 100}, kernel)
        self.assertEqual(result['missing_sequence_count'], 2)
        self.assertEqual(result['measurement_deauthentication_events'][0]['reason'], 34)
        self.assertEqual(result['measurement_deauthentication_events'][0]['until_next_kernel_associated_seconds'], 1)
        self.assertEqual(len(result['measurement_deauthentication_events'][0]['missing_sequence_ranges_bracketing_event']), 1)
        self.assertEqual(result['station_counter_observations']['tx retries']['sum_observed_nondecreasing_increments'], 2)
        self.assertEqual(len(result['station_counter_observations']['tx retries']['decreases_or_resets']), 1)
        self.assertEqual(result['noncompleted_sample_spans'][0]['next_completed_sample']['epoch'], 105)


if __name__ == '__main__':
    unittest.main()
