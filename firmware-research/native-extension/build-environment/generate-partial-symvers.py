import json,subprocess,pathlib
base=pathlib.Path('/root/edimax-native-build'); d=json.load(open(base/'installed-import-crcs.json'))['symbols']; obj=base/'compile-probe/edimax_h2c.o'; lines=subprocess.check_output(['nm','-u',str(obj)],text=True).splitlines(); syms=[l.split()[-1] for l in lines if l.split()[-1]!='__this_module']+['module_layout']; out=[]
for sym in syms:
    versions = d.get(sym, {})
    if not len(versions) == 1:
        raise AssertionError((sym, versions))
    crc = next(iter(versions))
    owner = {'rtl92c_fill_h2c_cmd': 'drivers/net/wireless/realtek/rtlwifi/rtl8192c/rtl8192c-common', 'wiphy_to_ieee80211_hw': 'net/mac80211/mac80211'}.get(sym, 'vmlinux')
    kind = 'EXPORT_SYMBOL_GPL' if sym in ['debugfs_create_dir', 'debugfs_create_file_full', 'debugfs_remove'] else 'EXPORT_SYMBOL'
    out.append(f'{crc}\t{sym}\t{owner}\t{kind}\t')
(base/'partial-runtime-imports.symvers').write_text('\n'.join(out)+'\n'); print('Generated',len(out),'entries, all CRCs from installed exact-release module imports; owner/namespace assumptions require review.')
