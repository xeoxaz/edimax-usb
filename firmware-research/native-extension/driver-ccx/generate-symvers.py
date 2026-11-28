import json,subprocess,pathlib,re
base=pathlib.Path('/root/edimax-native-build'); release=subprocess.check_output(['uname','-r'],text=True).strip(); root=pathlib.Path('/lib/modules')/release; table=json.loads((base/'installed-import-crcs.json').read_text())['symbols']; obj=base/'driver-source/rtlwifi/rtl8192cu/rtl8192cu.o'; imports=[x.split()[-1] for x in subprocess.check_output(['nm','-u',str(obj)],text=True).splitlines() if x.split()[-1]!='__this_module']+['module_layout']; providers={}
for name in ['rtlwifi.ko','rtl8192c-common.ko','rtl_usb.ko','usbcore.ko','mac80211.ko']:
 paths = list(root.rglob(name))
 if not len(paths) == 1:
     raise AssertionError((name, paths))
 proc = subprocess.check_output(['readelf', '-rW', str(paths[0])], text=True)
 section = ''
 for line in proc.splitlines():
  if line.startswith('Relocation section '): section=line.split("'")[1]
  elif section in ('.rela__ksymtab','.rela__ksymtab_gpl'):
   parts=line.split()
   if len(parts)>4 and parts[4] in imports:
    sym = parts[4]
    entry = (str(paths[0].relative_to(root)).removesuffix('.ko'), 'EXPORT_SYMBOL_GPL' if section.endswith('_gpl') else 'EXPORT_SYMBOL')
    if not (sym not in providers or providers[sym] == entry):
        raise AssertionError()
    providers[sym] = entry
out=[]; sources={}
for sym in imports:
 variants = table.get(sym, {})
 if not len(variants) == 1:
     raise AssertionError((sym, variants))
 crc = next(iter(variants))
 owner, kind = providers.get(sym, ('vmlinux', 'EXPORT_SYMBOL_GPL'))
 out.append(f'{crc}\t{sym}\t{owner}\t{kind}\t')
 sources[sym] = {'crc': crc, 'provider': owner, 'class': kind, 'sample_importer': variants[crc][0]}
(base/'ccx-runtime-imports.symvers').write_text('\n'.join(out)+'\n'); pathlib.Path('/mnt/c/Lab/edimax-usb/firmware-research/native-extension/driver-ccx/ccx-imports.json').write_text(json.dumps(sources,indent=2)); print(len(out),'CRC entries',len(providers),'identified modular providers; vmlinux classified GPL conservatively; namespaces unverified')
