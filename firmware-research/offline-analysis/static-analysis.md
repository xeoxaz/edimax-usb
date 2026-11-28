# Offline firmware analysis

Payload base 0x4000 is a working hypothesis; addresses are inferred, not verified on hardware.

## rtl8192cufw.bin
- SHA-256: `6327de71c544c27fe909d509a3d5605d46b94c102a3c27700f812b95cbe74254`
- Header identifier 0x88c1; version 63.0; payload 15982 bytes; header RAM size 15982 bytes.
- Payload XOR of little-endian 16-bit words including final word: 0x0000.
- First bytes: `02 73 eb 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 02 59 96 00 00`
- At payload offset 0: 8051 `LJMP 0x73eb` (conditional on 8051 decoding).
- File last 16-bit word: `0x82d3`; presumed checksum word, unverified on hardware.

## rtl8192cufw_A.bin
- SHA-256: `32846065b017c8b1d2d448e8c0ea2f5e741424809be49f2c6a6261339cd0b0cf`
- Header identifier 0x88c1; version 88.2; payload 16094 bytes; header RAM size 16094 bytes.
- Payload XOR of little-endian 16-bit words including final word: 0x0000.
- First bytes: `02 46 30 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 02 60 f2 00 00`
- At payload offset 0: 8051 `LJMP 0x4630` (conditional on 8051 decoding).
- File last 16-bit word: `0x98fb`; presumed checksum word, unverified on hardware.

## rtl8192cufw_B.bin
- SHA-256: `479e5e6732b0e07cfcab4cc190b8c30465c0b7f8c0ed22d742bedd4412cbcf2a`
- Header identifier 0x88c2; version 88.2; payload 16064 bytes; header RAM size 16064 bytes.
- Payload XOR of little-endian 16-bit words including final word: 0x0000.
- First bytes: `02 46 30 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 02 60 f3 00 00`
- At payload offset 0: 8051 `LJMP 0x4630` (conditional on 8051 decoding).
- File last 16-bit word: `0xd3dc`; presumed checksum word, unverified on hardware.

## rtl8192cufw_TMSC.bin
- SHA-256: `c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286`
- Header identifier 0x88c1; version 88.2; payload 16094 bytes; header RAM size 16094 bytes.
- Payload XOR of little-endian 16-bit words including final word: 0x0000.
- First bytes: `02 46 30 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 02 60 f2 00 00`
- At payload offset 0: 8051 `LJMP 0x4630` (conditional on 8051 decoding).
- File last 16-bit word: `0x0092`; presumed checksum word, unverified on hardware.
