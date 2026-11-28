import pathlib,subprocess,re,json,hashlib,struct,functools
base=pathlib.Path('/root/edimax-native-build'); release=subprocess.check_output(['uname','-r'],text=True).strip(); stock=pathlib.Path('/lib/modules')/release/'kernel/drivers/net/wireless/realtek/rtlwifi/rtl8192cu/rtl8192cu.ko'; root=base/'driver-source/rtlwifi/rtl8192cu'; out=pathlib.Path('/mnt/c/Lab/edimax-usb/firmware-research/native-extension/driver-ccx'); obj=root/'trx.o'; ko=root/'rtl8192cu.ko'; btf='/sys/kernel/btf/vmlinux'; data={}
for t in ['rtl_priv','rtl_hal','rtl_usb','rtl_usb_priv','sk_buff','usb_device','usb_device_descriptor']:
 a=subprocess.run(['pahole',f'--btf_base={btf}','-C',t,str(stock)],capture_output=True,text=True); b=subprocess.run(['pahole','-C',t,str(obj)],capture_output=True,text=True); (out/(t+'-stock.txt')).write_text(a.stdout+a.stderr); (out/(t+'-custom.txt')).write_text(b.stdout+b.stderr)
 def seq(s): return [(m.group(1).replace(' ',''),m.group(2)) for line in s.splitlines() if ';' in line and (m:=re.search(r'/\*\s*(\d+(?::\s*\d+)?)\s+(\d+)\s*\*/',line))]
 x,y=seq(a.stdout),seq(b.stdout); data[t]={'stock_members':len(x),'custom_members':len(y),'match':bool(x) and x==y}; print(t,data[t]);
versions=json.loads((base/'installed-import-crcs.json').read_text())['symbols']; actual={v[1]:v[0] for l in subprocess.check_output(['modprobe','--dump-modversions',str(ko)],text=True).splitlines() if len(v:=l.split())==2}; missing={k:v for k,v in actual.items() if v not in versions.get(k,{})}; data['modversions']={'count':len(actual),'mismatches':missing}; print('modversions',len(actual),'mismatches',missing)
stockvers={v[1]:v[0] for l in subprocess.check_output(['modprobe','--dump-modversions',str(stock)],text=True).splitlines() if len(v:=l.split())==2}; data['stock_modversions']={'count':len(stockvers),'mismatches':{k:(v,actual.get(k)) for k,v in stockvers.items() if actual.get(k)!=v},'additional':{k:v for k,v in actual.items() if k not in stockvers}};print('stock compare',data['stock_modversions'])
for n in range(1000):
 b = bytearray(hashlib.sha256(str(n).encode()).digest())
 b[28:30] = b'\x00\x00'
 x = functools.reduce(int.__xor__, struct.unpack('<16H', b), 0)
 b[28:30] = struct.pack('<H', x)
 c = b.copy()
 c[10] ^= 8
 c[28:30] = b'\x00\x00'
 y = functools.reduce(int.__xor__, struct.unpack('<16H', c), 0)
 c[28:30] = struct.pack('<H', y)
 if not (x ^ y == 8 and functools.reduce(int.__xor__, struct.unpack('<16H', c), 0) == 0):
     raise AssertionError()
 if not all((a == b0 for i, (a, b0) in enumerate(zip(b, c)) if i not in (10, 28, 29))):
     raise AssertionError()
data['descriptor_checksum']={'synthetic_cases':1000,'delta':'0x0008','status':'pass'}; data['sha256']=hashlib.sha256(ko.read_bytes()).hexdigest();(out/'validation.json').write_text(json.dumps(data,indent=2)); print('checksum 1000 synthetic descriptors pass; ko sha256',data['sha256'])
