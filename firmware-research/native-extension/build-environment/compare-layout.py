import pathlib,subprocess,re,json
out=pathlib.Path('/mnt/c/Lab/edimax-usb/firmware-research/native-extension/build-environment/layout-evidence'); out.mkdir(exist_ok=True)
obj='/mnt/c/Lab/edimax-usb/firmware-research/native-extension/driver/edimax_h2c.o'; btf='/sys/kernel/btf/vmlinux'; rel=subprocess.check_output(['uname','-r'],text=True).strip(); usb=f'/lib/modules/{rel}/kernel/drivers/usb/core/usbcore.ko'
types={'net_device':['state','ieee80211_ptr'],'wireless_dev':['wiphy'],'wiphy':['dev'],'device':['parent','type','driver'],'device_type':['name'],'device_driver':['name'],'usb_interface':['dev'],'usb_device':['dev','descriptor'],'usb_device_descriptor':['idVendor','idProduct','bcdDevice']}
report=[]
for typ,fields in types.items():
  orig=usb if typ.startswith('usb_') else btf
  cmd=(['pahole',f'--btf_base={btf}','-C',typ,orig] if orig==usb else ['pahole','-C',typ,orig]); a=subprocess.run(cmd,text=True,capture_output=True); b=subprocess.run(['pahole','-C',typ,obj],text=True,capture_output=True); (out/f'{typ}-runtime.txt').write_text(a.stdout+a.stderr); (out/f'{typ}-object.txt').write_text(b.stdout+b.stderr)
  for name in fields:
    def extract(text):
      found=[]
      for line in text.splitlines():
       m=re.search(r'\b'+re.escape(name)+r'\b.*?/\*\s*(\d+)\s+(\d+)\s*\*/',line)
       if m: found.append((int(m[1]),int(m[2]),line.strip()))
      return found
    av=extract(a.stdout); bv=extract(b.stdout); match=len(av)==len(bv)==1 and av[0][:2]==bv[0][:2]; report.append({'type':typ,'field':name,'runtime':av,'compiled':bv,'match':match})
(out/'comparison.json').write_text(json.dumps(report,indent=2));
for x in report: print(x['type']+'.'+x['field'], 'MATCH' if x['match'] else 'UNVERIFIED',x['runtime'][:1],x['compiled'][:1])

