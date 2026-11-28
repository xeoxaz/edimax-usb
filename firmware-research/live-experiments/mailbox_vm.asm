.module mailbox
.area HOME (ABS,CODE)
.org 0x7ede
entry:
 ; Distinct runtime heartbeat makes stock restoration independently observable.
 add a,#0x96
 mov dptr,#0x01c4
 movx @dptr,a
 mov a,#0x50
 inc dptr
 movx @dptr,a
 push 0xd0
 push 0xf0
 mov dptr,#0x01af
 movx a,@dptr
 jnz nonzero
 mov dptr,#0x01a0
 mov a,#0xd5
 movx @dptr,a
 mov dptr,#0x01af
 mov a,#0xfd
 movx @dptr,a
 ljmp finish
nonzero:
 cjne a,#0xfe,no_request
 sjmp request
no_request:
 ljmp finish
request:
 mov dptr,#0x01a0
 movx a,@dptr
 cjne a,#0xd5,badframe
 lcall checksum
 jnz badframe
 mov dptr,#0x01a7
 movx a,@dptr
 mov b,a
 dec dpl
 movx a,@dptr
 cjne a,#3,notwrite
 mov a,b
 cjne a,#4,badframe
 mov dptr,#0x01a2
copyout:
 movx a,@dptr
 xrl dpl,#8
 movx @dptr,a
 xrl dpl,#8
 inc dptr
 mov a,dpl
 cjne a,#0xa6,copyout
 sjmp success
notwrite:
 mov a,b
 jnz badframe
 movx a,@dptr
 cjne a,#5,notclear
 mov dptr,#0x01aa
clearloop:
 clr a
 movx @dptr,a
 inc dptr
 mov a,dpl
 cjne a,#0xae,clearloop
 sjmp success
notclear:
 cjne a,#2,notinfo
 mov dptr,#0x01a2
 mov a,#2
 movx @dptr,a
 inc dptr
 mov a,#4
 movx @dptr,a
 inc dptr
 mov a,#88
 movx @dptr,a
 inc dptr
 mov a,#2
 movx @dptr,a
 sjmp success
notinfo:
 cjne a,#1,notping
 sjmp readout
notping:
 cjne a,#4,checkrun
readout:
 mov dptr,#0x01aa
copyin:
 movx a,@dptr
 xrl dpl,#8
 movx @dptr,a
 xrl dpl,#8
 inc dptr
 mov a,dpl
 cjne a,#0xae,copyin
 sjmp success
badframe:
 mov a,#1
 sjmp respond
unsupported:
 mov a,#2
 sjmp respond
success:
 clr a
respond:
 mov dptr,#0x01a8
 movx @dptr,a
 dec dpl
 mov a,#4
 movx @dptr,a
 mov dptr,#0x01a9
 clr a
 movx @dptr,a
 lcall checksum
 mov dptr,#0x01a9
 movx @dptr,a
 mov dptr,#0x01af
 mov a,#0xff
 movx @dptr,a
finishjump:
finish:
 pop 0xf0
 pop 0xd0
 mov dptr,#0x01c5
 mov a,#0x50
 ljmp 0x5140
checksum:
 mov dptr,#0x01a0
 mov b,#0xa7
sumloop:
 movx a,@dptr
 xrl a,b
 mov b,a
 inc dptr
 mov a,dpl
 cjne a,#0xaa,sumloop
 mov a,b
 ret


; Offline-only bounded interpreter: opcode 1 = add two immediate bytes.
checkrun:
 cjne a,#6,unsupported
 mov dptr,#0x01aa
 movx a,@dptr
 cjne a,#1,unsupported
 inc dptr
 movx a,@dptr
 mov b,a
 inc dptr
 movx a,@dptr
 add a,b
 mov dptr,#0x01a2
 movx @dptr,a
 sjmp success
