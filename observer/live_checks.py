"""Explicit read-only Windows checks; excluded from ordinary test discovery.

Run: python observer/live_checks.py -v
These checks enumerate the target adapter and register OS notifications. They
do not configure networking or send device commands. An absent adapter is a
valid observation, not a test failure.
"""
import sys
import unittest


@unittest.skipUnless(sys.platform == 'win32', 'Windows telemetry required')
class LiveChecks(unittest.TestCase):
    def test_device_enumeration(self):
        from telemetry import native_devices

        result = native_devices()
        self.assertIsInstance(result['device_count'], int)
        self.assertGreaterEqual(result['device_count'], 0)
        self.assertEqual(result['device_count'], len(result['device_ids']))

    def test_subscription_registration_and_cleanup(self):
        from notifications import Notifications

        notifier = Notifications(lambda *args: None)
        try:
            status = notifier.start()
            self.assertEqual(status.get('device'), 'registered', status)
            self.assertEqual(status.get('network'), 'registered', status)
        finally:
            notifier.close()
        self.assertFalse(notifier.device_handle)
        self.assertFalse(notifier.wlan_handle)


if __name__ == '__main__':
    unittest.main()
