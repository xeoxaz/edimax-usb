import pty,subprocess,os,select,time
p='/mnt/c/Lab/edimax-usb/firmware-research/native-extension/firmware/SIM_ONLY_native_combined.ihex';a,b=pty.openpty();q=subprocess.Popen(['s51','-q','-c','-','-p','READYXYZ',p],stdin=b,stdout=b,stderr=b);os.close(b)
def read(t=3):
 d=b'';deadline=time.monotonic()+t
 while b'READYXYZ' not in d:
  r,_,_=select.select([a],[],[],max(0,deadline-time.monotonic()))
  if not r:break
  d+=os.read(a,16384)
 return d.decode(errors='replace')
def cmd(c):os.write(a,(c+'\n').encode());print('>',c,read())
read()
for c in ['set memory sfr 0x81 0xc3','set memory iram 0xc2 0x40 0x51','set memory iram 1 0xd2 0x8a 0x01 0 0 0 0x7e','set memory xram 0x01cc 1','set memory xram 0x8b51 0','set memory xram 0x01d0 0xfe 0x03 0x04 0xb3','set memory xram 0x0088 0x01 0x12','set memory xram 0x8b53 0','set memory xram 0x1af 0','run 0x5559 0x565f','dump xram 0x1a0 0x1af','dump xram 0x8ad1 0x8ad6']:
 cmd(c)
q.terminate();q.wait();os.close(a)
