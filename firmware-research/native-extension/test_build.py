import hashlib, json, unittest
from pathlib import Path
from core import build, parse_ihex, xor16

r=Path(__file__).resolve().parent; root=r.parent
orig=(root/'backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin').read_bytes()
hook=(0x5136,bytes.fromhex('24c69001c4f07450a3f0'),bytes.fromhex('027ede00000000000000'))
disable=(0x5f33,bytes.fromhex('d310'),bytes.fromhex('e422'))

class BuilderTests(unittest.TestCase):
    def test_legacy_regression(self):
        expected={'mailbox':'c6c9b98270387c1fa0326470698148d3adb7c9a8f8f64d48dd2300205bd216e7','mailbox_vm':'3365a7ffff149a879fbf26fab5c477d4e9a30bf3c27d3d0dd7a27af8c6791e8f'}
        for name,sha in expected.items():
            with self.subTest(name=name):
                addon=parse_ihex((root/'live-experiments'/f'{name}.ihx').read_text())
                image,m=build(orig,[hook,disable],addon,name)
                self.assertEqual(hashlib.sha256(image).hexdigest(),sha)
                # Full patched images are withheld; the historical SHA-256 above remains the regression oracle.
                self.assertEqual(xor16(image[32:]),0)
                self.assertEqual(m['append']['file_offset'],hex(len(orig)))
    def test_bad_original(self):
        bad=bytearray(orig);bad[100]^=1
        with self.assertRaisesRegex(ValueError,'SHA256'):build(bad,[hook],b'\x22','bad')
    def test_native_descriptor_preserves_stock_sender(self):
        d=json.loads((r/'firmware/build-descriptor.json').read_text())
        patches=[(int(x['code_address'],0),bytes.fromhex(x['from']),bytes.fromhex(x['to'])) for x in d['patches']]
        image,m=build(orig,patches,parse_ihex((r/'firmware/native.ihx').read_text()),'native')
        offset=32+0x5f33-0x4000
        self.assertEqual(image[offset:offset+2],orig[offset:offset+2])
        self.assertLessEqual(len(image),0x4000)
        self.assertEqual(m['append']['code_address'],'0x7ede')
    def test_wrong_original_bytes(self):
        with self.assertRaisesRegex(ValueError,'mismatch'):build(orig,[(0x5137,b'\0',b'\x96')],b'\x22','bad')
    def test_overlap_rejected(self):
        with self.assertRaisesRegex(ValueError,'overlapping'):build(orig,[hook,(0x5137,b'\xc6',b'\x96')],b'\x22','bad')
    def test_bounds(self):
        with self.assertRaisesRegex(ValueError,'outside'):build(orig,[(0x3fff,b'\0',b'\x01')],b'\x22','bad')
        with self.assertRaisesRegex(ValueError,'exceeds'):build(orig,[hook],b'\0'*260,'bad')
    def test_ihex_invalid(self):
        for text in (':017EDE002200\n:00000001FF\n',':00000001FF\n',':017EDE002281\n'):
            with self.subTest(text=text), self.assertRaises(ValueError):parse_ihex(text)
if __name__=='__main__':unittest.main()
