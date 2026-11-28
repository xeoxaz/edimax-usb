"""Revalidate historical experiment artifacts without changing them."""
from pathlib import Path
from contextlib import redirect_stdout
import io,json,runpy,unittest

root=Path(__file__).resolve().parent
suite=unittest.defaultTestLoader.discover(str(root),pattern='test_build.py')
if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful(): raise SystemExit(1)
target=root.parent/'live-experiments'/'verified-evidence.json'
original=Path.write_text
def read_only(self, content, *args, **kwargs):
    if self == target: return len(content)
    raise RuntimeError(f'unexpected write: {self}')
Path.write_text=read_only
output=io.StringIO()
try:
    with redirect_stdout(output): runpy.run_path(str(target.parent/'verify_evidence.py'),run_name='__main__')
finally:
    Path.write_text=original
records=json.loads(output.getvalue())
v2=next(item for item in records if item['experiment']=='hardware-02')
if not (v2['transactions'] == 536 and v2['usb_capture_complete'] and v2['stock_restoration_verified']):
    raise AssertionError()
if not (v2['usb_out_frames_matched'] == 536 and v2['host_writes_to_storage'] == 0):
    raise AssertionError()
if not (v2['unexpected_mailbox_writes'] == 0 and v2['firmware_download_writes_during_session'] == 0):
    raise AssertionError()
if not (v2['dynamic_program_execution'] and len(v2['program_results']) == 5):
    raise AssertionError()
print('PASS: 536 historical transactions, complete USB trace, restoration checks, 5 interpreter results; evidence not rewritten')
