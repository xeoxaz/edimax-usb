.module unified_v1
.area HOME (ABS,CODE)
.org 0x7ede
entry:
 mov dptr,#0x8ad1
 movx a,@dptr
 anl a,#0x7f
 cjne a,#0x7e,chain_near
 sjmp custom
chain_near:
 ljmp 0x5551
custom:
 ; An unextended request cannot contain the required five-byte envelope.
 movx a,@dptr
 cjne a,#0xfe,chain_near
 ; Delegate mailbox arbitration to the stock bounded sender.
 mov dptr,#0x8ad2
 movx a,@dptr
 mov r4,a
 mov b,a
 inc dptr
 movx a,@dptr
 mov r5,a
 xrl a,b
 mov b,a
 inc dptr
 movx a,@dptr
 mov r6,a
 xrl a,b
 mov b,a
 inc dptr
 movx a,@dptr
 mov r7,a
 xrl a,b
 mov b,a
 inc dptr
 movx a,@dptr
 xrl a,b
 cjne a,#0xa7,badcrc
 mov a,r4
 cjne a,#1,notping
 mov r6,#4
 sjmp good
notping:
 cjne a,#2,notinfo
 mov r6,#88
 sjmp good
notinfo:
 cjne a,#6,bytecode
 sjmp add8
bytecode:
 cjne a,#0x81,badop
add8:
 mov a,r6
 add a,r7
 mov r6,a
 sjmp good
badcrc:
 mov r3,#0xd6
 mov r6,#0
 sjmp compose
badop:
 mov r3,#0xd7
 mov r6,#0
 sjmp compose
good:
 mov r3,#0xd5
compose:
 mov dptr,#0x8ad1
 mov a,#0x4f
 movx @dptr,a
 inc dptr
 inc dptr
 mov a,r3
 movx @dptr,a
 xrl a,#0xa7
 mov b,a
 inc dptr
 mov a,r5
 movx @dptr,a
 xrl a,b
 mov b,a
 inc dptr
 mov a,r6
 movx @dptr,a
 xrl a,b
 inc dptr
 movx @dptr,a
 mov dptr,#0x8b48
 mov a,#1
 movx @dptr,a
 inc dptr
 mov a,#0x8a
 movx @dptr,a
 inc dptr
 mov a,#0xd3
 movx @dptr,a
 mov r3,#1
 mov r2,#0x8a
 mov r1,#0xd1
 lcall 0x5f33
busy:
 ret
chain:
 ljmp 0x5551
