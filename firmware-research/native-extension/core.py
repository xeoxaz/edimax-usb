"""Pure builder for versioned RTL8192CU firmware research images."""
import hashlib
import struct

ORIGINAL_SHA256 = 'c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286'
CODE_BASE, HEADER, APPEND_BASE, LIMIT = 0x4000, 32, 0x7ede, 0x4000

def digest(data):
    return hashlib.sha256(data).hexdigest()

def xor16(data):
    if len(data) % 2: raise ValueError('odd payload length')
    value = 0
    for (word,) in struct.iter_unpack('<H', data): value ^= word
    return value

def parse_ihex(text):
    code, done = {}, False
    for line in text.splitlines():
        if not line.startswith(':') or done: raise ValueError('invalid Intel HEX record')
        try: b = bytes.fromhex(line[1:])
        except ValueError as exc: raise ValueError('invalid hex') from exc
        if len(b) < 5 or len(b) != b[0]+5 or sum(b)%256: raise ValueError('bad Intel HEX checksum/length')
        addr = b[1]*256+b[2]
        if b[3] == 1:
            if b[0] or addr: raise ValueError('bad EOF')
            done = True
        elif b[3] == 0:
            for i, value in enumerate(b[4:-1]):
                if addr+i in code: raise ValueError('overlapping HEX records')
                code[addr+i] = value
        else: raise ValueError('unsupported Intel HEX record')
    if not done or not code or min(code) != APPEND_BASE or sorted(code) != list(range(min(code),max(code)+1)):
        raise ValueError('missing EOF or noncontiguous appendix')
    return bytes(code[a] for a in sorted(code))

def build(original, patches, addon, profile):
    if digest(original) != ORIGINAL_SHA256: raise ValueError('wrong original SHA256')
    if len(original) != 16126 or original[:2] != bytes.fromhex('c188') or struct.unpack_from('<H',original,12)[0] != len(original)-HEADER or xor16(original[HEADER:]):
        raise ValueError('invalid original header or checksum')
    if not addon: raise ValueError('empty appendix')
    data = bytearray(original); used = set(); changes = []
    for addr, before, after in patches:
        if not before or len(before)!=len(after): raise ValueError('invalid patch size')
        offset = HEADER + addr - CODE_BASE
        if offset < HEADER or offset + len(before) > len(original)-2: raise ValueError('patch outside original code')
        positions = set(range(offset,offset+len(before)))
        if used & positions: raise ValueError('overlapping patches')
        if original[offset:offset+len(before)] != before: raise ValueError('original patch bytes mismatch')
        used |= positions; data[offset:offset+len(before)] = after
        changes.append({'code_address':f'0x{addr:04x}','file_offset':f'0x{offset:x}','original':before.hex(),'replacement':after.hex()})
    data.extend(addon)
    pad = (len(data)-HEADER)%2
    if pad: data.append(0)
    data.extend(b'\0\0')
    if len(data)>LIMIT: raise ValueError('image exceeds driver limit')
    struct.pack_into('<H',data,12,len(data)-HEADER)
    checksum=xor16(data[HEADER:]); struct.pack_into('<H',data,len(data)-2,checksum)
    if xor16(data[HEADER:]): raise ValueError('checksum build failed')
    manifest={'profile':profile,'original_sha256':digest(original),'image_sha256':digest(data),'image_bytes':len(data),'patches':changes,
              'header_ramcodesize':{'file_offset':'0xc','original':original[12:14].hex(),'replacement':data[12:14].hex()},
              'append':{'code_address':f'0x{APPEND_BASE:04x}','file_offset':hex(len(original)),'code_bytes':len(addon),'padding_bytes':pad,'sha256':digest(addon)},
              'checksum':{'file_offset':hex(len(data)-2),'little_endian':data[-2:].hex(),'xor16':0},'hardware_approved':False}
    return bytes(data), manifest
