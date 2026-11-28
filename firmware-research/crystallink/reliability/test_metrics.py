import unittest
from metrics import ping_metrics,signal_metrics,summarize_trials

class MetricsTests(unittest.TestCase):
    def test_received(self):
        x=ping_metrics('600 packets transmitted, 550 received, 8.33333% packet loss, time 120000ms\nrtt min/avg/max/mdev = 2.1/11.113/77.5/6.2 ms')
        self.assertEqual(x['received'],550);self.assertAlmostEqual(x['loss_percent'],100*50/600)
        self.assertEqual(x['rtt_ms']['mean'],11.113)
    def test_zero_received(self):
        self.assertIsNone(ping_metrics('600 packets transmitted, 0 received, 100% packet loss, time 120000ms')['rtt_ms'])
    def test_missing_summary(self):
        with self.assertRaises(ValueError):ping_metrics('PING gateway')
    def test_signal(self):
        self.assertEqual(signal_metrics([{'station':{'stdout':'\tsignal: -54 [-54] dBm\n'}},{'station':{'stdout':'\tsignal: -60 dBm'}}])['median_dbm'],-57)
    def test_alternating_conditions(self):
        condition={'count':600,'interval_seconds':.2,'telemetry_seconds':2,'settle_seconds':5,'collector':'original NativeClient','custom_commands':False,'gateway':'192.0.2.2'}
        trials=[{'profile':p,'condition':condition.copy(),'ping':{'transmitted':600,'received':600,'loss_percent':0},'cleanup':{'passed':True},'completed':True} for p in ['stock','patched']*3]
        self.assertEqual(summarize_trials(trials)['profiles']['stock']['received'],1800)
        trials[1]['condition']['custom_commands']=True
        with self.assertRaises(ValueError):summarize_trials(trials)
    def test_complete_ping_but_failed_trial_rejected(self):
        condition={'count':600,'interval_seconds':.2,'telemetry_seconds':2,'settle_seconds':5,'collector':'original NativeClient','custom_commands':False,'gateway':'192.0.2.2'}
        trials=[{'profile':p,'condition':condition.copy(),'ping':{'transmitted':600,'received':600,'loss_percent':0},'cleanup':{'passed':True},'completed':True} for p in ['stock','patched']*3]
        trials[4]['completed']=False
        with self.assertRaises(ValueError):summarize_trials(trials)
        trials[4]['completed']=True;trials[4]['error']={'type':'RuntimeError'}
        with self.assertRaises(ValueError):summarize_trials(trials)
    def test_order_rejected(self):
        with self.assertRaises(ValueError):summarize_trials([])

if __name__=='__main__':unittest.main()
